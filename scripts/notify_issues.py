"""Alerts as GitHub issue comments: GitHub then emails / pushes them to the repo owner.

No secret is needed: the workflow's temporary token may comment on this repository's issues.
Durable state (hashes of already-announced offers, last health alert) lives on the
``notification-state`` branch, never in the public site.

  python scripts/notify_issues.py               # new offers in the published snapshot
  python scripts/notify_issues.py --health      # lasting collection problems
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import requests
from internships_project.public_safety import assert_public, validate_snapshot

BRANCH = "notification-state"
MONTHS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
          "octobre", "novembre", "décembre")
FLAG_TEXT = {"cible": "🎯 cible", "francophone": "🇫🇷 francophone", "visa-uk": "🇬🇧 visa UK", "lm": "✉️ LM demandée",
             "debut-avril": "début avril", "signal": "📡 signal : trop tôt pour toi, écrire à l'équipe pour juillet"}
MAX_LISTED = 40


class GitHub:
    def __init__(self, token: str, repository: str):
        if not token or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository or ""):
            raise ValueError("Missing token or repository")
        self.repository = repository
        self.session = requests.Session()
        self.session.headers.update({"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                                     "X-GitHub-Api-Version": "2022-11-28"})
        self.api = f"https://api.github.com/repos/{repository}"

    def read_state(self, name: str) -> tuple[dict | None, str | None]:
        response = self.session.get(f"{self.api}/contents/{name}", params={"ref": BRANCH}, timeout=30)
        if response.status_code == 404:
            return None, None
        response.raise_for_status()
        blob = response.json()
        return json.loads(base64.b64decode(blob["content"])), blob["sha"]

    def write_state(self, name: str, document: dict, sha: str | None) -> None:
        payload = json.dumps(document, sort_keys=True).encode()
        assert_public(payload, name)
        self.ensure_branch()
        body = {"message": f"Update {name}", "branch": BRANCH, "content": base64.b64encode(payload).decode(),
                "author": {"name": "StageRadar", "email": "41898282+github-actions[bot]@users.noreply.github.com"}}
        if sha:
            body["sha"] = sha
        self.session.put(f"{self.api}/contents/{name}", json=body, timeout=30).raise_for_status()

    def ensure_branch(self) -> None:
        if self.session.get(f"{self.api}/branches/{BRANCH}", timeout=30).status_code == 200:
            return
        default = self.session.get(self.api, timeout=30).json()["default_branch"]
        head = self.session.get(f"{self.api}/git/ref/heads/{default}", timeout=30).json()["object"]["sha"]
        response = self.session.post(f"{self.api}/git/refs", json={"ref": f"refs/heads/{BRANCH}", "sha": head}, timeout=30)
        if response.status_code not in (201, 422):  # 422: created meanwhile by another run
            response.raise_for_status()

    def issue(self, title: str, body: str) -> int:
        response = self.session.get(f"{self.api}/issues", params={"state": "open", "per_page": 100,
                                                                  "creator": "github-actions[bot]"}, timeout=30)
        response.raise_for_status()
        for item in response.json():
            if item.get("title") == title and "pull_request" not in item:
                return item["number"]
        created = self.session.post(f"{self.api}/issues", json={"title": title, "body": body}, timeout=30)
        created.raise_for_status()
        return created.json()["number"]

    def comment(self, number: int, body: str) -> None:
        assert_public(body.encode(), "issue comment")
        self.session.post(f"{self.api}/issues/{number}/comments", json={"body": body}, timeout=30).raise_for_status()


def offer_key(record: dict) -> str:
    """Same vacancy, same key: company + title + city, across sources and URL changes."""
    text = "\x1f".join(re.sub(r"\W+", " ", str(record.get(field) or "")).casefold().strip()
                       for field in ("company", "title", "location"))
    return hashlib.sha256(text.encode()).hexdigest()


def alert_offers(snapshot: dict) -> dict[str, dict]:
    """Offers that deserve an alert: in "Pour toi" (summers included), read on the employer's own site."""
    validate_snapshot(snapshot)
    chosen = {}
    for record in snapshot["offers"]:
        if not record.get("default_view"):
            continue
        if urlsplit(record["url"]).hostname in {"www.jobteaser.com", "jobteaser.com"}:
            continue  # Sitemap entries are leads, not confirmed open vacancies.
        chosen.setdefault(offer_key(record), record)
    return chosen


def _escape(text: str) -> str:
    return re.sub(r"([\\\[\]()*_`<>#|])", r"\\\1", str(text or "")).replace("@", "@​")


# An offer the employer published over a week ago is still listed, but apart: the
# radar has only just read its source (a new or long-blocked one), it is not news.
OLDER_AFTER = timedelta(days=7)


def _published_long_ago(record: dict, now: datetime) -> bool:
    if not str(record.get("date_label") or "").startswith("Publiée"):
        return False
    try:
        return datetime.fromisoformat(record["published"]).date() < (now - OLDER_AFTER).date()
    except (KeyError, TypeError, ValueError):
        return False


def _offer_lines(records: list[dict], limit: int) -> list[str]:
    lines = []
    for record in records[:limit]:
        flags = [FLAG_TEXT[flag] for flag in record.get("flags", []) if flag in FLAG_TEXT]
        start = record["start"] if record["start"] != "Non précisé" else "début à confirmer"
        lines.append(f"- **{_escape(record['company'])}** · [{_escape(record['title'])}]({record['url']})"
                     f" · {_escape(record['location'])} · {record['kind']} · {_escape(start)}"
                     + (f" · {' · '.join(flags)}" if flags else ""))
    return lines


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count > 1 else ''}"


def format_offers(records: list[dict], site_url: str, *, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    ranked = sorted(records, key=lambda record: (-record.get("score", 0), record["company"].casefold()))
    recent = [record for record in ranked if not _published_long_ago(record, now)]
    older = [record for record in ranked if _published_long_ago(record, now)]
    parts = []
    if recent:
        parts.append(f"**{_plural(len(recent), 'nouvelle')} {'offres' if len(recent) > 1 else 'offre'}** pour toi\n\n"
                     + "\n".join(_offer_lines(recent, MAX_LISTED)))
    room = max(0, MAX_LISTED - len(recent))
    if older:
        heading = (f"**{_plural(len(older), 'offre')} plus {'anciennes' if len(older) > 1 else 'ancienne'}**, "
                   f"en ligne depuis plus d’une semaine, que le radar vient de lire")
        parts.append(heading + (" :\n\n" + "\n".join(_offer_lines(older, room)) if room else "."))
    more = len(records) - min(len(recent), MAX_LISTED) - min(len(older), room)
    if more > 0:
        parts.append(f"… et {more} autre{'s' if more > 1 else ''} sur le site.")
    footer = f"\n\n[Ouvrir le radar]({site_url})" if site_url else ""
    return "\n\n".join(parts) + footer


def monthly_issue_title(now: datetime) -> str:
    return f"Alertes StageRadar · {MONTHS[now.month - 1]} {now.year}"


def notify(snapshot: dict, github: GitHub, *, owner: str, site_url: str, now: datetime) -> int:
    current = alert_offers(snapshot)
    state, sha = github.read_state("seen.json")
    title = monthly_issue_title(now)
    body = (f"@{owner} les nouvelles offres de ton radar arrivent ici, en commentaires. GitHub te les envoie par mail "
            f"et, si tu as l’app GitHub, en notification.\n\nSite : {site_url or '(adresse GitHub Pages du dépôt)'}")
    if state is None:
        github.write_state("seen.json", {"version": 1, "seen": sorted(current), "updated": now.isoformat()}, None)
        github.comment(github.issue(title, body),
                       f"Radar initialisé : {len(current)} offres déjà en ligne pour toi. Les alertes portent sur les "
                       f"offres publiées à partir de maintenant." + (f"\n\n[Ouvrir le radar]({site_url})" if site_url else ""))
        return 0
    seen = set(state.get("seen", []))
    fresh = [record for key, record in current.items() if key not in seen]
    if not fresh:
        print("No new offer for the alert")
        return 0
    github.comment(github.issue(title, body), format_offers(fresh, site_url, now=now))
    # Mark as announced only after GitHub accepted the comment; keep at most a year of keys.
    keys = sorted(seen | set(current))[-20000:]
    github.write_state("seen.json", {"version": 1, "seen": keys, "updated": now.isoformat()}, sha)
    return len(fresh)


def health(github: GitHub, *, owner: str, now: datetime) -> str:
    """Comment once per 12 hours while the collection is failing and the site is stale."""
    results = os.environ.get("JOB_RESULTS", "").split()  # window, build, deploy
    failing = "failure" in results
    age = None
    try:
        response = requests.get(os.environ.get("PUBLIC_OFFERS_URL", ""), timeout=15, headers={"Cache-Control": "no-cache"})
        updated = datetime.fromisoformat(response.json()["updated"])
        age = now - updated if updated.tzinfo else None
    except (requests.RequestException, ValueError, KeyError, TypeError):
        pass
    state, sha = github.read_state("health.json")
    state = state or {}
    last = state.get("alerted_at")
    recent = False
    try:
        recent = bool(last) and now - datetime.fromisoformat(last) < timedelta(hours=12)
    except ValueError:
        pass
    title = "Santé du radar"
    if failing and (age is None or age >= timedelta(hours=3)) and not recent:
        since = f"{age.total_seconds() / 3600:.0f} h" if age else "une durée inconnue"
        github.comment(github.issue(title, f"@{owner} problèmes de collecte durables, s’il y en a."),
                       f"La collecte échoue et le site n’est plus mis à jour depuis {since}. "
                       f"Détail : {os.environ.get('RUN_URL', '')}")
        github.write_state("health.json", {"alerted_at": now.isoformat(), "failing": True}, sha)
        return "alerted"
    if not failing and state.get("failing") and "success" in results:
        github.comment(github.issue(title, f"@{owner} problèmes de collecte durables, s’il y en a."),
                       "La collecte fonctionne de nouveau et le site est à jour.")
        github.write_state("health.json", {"alerted_at": last or "", "failing": False}, sha)
        return "recovered"
    return "quiet"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, default=Path("public-snapshot/offers.json"))
    parser.add_argument("--health", action="store_true")
    args = parser.parse_args()
    github = GitHub(os.environ.get("GITHUB_TOKEN", ""), os.environ.get("GITHUB_REPOSITORY", ""))
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", github.repository.split("/")[0])
    now = datetime.now(timezone.utc)
    try:
        if args.health:
            print("Collection health: " + health(github, owner=owner, now=now))
        else:
            payload = args.snapshot.read_bytes()
            assert_public(payload, "notification snapshot")
            print(f"Alert comment posted: {notify(json.loads(payload), github, owner=owner, site_url=os.environ.get('PUBLIC_SITE_URL', ''), now=now)} new offers")
    except Exception as exc:
        print(f"::warning::Alert failed ({type(exc).__name__}); offers remain published")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
