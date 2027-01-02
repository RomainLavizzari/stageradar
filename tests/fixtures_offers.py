"""A small, varied set of offers shared by the export, alert and site tests."""
from datetime import date, datetime, timedelta, timezone

from internships_project.internships import Opportunity


# Always ahead, whatever the day the tests run: a past closing date would take the offer off the site.
DEADLINE = (date.today() + timedelta(days=57)).isoformat()


def confirmed_offers(**exceptions: tuple[str, str]) -> dict[str, tuple[str, str]]:
    """What the collectors report: each sample offer seen in its employer's list ten minutes ago.

    exceptions: a piece of the offer's address (underscores for dashes) -> (last confirmation, reason).
    """
    recent = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    seen = {job.url: (recent, "") for job in sample_offers()}
    for part, confirmation in exceptions.items():
        for url in seen:
            if part.replace("_", "-") in url:
                seen[url] = confirmation
    return seen


def sample_offers() -> list[Opportunity]:
    def offer(title, company, location, kind, url, published="2026-12-10", start="", description="", deadline=""):
        return Opportunity(title=title, company=company, location=location, kind=kind, url=url, published=published,
                           score=0, start_period=start, description=description, deadline=deadline, source="Employeur")
    return [
        offer("Stage - Real Estate Finance Analyst", "BNP Paribas", "Paris, France", "Stage",
              "https://careers.cib.bnpparibas/jobs/ref-paris/", start="mai 2027", deadline=DEADLINE,
              description="Merci de joindre votre CV et votre lettre de motivation."),
        offer("Project Finance Analyst Intern", "SMBC", "Singapore", "Stage",
              "https://careers.smbcgroup.com/smbc/job/pf-singapore/"),
        offer("V.I.E. - Infrastructure Finance", "Natixis CIB New York", "New York, USA", "VIE",
              "https://recrutement.bpce.fr/job/vie-infra-ny"),
        offer("Summer Analyst 2027 - Leveraged Finance", "Barclays", "London", "Summer",
              "https://barclays.wd3.myworkdayjobs.com/en-US/External_Career_Site_Barclays/job/summer-levfin"),
        offer("Praktikant Real Estate Finance (w/m/d)", "Commerzbank", "Frankfurt am Main", "Stage",
              "https://jobs.commerzbank.com/index.php?ac=jobad&id=1", start="mai 2027"),
        offer("Stage - Investor Relations Private Equity", "Ardian", "Paris", "Stage",
              "https://ardian.wd103.myworkdayjobs.com/en-US/ArdianCareers/job/Paris/ir", start="janvier 2027"),
        offer("Real Estate Acquisitions Intern", "Blackstone", "Paris, France", "Stage",
              "https://blackstone.wd1.myworkdayjobs.com/en-US/Blackstone_Campus_Careers/job/Paris/re", start="juin 2027"),
        offer("Stage - Analyste Dette Immobilière", "Tikehau Capital", "Londres, Royaume-Uni", "Stage",
              "https://tikehau-capital-career.talentview.io/jobs/dette-immobiliere", published="2026-12-11"),
        offer("Real Estate Finance Intern", "UBS", "Zurich, Switzerland", "Stage",
              "https://jobs.ubs.com/TGnewUI/Search/home/HomeWithPreLoad?jobid=1", start="mai 2027"),
    ]
