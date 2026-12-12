"""Public inventory generated from the same registry as the collectors, plus the
career sites this radar cannot read automatically (checked by hand: "Veille")."""
import re
from datetime import date

from . import internships as jobs
from . import profile
from .public_safety import public_job_url


GROUPS = {
    'Société Générale Careers': 'Société Générale',
    'Amundi · portail groupe': 'Amundi',
    'BPCE Open Data': 'BPCE / Natixis / BRED',
    'Lazard Student Careers': 'Lazard',
    'J.P. Morgan Careers': 'J.P. Morgan', 'Goldman Sachs Campus Careers': 'Goldman Sachs',
    'Morgan Stanley Campus': 'Morgan Stanley',
    'Schroders Careers': 'Schroders', 'JobTeaser · sitemap': 'JobTeaser',
    'Business France VIE': 'Business France',
}
EXTRA_URLS = {
    'La Banque Postale AM': 'https://www.lbpam.com/fr/carrieres/liste-des-postes',
    'Mirova': 'https://recrutement.natixis.com/en/our-job-offers?tax_brands=mirovaen-en,mirova-usen-en&external=false',
    'Société Générale Careers': 'https://careers.societegenerale.com/',
    'Société Générale': 'https://careers.societegenerale.com/',
    'BNP Paribas VIE': 'https://group.bnpparibas/emploi-carriere/toutes-offres-emploi/vie',
    'Business France VIE': 'https://mon-vie-via.businessfrance.fr/offres',
    'BPCE Open Data': 'https://recrutement.bpce.fr/offres-emploi',
    'JobTeaser · sitemap': 'https://www.jobteaser.com/fr/job-offers',
    'AXA': "https://recrutement.axa.fr/recherche-d%27offres",
    'Pictet': 'https://career5.successfactors.eu/career?company=banquepict',
    'Meridiam': 'https://careers.meridiam.com/',
    'PAI Partners': 'https://paipartners.recruitee.com/',
    'Cinven': 'https://cinven.pinpointhq.com/',
    '17Capital': 'https://17capital.bamboohr.com/careers',
}
# Career sites without a public feed this radar can read: open them by hand.
WATCH = {
    'KKR': 'https://www.kkr.com/careers',
    'Eurazeo': 'https://eurazeo.csod.com/ux/ats/careersite/1/home',
    'Partners Group': 'https://www.partnersgroup.com/en/careers',
    'InfraVia Capital Partners': 'https://www.infraviacapital.com/',
    'Altaroc': 'https://www.altaroc.pe/',
    'Peqan': 'https://www.peqan.com/careers',
    'Campbell Lutyens': 'https://www.campbell-lutyens.com/',
    'Rede Partners': 'https://www.redepartners.com/',
    'Asante Capital': 'https://www.asantecapital.com/careers',
    'Evercore (Private Capital Advisory)': 'https://www.evercore.com/careers',
    'Triago': 'https://www.triago.com/',
    'Jasmin Capital': 'https://www.jasmincapital.com/',
    'Reach Capital': 'https://www.reach-capital.com/join-us',
    'Convero': 'https://www.convero.ch/',
    'Houlihan Lokey': 'https://hl.com/careers',
    'Julius Baer': 'https://www.juliusbaer.com/en/careers/',
    'UBP': 'https://www.ubp.com/en/careers',
    'Mirabaud': 'https://www.mirabaud.com/careers',
    'LGT Capital Partners': 'https://www.lgtcp.com/en/careers',
    'Unigestion': 'https://www.unigestion.com/',
    'Hayfin': 'https://www.hayfin.com/',
    'Arcmont': 'https://www.arcmont.com/',
    'CVC Capital Partners': 'https://www.cvc.com/',
    'BC Partners': 'https://www.bcpartners.com/careers',
    'Abenex': 'https://www.abenex.com/careers',
    'Andera Partners': 'https://www.anderapartners.com/',
    'Siparex': 'https://www.siparex.com/',
    'Keensight Capital': 'https://www.keensightcapital.com/',
    'Omnes Capital': 'https://www.omnescapital.com/',
    'Bpifrance': 'https://talents.bpifrance.fr/',
    'AXA IM Alts': 'https://www.axa-im.com/careers',
    'SWEN Capital Partners': 'https://www.swen-cp.fr/',
    'AEW': 'https://www.aew.com/',
    'Praemia REIM': 'https://www.praemiareim.com/',
    'Swiss Life Asset Managers': 'https://www.swisslife-am.com/',
    'StepStone Group': 'https://www.stepstoneglobal.com/careers',
    'DWS': 'https://careers.dws.com/',
    'Macquarie Asset Management': 'https://www.macquarie.com/careers',
    'Business France · VIE': 'https://mon-vie-via.businessfrance.fr/offres',
    'Welcome to the Jungle': 'https://www.welcometothejungle.com/fr/jobs',
    'eFinancialCareers': 'https://www.efinancialcareers.fr/',
}
CATEGORIES = {
    'bank': 'Banques & CIB', 'am': 'Gestion d’actifs', 'pm': 'Private Markets', 'wm': 'Gestion de fortune',
}
AGGREGATORS = {'JobTeaser', 'Business France', 'Welcome to the Jungle', 'eFinancialCareers', 'Business France · VIE'}
WATCH_CATEGORY = 'À consulter à la main'

# First live addition, not the collection date. Record new sources here.
SOURCE_ADDED_ON: dict[str, str] = {}


def _category(group: str) -> str:
    if group in AGGREGATORS:
        return 'Agrégateurs & VIE'
    return CATEGORIES.get(profile.employer_kind(group), 'Banques & CIB')


def public_source_catalog() -> list[dict]:
    urls = dict(jobs.CAREER_PORTALS)
    urls.update({company: config[0] for company, config in jobs.CAREER_LISTINGS.items()})
    urls.update({company: f'https://{host}/en-US/{site}' for company, (host, tenant, site) in jobs.WORKDAY.items()})
    urls.update({name: f'{host}/hcmUI/CandidateExperience/en/sites/{site}/jobs'
                 for name, (host, site, company) in jobs.ORACLE_CAREER_BOARDS.items()})
    for registry, base in ((jobs.SMARTRECRUITERS, 'https://careers.smartrecruiters.com/'),
                           (jobs.GREENHOUSE, 'https://job-boards.greenhouse.io/'),
                           (jobs.LEVER, 'https://jobs.lever.co/'), (jobs.ASHBY, 'https://jobs.ashbyhq.com/')):
        urls.update({company: base + slug for slug, company in registry.items()})
    urls.update(EXTRA_URLS)
    groups = {}
    for name, _, _ in jobs._opportunity_source_tasks():
        url = public_job_url(urls[name])
        group = 'BNP Paribas' if name.startswith('BNP Paribas') else GROUPS.get(name, name)
        if group not in groups:
            groups[group] = {'name': group, 'category': _category(group), 'url': url, 'feeds': [],
                             'added_on': SOURCE_ADDED_ON.get(group, '')}
        groups[group]['feeds'].append({'name': name, 'url': url})
        if name == group:
            groups[group]['url'] = url
    for name, url in WATCH.items():
        if name in groups:
            continue
        url = public_job_url(url)
        groups[name] = {'name': name, 'category': WATCH_CATEGORY, 'url': url,
                        'feeds': [{'name': name, 'url': url}], 'added_on': '',
                        'target': profile.is_target(name)}
    return sorted(groups.values(), key=lambda source: source['name'].casefold())


def validate_source_catalog(data: dict) -> None:
    if set(data) != {'updated', 'sources', 'request_endpoint'} or not isinstance(data['updated'], str) or not isinstance(data['sources'], list):
        raise ValueError('Invalid public source catalog')
    if data['request_endpoint'] != '':
        raise ValueError('Invalid source request endpoint')
    for source in data['sources']:
        if set(source) - {'added_on', 'target'} != {'name', 'category', 'url', 'feeds', 'logo'}:
            raise ValueError('Unexpected source catalog field')
        if not isinstance(source.get('target', False), bool):
            raise ValueError('Invalid source target flag')
        added = source.get('added_on', '')
        if not isinstance(added, str) or added and (not re.fullmatch(r'\d{4}-\d{2}-\d{2}', added)
                                                   or date.fromisoformat(added).isoformat() != added):
            raise ValueError('Invalid source addition date')
        if any(not isinstance(source[key], str) or len(source[key]) > 500 for key in ('name', 'category', 'url', 'logo')):
            raise ValueError('Invalid source catalog value')
        public_job_url(source['url'])
        if source['logo'] and not re.fullmatch(r'logos/[A-Za-z0-9._-]+\.png', source['logo']):
            raise ValueError('Invalid public source logo')
        if not isinstance(source['feeds'], list) or not source['feeds']:
            raise ValueError('Missing source feeds')
        for feed in source['feeds']:
            if set(feed) != {'name', 'url'} or not isinstance(feed['name'], str) or len(feed['name']) > 150 or not isinstance(feed['url'], str) or len(feed['url']) > 500:
                raise ValueError('Invalid public source feed')
            public_job_url(feed['url'])
