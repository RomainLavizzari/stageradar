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
