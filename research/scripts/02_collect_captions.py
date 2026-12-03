"""Step 2: collect figure captions (and image links) from open-access full texts.
Sources: Copernicus journals (NHESS, Ocean Science, ESurf) via OpenAlex DOIs + article XML,
and Europe PMC open-access full-text XML (JATS)."""
import re, html, json, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from common import get, DATA, CACHE, is_coastal, COASTAL_RE

ENG_RE = re.compile(r"wave|surge|sediment|morpho|erosion|hydrodynamic|flood|numerical|tide|tidal|"
                    r"current|runup|run-up|overtopping|breakwater|shoreline|bathymetr|inundation", re.I)
def relevant(text):
    return is_coastal(text) and len(set(m.lower() for m in ENG_RE.findall(text))) >= 2

FIG_RE = re.compile(r"<fig\b([^>]*)>(.*?)</fig>", re.S)
def strip(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

def parse_figs(xml, base_img=None):
    figs = []
    for attrs, body in FIG_RE.findall(xml):
        lab = re.search(r"<label>(.*?)</label>", body, re.S)
        cap = re.search(r"<caption>(.*?)</caption>", body, re.S)
        g = re.search(r'xlink:href="([^"]+)"', body)
        figs.append(dict(label=strip(lab.group(1)) if lab else "",
                         caption=strip(cap.group(1)) if cap else "",
                         double_column=('specific-use="star"' in attrs),
                         img=(g.group(1) if g else "")))
    return [f for f in figs if f["caption"]]

# ---------- Copernicus ----------
def openalex_works(source_id, n):
    out, cursor = [], "*"
    while cursor and len(out) < n:
        d = get("https://api.openalex.org/works", {
            "filter": f"primary_location.source.id:{source_id},publication_year:2019-2026,type:article",
            "search": "coastal OR beach OR shoreline OR nearshore OR \"storm surge\" OR tsunami OR estuary OR breakwater",
            "per-page": 100, "cursor": cursor, "select": "doi,title,publication_year,cited_by_count"})
        if not d: break
        out += d["results"]; cursor = d["meta"].get("next_cursor")
    return out[:n]

def copernicus_fetch(w):
    doi = (w["doi"] or "").replace("https://doi.org/", "")
    m = re.match(r"10\.5194/([a-z]+)-(\d+)-(\d+)-(\d{4})$", doi)
    if not m: return None
    j, vol, page, yr = m.groups()
    url = f"https://{j}.copernicus.org/articles/{vol}/{page}/{yr}/{j}-{vol}-{page}-{yr}.xml"
    cf = CACHE / f"{doi.replace('/', '_')}.xml"
    if cf.exists(): xml = cf.read_text()
    else:
        b = get(url, as_json=False)
        if not b: return None
        xml = b.decode("utf8", "ignore"); cf.write_text(xml)
    ab = re.search(r"<abstract>(.*?)</abstract>", xml, re.S)
    if not relevant((w["title"] or "") + " " + (strip(ab.group(1)) if ab else "")): return None
    figs = parse_figs(xml)
    for f in figs: f["img"] = f["img"].replace(".jpg", "-web.jpg") if f["img"].endswith(".jpg") and "-web" not in f["img"] else f["img"]
    return dict(source="Copernicus", journal=j.upper(), doi=doi, title=w["title"], year=w["publication_year"], figs=figs)

# ---------- Europe PMC ----------
EPMC_Q = ('(TITLE:"coastal" OR TITLE:"beach" OR TITLE:"shoreline" OR TITLE:"storm surge" OR TITLE:"breakwater" '
          'OR TITLE:"tsunami" OR TITLE:"nearshore" OR TITLE:"wave" OR TITLE:"overtopping" OR TITLE:"estuary" '
          'OR TITLE:"sediment transport" OR TITLE:"coast" OR TITLE:"seawall" OR TITLE:"sea level") '
          'AND OPEN_ACCESS:y AND IN_EPMC:y AND PUB_YEAR:[2019 TO 2026] AND SRC:MED')
def epmc_list(n):
    out, cursor = [], "*"
    while len(out) < n:
        d = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                {"query": EPMC_Q, "format": "json", "pageSize": 1000, "cursorMark": cursor, "resultType": "core"})
        if not d or not d["resultList"]["result"]: break
        for r in d["resultList"]["result"]:
            if r.get("pmcid") and relevant((r.get("title") or "") + " " + (r.get("abstractText") or "")):
                out.append(r)
        if d.get("nextCursorMark") in (None, cursor): break
        cursor = d["nextCursorMark"]
    return out[:n]

def epmc_fetch(r):
    pmc = r["pmcid"]; cf = CACHE / f"{pmc}.xml"
    if cf.exists(): xml = cf.read_text()
    else:
        b = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML", as_json=False)
        if not b: return None
        xml = b.decode("utf8", "ignore"); cf.write_text(xml)
    figs = parse_figs(xml)
    for f in figs:
        if f["img"] and not f["img"].startswith("http"):
            f["img"] = f"https://europepmc.org/articles/{pmc}/bin/{f['img']}" + ("" if re.search(r"\.(jpe?g|png|gif|tif)$", f["img"]) else ".jpg")
    return dict(source="EuropePMC", journal=r.get("journalInfo", {}).get("journal", {}).get("isoabbreviation") or r.get("journalTitle"),
                doi=r.get("doi"), pmcid=pmc, title=r.get("title"), year=int(r.get("pubYear", 0)), figs=figs)

if __name__ == "__main__":
    jobs = []
    for sid, n in [("S70708404", 400), ("S4210169354", 150)]:
        jobs += [(copernicus_fetch, w) for w in openalex_works(sid, n)]
    os_src = get("https://api.openalex.org/sources", {"search": "Ocean Science", "filter": "issn:1812-0784"})
    if os_src and os_src["results"]:
        jobs += [(copernicus_fetch, w) for w in openalex_works(os_src["results"][0]["id"].split("/")[-1], 200)]
    jobs += [(epmc_fetch, r) for r in epmc_list(450)]
    print("candidate papers:", len(jobs))
    with ThreadPoolExecutor(6) as ex:
        res = [x for x in ex.map(lambda j: j[0](j[1]), jobs) if x and x["figs"]]
    papers = pd.DataFrame([{k: v for k, v in p.items() if k != "figs"} | {"n_figs": len(p["figs"])} for p in res]).drop_duplicates("title")
    figs = pd.DataFrame([{"doi": p["doi"], "source": p["source"], "journal": p["journal"], "year": p["year"], **f}
                         for p in res for f in p["figs"]])
    figs = figs[figs.doi.isin(papers.doi)]
    papers.to_csv(DATA / "fulltext_papers.csv", index=False)
    figs.to_csv(DATA / "figure_captions.csv", index=False)
    print(papers.groupby("source").size(), "\nfigures:", len(figs))
