"""The public export: only allowlisted fields, the profile's verdicts, and source health."""
import json
from datetime import datetime, timezone

import pytest

from internships_project import internships as jobs
from internships_project.public_safety import validate_health, validate_snapshot
from scripts import build_internships_pages as build
from tests.fixtures_offers import DEADLINE, confirmed_offers, sample_offers


@pytest.fixture
def site(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "CACHE_PATH", tmp_path / "cache" / "internships_cache.json")
    monkeypatch.delenv("PUBLIC_OFFERS_URL", raising=False)
    monkeypatch.setenv("PUBLIC_SITE_URL", "https://example.github.io/stageradar")
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "discovered_at.json").write_text(json.dumps(
        {"https://careers.cib.bnpparibas/jobs/ref-paris/": "2026-12-01T08:00:00+00:00"}))
    updated = datetime(2026, 12, 11, 17, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(jobs, "load_opportunities", lambda refresh=False: (sample_offers(), [], updated))
    monkeypatch.setattr(jobs, "offer_confirmations", confirmed_offers)
    monkeypatch.setattr(jobs, "source_checks", lambda: {
        "BNP Paribas CIB": {"status": "ok", "count": 1, "cache_status": "none"},
        "Ardian": {"status": "empty", "count": 0, "cache_status": "hit"},
        "UBS": {"status": "error", "count": None, "error": "HTTP 503 https://jobs.ubs.com/x", "cache_status": "none"},
    })
    output = tmp_path / "site"
    count = build.build_site(output)
    return output, count


def test_export_follows_the_profile(site):
    output, count = site
    data = json.loads((output / "offers.json").read_text())
    validate_snapshot(data)
    offers = {offer["title"]: offer for offer in data["offers"]}
    # Never published: a non-VIE outside Europe, another working language, Zurich.
    assert count == len(offers) == 6
    assert not {"Project Finance Analyst Intern", "Praktikant Real Estate Finance", "Real Estate Finance Intern"} & set(offers)
    paris = offers["Real Estate Finance Analyst"]
    assert paris["default_view"] and paris["track"] == "Financement CIB" and paris["zone"] == "Paris"
    assert {"cible", "lm"} <= set(paris["flags"]) and paris["categories"] == ["Stage"]
    assert paris["discovered_at"] == "2026-12-01T08:00:00+00:00"  # kept from the previous publication
    assert offers["V.I.E. - Infrastructure Finance"]["default_view"]
    assert offers["V.I.E. - Infrastructure Finance"]["zone"] == "Hors Europe"
    assert offers["Summer Analyst - Leveraged Finance"]["default_view"]  # summers are in the main view
    signal = offers["Investor Relations Private Equity"]  # starts in January 2027: a team to write to
    assert "signal" in signal["flags"] and not signal["default_view"]  # apart from what he can apply to
    assert paris["deadline"] == DEADLINE and signal["deadline"] == ""
    immo = offers["Analyste Dette Immobilière"]
    assert "visa-uk" in immo["flags"] and immo["track"] == "Investissement immo & infra"
    assert all("description" not in offer for offer in data["offers"])
    seat = offers["Real Estate Acquisitions Intern"]  # Blackstone: only in "Tout voir"
    assert "ultra-selectif" in seat["flags"] and not seat["default_view"]
    ranked = [offer["title"] for offer in data["offers"] if offer["default_view"]]
    assert ranked[0] == "Real Estate Finance Analyst" and "Investor Relations Private Equity" not in ranked
    assert paris["availability"] == "open" and paris["verified_at"]


def test_health_and_page_metadata(site):
    output, _ = site
    health = json.loads((output / "health.json").read_text())
    validate_health(health)
    rows = {row["name"]: row for row in health["sources"]}
    assert rows["Ardian"]["status"] == "cached" and rows["UBS"]["status"] == "error"
    assert "https://" not in rows["UBS"]["reason"]
    page = (output / "index.html").read_text()
    assert "https://example.github.io/stageradar/" in page and "__SITE_URL__" not in page
    assert "caruanatheo" not in page.split("<footer>")[0]


def test_safety_rejects_unknown_flags_and_fields(site):
    output, _ = site
    data = json.loads((output / "offers.json").read_text())
    data["offers"][0]["flags"] = ["note: candidate"]
    with pytest.raises(ValueError):
        validate_snapshot(data)
    data = json.loads((output / "offers.json").read_text())
    data["offers"][0]["description"] = "secret"
    with pytest.raises(ValueError):
        validate_snapshot(data)
    data = json.loads((output / "offers.json").read_text())
    data["offers"][0]["deadline"] = "bientôt"
    with pytest.raises(ValueError):
        validate_snapshot(data)
