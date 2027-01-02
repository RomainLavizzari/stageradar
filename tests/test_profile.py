"""The search profile: roles, places, languages and dates this radar keeps or drops."""
import pytest

from internships_project import profile as P

REF, INFRA, FUND = P.REAL_ESTATE_FINANCE.name, P.INFRA_FINANCE.name, P.FUND_FINANCE.name
LEVFIN, TRADE = P.LEVFIN.name, P.TRADE_FINANCE.name
IR, PS, PMWM = P.INVESTOR_RELATIONS.name, P.PRODUCT_DISTRIBUTION.name, P.PRIVATE_MARKETS_WM.name
REINV, INFINV = P.REAL_ESTATE_INVEST.name, P.INFRA_INVEST.name
MARA, DCM = P.MA_REAL_ASSETS.name, P.DCM.name
DEBT_ADV, BROKER = P.DEBT_ADVISORY.name, P.RE_ADVISORY.name
WEALTH = P.WEALTH.name
CREDIT = P.CREDIT_BULGE.name

KEPT = [
    # Credit roles: bulge-bracket banks only (wanted again on 15 December 2026).
    ("Credit Analyst Intern", "Goldman Sachs", CREDIT),
    ("Summer Analyst - Credit Risk", "Barclays", CREDIT),
    ("Stage - Analyste Crédit (H/F)", "Citi", CREDIT),
    ("Credit Portfolio Management Intern", "J.P. Morgan", CREDIT),
    ("Off-cycle Internship - Structured Credit", "Deutsche Bank", CREDIT),
    ("Credit Officer Intern", "UBS", CREDIT),
    ("Credit Analyst Intern", "Bank of America", CREDIT),
    ("Real Estate Credit Analyst", "Barclays", REF),  # a named financing team keeps its own family
    # Financement CIB.
    ("Stage - Real Estate Finance Analyst (H/F)", "BNP Paribas", REF),
    ("Stage – Financements Immobiliers – Origination", "Crédit Agricole CIB", REF),
    ("Off-cycle Internship - Commercial Real Estate Lending", "Barclays", REF),
    ("Stage – 6 mois – Syndication Financements Immobiliers F/H", "Natixis CIB France", REF),
    ("Real Estate Debt Origination Intern", "ING", REF),  # a bank lends: financing, not investing
    ("Global Banking Graduate Programme Commercial Real Estate", "Standard Chartered", REF),
    ("Stage - Analyste Financement de Projets Energie & Infrastructure", "Société Générale", INFRA),
    ("Project Finance Analyst Intern", "SMBC", INFRA),
    ("12 Month Internship - EIG Portfolio Management", "Crédit Agricole CIB", INFRA),
    ("V.I.E. - Infrastructure Finance - London", "Natixis CIB London", INFRA),
    ("Stage - 6 mois - Chargé d'Affaires Infra & Energy finance - F/H", "Natixis CIB France", INFRA),
    ("Infrastructure Debt Origination Intern", "BNP Paribas", INFRA),
    ("Stage - Fund Finance - Subscription Lines", "BNP Paribas", FUND),
    ("Portfolio Manager – Fund Financing", "BNP Paribas", FUND),
    ("Fund Finance NAV Lending Intern", "17Capital", FUND),
    ("Internship - NAV Financing", "Société Générale", FUND),
    ("Assistant analyste titrisation – Capital Markets Funding H/F", "Crédit Agricole CIB", FUND),
    ("Securitisation Off-cycle Intern", "HSBC", FUND),
    ("Stage - Leveraged Finance Analyst", "Société Générale", LEVFIN),
    ("Intern, Acquisition Finance", "ING", LEVFIN),
    ("Analyste Sponsor Coverage", "Natixis CIB France", LEVFIN),
    ("Stage - 6 mois - Corporate Loan Syndicate F/H", "Natixis CIB France", LEVFIN),
    ("Stage - Syndication de prêts", "BNP Paribas", LEVFIN),
    ("Leveraged Capital Markets Off-cycle Analyst", "Barclays", LEVFIN),
    ("International Coordination - Corporate Acquisition and Leverage Finance (F/H)", "Natixis CIB France", LEVFIN),
    ("NatWest Markets - Private Financing Sales Paris Internship", "NatWest Markets", LEVFIN),
    ("Stage - Assistant Chargé d’affaires - Trade Finance F/H", "Natixis CIB France", TRADE),
    ("Commodity Structured Finance Analyst F/H", "Natixis CIB France", TRADE),
    ("Stage - Structured Export Solutions F/H", "Natixis CIB France", TRADE),
    # Private Markets, côté clients.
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
    ("Developpement Commercial Private Equity", "Edmond de Rothschild", PS),
    ("Private Markets Sales Intern", "Amundi", PS),
    ("Alternatives Distribution Off-cycle", "Goldman Sachs", PS),
    ("EMEA - Wealth Management, Alternative Investments - Off-Cycle", "Goldman Sachs", PMWM),
    ("Stage - Sélection de fonds Private Equity", "BNP Paribas Wealth Management", PMWM),
    ("Private Markets Analyst", "Pictet", PMWM),
    ("Sélection Private Assets", "Rothschild & Co", PMWM),
    ("Private Equity - Fund of Funds", "BNP Paribas Asset Management", PMWM),
    ("Stage - Chargé de relations investisseurs", "La Banque Postale", IR),
    # Gestion de fortune (remise le 13 décembre).
    ("Stage - 6 mois - Assistant Banquier Privé F/H", "Natixis Wealth Management", WEALTH),
    ("Assistant Relationship Manager Intern", "Pictet", WEALTH),
    ("Stage - Conseil en investissement", "BNP Paribas Wealth Management", WEALTH),
    ("Family Office", "Rothschild & Co", WEALTH),
    ("EMEA - Wealth Management, Private Wealth Management - Seasonal/Off-Cycle", "Goldman Sachs", WEALTH),
    ("Gestion Sous Mandat Assistant Gerant", "Amundi", WEALTH),
    # Investissement immobilier et infrastructure, equity ou dette.
    ("Stage - 6 mois - Analyste Fonds d’Investissement Immobiliers F/H", "AEW", REINV),
    ("Real Estate Acquisitions Intern", "Blackstone", REINV),
    ("Stage – Asset Manager Immobilier", "BNP Paribas", REINV),
    ("Stage - Gestion de fonds immobiliers (SCPI)", "La Française", REINV),
    ("Analyste Investissement Et Asset Management", "Praemia REIM", REINV),
    ("Real Estate Debt Analyst Intern", "AXA IM Alts", REINV),
    ("Private Equity Real Estate Off-cycle", "Morgan Stanley", REINV),
    ("Stage - Analyste Dette Immobilière", "Tikehau Capital", REINV),
    ("Infrastructure Equity Internship", "Meridiam", INFINV),
    ("Private Equity Infrastructure", "Ardian", INFINV),
    ("Stage - Analyste Dette Infrastructure", "Ardian", INFINV),
    # M&A immobilier et infrastructure, DCM.
    ("M&A Internship - Energy, Transport, and Infrastructure", "Lazard", MARA),
    ("Stage - M&A Immobilier", "Rothschild & Co", MARA),
    ("Real Estate Advisory Intern", "Evercore", MARA),
    ("Stage - DCM Origination", "BNP Paribas", DCM),
    ("Debt Capital Markets Off-cycle Intern", "Barclays", DCM),
    ("Analyste Marchés de Capitaux Obligataires", "Natixis CIB France", DCM),
    ("Stage - 6 mois - Equity and Debt advisory F/H", "Natixis CIB France", DEBT_ADV),
    ("Origination & Advisory Finance Durable", "Natixis CIB France", DCM),
    ("NatWest Markets - Sustainable Finance Advisory Internship Programme", "NatWest Markets", DCM),
    # Added on 25 December 2026: advisory houses' campus boards, property advisers, digital infrastructure.
    ("Stage Infrastructure Debt Advisory - Global Advisory – Juillet 2027", "Rothschild & Co", INFRA),
    ("Stage Global Advisory / Debt Advisory and Restructuring – Juillet/Septembre 2027", "Rothschild & Co", DEBT_ADV),
    ("London Investment Banking Summer Analyst, Debt Advisory", "William Blair", DEBT_ADV),
    ("2027 Off-Cycle Intern - Communications & Digital Infrastructure, Paris (July Start)", "Evercore", MARA),
    ("2027 Investment Banking Off Cycle Internship Programme London - Energy (March start)", "Jefferies", MARA),
    ("Real Estate Off-Cycle Internship 2027", "Lazard", MARA),
    ("PCA Capital Formation Off Cycle Internship", "Evercore", IR),
    ("Private Equity - Investor Relations and ESG - InfraVia Capital Partners - Internship 2027", "InfraVia Capital Partners", IR),
    ("Stagiaire Analyste en Transactions, Hotels & Hospitality H/F", "JLL", BROKER),
    ("Debt Advisory Intern", "CBRE", BROKER),
    ("Stage Analyste Investissement H/F", "Cushman & Wakefield", BROKER),
    ("Stage - Investment analyst", "Klépierre", REINV),
    ("Stage - Chargé(e) d'Acquisitions H/F", "Swiss Life Asset Managers", REINV),
]
DROPPED = [
    ("Real Assets Credit Trainee", "BNP Paribas"),  # a credit-risk analyst, and BNP is not a bulge bracket
    # Property advisers: selling buildings and arranging their debt only.
    ("Stagiaire Expertise immobilière H/F", "JLL"),
    ("Valuation Intern", "CBRE"),
    ("Stage Property Management", "Cushman & Wakefield"),
    ("Office Leasing Internship", "Savills"),
    # An advisory house's generalist M&A, tech or growth-equity teams.
    ("2027 Investment Banking Off Cycle Internship Programme London", "Jefferies"),
    ("Internship - Investment Analyst – Five Arrows Growth Partners – January / March 2027", "Rothschild & Co"),
    ("Digital Infrastructure Engineer Intern", "Barclays"),
    ("Communications & Digital Intern", "Tikehau Capital"),
    # A fund house's "Fund Finance" is fund accounting, not lending to funds.
    ("Fund Finance Infrastructure Stage - Mars 2027 | Paris (H/F)", "Ardian"),
    ("Fund Finance Secondaries & Primaries Intern", "Ardian"),
    # Credit analysis and credit risk stay out away from the bulge brackets, and trading, senior or ops titles everywhere.
    ("Credit Analyst Intern", "Natixis CIB France"),
    ("Credit Risk Analyst Intern", "BNP Paribas"),
    ("Credit Trading Intern", "Goldman Sachs"),
    ("Operations Analyst Credit Risk", "Citi"),
    ("Senior Credit Analyst", "Barclays"),
    # Left out on 12 December 2026: classic PE and private debt, generalist M&A, ECM,
    # coverage, credit analysis, vague titles without a team. Wealth management was
    # left out by mistake and put back on 13 December (see KEPT).
    ("Stage - Private Equity - Mid Cap", "Ardian"),
    ("Private Equity Co Investment Stage", "Ardian"),
    ("Secondaries & Primaries Intern", "Ardian"),
    ("Stage - Secondaires", "Ardian"),
    ("Stage - Analyste Dette Privée", "Tikehau Capital"),
    ("Direct Lending Intern", "Ares Management"),
    ("Stage - 6 mois - Private Equity F/H", "BPCE Vie"),
    ("Venture Capital Analyst Intern", "Eurazeo"),
    ("Stage - M&A Analyst", "Rothschild & Co"),
    ("M&A Internship - Telecom, Media & Entertainment", "Lazard"),
    ("Stage Fusions & Acquisitions", "Lazard"),
    ("Investment Banking Off-cycle Internship", "Goldman Sachs"),
    ("ECM Off-cycle Internship", "Goldman Sachs"),
    ("Coverage Analyst M/F", "Crédit Agricole CIB"),
    ("STAGE - Analyste Coverage DES - F/H", "BRED Banque Populaire"),
    ("Assistant Relationship Manager", "Natixis CIB France"),
    ("Stage - Conseiller en Gestion de Patrimoine H/F", "BNP Paribas"),
    ("Analyste Crédit – Financements structurés LBO & TMT H/F", "Crédit Agricole CIB"),
    ("Analyste Credit Export", "Bpifrance"),
    ("Stage - Financements structurés", "Crédit Agricole CIB"),
    ("Financing Solutions Officer", "BNP Paribas"),
    ("Sustainability Real Assets", "Ardian"),
    # Support, markets, retail and listed-markets roles.
    ("AI Innovation Intern (Private Banking) - 6 months", "Lombard Odier"),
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


def test_vague_titles_stay_only_when_the_description_names_a_wanted_team():
    role = P.match_role("Stage - Financements structurés", "Au sein de l'équipe Financements de Projets, vous...",
                        "Crédit Agricole CIB")
    assert role and role.family == INFRA and role.strength == "context"
    assert P.match_role("Stage - Financements structurés", "Au sein de l'équipe Coverage, vous...", "Crédit Agricole CIB") is None
    role = P.match_role("Stage - Analyste Investissement F/H", "Vous rejoindrez l'équipe Infrastructure de Mirova.", "Mirova")
    assert role and role.family == INFINV
    # A title that names a left-out role is not rescued by its description.
    assert P.match_role("Private Equity Analyst", "You will join the Infrastructure team.", "Ardian") is None


def test_listing_candidates_are_permissive_but_skip_obvious_support_roles():
    assert P.title_candidate("Stage - Financement de projets")
    assert P.title_candidate("Off-cycle Internship")
    assert P.title_candidate("Stage - Analyste")
    assert not P.title_candidate("Stage - Développeur Python")
    assert not P.title_candidate("Stage - Juriste")


@pytest.mark.parametrize("place,expected", [
    ("Paris 8e · France", "Paris"), ("La Défense · France", "Paris"), ("Île-de-France · France", "Paris"),
    ("Montrouge · France", "Paris"), ("Pantin · France", "Paris"), ("France", "France"),
    ("Londres · Royaume-Uni", "Londres & UK"), ("Genève · Suisse", "Europe"), ("Madrid · Espagne", "Europe"),
    ("Lyon · France", P.REGIONS), ("Toulon · France", P.REGIONS), ("Lille", P.REGIONS), ("Aix-en-Provence", P.REGIONS),
    ("Zurich · Suisse", P.EXCLUDED_PLACE), ("Luxembourg", P.EXCLUDED_PLACE), ("Zug · Suisse", P.EXCLUDED_PLACE),
    ("New York · États-Unis", "Hors Europe"), ("Bengaluru", "Hors Europe"), ("Non précisé", "Non précisé"),
    ("Atlanta, GA", "Hors Europe"), ("Dublin, OH", "Hors Europe"), ("Wayne, PA 19087", "Hors Europe"),
    ("Milan · Italie", "Europe"), ("Francfort · Allemagne", "Europe"), ("Dublin · Irlande", "Europe"),
    ("Paris · France / Londres · Royaume-Uni", "Paris"), ("Genève · Suisse / Zurich · Suisse", "Europe"),
])
def test_zones(place, expected):
    assert P.zone(place) == expected


def test_second_year_internships_are_for_undergraduates():
    assert P.undergraduate_only("2027 Wealth Management Internship Programme", "When the internship commences, you will have completed your "
                                "second year of studies and will be on track to graduate with a degree (or equivalent) in 2028")
    assert not P.undergraduate_only("Off-cycle Internship", "You are in the second year of a master's degree and will graduate in 2027")


def test_languages_beyond_french_and_english_are_flagged():
    assert P.language_barrier("2027 Internship – Private Wealth", "has language skills in Italian, German and English") == "Allemand"
    assert P.language_barrier("Praktikant Relationship Management – Wholesale Banking (w/m/d)") == "Allemand"
    assert P.language_barrier("Analyst Intern - German speaker") == "Allemand"
    assert P.language_barrier("Analyst Intern", "Fluent German is required for this role.") == "Allemand"
    assert P.language_barrier("Analyst Intern", "Maîtrise de l'italien indispensable.") == "Italien"
    assert P.language_barrier("Analyst Intern", "German is a plus.") == ""
    assert P.language_barrier("Analyst Intern", "English and French required; Spanish is an advantage.") == ""
    assert P.language_barrier("Stage - Analyste financement") == ""
    assert P.language_barrier("Stagiaire Analyste en Transactions, Hotels & Hospitality H/F") == ""  # French, not Dutch
    assert P.language_barrier("Stagiair Real Estate Finance") == "Néerlandais"
    assert P.francophone("EMEA AM Client Solutions Group - Seasonal/Off-Cycle (French Speaker)")


@pytest.mark.parametrize("kind,month,title,expected", [
    ("Stage", "2027-05", "", "ok"), ("Stage", "2027-09", "", "ok"), ("Stage", "2027-04", "", "early"),
    ("Stage", "2027-01", "", "signal"), ("Stage", "2027-03", "", "signal"), ("Stage", "2026-12", "", "out"),
    ("Stage", "2027-10", "", "out"), ("Stage", "", "", "unknown"), ("Stage", "asap", "", "out"),
    ("VIE", "2027-06", "", "ok"), ("VIE", "2027-01", "", "out"), ("Graduate", "2028-09", "", "ok"), ("Graduate", "", "Graduate Programme 2027", "out"),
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


def test_left_out_places_and_languages_are_never_published():
    common = dict(title="Real Estate Finance Analyst", company="BNP Paribas", kind="Stage", start_month="2027-05")
    for place in ("Lyon · France", "Zurich · Suisse", "Luxembourg · Luxembourg"):
        assert not P.assess(place=place, **common).publish, place
    assert not P.assess(place="Paris · France", kind="VIE", title="V.I.E. Real Estate Finance", company="BNP Paribas",
                        start_month="", description="").publish is False
    assert P.assess(place="Genève · Suisse", **common).publish
    assert P.assess(place="France", **common).publish  # no city: most often the Paris head office
    german = P.assess(title="Praktikant Real Estate Finance (w/m/d)", company="Commerzbank", place="Francfort · Allemagne",
                      kind="Stage", start_month="2027-05")
    assert "langue:Allemand" in german.flags and not german.publish


def test_assessment_flags_and_main_view():
    result = P.assess(title="Real Estate Finance Analyst", company="BNP Paribas", place="Londres · Royaume-Uni",
                      kind="Stage", start_month="", description="Please send your CV and cover letter.")
    assert {"cible", "visa-uk", "lm", "debut-a-confirmer"} <= set(result.flags)
    assert result.default_view
    late = P.assess(title="Real Estate Finance Analyst", company="BNP Paribas", place="Paris · France",
                    kind="Stage", start_month="2026-11")
    assert "hors-fenetre" in late.flags and late.publish and not late.default_view
    # January-March: too early for him, kept as a signal after everything he can apply to.
    signal = P.assess(title="Real Estate Finance Analyst", company="BNP Paribas", place="Paris · France",
                      kind="Stage", start_month="2027-02")
    weakest = P.assess(title="Off-cycle Internship", company="Helaba", place="Londres · Royaume-Uni", kind="Stage",
                       start_month="", description="You will join the Real Estate Finance team.")
    assert "signal" in signal.flags and signal.default_view and late.score < signal.score < weakest.score
    # Signals are teams to write to: Paris, London and Geneva, not Milan or Madrid.
    away = P.assess(title="Real Estate Finance Analyst", company="BNP Paribas", place="Madrid · Espagne", kind="Stage", start_month="2027-02")
    geneva = P.assess(title="Private Markets Sales Intern", company="Pictet", place="Genève · Suisse", kind="Stage", start_month="2027-02")
    assert "hors-fenetre" in away.flags and not away.default_view and "signal" in geneva.flags and geneva.default_view
    summer = P.assess(title="Summer Analyst 2027 - Leveraged Finance", company="Barclays", place="Londres · Royaume-Uni",
                      kind="Summer", start_month="")
    assert summer.publish and summer.default_view
    graduate = P.assess(title="Graduate Programme - Project Finance", company="SMBC", place="Londres · Royaume-Uni",
                        kind="Graduate", start_month="")
    assert graduate.publish and graduate.default_view and "intake-a-verifier" in graduate.flags
    # An offer saved under a family this search no longer follows is not published.
    old = P.assess(title="Analyst", company="Ardian", place="Paris · France", kind="Stage", start_month="",
                   family="Private equity & dette privée")
    assert not old.publish


def test_cib_financing_ranks_first():
    common = dict(company="Natixis CIB France", place="Paris · France", kind="Stage", start_month="2027-05")
    cib = P.assess(title="Stage - Real Estate Finance Analyst", **common)
    dcm = P.assess(title="Stage - DCM Origination", **common)
    assert cib.track == P.CIB and dcm.track == P.OTHER and cib.score > dcm.score


def test_targets_rank_above_comparable_offers():
    target = P.assess(title="Real Estate Finance Analyst", company="Crédit Agricole CIB", place="Paris · France",
                      kind="Stage", start_month="2027-05")
    other = P.assess(title="Real Estate Finance Analyst", company="Helaba", place="Paris · France",
                     kind="Stage", start_month="2027-05")
    assert target.score > other.score


def test_credit_titles_pass_the_listing_test_and_the_employer_decides():
    assert P.title_candidate("Credit Analyst Intern")  # employer unknown at listing level
    assert P.title_candidate("Credit Analyst Intern", "Barclays")
    assert not P.title_candidate("Credit Analyst Intern", "Natixis CIB France")


@pytest.mark.parametrize("text,refused", [
    ("William Blair is not currently hiring individuals for this position who now or in the future require sponsorship for a visa.", True),
    ("We are unable to offer visa sponsorship for this role.", True),
    ("Please note that we do not currently sponsor work visas.", True),
    ("Sponsorship is not available for this internship.", True),
    ("Candidates must have the right to work in the UK without the need for company sponsorship.", True),
    ("Applicants must have an unrestricted right to work in the UK.", True),
    ("No visa sponsorship.", True),
    ("We cannot guarantee sponsorship but will consider every application.", False),
    ("Sponsorship is not guaranteed.", False),
    ("Visa sponsorship may be offered to successful candidates.", False),
    ("If you do not require sponsorship, please tell us.", False),
    ("You must have the right to work in the UK.", False),  # silent on sponsorship: he keeps these
    ("Our sponsors coverage team works with private equity firms.", False),
    ("You will not only support our financial sponsors team but also draft pitch books.", False),
])
def test_clear_visa_refusals_leave_the_main_view_in_london_only(text, refused):
    assert P.visa_refused(text) is refused
    common = dict(title="Fund Placement Off-cycle Internship", company="William Blair", kind="Stage", start_month="2027-06",
                  description=text)
    london = P.assess(place="Londres · Royaume-Uni", **common)
    assert ("visa-refuse" in london.flags) is refused and london.default_view is not refused and london.publish
    assert "visa-refuse" not in P.assess(place="Paris · France", **common).flags  # a French citizen needs no visa


def test_placement_years_for_undergraduates_leave_the_main_view():
    common = dict(company="BNP Paribas Asset Management", place="Londres · Royaume-Uni", kind="Stage", start_month="2027-07")
    year = P.assess(title="Client Service Placement Year", **common)
    assert "reserve-licence" in year.flags and year.publish and not year.default_view
    text = "This industrial placement is for students in the penultimate year of their degree."
    assert "reserve-licence" in P.assess(title="Investor Relations Intern", description=text, **common).flags
    both = "Open to students on a placement year or enrolled in a Master's degree."
    assert "reserve-licence" not in P.assess(title="Investor Relations Intern", description=both, **common).flags


def test_real_estate_investing_keeps_known_houses_and_deals_only():
    common = dict(place="Paris · France", kind="Stage", start_month="2027-06")
    known = P.assess(title="Stage - Chargé d'acquisitions immobilières", company="AEW", **common)
    assert known.default_view and not {"peu-connu", "gestion-d-actifs", "ultra-selectif"} & set(known.flags)
    small = P.assess(title="Analyste Real Estate Private Equity", company="Meanings Capital Partners", **common)
    assert "peu-connu" in small.flags and small.publish and not small.default_view
    managed = P.assess(title="Stage - Asset Manager Immobilier", company="AEW", **common)
    assert "gestion-d-actifs" in managed.flags and not managed.default_view
    mixed = P.assess(title="Stage - Investissement et Asset Management Immobilier", company="AEW", **common)
    assert mixed.default_view
    # Ultra-selective houses: the investment seat leaves the main view, the client side stays.
    deal = P.assess(title="Real Estate Acquisitions Intern", company="Blackstone", **common)
    client = P.assess(title="Private Wealth Solutions, Investor Relations Intern", company="Blackstone", **common)
    assert "ultra-selectif" in deal.flags and "peu-connu" not in deal.flags and not deal.default_view and client.default_view


def test_off_cycles_rank_above_summers():
    common = dict(company="Barclays", place="Londres · Royaume-Uni")
    off_cycle = P.assess(title="Leveraged Finance Off-cycle Internship", kind="Stage", start_month="2027-07", **common)
    summer = P.assess(title="Summer Analyst 2027 - Leveraged Finance", kind="Summer", start_month="2027-07", **common)
    assert off_cycle.score > summer.score
