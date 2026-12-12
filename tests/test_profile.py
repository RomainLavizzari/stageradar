"""The search profile: roles, places, languages and dates this radar keeps or drops."""
import pytest

from internships_project import profile as P

REF, INFRA, FUND = P.REAL_ESTATE_FINANCE.name, P.INFRA_FINANCE.name, P.FUND_FINANCE.name
LEVFIN, TRADE, STRUCT = P.LEVFIN.name, P.TRADE_FINANCE.name, P.STRUCTURED.name
IR, PS = P.INVESTOR_RELATIONS.name, P.PRODUCT_DISTRIBUTION.name
REINV, PE = P.REAL_ESTATE_INVEST.name, P.PRIVATE_EQUITY_DEBT.name
MA, WM = P.MA_COVERAGE.name, P.WEALTH.name

KEPT = [
    # Selling private-markets funds is the distribution track, whatever asset class the title names.
    ("Developpement Commercial Private Equity", "Edmond de Rothschild", PS),
    ("Private Markets Sales Intern", "Amundi", PS),
    ("Alternatives Distribution Off-cycle", "Goldman Sachs", PS),
    # At a real-estate manager, an investment role is real-estate investment.
    ("Analyste Investissement Et Asset Management", "Praemia REIM", REINV),
    ("Stage - Real Estate Finance Analyst (H/F)", "BNP Paribas", REF),
    ("Stage – Financements Immobiliers – Origination", "Crédit Agricole CIB", REF),
    ("Off-cycle Internship - Commercial Real Estate Lending", "Barclays", REF),
    ("Stage – 6 mois – Syndication Financements Immobiliers F/H", "Natixis CIB France", REF),
    ("Stage - Analyste Financement de Projets Energie & Infrastructure", "Société Générale", INFRA),
    ("Project Finance Analyst Intern", "SMBC", INFRA),
    ("12 Month Internship - EIG Portfolio Management", "Crédit Agricole CIB", INFRA),
    ("V.I.E. - Infrastructure Finance - London", "Natixis CIB London", INFRA),
    ("Stage - 6 mois - Chargé d'Affaires Infra & Energy finance - F/H", "Natixis CIB France", INFRA),
    ("Stage - Fund Finance - Subscription Lines", "BNP Paribas", FUND),
    ("Internship - NAV Financing", "Société Générale", FUND),
    ("Assistant analyste titrisation – Capital Markets Funding H/F", "Crédit Agricole CIB", FUND),
    ("Securitisation Off-cycle Intern", "HSBC", FUND),
    ("Stage - Leveraged Finance Analyst", "Société Générale", LEVFIN),
    ("Intern, Acquisition Finance", "ING", LEVFIN),
    ("Stage - 6 mois - Corporate Loan Syndicate F/H", "Natixis CIB France", LEVFIN),
    ("Stage - Syndication de prêts", "BNP Paribas", LEVFIN),
    ("Analyste Crédit – Financements structurés LBO & TMT H/F", "Crédit Agricole CIB", LEVFIN),
    ("International Coordination - Corporate Acquisition and Leverage Finance (F/H)", "Natixis CIB France", LEVFIN),
    ("NatWest Markets - Private Financing Sales Paris Internship", "NatWest Markets", LEVFIN),
    ("Stage - Assistant Chargé d’affaires - Trade Finance F/H", "Natixis CIB France", TRADE),
    ("Commodity Structured Finance Analyst F/H", "Natixis CIB France", TRADE),
    ("Stage - Structured Export Solutions F/H", "Natixis CIB France", TRADE),
    ("Stage - Financements structurés", "Crédit Agricole CIB", STRUCT),
    ("Structured Finance Off-cycle Internship", "MUFG", STRUCT),
    ("Stage - Investor Relations Private Equity", "Ardian", IR),
    ("Stage - Relations Investisseurs", "Tikehau Capital", IR),
    ("Fundraising Analyst Intern", "Campbell Lutyens", IR),
    ("Private Funds Group Analyst - Off-cycle", "Houlihan Lokey", IR),
    ("Stage - Product Specialist Private Markets", "Amundi", PS),
    ("Investment Specialist Internship - Real Assets", "BlackRock", PS),
    ("Assistant(e) Sales - Offre de Stage - Janvier 2027", "Sienna Investment Managers", PS),
    ("Investment Management Off-cycle Internship - Sales & Distribution", "Morgan Stanley", PS),
    ("Stage - Business Coordination & RFP, Actifs Privés et Alternatifs H/F", "Amundi", PS),
    ("V.I.E. - 12 mois - Sales Support and Marketing Assistant F/M", "Natixis IM, Switzerland Geneva", PS),
    ("Stage - 6 mois - Analyste Fonds d’Investissement Immobiliers F/H", "AEW", REINV),
    ("Real Estate Acquisitions Intern", "Blackstone", REINV),
    ("Stage – Asset Manager Immobilier", "BNP Paribas", REINV),
    ("Stage - Gestion de fonds immobiliers (SCPI)", "La Française", REINV),
    ("Stage - Private Equity - Mid Cap", "Ardian", PE),
    ("Stage - Analyste Dette Privée", "Tikehau Capital", PE),
    ("Direct Lending Intern", "Ares Management", PE),
    ("Infrastructure Equity Internship", "Meridiam", PE),
    ("Stage - Secondaires", "Ardian", PE),
    ("Stage - 6 mois - Analyste Investissement F/H", "Mirova", PE),
    ("Stage - 6 mois - Private Equity F/H", "BPCE Vie", PE),
    ("Stage - M&A Analyst", "Rothschild & Co", MA),
    ("Stage Fusions & Acquisitions", "Lazard", MA),
    ("ECM Off-cycle Internship", "Goldman Sachs", MA),
    ("Stage - DCM Origination", "BNP Paribas", MA),
    ("Coverage Analyst M/F", "Crédit Agricole CIB", MA),
    ("Stage - 6 mois - Equity and Debt advisory F/H", "Natixis CIB France", MA),
    ("STAGE - Analyste Coverage DES - F/H", "BRED Banque Populaire", MA),
    ("Stage - 6 mois - Assistant Banquier Privé F/H", "Natixis Wealth Management", WM),
    ("Assistant Relationship Manager Intern", "Pictet", WM),
    ("Stage - Conseil en investissement", "BNP Paribas Wealth Management", WM),
]
DROPPED = [
    ("AI Innovation Intern (Private Banking) - 6 months", "Lombard Odier"),
    ("Stage - Conseiller en Gestion de Patrimoine H/F", "BNP Paribas"),
    ("Women in Global Banking & FIC Networking Breakfast", "BNP Paribas"),
    ("Cost Office Trainee Analyst", "BNP Paribas"),
    ("Markets Sales Intern", "Barclays"),
    ("Stage - Analyste Risque de Crédit", "Natixis CIB France"),
    ("Stage - 6 mois - Credit Risk Real Estate F/H", "Natixis CIB France"),
    ("Stage - 6 mois - Gestionnaire Trade Finance F/H", "Natixis CIB France"),
    ("Business Manager - Filière Trade Finance & Receivables Supply Chain H/F", "Crédit Agricole CIB"),
    ("NatWest Markets - Fixed Income Sales Paris Internship", "NatWest Markets"),
    ("Equity Derivatives Structuring Intern", "BNP Paribas"),
    ("Assistant Fixed Income Structurer H/F", "Crédit Agricole CIB"),
    ("Stage - 6 mois - Structuration SECM - F/H", "Natixis CIB France"),
    ("Quantitative Analyst Intern", "Société Générale"),
    ("Stage - Middle Office Financements Structurés", "Crédit Agricole CIB"),
    ("Stage - Chargé(e) de contrôle de données en private equity H/F", "Amundi"),
    ("Stage - Juriste Financements", "BNP Paribas"),
    ("Stage - Contrôle de gestion", "Ardian"),
    ("Stage - Conseiller Banque Privée (F/H)", "Banque Populaire Grand Ouest"),
    ("STAGE - Ingénieur Patrimonial - Paris Louvre 75", "Caisse d'Epargne Ile de France"),
    ("Stage - Assistant Chargé d’Affaires Entreprises - Vincennes 94 H/F", "Caisse d'Epargne Ile de France"),
    ("Stage - 6 mois - Analyste ESG F/H", "Mirova"),
    ("Stage - Gérant actions européennes", "Amundi"),
    ("Product Specialist Fixed Income Intern", "PIMCO"),
    ("Software Engineer Intern", "KKR"),
    ("Stage - Assistant RH", "Tikehau Capital"),
    ("Alternance - Analyste Financement de projets", "Société Générale"),
    ("Spring Week 2027", "Goldman Sachs"),
    ("Sales Trader Intern", "Barclays"),
    ("Stage - Analyste crédit junior (F/H)", "Banque Populaire Grand Ouest"),
    ("Stage – 6 mois - Assistant Operations Private Assets F/H", "Mirova"),
    ("Venture Capital Analyst Intern", "Eurazeo"),
    ("Intern - SPG Sales", "Natixis CIB London"),
    ("Stage - 6 mois - Sustainable Finance Data Expert F/H", "Natixis CIB France"),
    ("Stage - Attaché commercial grands comptes (F/H) - Charenton", "BPCE Car Lease"),
    ("Stage - Gestionnaire Securities Primary Distribution Fees (F/H)", "Natixis CIB France"),
]


@pytest.mark.parametrize("title,company,family", KEPT)
def test_wanted_roles_are_kept_in_their_family(title, company, family):
    role = P.match_role(title, "", company)
    assert role is not None, title
    assert role.family == family, (title, role.family)
    assert role.strength == "title"


@pytest.mark.parametrize("title,company", DROPPED)
def test_support_markets_retail_and_listed_roles_are_dropped(title, company):
    assert P.match_role(title, "", company) is None


def test_generic_titles_use_only_the_team_named_in_the_description():
    role = P.match_role("Off-cycle Internship", "You will join the Real Estate Finance team in Paris.", "Barclays")
    assert role and role.family == REF and role.strength == "context"
    role = P.match_role("Stage - Analyste (H/F)", "Au sein de l'équipe Financements de Projets, vous...", "Société Générale")
    assert role and role.family == INFRA
    assert P.match_role("Stage - Analyste (H/F)", "Au sein de la Direction des Risques, l'équipe financements "
                        "structurés vous confie...", "Société Générale") is None
    assert P.match_role("Real Estate Finance Analyst", "", "BNP Paribas").family == REF


def test_listing_candidates_are_permissive_but_skip_obvious_support_roles():
    assert P.title_candidate("Stage - Financement de projets")
    assert P.title_candidate("Off-cycle Internship")
    assert P.title_candidate("Stage - Analyste")
    assert not P.title_candidate("Stage - Développeur Python")
    assert not P.title_candidate("Stage - Juriste")


@pytest.mark.parametrize("place,expected", [
    ("Paris 8e · France", "Paris"), ("La Défense · France", "Paris"), ("Île-de-France · France", "Paris"),
    ("Londres · Royaume-Uni", "Londres & UK"), ("Genève · Suisse", "Europe"), ("Luxembourg", "Europe"),
    ("Lyon · France", "France"), ("New York · États-Unis", "Hors Europe"), ("Bengaluru", "Hors Europe"),
    ("Non précisé", "Non précisé"), ("Paris · France / Londres · Royaume-Uni", "Paris"),
])
def test_zones(place, expected):
    assert P.zone(place) == expected


def test_languages_beyond_french_and_english_are_flagged():
    assert P.language_barrier("Praktikant Relationship Management – Wholesale Banking (w/m/d)") == "Allemand"
    assert P.language_barrier("Analyst Intern - German speaker") == "Allemand"
    assert P.language_barrier("Analyst Intern", "Fluent German is required for this role.") == "Allemand"
    assert P.language_barrier("Analyst Intern", "Maîtrise de l'italien indispensable.") == "Italien"
    assert P.language_barrier("Analyst Intern", "German is a plus.") == ""
    assert P.language_barrier("Analyst Intern", "English and French required; Spanish is an advantage.") == ""
    assert P.language_barrier("Stage - Analyste financement") == ""
    assert P.francophone("EMEA AM Client Solutions Group - Seasonal/Off-Cycle (French Speaker)")


@pytest.mark.parametrize("kind,month,title,expected", [
    ("Stage", "2027-05", "", "ok"), ("Stage", "2027-09", "", "ok"), ("Stage", "2027-04", "", "early"),
    ("Stage", "2027-01", "", "out"), ("Stage", "2027-10", "", "out"), ("Stage", "", "", "unknown"),
    ("VIE", "2027-06", "", "ok"), ("Graduate", "2028-09", "", "ok"), ("Graduate", "", "Graduate Programme 2027", "out"),
    ("Graduate", "", "Graduate Programme 2028", "ok"), ("Graduate", "", "Graduate Programme", "intake"),
    ("Summer", "", "Summer Analyst 2027", "ok"), ("Summer", "", "Summer Analyst 2026", "out"),
])
def test_dates_follow_the_may_to_september_2027_window(kind, month, title, expected):
    assert P.timing(kind, month, title) == expected


def test_assessment_publishes_vie_outside_europe_but_not_other_contracts():
    common = dict(title="Project Finance Analyst", company="SMBC", start_month="2027-05")
    assert P.assess(place="Singapour", kind="VIE", **common).publish
    assert not P.assess(place="Singapour", kind="Stage", **common).publish
    paris = P.assess(place="Paris · France", kind="Stage", **common)
    assert paris.publish and paris.default_view and paris.zone == "Paris" and paris.track == P.CIB


def test_assessment_flags():
    result = P.assess(title="Real Estate Finance Analyst", company="BNP Paribas", place="Londres · Royaume-Uni",
                      kind="Stage", start_month="", description="Please send your CV and cover letter.")
    assert {"cible", "visa-uk", "lm", "debut-a-confirmer"} <= set(result.flags)
    assert result.default_view
    german = P.assess(title="Praktikant Real Estate Finance (w/m/d)", company="Commerzbank", place="Francfort · Allemagne",
                      kind="Stage", start_month="2027-05")
    assert "langue:Allemand" in german.flags and german.publish and not german.default_view
    late = P.assess(title="Real Estate Finance Analyst", company="BNP Paribas", place="Paris · France",
                    kind="Stage", start_month="2027-01")
    assert "hors-fenetre" in late.flags and not late.default_view
    summer = P.assess(title="Summer Analyst 2027 - Leveraged Finance", company="Barclays", place="Londres · Royaume-Uni",
                      kind="Summer", start_month="")
    assert summer.publish and not summer.default_view


def test_targets_rank_above_comparable_offers():
    target = P.assess(title="Real Estate Finance Analyst", company="Crédit Agricole CIB", place="Paris · France",
                      kind="Stage", start_month="2027-05")
    other = P.assess(title="Real Estate Finance Analyst", company="Helaba", place="Paris · France",
                     kind="Stage", start_month="2027-05")
    assert target.score > other.score
