"""Is an offer still taking applications, at the address where one actually applies?

An employer's public page can keep showing an advert, "Apply" button included, after its
application portal has closed it: BNP Paribas does. This module asks the portal, or the
employer's own posting service, and answers:

- "open": applications are accepted today;
- "closed": the portal refuses them, or the posting is gone;
- "paused": the employer has shut its whole recruitment site until a date;
- "unknown": the answer cannot be read from here.

It only reads public pages: it never signs in, fills in or submits anything, and a page
that asks to prove one is human is "unknown", not something to get round.

    python3 -m internships_project.open_check [--browser] URL [URL ...]

prints one "state<TAB>url<TAB>reason" line per address. --browser also opens the
script-based sites (Workday, Talentview, Sainoo…) in a local Chromium when Playwright is there.
"""
from __future__ import annotations

import html
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlparse

import requests

TIMEOUT = (8, 20)
SITE_PAUSE = 2.5  # seconds between two pages of the same site: BNP and Tal.net turn a hurried reader away


@dataclass(frozen=True)
class Check:
    state: str        # open, closed, paused or unknown
    reason: str = ""  # short, in French: shown on the site
    until: str = ""   # paused: last closed day, ISO


_CLOSED_TEXT = re.compile(
    r"n['’]acceptons plus (?:de|les) candidatures|(?:is|are) no longer (?:accepting applications|available|active|open)|"
    r"no longer accepting applications|(?:vacancy|opportunity|position|job|programme?) (?:is|has been) (?:now )?(?:closed|filled)|"
    r"(?:offre|annonce|poste) (?:n['’]est plus (?:disponible|en ligne)|(?:est |a été )?(?:déjà )?(?:pourvue?|clôturée?|expirée?))|"
    r"the page you are looking for doesn['’]t exist", re.I)
_HUMAN_CHECK = re.compile(r"quick check needed|confirm you['’]re a real person|verify you are (?:a )?human|are you a robot|"
                          r"vérifiez que vous êtes (?:bien )?(?:un )?humain", re.I)
_MONTHS = {name: number for number, names in enumerate((
    ("janvier", "january"), ("février", "fevrier", "february"), ("mars", "march"), ("avril", "april"), ("mai", "may"),
    ("juin", "june"), ("juillet", "july"), ("août", "aout", "august"), ("septembre", "september"),
    ("octobre", "october"), ("novembre", "november"), ("décembre", "decembre", "december")), 1) for name in names}
HUMAN_CHECK = "le site demande de prouver qu’on est humain"
CLOSED = "l’employeur n’accepte plus de candidatures"
WITHDRAWN = "l’employeur a retiré l’annonce"


def visible_text(page_html: str) -> str:
    """The page's words, without markup, scripts or styles."""
    bare = re.sub(r"<(script|style|noscript|template)\b.*?</\1>", " ", page_html, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", bare))).strip()


def asks_for_a_human(page_html: str) -> bool:
    return bool(_HUMAN_CHECK.search(visible_text(page_html)[:2000]))


def site_closed_until(page_html: str) -> str:
    """The last day of an announced closure of the whole recruitment site, as ISO, or ''.

    Amundi and Crédit Agricole CIB: "fermé du 18 décembre 2026 au 4 janvier 2027 inclus".
    """
    text = visible_text(page_html)
    if not re.search(r"(?:site de recrutement|careers? (?:web)?site)[^.]{0,80}(?:fermé|closed)|fermeture temporaire|temporary closure", text, re.I):
        return ""
    span = re.search(r"\b(?:au|jusqu['’]au|to|until)\s+(\d{1,2})(?:er|st|nd|rd|th)?\s+([a-zàâéèêîôûç]{3,10})\.?\s+(20\d{2})", text, re.I)
    if not span or span[2].casefold() not in _MONTHS:
        return ""
    try:
        return date(int(span[3]), _MONTHS[span[2].casefold()], int(span[1])).isoformat()
    except ValueError:
        return ""


def _day(iso: str) -> str:
    names = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")
    value = date.fromisoformat(iso)
    return f"{'1er' if value.day == 1 else value.day} {names[value.month - 1]}"


def closure_reason(iso: str) -> str:
    return f"site de recrutement fermé par l’employeur jusqu’au {_day(iso)} inclus"


def _get(url: str, **kwargs) -> requests.Response:
    return requests.get(url, timeout=TIMEOUT, headers={"Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8", **kwargs.pop("headers", {})}, **kwargs)


def _from_page(status: int, page_html: str, apply_marks: str = "") -> Check:
    """Judge one public page: gone, refusing applications, shut for a while, or showing its apply form."""
    if status in (404, 410):
        return Check("closed", "l’annonce n’existe plus")
    if status >= 400:
        # BNP's portal answers a closed offer with an error page that says so.
        refused = _CLOSED_TEXT.search(visible_text(page_html))
        return Check("closed", CLOSED) if refused else Check("unknown", f"réponse HTTP {status}")
    if asks_for_a_human(page_html):
        return Check("unknown", HUMAN_CHECK)
    until = site_closed_until(page_html)
    if until:
        return Check("paused", closure_reason(until), until)
    if apply_marks and re.search(apply_marks, page_html, re.I):
        return Check("open")
    if _CLOSED_TEXT.search(visible_text(page_html)):
        return Check("closed", CLOSED)
    return Check("unknown", "page lue, sans formulaire de candidature visible")


def _oracle(url: str) -> Check | None:
    """Oracle's public posting service returns nothing for a requisition that was taken down."""
    parsed = urlparse(url)
    match = re.search(r"/sites/([^/]+)/(?:job|requisitions/(?:job|preview))/(\d+)", parsed.path)
    if not match:
        return None
    response = _get(f"https://{parsed.hostname}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails", params={
        "expand": "all", "onlyData": "true", "finder": f'ById;Id="{match[2]}",siteNumber={match[1]}'}, headers={"Accept": "application/json"})
    if response.status_code >= 400:
        return Check("unknown", f"réponse HTTP {response.status_code}")
    try:
        items = response.json().get("items")
    except ValueError:
        return Check("unknown", "réponse illisible")
    if not isinstance(items, list):
        return Check("unknown", "réponse illisible")
    return Check("open") if items else Check("closed", WITHDRAWN)


def _workday_parts(url: str) -> tuple[str, str] | None:
    parsed = urlparse(url)
    match = re.match(r"^/(?:[a-z]{2}-[A-Z]{2}/)?([^/]+)/job/(.+?)/?$", parsed.path)
    if not match or not (parsed.hostname or "").endswith(".myworkdayjobs.com"):
        return None
    tenant = parsed.hostname.split(".")[0]
    return f"https://{parsed.hostname}/en-US/{match[1]}", f"/wday/cxs/{tenant}/{match[1]}/job/{match[2]}"


def _workday_answer(status: int, payload: object) -> Check:
    payload = payload if isinstance(payload, dict) else {}
    # S21: no such posting. S22 ("permission denied"): a posting taken down. A throttled request has neither.
    if status in (404, 410) or payload.get("errorCode") in {"S21", "S22"}:
        return Check("closed", WITHDRAWN)
    info = payload.get("jobPostingInfo")
    if status != 200 or not isinstance(info, dict):
        return Check("unknown", f"réponse HTTP {status}")
    if info.get("canApply") is False or info.get("posted") is False:
        return Check("closed", CLOSED)
    return Check("open")


# What an open offer shows on the sites whose plain page is enough.
_APPLY_MARKS = (
    (re.compile(r"\.tal\.net$"), r'class="[^"]*\bapply-form\b'),
    (re.compile(r"^bwelcome\.hr\.bnpparibas$"), r"externalcareers/(?:Login|ApplicationMethods|Register)|JobDetail"),
    (re.compile(r"^(?:jobs\.amundi\.com|jobs\.ca-cib\.com|jobs\.candriam\.com|.*\.talent-soft\.com)$"), r"bt_Postuler|btnPostuler"),
    (re.compile(r"^careers\.blackrock\.com$"), r'data-selector-name="job-apply-link"'),
    (re.compile(r"^jobs\.smartrecruiters\.com$"), r"oneclick-ui/company/|st-apply"),
)


_BNP_PORTAL_LINK = re.compile(
    r"https://bwelcome\.hr\.bnpparibas/[A-Za-z_]{2,6}/externalcareers/JobDetails\?[^\"'<>\s]*?\bjobId=(\d{3,9})")


def _bnp_public(host: str) -> bool:
    return host in {"group.bnpparibas", "careers.cib.bnpparibas"}


def bnp_portal(page_html: str) -> Check:
    """BNP's public pages keep closed adverts, "Postuler" button included: only its portal knows."""
    link = _BNP_PORTAL_LINK.search(page_html)
    if not link:
        return Check("unknown", "lien vers le portail de candidature introuvable")
    return check(f"https://bwelcome.hr.bnpparibas/fr_FR/externalcareers/JobDetails?jobId={link[1]}")


def check(url: str) -> Check:
    """Ask the employer, over plain HTTP, whether this address still takes applications."""
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if parsed.scheme != "https" or not host:
        return Check("unknown", "adresse non valide")
    try:
        if "oraclecloud." in host:
            answer = _oracle(url)
            if answer:
                return answer
        workday = _workday_parts(url)
        if workday:
            response = _get(f"https://{host}{workday[1]}", headers={"Accept": "application/json"})
            try:
                return _workday_answer(response.status_code, response.json())
            except ValueError:
                return _workday_answer(response.status_code, None)
        response = _get(url)
        if _bnp_public(host) and response.status_code < 400:
            return bnp_portal(response.text)
        marks = next((mark for pattern, mark in _APPLY_MARKS if pattern.search(host)), "")
        return _from_page(response.status_code, response.text, marks)
    except requests.RequestException as exc:
        return Check("unknown", "délai dépassé" if isinstance(exc, requests.Timeout) else "connexion interrompue")


def _check_in_browser(urls: list[str]) -> dict[str, Check]:
    """Script-based career sites: read what the page shows a visitor, in a local Chromium."""
    from playwright.sync_api import Error as BrowserError
    from playwright.sync_api import sync_playwright
    answers: dict[str, Check] = {}
    with sync_playwright() as playwright:
        # As for the collection: BNP refuses a headless browser on a runner, which has a virtual screen.
        browser = playwright.chromium.launch(headless=not (os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("DISPLAY")))
        try:
            for url in urls:
                page = browser.new_page(locale="fr-FR")
                try:
                    workday = _workday_parts(url)
                    if workday:
                        page.goto(workday[0], wait_until="domcontentloaded", timeout=40_000)
                        page.wait_for_timeout(1500)
                        status, body = page.evaluate(
                            "async path => { const r = await fetch(path, {headers: {Accept: 'application/json'}});"
                            " let body = null; try { body = await r.json(); } catch {} return [r.status, body]; }", workday[1])
                        answers[url] = _workday_answer(status, body)
                        continue
                    response = page.goto(url, wait_until="domcontentloaded", timeout=40_000)
                    status = response.status if response else 200
                    if _bnp_public(urlparse(url).hostname or "") and status < 400:
                        answers[url] = bnp_portal(page.content())
                        continue
                    page.wait_for_timeout(6000)
                    answer = _from_page(status, page.content())
                    if answer.state == "unknown" and not asks_for_a_human(page.content()) and page.evaluate(
                            "() => [...document.querySelectorAll('a,button,input[type=submit]')].some(e => e.offsetParent !== null && !e.disabled"
                            " && /^(?:je |commencer à )?postule|^(?:start to )?apply|^candidater|intéressé/i.test((e.innerText || e.value || '').trim()))"):
                        answer = Check("open")
                    answers[url] = answer
                except BrowserError as exc:
                    answers[url] = Check("unknown", f"navigateur : {type(exc).__name__}")
                finally:
                    page.close()
        finally:
            browser.close()
    return answers


def check_many(urls: list[str], browser: bool = False) -> dict[str, Check]:
    """One answer per address. browser: read the script-based sites in a local Chromium when there is one."""
    answers: dict[str, Check] = {}
    last_read: dict[str, float] = {}
    for url in dict.fromkeys(urls):
        site = urlparse(url).hostname or ""
        if site in last_read:
            time.sleep(max(0.0, last_read[site] + SITE_PAUSE - time.monotonic()))
        answers[url] = check(url)
        last_read[site] = time.monotonic()
    doubtful = [url for url, answer in answers.items() if answer.state == "unknown" and answer.reason != HUMAN_CHECK]
    if browser and doubtful:
        try:
            answers.update(_check_in_browser(doubtful))
        except Exception as exc:  # No Playwright or no Chromium here: the plain answers stand.
            print(f"navigateur indisponible : {type(exc).__name__}", file=sys.stderr)
    return answers


def main(arguments: list[str]) -> int:
    urls = [value for value in arguments if not value.startswith("--")]
    if not urls:
        print(__doc__)
        return 2
    for url, answer in check_many(urls, browser="--browser" in arguments).items():
        print("\t".join((answer.state, url, answer.reason)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
