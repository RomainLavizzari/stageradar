"""The site in Chromium: default view, all-offers view, summer tab, tracking buttons, badges."""
import functools
import http.server
import json
import socketserver
import threading
from datetime import datetime, timezone

import pytest

from internships_project import internships as jobs
from scripts import build_internships_pages as build
from tests.fixtures_offers import DEADLINE, confirmed_offers, sample_offers

playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def site_url(tmp_path_factory):
    root = tmp_path_factory.mktemp("ui")
    patch = pytest.MonkeyPatch()
    patch.setattr(jobs, "CACHE_PATH", root / "cache" / "internships_cache.json")
    patch.delenv("PUBLIC_OFFERS_URL", raising=False)
    patch.delenv("PUBLIC_SITE_URL", raising=False)
    updated = datetime(2026, 12, 11, 17, 0, tzinfo=timezone.utc)
    patch.setattr(jobs, "load_opportunities", lambda refresh=False: (sample_offers(), [], updated))
    patch.setattr(jobs, "offer_confirmations", confirmed_offers)
    patch.setattr(jobs, "source_checks", lambda: {
        "Ardian": {"status": "ok", "count": 1, "cache_status": "none"},
        "BNP Paribas": {"status": "partial", "count": 7, "cache_status": "none",
                        "error": "collecte incomplète : pagination BNP HTTP 403"},
        "Citi": {"status": "error", "count": None, "cache_status": "none", "error": "HTTP 429"},
        "Amundi": {"status": "error", "count": None, "cache_status": "none",
                   "error": "site de recrutement fermé par l’employeur jusqu’au 4 janvier inclus"}})
    output = root / "site"
    build.build_site(output)
    patch.undo()

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(output)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()


@pytest.fixture
def page(site_url):
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        tab = context.new_page()
        errors = []
        tab.on("pageerror", lambda error: errors.append(str(error)))
        tab.goto(site_url, wait_until="networkidle")
        tab.wait_for_selector("#offers .card")
        yield tab
        assert not errors, errors
        browser.close()


def titles(tab):
    return [text.strip() for text in tab.locator("#offers .card h3").all_inner_texts()]


def choose(tab, select, value):
    tab.evaluate("([id, value]) => { const s = document.getElementById(id); s.value = value; "
                 "s.dispatchEvent(new Event('change', {bubbles: true})); }", [select, value])


def test_default_view_keeps_the_window_and_every_contract(page):
    shown = titles(page)
    assert shown[0] == "Real Estate Finance Analyst"
    assert "V.I.E. - Infrastructure Finance" in shown and "Analyste Dette Immobilière" in shown
    assert "Praktikant Real Estate Finance" not in shown          # German required: never published
    assert "Investor Relations Private Equity" not in shown       # starts in January 2027: nothing to apply to
    assert "ouverte" in page.locator("#count").inner_text()
    assert "Real Estate Acquisitions Intern" not in shown         # an investment seat at Blackstone
    assert "Summer Analyst - Leveraged Finance" in shown          # summers are in the main view too
    first = page.locator("#offers .card").first
    assert {"Cible", "LM demandée"} <= set(first.locator(".flag").all_inner_texts())
    closing = page.evaluate("day => 'Clôture ' + new Date(day + 'T12:00:00Z').toLocaleDateString('fr-FR', "
                            "{day: 'numeric', month: 'short', timeZone: 'UTC'})", DEADLINE)
    assert any(text.startswith(closing) for text in first.locator(".flag").all_inner_texts())
    assert "1 équipe recrute pour janvier-mars" in page.locator("#signals-line").inner_text()
    page.click("#signals-button")
    assert titles(page) == ["Investor Relations Private Equity"]
    assert "Signal : écris à l’équipe" in page.locator("#offers .card .flag").all_inner_texts()
    assert "n’y postule pas" in page.locator("#signals-line").inner_text()
    page.click("#signals-button")
    assert titles(page) == shown
    choose(page, "view", "tout")
    assert "Real Estate Acquisitions Intern" in titles(page)


def test_summer_tab_and_track_filter(page):
    page.evaluate("location.hash = '#summer'")
    page.wait_for_function("document.querySelector('#count').textContent.includes('summer')")
    assert titles(page) == ["Summer Analyst - Leveraged Finance"]
    page.evaluate("location.hash = '#offres'")
    page.wait_for_function("!document.querySelector('#count').textContent.includes('summer')")
    choose(page, "track", "Investissement immo & infra")
    assert titles(page) == ["Analyste Dette Immobilière"]
    choose(page, "track", "")
    choose(page, "category", "Summer")
    assert titles(page) == ["Summer Analyst - Leveraged Finance"]


def test_applied_and_hidden_offers_leave_the_list_and_persist(page):
    before = len(titles(page))
    page.locator("#offers .card .action-applied").first.click()
    assert len(titles(page)) == before - 1
    assert page.locator("#applied-count").inner_text() == "(1)"
    page.locator("#offers .card .action-hide").first.click()
    assert len(titles(page)) == before - 2
    page.reload(wait_until="networkidle")
    page.wait_for_selector("#offers .card")
    assert len(titles(page)) == before - 2
    page.locator("#status-options button[data-status='applied']").click()
    assert titles(page) == ["Real Estate Finance Analyst"]


def test_a_list_he_has_finished_sorting_says_so(page):
    before = len(titles(page))
    for _ in range(before):
        page.locator("#offers .card .action-hide").first.click()
    assert titles(page) == []
    assert page.locator("#count").inner_text() == f"Rien de nouveau : tu as déjà trié les {before} offres ouvertes"
    assert page.locator("#hidden-count").inner_text() == f"({before})"  # the signal, in its own view, is not counted
    page.locator("#status-options button[data-status='hidden']").click()
    assert len(titles(page)) == before
    page.locator("#status-options button[data-status='todo']").click()
    page.fill("#search", "zzzz")
    page.wait_for_function("document.querySelector('#count').textContent === 'Aucune offre pour ces critères'")


def test_start_filter_keeps_offers_without_a_start_date(page):
    choose(page, "start", "2027-06")
    shown = titles(page)
    assert "V.I.E. - Infrastructure Finance" in shown  # start not given by the employer
    assert "Real Estate Finance Analyst" not in shown   # May 2027 is before June


def test_blocked_sources_are_flagged_above_the_offers_and_first_in_sources(page):
    alert = page.locator("#blocked-alert")
    alert.wait_for(state="visible")
    assert "BNP Paribas" in alert.locator("#blocked-summary").inner_text()
    page.click("#blocked-summary")
    body = alert.locator("#blocked-body").inner_text()
    assert "Tous les jours" in body and "BNP Paribas" in body and "refuse l’accès" in body
    assert "limite le nombre de requêtes" in body  # Citi, 429
    assert "Fermés ou en maintenance chez l’employeur : rien à faire" in body and "Amundi" in body
    assert "fermé par l’employeur jusqu’au 4 janvier : impossible de postuler d’ici là" in body
    assert "Amundi" not in alert.locator("#blocked-summary").inner_text()  # nothing for him to open there
    page.click("#nav-sources")
    page.wait_for_selector("#source-list .source-group")
    first = page.locator("#source-list .source-group h3").first.inner_text()
    assert first.startswith("Banques qui bloquent et autres")
    assert "bloqué" in page.locator("#source-count").inner_text()


def test_private_cockpit_links_show_only_in_this_browser(page, site_url):
    assert page.locator("#nav-contacts").is_hidden() and page.locator("#nav-cockpit").is_hidden()
    page.goto(site_url + "#prive-ABCDEFGHIJKLMNOPQRSTUV", wait_until="networkidle")
    page.wait_for_selector("#nav-contacts", state="visible")
    assert page.get_attribute("#nav-contacts", "href") == "https://claude.ai/artifact/ABCDEFGHIJKLMNOPQRSTUV#contacts"
    assert page.get_attribute("#nav-cockpit", "href").endswith("#jour")
    assert "prive" not in page.url
    page.goto(site_url + "#prive-off", wait_until="networkidle")
    page.reload(wait_until="networkidle")
    assert page.locator("#nav-contacts").is_hidden()
