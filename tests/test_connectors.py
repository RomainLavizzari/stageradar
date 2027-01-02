"""Contracts, places and the new public job boards (offline, with recorded payloads)."""
import pytest

from internships_project import internships as jobs


@pytest.mark.parametrize("title,employment,expected", [
    ("Stage - 6 mois - Analyste Financement de projets", "", "Stage"),
    ("V.I.E. - 18 months - Real Assets and Global Trade Syndicate", "", "VIE"),
    ("Finance - Process vie fond d'investissement", "", None),
    ("Analyst", "VIE", "VIE"),
    ("Summer Analyst 2027 - Leveraged Finance", "", "Summer"),
    ("Graduate Programme 2028 - Global Banking", "", "Graduate"),
    ("Junior Analyst - Real Estate Finance", "", None),
    ("Alternance - Analyste Financement", "", None),
    ("Spring Week 2027", "", None),
    ("Off-cycle Internship - Leveraged Finance", "", "Stage"),
])
def test_contract_kinds(title, employment, expected):
    assert jobs._kind(title, employment) == expected


def test_only_vie_is_kept_outside_europe():
    args = dict(company="SMBC", employment="", url="https://careers.smbcgroup.com/smbc/job/x/", published="2026-12-10")
    assert jobs._opportunity("Project Finance Intern", location="Singapore", **args) is None
    assert jobs._opportunity("V.I.E. - Project Finance", location="Singapore", **args).kind == "VIE"
    assert jobs._opportunity("Project Finance Intern", location="London", **args).family == "Infrastructure, énergie & projets"


class Reply:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise jobs.requests.HTTPError(str(self.status_code))

    def json(self):
        return self.payload


def test_recruitee_pinpoint_and_bamboohr(monkeypatch):
    payloads = {
        "https://meridiam.recruitee.com/api/offers/": {"offers": [
            {"title": "Infrastructure Equity Intern – Paris – May 2027", "slug": "infra-intern", "status": "published",
             "location": "Paris, Île-de-France, France", "employment_type_code": "internship", "published_at": "2026-12-11 10:00:00 UTC",
             "description": "<p>Start date: May 2027</p>", "requirements": ""},
            {"title": "HR Controller - France", "slug": "hr", "status": "published", "location": "Paris",
             "employment_type_code": "fulltime", "description": "", "requirements": ""}]},
        "https://cinven.pinpointhq.com/postings.json": {"data": [
            {"id": "1", "title": "Investor Relations Intern", "url": "https://Cinven.pinpointhq.com/en/postings/abc",
             "employment_type_text": "Internship", "location": {"city": "London"}, "description": "Investor Relations team."}]},
        "https://17capital.bamboohr.com/careers/list": {"result": [
            {"id": "7", "jobOpeningName": "Investment Intern - NAV Financing", "employmentStatusLabel": "Internship",
             "location": {"city": "London", "addressCountry": "United Kingdom"}},
            {"id": "8", "jobOpeningName": "Fund Accountant", "employmentStatusLabel": "Full-Time", "location": {"city": "London"}}]},
        "https://17capital.bamboohr.com/careers/7/detail": {"result": {"jobOpening": {"description": "NAV financing team."}}},
    }
    monkeypatch.setattr(jobs.requests, "get", lambda url, **kwargs: Reply(payloads[url]))
    meridiam = jobs._recruitee_jobs("meridiam", "Meridiam")
    assert [job.title for job in meridiam] == ["Infrastructure Equity Intern – Paris – May 2027"]
    assert meridiam[0].url == "https://meridiam.recruitee.com/o/infra-intern" and meridiam[0].start_period
    cinven = jobs._pinpoint_jobs("cinven", "Cinven")  # a PE house: only its client-side roles are kept
    assert cinven[0].url == "https://cinven.pinpointhq.com/en/postings/abc"
    capital = jobs._bamboohr_jobs("17capital", "17Capital")
    assert [job.title for job in capital] == ["Investment Intern - NAV Financing"]
    assert capital[0].family == "Fund finance, titrisation & asset finance"


def test_every_source_has_a_public_catalogue_link():
    from internships_project.source_catalog import public_source_catalog, validate_source_catalog
    catalog = {"updated": "2026-12-11T00:00:00+00:00", "sources": public_source_catalog(), "request_endpoint": ""}
    for source in catalog["sources"]:
        source["logo"] = ""
    validate_source_catalog(catalog)
    names = {source["name"] for source in catalog["sources"]}
    assert {"Ardian", "Meridiam", "BNP Paribas", "KKR", "Campbell Lutyens"} <= names


class WorkdayBoard:
    """A fake Workday CXS endpoint: records every search and serves fixed pages."""

    def __init__(self, total, postings_by_term, facets=()):
        self.total, self.postings_by_term, self.facets = total, postings_by_term, list(facets)
        self.searches = []

    def post(self, url, json=None, **kwargs):
        term, offset, facets = json["searchText"], json["offset"], json["appliedFacets"]
        self.searches.append((term, offset, facets))
        rows = self.postings_by_term.get(term, [])
        if not term and not facets:
            rows = self.postings_by_term.get("", [])
        page = rows[offset:offset + 20]
        return Reply({"total": self.total if not term and not facets else len(rows),
                      "jobPostings": page, "facets": self.facets if offset == 0 else []})

    def get(self, url, **kwargs):
        path = "/job/" + url.split("/job/", 1)[1]
        title = next(row["title"] for rows in self.postings_by_term.values() for row in rows
                     if row["externalPath"] == path)
        return Reply({"jobPostingInfo": {"title": title, "location": "London", "canApply": True,
                                         "jobDescription": "<p>You will join the Real Estate Finance team.</p>"}})


def posting(title, number, place="London"):
    return {"title": title, "externalPath": f"/job/{place}/{number}", "locationsText": place, "postedOn": "Posted Today"}


@pytest.fixture
def quick_workday(monkeypatch):
    monkeypatch.setattr(jobs, "_workday_pacer", jobs._RequestPacer(0))


def test_small_workday_boards_are_read_whole(quick_workday):
    rows = [posting("Real Estate Finance Intern", 1)] + [posting(f"Software Engineer {n}", n + 10) for n in range(30)]
    board = WorkdayBoard(len(rows), {"": rows})
    found = jobs._workday_jobs("Barclays", jobs.WORKDAY["Barclays"], _client=board)
    assert [job.title for job in found] == ["Real Estate Finance Intern"]
    assert all(term == "" and facets == {} for term, _, facets in board.searches)
    assert [offset for _, offset, _ in board.searches] == [0, 20]


def test_large_workday_boards_search_european_internships_only(quick_workday):
    facets = [
        {"facetParameter": "jobFamilyGroup", "values": [{"descriptor": "Technology", "id": "tech", "count": 900}]},
        {"facetParameter": "locationMainGroup", "values": [
            {"facetParameter": "locationCountry", "values": [
                {"descriptor": "United Kingdom", "id": "uk", "count": 300},
                {"descriptor": "France", "id": "fr", "count": 120},
                {"descriptor": "India", "id": "in", "count": 900}]},
            {"facetParameter": "locations", "values": [{"descriptor": "London", "id": "ldn", "count": 290}]}]},
        {"facetParameter": "workerSubType", "values": [
            {"descriptor": "Regular", "id": "reg", "count": 2000}, {"descriptor": "Intern (Paid)", "id": "int", "count": 9}]},
    ]
    # More internship results than the page cap: relevance order, no "incomplete" error.
    many = [posting(f"Leveraged Finance Off-Cycle Internship {n}", n) for n in range(150)]
    board = WorkdayBoard(5000, {"": [posting("Software Engineer", 999)], "internship": many,
                                "off-cycle": many[:3]}, facets)
    found = jobs._workday_jobs("Barclays", jobs.WORKDAY["Barclays"], _client=board)
    first, *targeted = board.searches
    assert first == ("", 0, {})
    assert all(facets.get("locationCountry") == ["uk", "fr"] for _, _, facets in targeted)
    assert ("", 0, {"locationCountry": ["uk", "fr"], "workerSubType": ["int"]}) in targeted
    assert {term for term, _, _ in targeted} == {""} | set(jobs.WORKDAY_TERMS)
    assert max(offset for term, offset, _ in targeted if term == "internship") == (jobs.WORKDAY_TERM_PAGES - 1) * 20
    assert len(found) == jobs.WORKDAY_TERM_PAGES * 20
    assert {job.family for job in found} == {"LevFin, acquisition & syndication"}


def test_workday_boards_are_spread_over_collections(monkeypatch):
    monkeypatch.setenv("INTERNSHIPS_WORKDAY_BOARDS_PER_RUN", "2")
    monkeypatch.setattr(jobs, "_workday_boards_opened", 0)
    assert [jobs._take_workday_slot() for _ in range(3)] == [True, True, False]
    monkeypatch.delenv("INTERNSHIPS_WORKDAY_BOARDS_PER_RUN")
    assert jobs._take_workday_slot()


def test_large_workday_boards_with_few_european_offers_read_those_whole(quick_workday):
    facets = [{"facetParameter": "Country_and_Jurisdiction", "values": [
        {"descriptor": "United Kingdom", "id": "uk", "count": 150}, {"descriptor": "France", "id": "fr", "count": 50},
        {"descriptor": "United States of America", "id": "us", "count": 1400}]}]
    rows = [posting("Fund Finance Summer Analyst 2027", 1)] + [posting(f"Engineer {n}", n + 10) for n in range(25)]
    board = WorkdayBoard(2000, {"": rows}, facets)
    found = jobs._workday_jobs("Citi", jobs.WORKDAY["Citi"], _client=board)
    assert [job.kind for job in found] == ["Summer"]
    assert board.searches == [("", 0, {}), ("", 0, {"Country_and_Jurisdiction": ["uk", "fr"]}),
                              ("", 20, {"Country_and_Jurisdiction": ["uk", "fr"]})]


def test_blocked_workday_boards_go_through_the_browser_client(quick_workday, monkeypatch):
    rows = [posting("Real Estate Finance Intern", 1)]
    board = WorkdayBoard(len(rows), {"": rows})
    asked = []
    monkeypatch.setattr(jobs, "_workday_browser_client", lambda host: asked.append(host) or board)
    found = jobs._workday_jobs("Barclays", jobs.WORKDAY["Barclays"])
    assert asked == [jobs.WORKDAY["Barclays"][0]]
    assert [job.title for job in found] == ["Real Estate Finance Intern"]


def test_browser_client_is_off_without_the_switch(monkeypatch):
    monkeypatch.delenv("INTERNSHIPS_WORKDAY_BROWSER", raising=False)
    assert jobs._workday_browser_client("barclays.wd3.myworkdayjobs.com") is None


def test_browser_client_speaks_to_workday_through_the_shared_browser():
    class FakeBrowser:
        def __init__(self):
            self.calls = []

        def request(self, host, method, path, body=None, timeout=60):
            self.calls.append((host, method, path, body))
            response = jobs.requests.Response()
            response.status_code = 200
            response._content = b'{"total": 0, "jobPostings": []}'
            return response

    browser = FakeBrowser()
    client = jobs._BrowserWorkdayClient(browser, "h.example")
    reply = client.post("https://h.example/wday/cxs/t/s/jobs", json={"offset": 0}, timeout=(8, 25))
    client.get("https://h.example/wday/cxs/t/s/job/x?y=1", timeout=(8, 20))
    assert reply.json() == {"total": 0, "jobPostings": []}
    assert browser.calls == [("h.example", "POST", "/wday/cxs/t/s/jobs", {"offset": 0}),
                             ("h.example", "GET", "/wday/cxs/t/s/job/x?y=1", None)]


# --- Added on 25 December 2026: campus boards, Eurazeo, Sainoo, start dates in plain sentences ---------------------
class Page(Reply):
    def __init__(self, text="", payload=None, status=200):
        super().__init__(payload, status)
        self.text = text


CAMPUS = "https://rothschildandco.tal.net/vx/lang-en-GB/mobile-0/appcentre-1/brand-4/candidate/"


def _tile(number, slug, title, deadline):
    return (f'<li class="opp-container row"><h3><a class="subject" href="{CAMPUS}so/pm/1/pl/2/opp/{number}-{slug}/en-GB">{title}</a></h3>'
            f'<span class="label">Application Deadline:</span> {deadline}</li>')


def _sheet(**fields):
    rows = "".join(f'<div class="form-group"><label>{name}</label><div class="form-control">{value}</div></div>' for name, value in fields.items())
    return f"<html><body>{rows}</body></html>"


def test_talnet_campus_board_reads_every_programme_then_its_sheet(monkeypatch):
    listing = ("<p>4 results match your search</p><ul>"
               + _tile(1026, "Stage-Infrastructure-Debt-Advisory", "Stage Infrastructure Debt Advisory - Global Advisory – Juillet 2027", "31 May 2099")
               + _tile(1099, "Stage-Debt-Advisory", "Stage Debt Advisory – Juillet 2027", "31 May 2020")  # closed
               + _tile(1050, "Stage-Communication", "Stage Communication – Juillet 2027", "31 May 2099") * 2 + "</ul>")  # listed twice
    opened = []

    def get(url, **kwargs):
        opened.append(url)
        return Page(listing if "/jobboard/" in url else "sheet")
    monkeypatch.setattr(jobs.requests, "get", get)
    monkeypatch.setattr(jobs, "_talnet_fields", lambda text: {
        "country": "France", "programme": "Long Term Internship", "programme description": "Stage de 6 mois au sein de l'équipe, à Paris."})
    board = ("Rothschild & Co · campus", jobs.TALNET_BOARDS["Rothschild & Co · campus"])
    found = jobs._talnet_campus_jobs(*board)
    assert [job.title for job in found] == ["Stage Infrastructure Debt Advisory - Global Advisory – Juillet 2027"]
    job = found[0]
    assert (job.company, job.kind, job.deadline, job.location) == ("Rothschild & Co", "Stage", "2099-05-31", "Paris, France")
    assert jobs.start_month(job.start_period) == "2027-07" and job.family == "Infrastructure, énergie & projets"
    assert len(opened) == 2  # neither the closed offer nor the communication one is opened
    # A board that announces more programmes than it lists is incomplete, never silently truncated.
    monkeypatch.setattr(jobs.requests, "get", lambda url, **kwargs: Page(listing.replace("4 results", "30 results")))
    with pytest.raises(ValueError):
        jobs._talnet_campus_jobs(*board)


def test_eurazeo_board_uses_the_key_its_page_gives_every_visitor(monkeypatch):
    page = ('<script>csod.context={"token":"abc","endpoints":{"cloud":"https://eu-fra.api.csod.com/"},"corp":"eurazeo"};</script>')
    rows = [{"requisitionId": 412, "displayJobTitle": "Internship – Investor Relations – Paris – July 2027", "postingEffectiveDate": "12/20/2026",
             "locations": [{"city": "Paris", "country": "FR"}], "externalDescription": "<p>Join the Investor Relations team.</p>"},
            {"requisitionId": 413, "displayJobTitle": "Internship – Growth equity", "postingEffectiveDate": "12/20/2026",
             "locations": [{"city": "Paris", "country": "FR"}], "externalDescription": ""}]
    sent = {}

    class Session:
        headers = {}

        def get(self, url, **kwargs):
            return Page(page)

        def post(self, url, json=None, headers=None, **kwargs):
            sent.update(url=url, headers=headers)
            return Page(payload={"data": {"totalCount": len(rows), "requisitions": rows}})
    monkeypatch.setattr(jobs.requests, "Session", Session)
    found = jobs._eurazeo_jobs()
    assert [job.title for job in found] == ["Internship – Investor Relations – Paris – July 2027"]
    assert found[0].url.endswith("/requisition/412?c=eurazeo") and found[0].published == "2026-12-20"
    assert found[0].location == "Paris, France" and jobs.start_month(found[0].start_period) == "2027-07"
    assert sent["url"] == "https://eu-fra.api.csod.com/rec-job-search/external/jobs" and sent["headers"]["Authorization"] == "Bearer abc"


def test_sainoo_keeps_dated_internships_ahead_only(monkeypatch):
    def row(number, company, title, start, levels=("Internship",)):
        return {"id": number, "company": {"name": company}, "position_title": title, "start_date": start, "deadline": None,
                "experiences": list(levels), "brief": "<p>Équipe Investor Relations.</p>", "office": {"city": "Paris"}}
    rows = [row(1, "InfraVia", "Investor Relations and ESG - Internship", "2099-02-01"),
            row(2, "InfraVia", "Investor Relations - Internship", "2020-02-01"),          # already started
            row(3, "Sainoo", "Investor Relations - Placement Agents", "2099-02-01"),      # the board's own talent pools
            row(4, "InfraVia", "Investor Relations Associate", "2099-02-01", ("Associate (3 to 6 years)",))]
    monkeypatch.setattr(jobs.requests, "get", lambda url, **kwargs: Page(payload={"data": {"entities": rows}}))
    found = jobs._sainoo_jobs()
    assert [(job.company, job.url) for job in found] == [("InfraVia Capital Partners", "https://www.sainoo.com/jobs/1")]
    assert found[0].kind == "Stage" and jobs.start_month(found[0].start_period) == "2099-02"


@pytest.mark.parametrize("text,month", [
    ("Available from January 2027 or February 2027 for a 6-month internship.", "2027-01"),
    ("Stage 6 mois à compter de mars 2027.", "2027-03"),
    ("Le stage débutera en septembre 2027.", "2027-09"),
    ("Début souhaité : juin 2027", "2027-06"),
    ("Start date: H2 2027", "2027-07"),
    ("6-month internship from July 2027 to December 2027", "2027-07"),
    ("Stage de 6 mois (juillet - décembre 2027)", "2027-07"),
    ("Starting Sept. 2027 for six months", "2027-09"),
    ("a 6 month full time internship role expecting to start between January and March 2027.", "2027-03"),
    ("You are graduating in June 2028.", ""),
    ("Expected graduation dates: December 2027 to June 2028", ""),
    ("Applications are open from September 2026.", ""),
    ("Application deadline: 31 January 2027", ""),
])
def test_start_dates_written_in_plain_sentences(text, month):
    assert jobs.start_month(jobs._start_period(text)) == month


@pytest.mark.parametrize("title,month", [
    ("Stage Global Advisory – Juillet/Septembre 2027", "2027-09"), ("Internship – Infrastructure – S2 2027", "2027-07"),
    ("2027 Off-Cycle Intern, Paris (July Start)", "2027-07"), ("Off-cycle Q3 2027", "2027-07"), ("Off-cycle Internship 2027", ""),
])
def test_cohorts_named_in_a_title(title, month):
    assert jobs.start_month(jobs._title_period(title)) == month


def test_closing_dates_in_the_formats_campus_boards_use():
    assert jobs._closing_date("31 May 2027") == "2027-05-31" and jobs._closing_date("29/01/2027 09:00") == "2027-01-29"
    assert jobs._closing_date("1/29/27, 9:00 AM") == "2027-01-29" and jobs._closing_date("Rolling basis") == ""


def test_axa_list_is_complete_once_every_announced_offer_is_read(monkeypatch):
    """The page counter also covers AXA's articles: page 2 of 3 shows no offer at all."""
    card = ('<a class="search-results-list__job-link" href="/emploi/{n}">Stage - {title}</a><ul><li class="job-contract">Stage</li>'
            '<li class="job-location">Paris</li></ul>')
    first = ('<p>2 résultat(s) pour votre recherche</p>' + card.format(n=1, title="Analyste dette immobilière") + card.format(n=2, title="Juriste")
             + '<input class="pagination-current" max="3" value="1">')
    asked = []

    def get(url, params=None, **kwargs):
        asked.append((url, params))
        return Page(first if params else "<html></html>")
    monkeypatch.setattr(jobs.requests, "get", get)
    monkeypatch.setattr(jobs, "_jsonld_jobposting", lambda text: {"description": "Stage de 6 mois à partir de juillet 2027."})
    monkeypatch.setattr(jobs, "_jsonld_job_posted", lambda text: "2026-12-20")
    jobs._axa_jobs()
    assert len([1 for _, params in asked if params]) == 1  # one list page is enough


def test_an_employer_site_in_maintenance_says_so(monkeypatch):
    page = "<html><head><title>Nos offres</title></head><body>Cette application est en cours de maintenance.</body></html>"
    monkeypatch.setattr(jobs.requests, "get", lambda url, **kwargs: Page(page))
    monkeypatch.setattr(jobs.requests.Session, "get", lambda self, url, **kwargs: Page(page))
    with pytest.raises(ValueError, match="maintenance"):
        jobs._career_page_jobs("Crédit Mutuel / CIC", jobs.CAREER_LISTINGS["Crédit Mutuel / CIC"])
