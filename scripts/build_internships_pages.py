"""Export only allowlisted public offer fields to an isolated static directory."""
from __future__ import annotations

import argparse
import json
import hashlib
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE_ROOT = (ROOT / 'Internships/deploy/github-pages/site'
             if (ROOT / 'Internships/deploy').is_dir() else ROOT / 'deploy/github-pages/site')
sys.path.insert(0, str(ROOT))
from internships_project import internships as jobs
from internships_project import closures, offer_state, open_check
from internships_project.public_safety import assert_public, public_job_url, validate_closed, validate_health, validate_snapshot
from internships_project.source_catalog import public_source_catalog, validate_source_catalog


def record_source_failures(checks: dict, now: datetime, path: Path) -> list[str]:
    """Remember since when each source fails; return those failing for over a day.

    The file lives in the collection cache, which survives between runs.
    """
    try:
        previous = json.loads(path.read_text(encoding="utf-8"))
        previous = {name: datetime.fromisoformat(since) for name, since in previous.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        previous = {}
    failing = {name: previous.get(name, now) for name, check in checks.items()
               if check.get("status") in {"error", "stale"}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({name: since.isoformat() for name, since in failing.items()},
                               sort_keys=True), encoding="utf-8")
    return sorted(name for name, since in failing.items() if now - since >= timedelta(days=1))


def published_offers() -> list[dict]:
    """The offers now online: their first sightings survive even if the collection cache is lost."""
    url = os.getenv("PUBLIC_OFFERS_URL", "").strip()
    if not url.startswith("https://"):
        return []
    try:
        from urllib.request import Request, urlopen
        with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=15) as response:
            rows = json.load(response).get("offers", [])
        return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []
    except (OSError, ValueError, TypeError, AttributeError):
        return []


def source_health(checks: dict, updated: datetime) -> dict:
    rows = []
    for name, check in sorted(checks.items(), key=lambda item: item[0].casefold()):
        status = check.get("status") or "error"
        cache = check.get("cache_status") or ""
        label = ("partial" if status == "stale" and (cache == "partial" or str(check.get("error") or "").startswith("collecte incomplète"))
                 else "retained" if status == "stale" else "cached" if cache == "hit" and status in {"ok", "empty"}
                 else "ok" if status in {"ok", "empty"} else "error")
        reason = re.sub(r"https?://\S+", "", str(check.get("error") or ""))[:150].strip()
        count = check.get("count")
        rows.append({"name": name[:120], "status": label, "reason": reason,
                     "count": count if isinstance(count, int) and count >= 0 else None})
    return {"updated": updated.isoformat(), "sources": rows}


def build_site(output: Path, *, collect: bool = False, force: bool = False) -> int:
    if output.exists() and any(output.iterdir()):
        raise ValueError("Build directory must be empty; existing files are never published implicitly")
    if collect:
        seed = ROOT / "public_seed.json"
        if seed.is_file():
            seed_bytes = seed.read_bytes()
            assert_public(seed_bytes, "public seed")
            previous = json.loads(seed_bytes)
            validate_snapshot(previous)
            baseline = [jobs.Opportunity(
                title=j["title"], company=j["company"], location=j.get("location_source", j["location"]), kind=j["kind"],
                url=public_job_url(j["url"]), published=j["published"], score=max(0, 1000-i),
                start_period=j["start"], family=j["family"],
                published_inferred=j["date_label"].startswith("Détectée"),
                source="Employeur",
            ) for i, j in enumerate(previous["offers"])]
            seed_date = datetime.fromisoformat(previous["updated"])
            jobs._remember_opportunity_snapshot(seed_date, baseline, [], baseline=True)
            if not jobs.CACHE_PATH.exists():
                jobs._write_cache(seed_date, baseline, [])
        # A source whose own tests failed is left out of this collection only;
        # the other sources keep publishing (see scripts/run_internships_gate.py).
        skipped = set(json.loads(os.environ.get("INTERNSHIPS_SKIP_SOURCES") or "[]"))
        all_tasks = jobs._opportunity_source_tasks
        if skipped:
            print("Sources skipped after failed tests: " + ", ".join(sorted(skipped)), flush=True)
            jobs._opportunity_source_tasks = lambda: [task for task in all_tasks() if task[0] not in skipped]
        try:
            offers, _, updated = jobs.refresh_opportunities(force=force, notify_email=False, fail_if_busy=True)
        finally:
            jobs._opportunity_source_tasks = all_tasks
    else:
        offers, _, updated = jobs.load_opportunities(refresh=False)
    if not offers:
        raise ValueError("No offers available; preserve the previous deployment")
    now = datetime.now(timezone.utc)
    history_path = jobs.CACHE_PATH.parent / "discovered_at.json"
    history = offer_state.History.load(history_path, published_offers(), now)
    confirmations = jobs.offer_confirmations()
    records = []
    logos = {}
    def company_logo(company: str) -> str:
        host = jobs.COMPANY_ICON_HOSTS.get(jobs._canonical_company(company), "")
        logo = jobs.COMPANY_LOGO_DIR / f"{host}.png"
        icon = ""
        if host and logo.is_file() and not logo.is_symlink() and logo.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            icon = f"logos/{logo.name}"
            logos[icon] = logo
        return icon
    for job in jobs.matching_opportunities(offers):
        # No description, profile, tracking, raw error, token or account data.
        verdict = jobs.assessment(job)
        if not verdict.publish:
            continue
        place = jobs._display_offer_place(job.location, job.title)
        if place == "France" and re.search(r"\bparis\b", job.title, re.I):
            place = "Paris · France"  # The title names the city the location field leaves out.
        url = public_job_url(job.url)
        record = {
            "title": jobs._display_offer_title(job.title, place if place != "Non précisé" else job.location),
            "company": job.company,
            "location": place, "location_source": job.location or "Non précisé", "kind": job.kind,
            "url": url, "published": job.published,
            "date_label": ("Détectée le " if job.published_inferred else "Publiée le ") + jobs._display_offer_date(job.published),
            "start": jobs._display_offer_date(job.start_period), "start_month": jobs.start_month(job.start_period) or "",
            "family": verdict.family or job.family, "logo": company_logo(job.company),
            "categories": [job.kind], "track": verdict.track, "zone": verdict.zone,
            "flags": list(verdict.flags), "score": verdict.score,
            "deadline": job.deadline if re.fullmatch(r"20\d{2}-[01]\d-[0-3]\d", job.deadline or "") else "",
            **offer_state.availability(job, confirmations.get(job.url), now),
        }
        record["discovered_at"] = history.first_seen(record)
        detected = record["discovered_at"][:10]
        if job.published_inferred and detected < job.published:
            # No date from the employer: "detected" means the first time, at whichever address.
            record.update(published=detected, date_label="Détectée le " + jobs._display_offer_date(detected))
        # "Pour toi": what he can apply to today. Signals have their own view.
        record["default_view"] = verdict.default_view and "signal" not in verdict.flags and offer_state.can_apply(record, now)
        records.append(record)
    history.remember(records)
    history.save(history_path)
    # Offers that left this site: tell apart those their employer has closed.
    closed, counts = closures.follow(
        history, {record["url"] for record in records}, jobs.CACHE_PATH.parent / "closures.json",
        ask=(lambda urls: open_check.check_many(urls, browser=True)) if collect else None)
    if collect:
        left_site = json.dumps(counts, ensure_ascii=True)
        assert_public(left_site.encode(), "departed offers")
        print("Offers that left the site: " + left_site, flush=True)
    checks = jobs.source_checks()
    partial = {name for name, check in checks.items() if check.get('status') == 'stale'
               and (check.get('cache_status') == 'partial' or
                    str(check.get('error') or '').startswith('collecte incomplète'))}
    if collect:
        for name, check in checks.items():
            if check.get("status") in {"error", "stale"} or name.startswith("BNP Paribas") or name == "ODDO BHF":
                diagnostic = json.dumps({"source": name, **{key: check.get(key) for key in
                    ("status", "count", "error", "cache_status")}}, ensure_ascii=True)
                assert_public(diagnostic.encode(), "source diagnostic")
                print("Source diagnostic: " + diagnostic, flush=True)
        print("Application portals asked: " + json.dumps(dict(jobs.portal_answers), ensure_ascii=True), flush=True)
        lasting = record_source_failures(checks, datetime.now(timezone.utc),
                                         jobs.CACHE_PATH.parent / "source_failures.json")
        for name in lasting:
            print(f"::warning::{name}: no successful collection for over 24 hours; stop or repair it", flush=True)
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as github_output:
                github_output.write("failing_sources=" + json.dumps(lasting, ensure_ascii=True) + "\n")
    payload = json.dumps({"updated": updated.isoformat(), "generated": datetime.now(timezone.utc).isoformat(),
                          "sources": {"checked": len(checks),
                                      "unavailable": sum(c.get("status") == "error" for c in checks.values()),
                                      "partial": len(partial),
                                      "retained": sum(c.get("status") == "stale" and name not in partial for name, c in checks.items())},
                          "offers": records}, ensure_ascii=False, separators=(",", ":")).encode()
    assert_public(payload, "offers.json")
    validate_snapshot(json.loads(payload))
    endpoint = ""
    catalog = {"updated": updated.isoformat(), "sources": public_source_catalog(),
               "request_endpoint": endpoint}
    health = source_health(checks, updated)
    validate_health(health)
    health_payload = json.dumps(health, ensure_ascii=False, separators=(",", ":")).encode()
    assert_public(health_payload, "health.json")
    closures_public = {"updated": updated.isoformat(), "offers": closed}
    validate_closed(closures_public)
    closed_payload = json.dumps(closures_public, ensure_ascii=False, separators=(",", ":")).encode()
    assert_public(closed_payload, "closed.json")
    for source in catalog["sources"]:
        source["logo"] = company_logo(source["name"])
    validate_source_catalog(catalog)
    sources_payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":")).encode()
    assert_public(sources_payload, "sources.json")
    assets = {name: SITE_ROOT / name for name in (
        "index.html", "site.css", "app.js", "sources.js", "stageradar-icon.svg", "frosted-glass.webp",
        "manifest.webmanifest", "icon-192.png", "icon-512.png", "apple-touch-icon.png",
    )}
    assets.update(logos)
    # Validate every byte before creating the publish directory.
    for name, path in assets.items():
        if path.is_symlink():
            raise ValueError("Symlink in public assets")
        assert_public(path.read_bytes(), name)
    output.mkdir(parents=True, exist_ok=True)
    for name, path in assets.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if name == "index.html":
            document = path.read_text(encoding="utf-8")
            for asset in ("site.css", "app.js", "sources.js", "stageradar-icon.svg"):
                version = hashlib.sha256(assets[asset].read_bytes()).hexdigest()[:12]
                document = document.replace(f'"{asset}"', f'"{asset}?v={version}"')
            site_url = os.getenv("PUBLIC_SITE_URL", "").strip().rstrip("/")
            if site_url.startswith("https://") and re.fullmatch(r"https://[a-z0-9.-]+(?:/[A-Za-z0-9._-]+)*", site_url):
                document = document.replace("__SITE_URL__", site_url)
            else:
                document = re.sub(r'\s*<(?:link rel="canonical"|meta property="og:(?:url|image)")[^>]*__SITE_URL__[^>]*>', "", document)
            assert_public(document.encode(), "index.html")
            target.write_text(document, encoding="utf-8")
        else:
            shutil.copyfile(path, target)
    (output / "offers.json").write_bytes(payload)
    (output / "sources.json").write_bytes(sources_payload)
    (output / "health.json").write_bytes(health_payload)
    (output / "closed.json").write_bytes(closed_payload)
    (output / ".nojekyll").touch()
    return len(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "_site")
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--force", action="store_true", help="Recheck source caches during a manual collection")
    args = parser.parse_args()
    if args.force and not args.collect:
        parser.error("--force requires --collect")
    print(f"Static site built: {build_site(args.output, collect=args.collect, force=args.force)} public offers")
