"""Search profile: which roles, places, dates and employers matter for this radar.

Everything that decides "is this offer for me?" lives here, so the collectors stay
generic. Matching runs on accent-free, lower-case text (see ``fold``).

Profile (SFE from May 2027, start until September, 6 months):
- CIB financing: real estate, infrastructure and project finance, fund finance,
  securitisation and asset finance, acquisition / leveraged finance and loan
  syndication, trade / commodity / export finance, generic structured finance.
- Private markets, client side: investor relations and fundraising, product
  specialist and distribution (including private markets in wealth management).
- Private markets investing: private debt, real estate debt and equity,
  private equity including real estate private equity, infrastructure funds.
- Also wanted: M&A, coverage, ECM / DCM, wealth management (ARM, advisory).
- Contracts: 6-month internship (stage) or VIE starting April-September 2027;
  graduate programme starting in 2028; summer internships in a separate tab.
- Places: Paris first, then London, then the rest of Europe; outside Europe,
  only VIE. No German, Italian, Dutch, Portuguese, Spanish (basic only)...
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


def fold(value: object) -> str:
    """Lower-case, accent-free, single-spaced text for matching."""
    text = unicodedata.normalize("NFKD", str(value or "")).casefold()
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", text).strip()


def _rx(*parts: str) -> re.Pattern:
    return re.compile("(?:" + "|".join(parts) + ")")


# --- Pistes (tracks) -------------------------------------------------------------
CIB = "Financement CIB"
CLIENTS = "Private Markets · clients"
INVEST = "Investissement"
OTHER = "Autres pistes"
TRACKS = (CIB, CLIENTS, INVEST, OTHER)

# --- Employers ----------------------------------------------------------------------
# Order matters: a wealth or asset-management arm of a bank is not "the bank".
_WM_EMPLOYER = _rx(
    r"wealth management", r"banque privee", r"private bank", r"gestion de fortune", r"family office",
    r"\bpictet\b", r"lombard odier", r"julius baer", r"\bubp\b", r"union bancaire privee", r"mirabaud",
    r"\befg\b", r"banque transatlantique", r"neuflize", r"milleis", r"banque richelieu", r"indosuez",
    r"degroof", r"quintet", r"\blgt\b", r"vontobel", r"\bsafra\b", r"sarasin", r"edmond de rothschild",
)
_AM_EMPLOYER = _rx(
    r"asset management", r"investment managers?", r"investment management", r"\bam\b", r"\bim\b",
    r"\breim\b", r"gestion\b", r"capital partners", r"capital management", r"\bfinance$",
    r"amundi", r"\bcpr\b", r"\bbft\b", r"pimco", r"blackrock", r"schroders", r"fidelity", r"candriam",
    r"\bdnca\b", r"comgest", r"ostrum", r"mirova", r"\baew\b", r"sienna", r"sycomore", r"la francaise",
    r"ofi invest", r"\bswen\b", r"lbpam", r"groupama am", r"covea finance", r"capital group",
    r"carmignac", r"\baxa im\b", r"axa investment", r"praemia", r"primonial", r"swiss life",
    r"perial", r"\bcorum\b", r"sofidy", r"\bparef\b", r"\bodyssee\b", r"lazard freres gestion",
    r"natixis (?:investment managers|im\b|interepargne)",
)
_PM_EMPLOYER = _rx(
    r"tikehau", r"ardian", r"eurazeo", r"\bantin\b", r"meridiam", r"infravia", r"altaroc", r"peqan",
    r"\bkkr\b", r"partners group", r"\beqt\b", r"\bcvc\b", r"apollo", r"blackstone", r"carlyle",
    r"brookfield", r"\bares\b", r"hayfin", r"pemberton", r"arcmont", r"17capital", r"campbell lutyens",
    r"rede partners", r"\basante\b", r"triago", r"jasmin", r"reach capital", r"convero", r"bpifrance",
    r"idinvest", r"andera", r"siparex", r"isatis", r"keensight", r"abenex", r"azulis", r"capza",
    r"five arrows", r"merchant banking", r"park hill", r"\bpjt\b", r"cinven", r"permira", r"\bbc partners\b",
    r"\bpai\b", r"astorg", r"wendel", r"\bwise\b", r"capital dynamics", r"unigestion", r"\bstepstone\b",
    r"hamilton lane", r"adams street", r"neuberger", r"\btpg\b", r"\bbain capital\b", r"\bicg\b",
    r"intermediate capital", r"muzinich", r"eiffel", r"amundi transition", r"\bdemeter\b", r"\bvauban\b",
    r"\bmacquarie\b", r"\bdws\b", r"allianz (?:global|capital)", r"\bpgim\b", r"nuveen",
)
_BANK_EMPLOYER = _rx(
    r"bnp paribas", r"credit agricole", r"\bca.?cib\b", r"natixis", r"societe generale", r"\bhsbc\b",
    r"barclays", r"deutsche bank", r"\bing\b", r"natwest", r"santander", r"\bbbva\b", r"\bmufg\b",
    r"\bsmbc\b", r"mizuho", r"nomura", r"\bciti\b", r"citigroup", r"j\.?p\.? ?morgan", r"jpmorgan",
    r"goldman sachs", r"morgan stanley", r"bank of america", r"\bbofa\b", r"\bubs\b", r"commerzbank",
    r"standard chartered", r"intesa", r"unicredit", r"rabobank", r"abn amro", r"\bkbc\b", r"lazard",
    r"rothschild", r"evercore", r"houlihan", r"\bcic\b", r"credit mutuel", r"la banque postale",
    r"arkea", r"\bbred\b", r"banque populaire", r"caisse d.epargne", r"\blcl\b", r"\bbpce\b",
    r"kepler", r"oddo", r"\bnordea\b", r"\bseb\b", r"danske", r"helaba", r"\bnord ?lb\b", r"\blbbw\b",
    r"\bdz bank\b", r"aareal", r"pfandbrief", r"\bpbb\b", r"berlin hyp", r"\bbayernlb\b", r"\bsabadell\b",
    r"caixabank", r"mediobanca", r"rbc", r"scotiabank", r"\btd\b", r"bmo\b",
)
# In a bank's branch network, "conseiller en gestion de patrimoine" serves affluent retail clients.
_BRANCH_ADVISER = _rx(r"conseill\w* (?:en )?(?:gestion de )?patrimoin\w*", r"conseill\w* patrimonia\w*")
_RE_EMPLOYER = _rx(
    r"\breim\b", r"real estate", r"immobili", r"praemia", r"primonial", r"perial", r"\bcorum\b", r"sofidy",
    r"\bparef\b", r"\baew\b", r"swiss life (?:am|asset)", r"la francaise (?:re|real estate)", r"patrizia",
    r"\bheitman\b", r"\bkeys (?:am|reim)\b",
)
_RE_INVEST_WORDS = _rx(
    r"\binvest\w*", r"asset manag\w*", r"acquisitions?", r"\btransactions?\b", r"fund manag\w*",
    r"portfolio manag\w*", r"gestion (?:de fonds|d.actifs|de portefeuilles?)",
)
# Retail networks: their "chargé d'affaires" and private-banking advisers are branch
# jobs, not the CIB / wealth-management front office this radar looks for.
_REGIONAL_RETAIL = _rx(
    r"caisse d.epargne", r"(?<!bred )banque populaire", r"\blcl\b", r"credit mutuel(?! (?:am|asset|arkea))",
    r"\bcic\b(?! (?:corporate|market))", r"la banque postale(?! (?:am|asset))", r"\boney\b",
    r"capitole finance", r"fortuneo", r"boursorama", r"hello bank",
    r"credit agricole (?!cib|corporate|indosuez|titres|immobilier|assurances|consumer|leasing|s\.?a\b|sa\b|group)",
)

# Employers this search targets explicitly (badge "Cible" and ranking bonus).
_TARGET_CIB = _rx(r"bnp paribas(?! (?:asset|am\b|cardif|personal|arval))", r"credit agricole cib", r"\bca.?cib\b",
                  r"natixis(?! (?:investment managers|im\b|interepargne|wealth))", r"societe generale(?! (?:gestion|assurances))")
_TARGET_PM = _rx(
    r"tikehau", r"ardian", r"eurazeo", r"\bkkr\b", r"\bantin\b", r"meridiam", r"infravia", r"altaroc",
    r"peqan", r"blackrock", r"campbell lutyens", r"rede partners", r"\basante\b", r"evercore", r"triago",
    r"jasmin", r"reach capital", r"convero", r"houlihan", r"pimco", r"\bpictet\b", r"lombard odier",
    r"julius baer", r"partners group", r"\bubp\b", r"mirabaud", r"edmond de rothschild", r"amundi",
    r"bnp paribas (?:asset|am\b|real estate|reim|wealth)",
)


def employer_kind(company: str) -> str:
    """Return wm, pm, am, bank or other for an employer name."""
    name = fold(company)
    if not name:
        return "other"
    if _WM_EMPLOYER.search(name):
        return "wm"
    if _PM_EMPLOYER.search(name):
        return "pm"
    if _AM_EMPLOYER.search(name):
        return "am"
    if _BANK_EMPLOYER.search(name):
        return "bank"
    return "other"


def is_regional_retail(company: str) -> bool:
    return bool(_REGIONAL_RETAIL.search(fold(company)))


def is_target(company: str) -> bool:
    name = fold(company)
    return bool(_TARGET_CIB.search(name) or _TARGET_PM.search(name))


# --- Roles ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Family:
    name: str
    track: str
    strong: re.Pattern              # matches for any employer
    weak: re.Pattern | None = None  # matches only for the employers in ``weak_for``
    weak_for: tuple[str, ...] = ()


_NEVER = re.compile(r"(?!x)x")

FUND_FINANCE = Family("Fund finance, titrisation & asset finance", CIB, _rx(
    r"\bfund financ\w*", r"subscription (?:line|facilit\w*|financ\w*|credit)", r"capital call (?:facilit\w*|financ\w*|line)",
    r"\bnav (?:facilit\w*|financ\w*|lend\w*|loan\w*)", r"\bgp (?:financ\w*|facilit\w*|lend\w*)", r"financements? de fonds",
    r"lignes? de souscription", r"securiti[sz]ation", r"titrisation", r"\babs\b", r"asset[ -]backed",
    r"asset[ -]based (?:financ\w*|lending)", r"asset financ\w*", r"financements? d.actifs", r"structured credit (?:origination|financ\w*|solutions)",
    r"receivables? financ\w*", r"warehouse (?:financ\w*|lending)", r"\bfund solutions\b",
))
REAL_ESTATE_FINANCE = Family("Financement immobilier", CIB, _rx(
    r"real estate (?:finance|financing|lending|structured finance|banking|credit)", r"financements? (?:structures? )?immobili\w+",
    r"financement de l.immobilier", r"(?:commercial|corporate) real estate (?:lending|finance|financing|loans?)",
    r"\bcre (?:lending|finance|financing|loans?)", r"hospitality financ\w*", r"financements? hotel\w*",
    r"(?:syndicat\w*|origination) (?:de |des )?(?:financements? )?immobili\w*",
), weak=_rx(r"real estate debt", r"real estate.{0,25}(?:syndicat\w*|origination)", r"immobilier.{0,25}financ\w*"),
    weak_for=("bank",))
INFRA_FINANCE = Family("Infrastructure, énergie & projets", CIB, _rx(
    r"infra(?:structure)?s? (?:(?:&|and|et) (?:energy|energie) )?financ\w*", r"financements? (?:d.)?infra\w*",
    r"project financ\w*", r"projects? financ\w*", r"financements? (?:de |des )?projets?",
    r"energy (?:&|and|et) infra\w*", r"\beig\b", r"power (?:&|and) (?:utilities|renewables|infra\w*)",
    r"renewables? (?:energy )?financ\w*", r"energy financ\w*", r"natural resources (?:financ\w*|group)",
    r"(?:aviation|aircraft|shipping|rail|maritime) financ\w*", r"financements? (?:aeronautiques?|maritimes?|ferroviaires?)",
    r"\bpfi\b", r"\bppp\b", r"mining financ\w*",
), weak=_rx(r"transport (?:&|and|et) (?:infra\w*|environment|logisti\w*)", r"critical metals", r"energy (?:&|and) natural resources",
            r"energie (?:&|et) ressources", r"\breal assets\b"), weak_for=("bank",))
TRADE_FINANCE = Family("Trade, commodity & export finance", CIB, _rx(
    r"trade (?:&|and) (?:commodit\w*|receivables?|working capital)", r"trade financ\w*", r"global trade",
    r"commodit\w* (?:trade )?financ\w*", r"structured commodit\w*", r"commodit\w* structured financ\w*",
    r"(?:structured )?export (?:&|and )?(?:credit|financ\w*|solutions)", r"\beca\b", r"export credit",
    r"supply chain financ\w*", r"receivables? (?:&|and) supply chain", r"working capital (?:solutions|financ\w*)",
    r"financements? (?:du )?commerce (?:international|exterieur)", r"credits? export", r"financements? export",
))
LEVFIN = Family("LevFin, acquisition & syndication", CIB, _rx(
    r"leveraged (?:finance|financing|capital markets|loans?)", r"\blev ?fin\b", r"acquisition (?:&|and )?(?:strategic )?financ\w*", r"acquisition.{0,25}financ\w*", r"leverag\w* financ\w*",
    r"strategic financ\w*", r"financements? (?:d.)?acquisitions?", r"financements? (?:structures? )?(?:lbo|d.acquisition)",
    r"sponsors? (?:coverage|finance|solutions|group)", r"financial sponsors?", r"(?:loan|credit|debt) syndicat\w*",
    r"syndicat\w* (?:de |des )?(?:prets?|credits?|loans?|financements?)", r"loan (?:capital markets|origination|distribution|sales)",
    r"\blcm\b", r"debt (?:origination|financing|solutions|structuring)", r"private financ\w*", r"private placements?",
    r"placements? prives?", r"high yield", r"event.driven financ\w*", r"\buspp\b", r"unitranche", r"corporate (?:loans?|lending)",
), weak=_rx(r"\blbo\b", r"syndicat\w*", r"syndication", r"mezzanine"), weak_for=("bank",))
STRUCTURED = Family("Financement structuré", CIB, _rx(
    r"structured financ\w*", r"financements? structures?", r"specialis[ez]ed (?:finance|lending)", r"structured (?:lending|debt)",
    r"financ\w* (?:origination|structuring)", r"origination (?:&|and) (?:structuring|execution)",
    r"debt (?:&|and) (?:advisory|financing)", r"\bglobal finance\b",
), weak=_rx(r"\breal assets\b", r"\bfinancements?\b", r"\bfinancing\b", r"ingenierie financiere"), weak_for=("bank", "wm"))
INVESTOR_RELATIONS = Family("IR & levée de fonds", CLIENTS, _rx(
    r"investor relations?", r"relations? investisseurs?", r"fund ?raising", r"levees? de fonds", r"capital (?:raising|formation)",
    r"fund placement", r"placement agent", r"private (?:funds?|capital) (?:group|advisory)", r"\bpfg\b", r"\blp relations",
    r"client (?:&|and) investor relations", r"investor (?:coverage|engagement|solutions)",
))
PRODUCT_DISTRIBUTION = Family("Product specialist & distribution", CLIENTS, _rx(
    r"product specialist", r"investment specialist", r"portfolio specialist", r"specialiste (?:produits?|investissements?)",
    r"client portfolio manag\w*", r"\brfp\b", r"consultant relations",
    r"(?:developpement commercial|business development|\bsales\b|distribution)\W+(?:\w+\W+){0,3}?"
    r"(?:private equity|private markets?|private assets|private debt|private credit|dette privee|infrastructure|"
    r"real assets|actifs (?:prives|reels|non cotes)|alternatives?|alternatifs?)",
    r"(?:private equity|private markets?|private assets|private debt|private credit|dette privee|real assets|"
    r"actifs (?:prives|reels|non cotes)|alternatives?|alternatifs?)\W+(?:\w+\W+){0,3}?"
    r"(?:sales|distribution|business development|developpement commercial)",
), weak=_rx(
    r"product (?:analyst|strategist|management|manager|associate)", r"\bdistribution\b",
    r"(?:institutional|wholesale|intermediary|third.party|retail) (?:sales|distribution|business|clients?|relations?)",
    r"\bsales\b", r"\bventes?\b", r"commercial\w*", r"business development", r"developpement commercial",
    r"client (?:solutions|service|servicing|relationship|account|coverage|relations?)", r"relationship manag\w*",
    r"key account", r"account manag\w*", r"marketing",
), weak_for=("am", "pm", "wm", "am-title"))
REAL_ESTATE_INVEST = Family("Investissement immobilier", INVEST, _rx(
    r"real estate (?:investment|investing|acquisitions?|asset manag\w*|fund manag\w*|portfolio manag\w*|private equity|transactions?)",
    r"investissements? immobili\w*", r"(?:asset|fund|portfolio|property) manag\w* (?:immobili\w*|real estate)",
    r"immobili\w*.{0,30}(?:asset manag\w*|fund manag\w*|portfolio manag\w*|investissements?|acquisitions?)",
    r"gestion (?:de fonds|d.actifs|de portefeuilles?) immobili\w*", r"gerant\w* (?:de fonds |d.actifs )?immobili\w*",
    r"\bscpi\b", r"\bopci\b", r"fonds immobili\w*", r"analyste (?:fonds d.investissement |financier )?immobili\w*",
    r"property investment",
), weak=_rx(r"real estate", r"immobili\w*", r"\breal assets\b", r"actifs reels"), weak_for=("am", "pm", "wm"))
PRIVATE_EQUITY_DEBT = Family("Private equity & dette privée", INVEST, _rx(
    r"private equity", r"capital[- ]investissement", r"capital[- ](?:developpement|transmission)", r"\bbuy[- ]?outs?\b",
    r"growth (?:equity|capital)", r"private debt", r"dette privee", r"direct lending", r"private credit",
    r"infrastructure (?:equity|debt|investment|investing|funds?)", r"(?:dette|equity|fonds) (?:d.)?infrastructures?",
    r"infra(?:structure)? (?:investment|equity|debt)", r"investissements? (?:en )?infra\w*", r"secondar(?:y|ies)\b", r"\bsecondaires?\b",
    r"fund of funds", r"fonds de fonds", r"co-?invest\w*", r"private (?:markets?|assets?|capital|investments?)", r"marches prives",
    r"actifs (?:non cotes|prives|alternatifs)", r"alternative (?:investments?|assets?)", r"investissements? alternatifs?",
    r"venture debt", r"credit (?:investment|investissement|opportunities)", r"principal invest\w*",
), weak=_rx(
    r"\binvestment (?:analyst|associate|team|intern(?:ship)?|professional)\b", r"analyste (?:en )?investissements?",
    r"charge d.investissements?", r"charge d.affaires", r"\blbo\b", r"\bmezzanine\b", r"\bdeal team\b",
    r"transition energetique", r"energy transition", r"impact investing", r"\bcredit analyst\w*", r"analyste credit",
    r"\binvestissements?\b", r"\binvestments?\b",
), weak_for=("pm", "am", "wm"))
MA_COVERAGE = Family("M&A, coverage & marchés de capitaux", OTHER, _rx(
    r"\bm\s?&\s?a\b", r"\bm and a\b", r"mergers? (?:&|and) acquisitions?", r"fusions? (?:&|et) acquisitions?", r"\bfusac\b",
    r"corporate finance", r"finance d.entreprise", r"investment banking", r"banque d.(?:affaires|investissement)", r"\bibd\b",
    r"\becm\b", r"\bdcm\b", r"equity capital markets", r"debt capital markets", r"capital markets? (?:origination|advisory|solutions)",
    r"bond syndicat\w*", r"primary (?:bond|debt|equity|capital) markets?", r"marches? primaires?", r"equity (?:&|and) debt advisory",
    r"debt advisory", r"corporate (?:&|and) investment bank\w*", r"sustainable (?:finance|banking) (?:advisory|origination|analyst|structuring|coverage)",
    r"(?:origination|advisory).{0,25}(?:finance durable|sustainable)",
), weak=_rx(
    r"\bcoverage\b", r"\badvisory\b", r"\borigination\b", r"global banking", r"\bcib\b", r"banque de financement",
    r"relationship manag\w*", r"charge d.affaires", r"\bfig\b", r"financial institutions?", r"industry group",
    r"strategic equity", r"corporate (?:banking|coverage|clients?)", r"sustainable banking",
), weak_for=("bank",))
WEALTH = Family("Gestion de fortune", OTHER, _rx(
    r"private bank(?:er|ing)", r"banque privee", r"banquier prive", r"gestion de fortune", r"private wealth", r"\buhnw\b",
    r"high net worth", r"family office", r"wealth (?:management|planning|manager|advis\w*|solutions)", r"gestion patrimoniale",
    r"ingenieur\w* patrimonia\w*", r"conseill\w* (?:en )?(?:gestion de )?patrimoin\w*", r"gerant\w* (?:conseil|prive)",
    r"gestion (?:conseillee|sous mandat)",
), weak=_rx(r"assistant relationship manager", 
    r"investment advis\w*", r"conseil en investissements?", r"conseill\w* en investissements?", r"banquier conseil",
    r"relationship manag\w*", r"\barm\b", r"advis\w*", r"conseill\w*",
), weak_for=("wm",))

FAMILIES = (FUND_FINANCE, REAL_ESTATE_FINANCE, INFRA_FINANCE, TRADE_FINANCE, LEVFIN, STRUCTURED,
            INVESTOR_RELATIONS, PRODUCT_DISTRIBUTION, REAL_ESTATE_INVEST, PRIVATE_EQUITY_DEBT, MA_COVERAGE, WEALTH)
FAMILY_TRACK = {family.name: family.track for family in FAMILIES}

# Titles that never fit: support functions, control, IT and data, markets desks,
# listed-securities management, retail, insurance, HR, admin, ESG analysis...
_EXCLUDED = _rx(
    r"\b(?:back|middle)[ -]?office", r"\boperations?\b", r"\bops\b", r"\boperationn?el\w*", r"settlement", r"reglement.livraison",
    r"reconciliation", r"rapprochement", r"onboarding", r"\bkyc\b", r"\baml\b", r"anti.?blanchiment", r"\blcb.?ft\b",
    r"securite financiere", r"sanctions?\b", r"\bfraud\w*", r"compliance", r"conformite", r"\baudit\w*", r"inspection",
    r"controle (?:interne|permanent|periodique|des risques|de gestion|financier|des donnees|de donnees)", r"controleu?r\w*",
    r"\bcontrols?\b", r"\bcontroller\w*", r"\blegal\b", r"juri(?:ste|dique)\w*", r"paralegal", r"avocat", r"\btax\b",
    r"fiscal\w*", r"comptab\w*", r"accounting", r"accountant", r"reporting (?:reglementaire|regulatory|prudentiel)",
    r"regulatory", r"reglementaire", r"prudentiel", r"financial planning", r"\bfp ?& ?a\b", r"\balm\b", r"tresorerie",
    r"treasury", r"cash manag\w*", r"\bpayments?\b", r"paiements?", r"monetique",
    r"\brisk\w*", r"\brisques?\b", r"counterparty", r"contrepartie", r"\bxva\b", r"stress tests?",
    r"\bmodel (?:risk|validation|development)", r"valuation (?:risk|control)",
    r"\bit\b", r"informati\w*", r"developpe?u\w*", r"developer", r"software", r"logiciel", r"engineer\w*",
    r"\bingenieu(?:r|rs|rs?e|res?)?\b(?! patrimonia| financi)", r"\bdata\b", r"intelligence artificielle", r"machine learning",
    r"\bml\b", r"python", r"\bjava\b", r"c\+\+", r"business analyst", r"product owner", r"scrum", r"devops", r"cyber\w*",
    r"\bcloud\b", r"digital\w*", r"numerique", r"\bux\b", r"\bui\b", r"design\w*", r"automat\w*", r"\bbi\b",
    r"\bprocess\w*", r"\btechnology (?:change|risk|analyst|intern\w*|graduate|programme|program|solutions|operations|infrastructure)",
    r"\bchange (?:analyst|manager|management|expert)\b", r"\bcounsel\b", r"\bentrepreneurs?\b", r"\btpe\b", r"\bpme\b",
    r"affaires (?:europeennes|publiques|reglementaires|juridiques|sociales|generales|institutionnelles)", r"public affairs",
    r"investissement responsable", r"responsible invest\w*", r"^closed\b", r"\bclosed:",
    r"fullstack", r"full.stack", r"front.end", r"back.end", r"\bsi\b", r"\bmoa\b", r"\bmoe\b", r"systemes? d.information",
    r"\bquant\w*", r"trading", r"\btrader\w*", r"\bderivati\w*", r"\bderives?\b", r"structured products?", r"produits structures",
    r"(?:fixed income|equit(?:y|ies)|\bfx|forex|rates?|commodit(?:y|ies)|credit|flow|cash) (?:sales|structur(?:ing|er|ers)\b)",
    r"equit(?:y|ies) research", r"recherche (?:actions|credit|economique)",
    r"\beconomi(?:st|ste|e|cs|que)\b", r"strategist", r"global markets", r"(?<!private )\bmarkets? (?:risk|analyst|intern|graduate|division|sales)",
    r"marches? (?:de capitaux|financiers)", r"salle des marches", r"\brepo\b", r"securities lending", r"prets? emprunts? de titres",
    r"collateral", r"clearing", r"(?:trade|order|trading) execution", r"brok(?:er|ing)", r"market making", r"\bpricing\b",
    r"custod\w*", r"depositar\w*", r"depositaire", r"services? (?:aux )?titres", r"securities services", r"fund administration",
    r"transfer agen\w*", r"epargne salariale", r"retraite", r"\bretail\b", r"\bparticuliers?\b", r"\bprofessionnels?\b",
    r"\bagences?\b", r"\bbranch\w*", r"guichet", r"conseill\w* (?:clientele|particulier|accueil|commercial|professionnel|bancaire)",
    r"charg\w*(?:\W+e)?\W+de (?:clientele|relations? clients?|banque au quotidien)", r"accueil", r"customer", r"call cent\w*", r"relation client",
    r"\bassurances?\b", r"insurance", r"actuari\w*", r"underwrit\w*", r"sinistres?", r"\bclaims\b",
    r"credits? (?:immobiliers?|conso\w*|particuliers?)", r"prets? immobiliers?", r"mortgage\w*",
    r"\brh\b", r"ressources humaines", r"human resources", r"\bhr\b", r"recrut\w*", r"recruit\w*", r"talent (?:acquisition|management|pool|manager)",
    r"charge de formation", r"formation (?:professionnelle|continue|interne)", r"\btraining\b", r"learning", r"achats?\b",
    r"procurement", r"purchasing", r"facilit(?:y|ies)", r"workplace", r"services generaux", r"office manag\w*",
    r"assistant\w* (?:de direction|administrati\w*|executive|commercial\w*)", r"secretar\w*", r"business manag\w*",
    r"chief of staff", r"\bpmo\b", r"project manag\w*", r"chef\w* de projets?", r"transformation", r"organi[sz]ation",
    r"strategy (?:&|and) governance", r"gouvernance", r"governance", r"communication", r"evenementiel", r"\bevents?\b",
    r"\bpress\b", r"relations? presse", r"\besg\b", r"\bisr\b", r"\brse\b", r"\bcsr\b", r"durabilite", r"\bclimat\w*",
    r"sustainability (?:analyst|officer|data|reporting|expert)", r"expert\w* en finance durable", r"spontan\w*",
    r"talent pool", r"vivier", r"expression of interest", r"\bagency\b", r"loan (?:admin\w*|servicing|operations)",
    r"gestion des credits", r"gestionnaire(?! (?:de |d.)?(?:portefeuilles?|fonds|actifs|patrimoine|fortune))", r"secretariat",
    r"capital risque", r"venture capital", r"\bvc\b", r"internal", r"interne\b", r"spring (?:week|insight|internship)",
    r"insight (?:day|week|programme|program)", r"discovery (?:day|week)", r"open day", r"apprenti\w*", r"alternan\w*",
    r"networking (?:breakfast|lunch|dinner|evening|event|session|night)s?", r"\bbreakfast\b", r"\bwebinars?\b",
    r"\bwomen in\b", r"\binformation (?:day|evening|session)s?\b", r"\binfo sessions?\b",
    r"\bcost (?:office|control\w*|management|analys\w*|reduction)\b",
    r"\binnovation\b",
    r"work.?study", r"\bcdi\b", r"\bsenior\b", r"\bdirector\b", r"\bvice president\b", r"\bvp\b", r"\bhead of\b", r"\bmanaging director\b",
)
# A "support" or marketing role stays in only when it supports sales, distribution or IR.
_SUPPORT = _rx(r"\bsupport\b", r"marketing")
_CLIENT_FACING = _rx(r"\bsales\b", r"distribution", r"investor", r"fund ?raising", r"product specialist", r"client")
# Listed-markets portfolio management or research, even inside an asset manager.
_LISTED_MARKETS = _rx(
    r"\b(?:listed|public|global|emerging markets?|european|us|asian|japanese|quantitative|systematic|long.short) equit(?:y|ies)\b",
    r"\bequit(?:y|ies) (?:analyst|portfolio|fund manag\w*|investment)", r"\bequities\b", r"\bfixed income\b", r"obligataire",
    r"\brates\b", r"multi.?asset", r"gestions? (?:actions|taux|obligataires?|diversifiees?|monetaires?|quantitatives?)",
    r"\bactions (?:europeennes|internationales|cotees|francaises)", r"\bbonds?\b", r"\betf\b", r"\bindex\b", r"money market",
    r"cash equit", r"listed (?:infrastructure|real estate)",
)
# Mentions of an asset-management setting inside a bank's job title.
_AM_TITLE = _rx(
    r"asset management", r"investment management", r"gestion d.actifs", r"\bam\b", r"\bim\b", r"\bfunds?\b", r"\bfonds\b",
    r"private markets?", r"private assets", r"alternatives?", r"alternatifs?", r"real assets", r"wealth", r"patrimoin\w*",
    r"investment solutions", r"\bsicav\b", r"\bopcvm\b", r"\bawm\b", r"\bgsam\b", r"\bmsim\b",
)
# Generic early-career titles a CIB or fund publishes without naming the team.
_GENERIC = _rx(
    r"^(?:stage|internship|intern|off[ -]cycle(?: internship)?|summer (?:analyst|internship)|graduate(?: programme| program)?|"
    r"v\.?i\.?e\.?|stagiaire|analyst|analyste|associate|assistant)(?: .{0,30})?$",
    r"\b(?:off[ -]cycle|internship programme|internship program|analyst programme|analyst program|graduate programme|graduate program)\b",
    r"\b(?:analyste|analyst|associate)\b",
)
# The team a description says the hire joins.
_TEAM = re.compile(
    r"(?:au sein (?:du|de la|de l'|des)|rattache\w* (?:au|a la|a l'|aux)|(?:integrer\w*|rejoind\w*|rejoignez) (?:notre|nos|le|la|l'|les)|"
    r"(?:you will|you'll|will) join|joining|within (?:the|our)|as part of (?:the|our)|part of (?:the|our)|member of (?:the|our)|"
    r"(?:the|our|cette|l') (?:team|equipe|desk|department|departement|division|direction|pole|business line|ligne metier))"
    r"(.{0,120})"
)


@dataclass(frozen=True)
class RoleMatch:
    family: str
    track: str
    strength: str  # "title" when the title names the team, "context" when only the description does


_STRUCTURING = re.compile(r"structur(?:ing|er|ers|ation)\b")
_FINANCING_WORDS = re.compile(r"financ|debt|dette|origination|credit|lbo|infra|immobili|real estate|fund|titrisation|securiti")
_EXCLUDED_TEAM = re.compile(
    r"\brisk|\brisques?\b|conformite|compliance|\baudit|operations?\b|middle|back.?office|controle|\bit\b|informatique|\bdata\b|juridique|legal")


def _excluded(title: str) -> bool:
    if _EXCLUDED.search(title):
        return True
    if _STRUCTURING.search(title) and not _FINANCING_WORDS.search(title):
        return True
    if re.search(r"\b(?:ai|ia)\b", title) and not re.search(r"invest|financ|private|fund|fonds|credit|debt|m&a|coverage", title):
        return True
    if _SUPPORT.search(title) and not _CLIENT_FACING.search(title):
        return True
    return False


def _family_for(text: str, kinds: set[str]) -> Family | None:
    # Explicit team names first; employer-dependent hints only when none is named.
    for family in FAMILIES:
        if family.strong.search(text):
            return family
    if "re" in kinds and _RE_INVEST_WORDS.search(text):
        return REAL_ESTATE_INVEST
    weak_order = ((WEALTH,) + tuple(f for f in FAMILIES if f is not WEALTH)) if "wm" in kinds else FAMILIES
    for family in weak_order:
        if family.weak is not None and kinds & set(family.weak_for) and family.weak.search(text):
            return family
    return None


def _kinds(title: str, company: str) -> set[str]:
    kind = employer_kind(company)
    kinds = {kind}
    if kind == "bank" and _AM_TITLE.search(title):
        kinds.add("am-title")
    if kind in {"other"} and _AM_TITLE.search(title):
        kinds.add("am-title")
    if _RE_EMPLOYER.search(fold(company)):
        kinds.add("re")
    return kinds


def match_role(title: str, context: str = "", company: str = "") -> RoleMatch | None:
    """Return the family when the role fits this search, else None."""
    folded = fold(title)
    if not folded or _excluded(folded):
        return None
    kinds = _kinds(folded, company)
    listed = bool(_LISTED_MARKETS.search(folded)) and not re.search(r"private|real estate|immobili|infra", folded)
    family = _family_for(folded, kinds)
    if family is not None:
        if family.track in {CLIENTS, INVEST} and listed:
            return None
        if family in (WEALTH, MA_COVERAGE) and is_regional_retail(company):
            return None
        if family is WEALTH and "bank" in kinds and _BRANCH_ADVISER.search(folded):
            return None  # a bank's branch-network wealth adviser, not private banking
        return RoleMatch(family.name, family.track, "title")
    if not context or not _GENERIC.search(folded) or re.search(r"credit analys|analyste credit|credit officer", folded):
        return None
    # A generic title: read only the sentence that names the team the hire joins.
    text = fold(context)[:6000]
    for team in _TEAM.finditer(text):
        snippet = team.group(1)
        if _EXCLUDED_TEAM.search(snippet):
            continue
        family = _family_for(snippet, kinds)
        if family is None or (family in (WEALTH, MA_COVERAGE) and is_regional_retail(company)):
            continue
        if family.track in {CLIENTS, INVEST} and _LISTED_MARKETS.search(snippet) and not re.search(
                r"private|real estate|immobili|infra", snippet):
            continue
        return RoleMatch(family.name, family.track, "context")
    return None


def title_candidate(title: str) -> bool:
    """Cheap listing-level test: worth opening the offer's own page?"""
    folded = fold(title)
    if not folded or _excluded(folded):
        return False
    every = {"bank", "am", "pm", "wm", "am-title"}
    return _family_for(folded, every) is not None or bool(_GENERIC.search(folded))


# --- Places ------------------------------------------------------------------------------
EUROPE = {
    "France", "Royaume-Uni", "Allemagne", "Suisse", "Pays-Bas", "Italie", "Espagne", "Portugal", "Luxembourg",
    "Irlande", "Danemark", "Hongrie", "Pologne", "Monaco", "Suède", "Belgique", "Autriche", "Norvège", "Finlande",
    "Tchéquie", "Grèce", "Roumanie", "Slovaquie", "Croatie", "Bulgarie", "Malte", "Chypre", "Estonie", "Lettonie",
    "Lituanie", "Slovénie", "Islande", "Liechtenstein", "Jersey", "Guernesey", "Île de Man", "Gibraltar",
}
_EUROPE_WORDS = _rx(
    r"\baustria\b", r"autriche", r"vienna", r"vienne", r"wien", r"norway", r"norvege", r"\boslo\b", r"finland", r"finlande",
    r"helsinki", r"czech", r"tcheque", r"prague", r"praha", r"greece", r"grece", r"athens", r"athenes", r"romania", r"roumanie",
    r"bucharest", r"bucarest", r"slovakia", r"bratislava", r"croatia", r"zagreb", r"bulgaria", r"sofia", r"\bmalta\b", r"cyprus",
    r"chypre", r"estonia", r"tallinn", r"latvia", r"\briga\b", r"lithuania", r"vilnius", r"slovenia", r"ljubljana", r"iceland",
    r"liechtenstein", r"vaduz", r"jersey", r"st helier", r"guernsey", r"st peter port", r"isle of man", r"douglas.iom",
    r"gibraltar", r"edinburgh", r"manchester", r"birmingham", r"leeds", r"belfast", r"cardiff", r"bristol", r"lugano",
    r"basel", r"bale", r"lausanne", r"bern", r"berne", r"zug", r"rotterdam", r"utrecht", r"brussels", r"bruxelles",
    r"antwerp", r"anvers", r"hamburg", r"hambourg", r"cologne", r"koln", r"stuttgart", r"turin", r"torino", r"porto\b",
    r"barcelona", r"bilbao", r"valencia", r"seville", r"lyon", r"lille", r"bordeaux", r"nantes", r"marseille", r"toulouse",
    r"strasbourg", r"nice\b", r"montpellier", r"rennes",
)
_NON_EUROPE_WORDS = _rx(
    r"\bturkey\b", r"turquie", r"istanbul", r"riyadh", r"saudi", r"arabie", r"abu dhabi", r"bahrain", r"kuwait", r"israel",
    r"tel aviv", r"cairo", r"egypt", r"johannesburg", r"south africa", r"nigeria", r"lagos", r"nairobi", r"kenya", r"tunis",
    r"algiers", r"alger", r"dakar", r"abidjan", r"jakarta", r"indonesia", r"manila", r"philippines", r"kuala lumpur",
    r"malaysia", r"bangkok", r"vietnam", r"hanoi", r"ho chi minh", r"bengaluru", r"bangalore", r"pune", r"gurugram",
    r"gurgaon", r"chennai", r"hyderabad", r"noida", r"delhi", r"buenos aires", r"argentina", r"lima", r"peru", r"bogota",
    r"auckland", r"new zealand", r"melbourne", r"perth", r"vancouver", r"calgary", r"wilmington", r"whippany", r"jersey city",
    r"charlotte", r"new jersey", r"connecticut", r"texas", r"california", r"florida", r"illinois", r"massachusetts", r"\bny\b",
    r"usa\b", r"united states", r"americas", r"\bapac\b", r"asia", r"\bdubai\b", r"\bdoha\b", r"\bseoul\b", r"\btokyo\b",
)
PARIS_WORDS = _rx(
    r"\bparis\b", r"la defense", r"puteaux", r"courbevoie", r"montrouge", r"levallois", r"boulogne", r"issy", r"saint-denis",
    r"saint denis", r"charenton", r"nanterre", r"rueil", r"fontenay-sous-bois", r"neuilly", r"ile-de-france", r"ile de france",
    r"\bidf\b", r"saint-quentin-en-yvelines", r"guyancourt", r"vincennes", r"clichy", r"saint-cloud", r"\b75\d{3}\b", r"\b92\d{3}\b",
)


def zone(place: str) -> str:
    """Paris, France, Londres & UK, Europe, Hors Europe or Non précisé for a displayed place."""
    text = fold(place)
    if not text or text in {"non precise", "not specified"}:
        return "Non précisé"
    parts = [part.strip() for part in str(place).split(" / ") if part.strip()]
    zones: list[str] = []
    for part in parts:
        bits = part.split(" · ")
        country = bits[-1].strip()
        folded_part = fold(part)
        if PARIS_WORDS.search(folded_part):
            zones.append("Paris")
        elif country == "France":
            zones.append("France")
        elif country == "Royaume-Uni" or re.search(r"\blondon\b|\blondres\b|united kingdom|\buk\b|england|scotland", folded_part):
            zones.append("Londres & UK")
        elif country in EUROPE or _EUROPE_WORDS.search(folded_part):
            zones.append("Europe")
        elif _NON_EUROPE_WORDS.search(folded_part) or country in {
                "États-Unis", "Singapour", "Hong Kong", "Chine", "Japon", "Corée du Sud", "Émirats arabes unis", "Australie",
                "Maroc", "Chili", "Brésil", "Mexique", "Thaïlande", "Inde", "Qatar", "Taïwan", "Canada", "Colombie"}:
            zones.append("Hors Europe")
        else:
            zones.append("Non précisé")
    for preferred in ("Paris", "Londres & UK", "France", "Europe", "Non précisé", "Hors Europe"):
        if preferred in zones:
            return preferred
    return "Non précisé"


# --- Languages --------------------------------------------------------------------------
_LANGUAGES = {
    "Allemand": r"german|allemand|deutsch",
    "Italien": r"italian|italien",
    "Néerlandais": r"dutch|neerlandais|nederlands|flemish|flamand",
    "Espagnol": r"spanish|espagnol|castellano",
    "Portugais": r"portuguese|portugais",
    "Polonais": r"polish|polonais",
    "Langue nordique": r"swedish|suedois|norwegian|norvegien|danish|danois|finnish|finnois",
    "Tchèque": r"czech|tcheque",
    "Arabe": r"arabic|arabe",
    "Japonais": r"japanese|japonais",
    "Chinois": r"mandarin|cantonese|chinese|chinois",
    "Coréen": r"korean|coreen",
    "Russe": r"russian|russe",
}
_TITLE_LANGUAGE = {
    "Allemand": _rx(r"\bpraktik\w*", r"werkstudent\w*", r"\bm/w/d\b", r"\bw/m/d\b", r"\bd/m/w\b", r"\bm/w/x\b", r"mitarbeiter\w*",
                    r"\bim bereich\b", r"\babteilung\b", r"traineeprogramm", r"ausbildung", r"duales studium", r"\bberater\w*",
                    r"kundenbetreu\w*", r"finanzierung\w*", r"\bbetreuer\w*", r"\bvertrieb\w*", r"referent\w*", r"sachbearbeit\w*"),
    "Néerlandais": _rx(r"\bstagiair\w*", r"\bafstudeer\w*", r"\bmedewerker\w*", r"\bstage bij\b", r"\bwerkstudent\b"),
    "Italien": _rx(r"\btirocin\w*", r"\bstagista\b", r"\bstage curriculare\b", r"\bneolaureat\w*"),
    "Espagnol": _rx(r"\bpracticas\b", r"\bbecari[oa]s?\b", r"\bprograma de\b"),
    "Portugais": _rx(r"\bestagi\w*", r"\bestagio\b"),
    "Polonais": _rx(r"\bpraktyk\w*", r"\bstazyst\w*", r"\bstaz\b"),
}


def language_barrier(title: str, description: str = "") -> str:
    """Name the language an offer requires beyond French and English, or ''."""
    folded = fold(title)
    for language, pattern in _TITLE_LANGUAGE.items():
        if pattern.search(folded):
            return language
    for language, names in _LANGUAGES.items():
        if re.search(rf"\b(?:{names})(?:[- ]speak\w*| speaker| native| fluent| obligatoire| courant| requis| exige)", folded) or \
                re.search(rf"\b(?:fluent|fluency|native|courant|maitrise)\b.{{0,15}}\b(?:{names})\b", folded):
            return language
    text = fold(description)[:12000]
    if not text:
        return ""
    for language, names in _LANGUAGES.items():
        for match in re.finditer(
                rf"(?:fluent|fluency|native|mother tongue|maitrise|courant|parfaite?|excellent\w*|strong|business level|"
                rf"professional (?:working )?proficiency|bilingue?|bilingual)[^.;\n]{{0,40}}\b(?:{names})\b|"
                rf"\b(?:{names})\b[^.;\n]{{0,25}}(?:is |est )?(?:required|mandatory|essential|indispensable|obligatoire|exige|requis|"
                rf"necessaire|must)", text):
            tail = text[match.end():match.end() + 45]
            head = text[max(0, match.start() - 30):match.start()]
            if re.search(r"\b(?:plus|advantage|asset|atout|apprecie|souhaite|nice to have|bonus|preferred|is a plus|un plus)\b", tail + " " + head):
                continue
            return language
    return ""


def francophone(title: str, description: str = "") -> bool:
    text = fold(title) + " " + fold(description)[:12000]
    return bool(re.search(
        r"french[- ]speak\w*|\bfrancophone\b|(?:fluent|fluency|native)[^.;\n]{0,15}\bfrench\b|"
        r"\bfrench\b[^.;\n]{0,15}(?:is )?(?:required|mandatory|essential|native)|maitrise (?:parfaite )?du francais|"
        r"francais (?:courant|natif|exige|obligatoire)", text))


def cover_letter_required(description: str) -> bool:
    text = fold(description)[:12000]
    return bool(re.search(r"lettre de motivation|cover(?:ing)? letter|motivation letter|letter of motivation", text))


# --- Dates ----------------------------------------------------------------------------------
WINDOW_FIRST, WINDOW_LAST = "2027-04", "2027-09"


def timing(kind: str, start_month: str, title: str = "", description: str = "") -> str:
    """ok, early, unknown, intake (graduate year to check) or out."""
    month = start_month or ""
    if month == "asap":
        return "out"
    if kind == "Summer":
        if month:
            return "ok" if month.startswith("2027") else "out"
        return "ok" if re.search(r"\b2027\b", title) or not re.search(r"\b20\d{2}\b", title) else "out"
    if kind == "Graduate":
        if month:
            return "ok" if month >= "2028-01" else "out"
        years = set(re.findall(r"\b(20\d{2})\b", fold(title) + " " + fold(description)[:3000]))
        if "2028" in years:
            return "ok"
        if years and max(years) <= "2027":
            return "out"
        return "intake"
    if not month:
        return "unknown"
    if WINDOW_FIRST < month <= WINDOW_LAST:
        return "ok"
    if month == WINDOW_FIRST:
        return "early"
    return "out"


# --- Score --------------------------------------------------------------------------------
_ZONE_POINTS = {"Paris": 25, "Londres & UK": 20, "Europe": 16, "France": 13, "Non précisé": 10, "Hors Europe": 12}
_TIMING_POINTS = {"ok": 20, "early": 12, "unknown": 12, "intake": 8, "out": 0}


def score(*, strength: str, place_zone: str, when: str, kind: str, company: str,
          speaks_french: bool = False, visa_uk: bool = False) -> int:
    points = 30 if strength == "title" else 20
    points += _ZONE_POINTS.get(place_zone, 8)
    points += _TIMING_POINTS.get(when, 0)
    points += 15 if is_target(company) else 6 if employer_kind(company) in {"bank", "pm", "wm", "am"} else 0
    points += {"Stage": 5, "VIE": 5, "Graduate": 3, "Summer": 2}.get(kind, 0)
    points += 3 if speaks_french else 0
    points -= 3 if visa_uk else 0
    return max(0, min(100, points))


@dataclass(frozen=True)
class Assessment:
    family: str
    track: str
    zone: str
    timing: str
    flags: tuple[str, ...]
    score: int
    default_view: bool  # shown without "Tout voir", and alerted
    publish: bool       # false: never exported (e.g. non-VIE outside Europe)


def assess(*, title: str, company: str, place: str, kind: str, start_month: str,
           description: str = "", family: str = "") -> Assessment:
    role = match_role(title, description, company)
    name = role.family if role else family
    track = FAMILY_TRACK.get(name, OTHER)
    where = zone(place)
    if where in {"France", "Non précisé"} and PARIS_WORDS.search(fold(title)):
        where = "Paris"
    elif where == "Non précisé" and re.search(r"\blondon\b|\blondres\b", fold(title)):
        where = "Londres & UK"
    when = timing(kind, start_month, title, description)
    language = language_barrier(title, description)
    french = francophone(title, description)
    flags: list[str] = []
    if is_target(company):
        flags.append("cible")
    if french:
        flags.append("francophone")
    if where == "Londres & UK":
        flags.append("visa-uk")
    if language:
        flags.append("langue:" + language)
    if cover_letter_required(description):
        flags.append("lm")
    if when == "unknown":
        flags.append("debut-a-confirmer")
    elif when == "early":
        flags.append("debut-avril")
    elif when == "out":
        flags.append("hors-fenetre")
    elif when == "intake":
        flags.append("intake-a-verifier")
    publish = bool(name) and not (where == "Hors Europe" and kind != "VIE")
    default_view = publish and kind != "Summer" and when in {"ok", "early", "unknown"} and not language
    points = score(strength=role.strength if role else "context", place_zone=where, when=when, kind=kind,
                   company=company, speaks_french=french, visa_uk=where == "Londres & UK")
    return Assessment(name, track, where, when, tuple(flags), points, default_view, publish)
