"""Diagnostic: do the blocked career sites answer a real browser on a GitHub runner?"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import requests
from internships_project.internships import WORKDAY
from playwright.sync_api import sync_playwright

BLOCKED = ["Ardian", "Barclays", "Brookfield", "Citi", "Deutsche Bank", "ICG", "MUFG", "Rothschild & Co"]
PAGES = {
    "BNP Paribas CIB": "https://careers.cib.bnpparibas/job-contract-type/internship/",
    "BNP Paribas": "https://group.bnpparibas/emploi-carriere/toutes-offres-emploi/stage",
    "CIC": "https://recrutement.creditmutuel.fr/fr/nos_offres.html?offres=true&tc=3",
    "La Francaise": "https://recrutement.creditmutuel.fr/fr/nos_offres.html?socs=39|4962|1499|1497|4963|4965|5007|5008|1496&tc=3",
}
for name in BLOCKED:
    host, tenant, site = WORKDAY[name]
    url = f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
    out = {"site": name}
    try:
        r = requests.post(url, json={"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "Intern"}, timeout=(8, 25))
        out["requests"] = r.status_code
    except Exception as exc:
        out["requests"] = type(exc).__name__
    print(json.dumps(out), flush=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(locale="fr-FR", user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
    page = ctx.new_page()
    for name in BLOCKED:
        host, tenant, site = WORKDAY[name]
        out = {"site": name, "browser": None}
        try:
            resp = page.goto(f"https://{host}/{site}", wait_until="domcontentloaded", timeout=30000)
            out["page"] = resp.status if resp else None
            res = page.evaluate("""async ([t,s]) => {
              const r = await fetch(`/wday/cxs/${t}/${s}/jobs`, {method:'POST', headers:{'content-type':'application/json'},
                body: JSON.stringify({appliedFacets:{},limit:20,offset:0,searchText:'Intern'})});
              let j=null; try{ j=await r.json(); }catch(e){}
              return {status:r.status,total:j&&j.total,rows:j&&j.jobPostings&&j.jobPostings.length};
            }""", [tenant, site])
            out["browser"] = res
        except Exception as exc:
            out["error"] = type(exc).__name__ + ": " + str(exc)[:120]
        print(json.dumps(out), flush=True)
    for name, url in PAGES.items():
        out = {"site": name}
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=30000)
            out["status"] = resp.status if resp else None
            page.wait_for_timeout(3000)
            out["title"] = page.title()[:80]
            out["links"] = page.locator("a").count()
            out["textLen"] = len(page.inner_text("body"))
        except Exception as exc:
            out["error"] = type(exc).__name__ + ": " + str(exc)[:120]
        print(json.dumps(out), flush=True)
    browser.close()
