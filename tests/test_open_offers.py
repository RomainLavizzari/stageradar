"""An offer shown to him must still take applications, and an old one must never pass for a new one."""
import json
from datetime import datetime, timedelta, timezone

import pytest
import requests

from internships_project import internships as jobs
from internships_project import closures, offer_state, open_check
from internships_project.public_safety import validate_closed
from scripts import build_internships_pages as build
from tests.fixtures_offers import confirmed_offers, sample_offers

NOW = datetime(2027, 1, 1, 23, 54, tzinfo=timezone.utc)
# BNP Paribas on 1 January 2027: the public page still said "Postuler" for an offer its portal had closed.
BNP_PAGE = """<html><body><h1>Stage - Portfolio Manager - Real Estate Finance - H/F</h1>
<p>Type de contrat Stage Localisation Paris, Île-de-France, France Référence 1 Mise à jour le 11.12.2026</p>
<p>Le stage débute en juillet 2027 au sein de l'équipe Real Estate Finance.</p>
<a href="https://bwelcome.hr.bnpparibas/fr_FR/externalcareers/RecommendationMethods">CV</a>
<a href="https://bwelcome.hr.bnpparibas/fr_FR/externalcareers/JobDetails?jobId=115579&amp;source=BNP+Paribas+website">Postuler</a>
</body></html>"""
BNP_URL = "https://group.bnpparibas/emploi-carriere/offre-emploi/stage-portfolio-manager"
PORTAL_CLOSED = "<html><title>Erreur</title><body>Votre carrière commence ici Nous n'acceptons plus de candidatures pour cette offre</body></html>"
PORTAL_OPEN = '<html><body>Real Estate Finance <a href="https://bwelcome.hr.bnpparibas/fr_FR/externalcareers/Login">Postuler</a></body></html>'
CLOSED_SITE = ("<html><title>Page d'attente</title><body>Fermeture temporaire du site de recrutement. Notre site de recrutement est "
               "temporairement fermé du 18 décembre 2026 au 4 janvier 2027 inclus. Revenez dès le 5 janvier 2027.</body></html>")
QUICK_CHECK = "<html><body>Quick Check Needed We just need to confirm you're a real person. Please check the box below.</body></html>"


class Answer:
    def __init__(self, status=200, text="", payload=None):
        self.status_code, self.text, self.payload = status, text, payload
        self.content, self.headers = text.encode(), {}

    def json(self):
        if self.payload is None:
            raise ValueError("no JSON")
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)


def answering(monkeypatch, answer):
    asked = []
    def get(url, **kwargs):
        asked.append(url)
        if isinstance(answer, Exception):
            raise answer
        return answer
    monkeypatch.setattr(open_check.requests, "get", get)
    return asked


@pytest.mark.parametrize("status", [403, 404])
def test_bnp_offer_closed_on_its_portal_is_not_published(monkeypatch, status):
    asked = answering(monkeypatch, Answer(status, PORTAL_CLOSED))
    assert jobs._career_detail(BNP_URL, "BNP Paribas", html_override=BNP_PAGE) is None
    assert asked == ["https://bwelcome.hr.bnpparibas/fr_FR/externalcareers/JobDetails?jobId=115579"]


def test_bnp_offer_open_on_its_portal_is_published(monkeypatch):
    answering(monkeypatch, Answer(200, PORTAL_OPEN))
    job = jobs._career_detail(BNP_URL, "BNP Paribas", html_override=BNP_PAGE)
    assert job.application == "open" and jobs.start_month(job.start_period) == "2027-07"


@pytest.mark.parametrize("answer", [Answer(503, "busy"), Answer(403, "Access denied"), requests.Timeout()])
def test_a_silent_portal_keeps_the_offer_but_unconfirmed(monkeypatch, answer):
    answering(monkeypatch, answer)
    job = jobs._career_detail(BNP_URL, "BNP Paribas", html_override=BNP_PAGE)
    assert job.application == "unknown"
    state = offer_state.availability(job, ("", ""), NOW)
    assert state["availability"] == "unverified" and "portail" in state["availability_note"]


@pytest.mark.parametrize("url, answer, state", [
    ("https://x.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/Campus/job/6878/", Answer(200, payload={"items": []}), "closed"),
    ("https://x.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/Campus/job/6684/", Answer(200, payload={"items": [{"Id": "6684"}]}), "open"),
    ("https://jll.wd1.myworkdayjobs.com/en-US/jllcareers/job/Paris/Intern_REQ1", Answer(403, payload={"errorCode": "S22"}), "closed"),
    ("https://jll.wd1.myworkdayjobs.com/en-US/jllcareers/job/Paris/Intern_REQ1", Answer(429, "slow down"), "unknown"),
    ("https://jll.wd1.myworkdayjobs.com/en-US/jllcareers/job/Paris/Intern_REQ1",
     Answer(200, payload={"jobPostingInfo": {"canApply": True, "posted": True}}), "open"),
    ("https://morganstanley.tal.net/candidate/opp/1/en-GB", Answer(200, "<p>This program is no longer active.</p>"), "closed"),
    ("https://morganstanley.tal.net/candidate/opp/2/en-GB", Answer(200, '<form method="post" class="apply-form"></form>'), "open"),
    ("https://rothschildandco.tal.net/candidate/opp/3/en-GB", Answer(200, QUICK_CHECK), "unknown"),
    ("https://jobs.amundi.com/offre-de-emploi/emploi-x_1.aspx", Answer(200, CLOSED_SITE), "paused"),
    ("https://careers.example.com/job/1", Answer(404, ""), "closed"),
    ("https://careers.example.com/job/1", Answer(200, "<p>Une belle offre</p>"), "unknown"),
])
def test_checker_reads_what_each_site_answers(monkeypatch, url, answer, state):
    answering(monkeypatch, answer)
    assert open_check.check(url).state == state


def test_announced_closure_gives_its_date_and_waits_for_the_reopening(monkeypatch):
    assert open_check.site_closed_until(CLOSED_SITE) == "2027-01-04"
    monkeypatch.setattr(jobs.requests, "get", lambda *args, **kwargs: Answer(200, CLOSED_SITE))
    _, check, _ = jobs._collect_source("Test closed site", jobs._amundi_jobs, ("", ""), True)
    assert "fermé par l’employeur jusqu’au 4 janvier inclus" in check["error"]
    if datetime.now(timezone.utc) < datetime(2027, 1, 4, tzinfo=timezone.utc):
        assert check["next_retry_at"].startswith("2027-01-05")


def test_a_robot_check_is_left_alone_for_a_day(monkeypatch):
    monkeypatch.setattr(jobs.requests, "get", lambda *args, **kwargs: Answer(200, QUICK_CHECK))
    _, check, _ = jobs._collect_source("Test robot check", jobs._talnet_campus_jobs, ("x", ("https://x.tal.net/board", "X")), True)
    assert "anti-robot" in check["error"]
    assert datetime.fromisoformat(check["retry_not_before"]) - datetime.now(timezone.utc) > timedelta(hours=23)


def test_a_campus_board_that_starts_asking_for_a_human_is_not_opened_further(monkeypatch):
    tile = ('<li class="opp-container"><a href="https://x.tal.net/opp/{0}-Real-Estate-Finance-Internship/en-GB">Real Estate Finance Internship {0}</a></li>')
    opened = []
    def get(url, **kwargs):
        opened.append(url)
        return Answer(200, "9 results match " + "".join(tile.format(n) for n in range(1, 10)) if "board" in url else QUICK_CHECK)
    monkeypatch.setattr(jobs.requests, "get", get)
    with pytest.raises(jobs._PartialSourceError) as failure:
        jobs._talnet_campus_jobs("X", ("https://x.tal.net/board", "X"))
    assert len(failure.value.failed_urls) == 9 and len(opened) <= 4  # the list, then the pages already on their way
    assert datetime.fromisoformat(failure.value.retry_not_before) - datetime.now(timezone.utc) > timedelta(hours=23)


def record(**changes):
    return {"title": "Portfolio Manager - Fund Financing", "company": "BNP Paribas", "location": "Paris · France",
            "start_month": "2027-03", "url": "https://careers.cib.bnpparibas/jobs/stage-portfolio-manager/",
            "discovered_at": "2026-12-11T09:00:00+00:00", **changes}


def test_the_same_vacancy_at_another_address_is_not_new(tmp_path):
    path = tmp_path / "discovered_at.json"
    before = offer_state.History(NOW - timedelta(days=1))
    before.remember([record()])
    before.save(path)
    today = offer_state.History.load(path, [], NOW)
    moved = record(url=BNP_URL, title="Stage - Portfolio Manager – Fund Financing")
    assert today.first_seen(moved) == "2026-12-11T09:00:00+00:00"
    assert today.first_seen(record(url=BNP_URL, start_month="2027-09")) == NOW.isoformat(timespec="seconds")  # the next intake is new


def test_an_offer_that_left_for_a_week_keeps_its_first_date(tmp_path):
    path = tmp_path / "discovered_at.json"
    path.write_text(json.dumps({"https://a.example/1": "2026-12-01T08:00:00+00:00"}))  # the file's first version
    history = offer_state.History.load(path, [], NOW - timedelta(days=7))
    history.save(path)  # a collection without it
    assert offer_state.History.load(path, [], NOW).first_seen(record(url="https://a.example/1")) == "2026-12-01T08:00:00+00:00"


def test_an_undated_offer_back_at_another_address_keeps_its_first_detection(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "CACHE_PATH", tmp_path / "cache" / "internships_cache.json")
    monkeypatch.delenv("PUBLIC_OFFERS_URL", raising=False)
    today, before = datetime.now(timezone.utc), datetime.now(timezone.utc) - timedelta(days=22)
    offer = jobs.replace(sample_offers()[0], published=today.date().isoformat(), published_inferred=True, deadline="")
    monkeypatch.setattr(jobs, "load_opportunities", lambda refresh=False: ([offer], [], today))
    monkeypatch.setattr(jobs, "source_checks", lambda: {})
    monkeypatch.setattr(jobs, "offer_confirmations", lambda: {offer.url: (today.isoformat(), "")})
    history = offer_state.History(before)
    history.remember([{"title": "Real Estate Finance Analyst", "company": "BNP Paribas", "location": "Paris · France", "start_month": "2027-05",
                       "url": "https://careers.cib.bnpparibas/jobs/the-other-address/", "discovered_at": before.isoformat(timespec="seconds")}])
    history.save(tmp_path / "cache" / "discovered_at.json")
    build.build_site(tmp_path / "site")
    row = json.loads((tmp_path / "site" / "offers.json").read_text())["offers"][0]
    assert row["published"] == before.date().isoformat() and row["date_label"].startswith("Détectée le ")


def test_only_offers_he_can_apply_to_today_are_in_his_view(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "CACHE_PATH", tmp_path / "cache" / "internships_cache.json")
    monkeypatch.delenv("PUBLIC_OFFERS_URL", raising=False)
    stale = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
    monkeypatch.setattr(jobs, "load_opportunities", lambda refresh=False: (sample_offers(), [], datetime.now(timezone.utc)))
    monkeypatch.setattr(jobs, "source_checks", lambda: {})
    monkeypatch.setattr(jobs, "offer_confirmations", lambda: confirmed_offers(
        ref_paris=(stale, "contrôle anti-robot : à ouvrir soi-même"),
        vie_infra_ny=(stale, "site de recrutement fermé par l’employeur jusqu’au 4 janvier inclus"),
        dette_immobiliere=(stale, "HTTP 500")))
    build.build_site(tmp_path / "site")
    offers = {row["title"]: row for row in json.loads((tmp_path / "site" / "offers.json").read_text())["offers"]}
    dated = offers["Real Estate Finance Analyst"]  # not confirmed for four days, but its employer announced a later closing date
    assert dated["availability"] == "unverified" and dated["deadline"] and dated["default_view"]
    shut = offers["V.I.E. - Infrastructure Finance"]
    assert shut["availability"] == "paused" and "4 janvier" in shut["availability_note"] and not shut["default_view"]
    assert offers["Analyste Dette Immobilière"]["availability"] == "unverified" and not offers["Analyste Dette Immobilière"]["default_view"]
    assert offers["Summer Analyst - Leveraged Finance"]["default_view"]


def test_confirmations_come_from_the_last_successful_reading(monkeypatch):
    def source(status, job, **check):
        return {"updated": "2026-12-30T10:00:00+00:00", "jobs": [job], "check": {"status": status, **check}}
    job = sample_offers()[0]
    silent = jobs.replace(sample_offers()[2], application="unknown")
    monkeypatch.setattr(jobs, "_load_source_job_cache", lambda: None)
    monkeypatch.setattr(jobs, "_source_job_cache", {
        "read": source("ok", job, last_success="2027-01-01T10:00:00+00:00"),
        "down": source("stale", jobs.replace(job, url="https://a.example/2"), last_success="2026-12-20T10:00:00+00:00", error="HTTP 500"),
        "partial": source("stale", jobs.replace(job, url="https://a.example/3"), last_success="2026-12-20T10:00:00+00:00", cache_status="partial",
                          checked_at="2027-01-01T11:00:00+00:00", error="collecte incomplète : 1 fiche(s) indisponible(s)"),
        "portal": source("ok", silent, last_success="2027-01-01T10:00:00+00:00"),
    })
    seen = jobs.offer_confirmations()
    assert seen[job.url] == ("2027-01-01T10:00:00+00:00", "")
    assert seen["https://a.example/2"] == ("2026-12-20T10:00:00+00:00", "HTTP 500")
    assert seen["https://a.example/3"] == ("2027-01-01T11:00:00+00:00", "")
    assert seen[silent.url][0] == ""


def test_start_dates_and_languages_hidden_in_the_offer_page_are_read():
    assert jobs._yearless_start("Start date: 1st January. Your team", "2027 Internship Ultra High Net Worth (6 Months)") == "January 2027"
    assert jobs._yearless_start("Start date: July 1st, 2027 Your program", "2027 Internship") == ""
    assert jobs.start_month(jobs._start_period("Start date: July 1st, 2027 Your program")) == "2027-07"
    assert jobs.start_month(jobs._start_period("runs for 10 weeks, starting on Monday 14 June 2027 and finishing")) == "2027-06"
    advert = jobs.replace(sample_offers()[0], company="BlackRock", title="2027 Off-cycle Internship Program - EMEA", location="London, England",
        start_period="", description="Interested candidates should apply to the 'Private Markets Investing' business function. We are currently offering "
        "Off-Cycle Internship positions within our Private Debt Team for the following periods: Paris: June to December 2027 Frankfurt Cash Sales: "
        "apply to the 'Global Capital Markets' business function. Positions within our Cash Sales team for the following periods: Frankfurt: Q1 2027 start")
    paris = jobs._blackrock_cohort(advert)
    assert paris.location == "Paris" and paris.start_period == "June 2027" and "Private Markets Investing" in paris.title


def test_jobteaser_is_no_longer_read():
    assert not any("jobteaser" in name.casefold() for name, _, _ in jobs._opportunity_source_tasks())


@pytest.mark.parametrize("portal, state", [(Answer(404, PORTAL_CLOSED), "closed"), (Answer(200, PORTAL_OPEN), "open"), (Answer(502, ""), "unknown")])
def test_a_bnp_public_page_is_judged_by_its_portal(monkeypatch, portal, state):
    monkeypatch.setattr(open_check.requests, "get", lambda url, **kwargs: portal if "bwelcome" in url else Answer(200, BNP_PAGE))
    assert open_check.check(BNP_URL).state == state


def left_since(days=1, *urls):
    """A history where these addresses were last shown this many days ago."""
    history = offer_state.History(NOW)
    for url in urls:
        stamp = (NOW - timedelta(days=days)).isoformat(timespec="seconds")
        history.urls[url] = [stamp, stamp]
    return history


def test_an_offer_that_left_is_called_closed_after_two_agreeing_answers(tmp_path):
    path, url = tmp_path / "closures.json", "https://careers.example.com/job/1"
    history, asked = left_since(1, url), []
    def ask(urls, answer=open_check.Check("closed", open_check.WITHDRAWN)):
        asked.append(urls)
        return {each: answer for each in urls}
    assert closures.follow(history, set(), path, ask)[0] == []  # one reading is not enough
    history.now = NOW + timedelta(hours=1)
    assert closures.follow(history, set(), path, ask)[0] == [] and asked[-1] == []  # too soon to ask again
    history.now = NOW + timedelta(hours=3)
    closed, _ = closures.follow(history, set(), path, ask)
    assert closed == [{"url": url, "reason": open_check.WITHDRAWN, "since": "2027-01-01"}]
    validate_closed({"updated": NOW.isoformat(), "offers": closed})
    history.now = NOW + timedelta(days=2)
    assert closures.follow(history, set(), path, ask)[0] == closed and asked[-1] == []  # settled: never asked again
    assert closures.follow(history, set(), path)[0] == closed  # a build without collection only repeats it
    assert closures.follow(history, {url}, path, ask)[0] == []  # back on the site: no longer closed
    assert closures.follow(history, set(), path)[0] == []


@pytest.mark.parametrize("second", ["open", "unknown"])
def test_one_failed_page_does_not_close_an_offer(tmp_path, second):
    path, url = tmp_path / "closures.json", "https://careers.example.com/job/1"
    history = left_since(1, url)
    closures.follow(history, set(), path, lambda urls: {url: open_check.Check("closed", "l’annonce n’existe plus")})
    history.now = NOW + timedelta(hours=3)
    assert closures.follow(history, set(), path, lambda urls: {each: open_check.Check(second) for each in urls})[0] == []


def test_departed_offers_are_asked_a_few_at_a_time_and_not_for_ever(tmp_path):
    urls = [f"https://one.example.com/job/{n}" for n in range(9)] + [f"https://site{n}.example.com/job" for n in range(20)]
    history, asked = left_since(5, *urls), []
    history.urls["https://old.example.com/job"] = [(NOW - timedelta(days=90)).isoformat()] * 2
    history.urls["https://www.jobteaser.com/fr/job-offers/1"] = [(NOW - timedelta(days=1)).isoformat()] * 2  # never read
    def ask(batch):
        asked.append(batch)
        return {url: open_check.Check("open") for url in batch}
    for _ in range(6):
        closures.follow(history, set(), tmp_path / "closures.json", ask)
    assert all(len(batch) <= closures.ASKED_PER_RUN for batch in asked)
    assert max(sum("one.example" in url for url in batch) for batch in asked) == closures.ASKED_PER_SITE
    assert sorted(sum(asked, [])) == sorted(urls)  # each once, and the one gone for three months is forgotten
    (tmp_path / "closures.json").write_text(json.dumps({"version": closures.VERSION, "offers": {"https://x": {"state": "closed"}}}))
    assert closures.follow(history, set(), tmp_path / "closures.json")[0] == []  # a damaged file starts afresh


def test_the_site_publishes_the_closed_offers(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "CACHE_PATH", tmp_path / "cache" / "internships_cache.json")
    monkeypatch.delenv("PUBLIC_OFFERS_URL", raising=False)
    monkeypatch.setattr(jobs, "load_opportunities", lambda refresh=False: (sample_offers(), [], datetime.now(timezone.utc)))
    monkeypatch.setattr(jobs, "source_checks", lambda: {})
    monkeypatch.setattr(jobs, "offer_confirmations", confirmed_offers)
    gone = "https://careers.example.com/job/closed"
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec="seconds")
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "discovered_at.json").write_text(json.dumps({gone: yesterday}))
    (tmp_path / "cache" / "closures.json").write_text(json.dumps({"version": closures.VERSION, "offers": {gone: {
        "state": "closed", "reason": open_check.CLOSED, "since": yesterday, "confirmed": True, "ask_at": yesterday}}}))
    build.build_site(tmp_path / "site")
    published = json.loads((tmp_path / "site" / "closed.json").read_text())
    validate_closed(published)
    assert published["offers"] == [{"url": gone, "reason": open_check.CLOSED, "since": yesterday[:10]}]
    with pytest.raises(ValueError):
        validate_closed({**published, "offers": [{**published["offers"][0], "company": "X"}]})


def test_pages_of_one_site_are_read_slowly(monkeypatch):
    waits = []
    monkeypatch.setattr(open_check, "check", lambda url: open_check.Check("open"))
    monkeypatch.setattr(open_check.time, "sleep", waits.append)
    open_check.check_many(["https://a.example.com/1", "https://b.example.com/1", "https://a.example.com/2"])
    assert len(waits) == 1 and 0 < waits[0] <= open_check.SITE_PAUSE


def test_a_bnp_page_that_refuses_plain_readers_is_read_in_a_browser(monkeypatch):
    """On the runner the public page answers a browser only; the portal it links to still decides."""
    class Page:
        def goto(self, url, **kwargs):
            return type("Response", (), {"status": 200})()
        def content(self):
            return BNP_PAGE
        def close(self):
            pass
    class Browser:
        def new_page(self, **kwargs):
            return Page()
        def close(self):
            pass
    class Playwright:
        chromium = type("Chromium", (), {"launch": staticmethod(lambda **kwargs: Browser())})
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
    sync_api = pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr(sync_api, "sync_playwright", Playwright)
    monkeypatch.setattr(open_check.requests, "get", lambda url, **kwargs: Answer(404, PORTAL_CLOSED) if "bwelcome" in url else Answer(403, "Access denied"))
    assert open_check.check(BNP_URL).state == "unknown"
    assert open_check.check_many([BNP_URL], browser=True)[BNP_URL].state == "closed"
