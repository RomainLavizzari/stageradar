"""Alert comments: which offers, how they read, and the baseline on the first run."""
from datetime import datetime, timezone

from scripts import notify_issues as notify


def record(title, **extra):
    base = {"title": title, "company": "BNP Paribas", "location": "Paris · France", "location_source": "Paris",
            "kind": "Stage", "url": "https://careers.cib.bnpparibas/jobs/" + title.casefold().replace(" ", "-") + "/",
            "published": "2026-12-11", "date_label": "Publiée le 11 décembre 2026", "start": "mai 2027",
            "start_month": "2027-05", "family": "Financement immobilier", "logo": "", "categories": ["Stage"],
            "track": "Financement CIB", "zone": "Paris", "flags": ["cible"], "score": 90, "default_view": True}
    base.update(extra)
    return base


def snapshot(*records):
    return {"updated": "2026-12-11T17:00:00+00:00", "generated": "2026-12-11T17:01:00+00:00",
            "sources": {"checked": 1, "unavailable": 0, "retained": 0}, "offers": list(records)}


class FakeGitHub:
    def __init__(self, state=None):
        self.state, self.comments, self.issues, self.writes = state, [], [], []

    def read_state(self, name):
        return (self.state, "sha") if self.state is not None else (None, None)

    def write_state(self, name, document, sha):
        self.writes.append(document)

    def issue(self, title, body):
        self.issues.append((title, body))
        return 1

    def comment(self, number, body):
        self.comments.append(body)


NOW = datetime(2026, 12, 11, 17, 5, tzinfo=timezone.utc)


def test_only_confirmed_offers_of_the_default_view_are_alerted():
    chosen = notify.alert_offers(snapshot(
        record("Real Estate Finance Analyst"),
        record("Old Offer", default_view=False, flags=["hors-fenetre"]),
        record("Summer Analyst", kind="Summer", categories=["Summer"]),
        record("Lead", url="https://www.jobteaser.com/fr/job-offers/x"),
    ))
    assert [offer["title"] for offer in chosen.values()] == ["Real Estate Finance Analyst", "Summer Analyst"]


def test_first_run_sets_a_baseline_without_listing_offers():
    github = FakeGitHub()
    assert notify.notify(snapshot(record("A"), record("B")), github, owner="RomainLavizzari", site_url="https://x.github.io/r/", now=NOW) == 0
    assert len(github.writes[0]["seen"]) == 2
    assert github.comments[0].startswith("Radar initialisé : 2 offres")
    assert github.issues[0][0] == "Alertes StageRadar · décembre 2026"
    assert "@RomainLavizzari" in github.issues[0][1]


def test_new_offers_are_listed_once():
    first = snapshot(record("A"))
    seen = list(notify.alert_offers(first))
    github = FakeGitHub({"version": 1, "seen": seen, "updated": ""})
    assert notify.notify(snapshot(record("A"), record("B [x](y) @team")), github, owner="o", site_url="", now=NOW) == 1
    comment = github.comments[0]
    assert comment.startswith("**1 nouvelle offre** pour toi")
    assert "B \\[x\\]\\(y\\) @​team" in comment and "🎯 cible" in comment
    assert len(github.writes[0]["seen"]) == 2
    github = FakeGitHub({"version": 1, "seen": github.writes[0]["seen"], "updated": ""})
    assert notify.notify(snapshot(record("A"), record("B [x](y) @team")), github, owner="o", site_url="", now=NOW) == 0
    assert not github.comments


def test_offers_published_long_ago_are_listed_apart():
    recent = record("Fund Finance Intern", published="2026-12-10", date_label="Publiée le 10 décembre 2026")
    older = record("Project Finance Intern", published="2026-11-02", date_label="Publiée le 2 novembre 2026")
    detected = record("Infra Intern", published="2026-11-02", date_label="Détectée le 2 novembre 2026")
    comment = notify.format_offers([older, recent, detected], "https://x.github.io/r/", now=NOW)
    news, rest = comment.split("plus ancienne**", 1)
    assert news.startswith("**2 nouvelles offres** pour toi")
    assert "Fund Finance Intern" in news and "Infra Intern" in news and "Project Finance Intern" not in news
    assert "Project Finance Intern" in rest and rest.rstrip().endswith("(https://x.github.io/r/)")
    only_old = notify.format_offers([older], "", now=NOW)
    assert only_old.startswith("**1 offre plus ancienne**, en ligne depuis plus d’une semaine")
