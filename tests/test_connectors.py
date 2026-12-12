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
            {"id": "1", "title": "Private Equity Intern", "url": "https://Cinven.pinpointhq.com/en/postings/abc",
             "employment_type_text": "Internship", "location": {"city": "London"}, "description": "Investment team."}]},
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
    cinven = jobs._pinpoint_jobs("cinven", "Cinven")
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
