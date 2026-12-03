"""Step 1: collect bibliographic metadata of coastal-engineering papers (2019-2026)
from OpenAlex for core SCI/SCIE journals."""
import pandas as pd
from common import get, DATA, is_coastal, COASTAL_RE
CORE = {"S71934726", "S4210214080", "S4210228272", "S130567056"}  # coastal-only journals

JOURNALS = {  # OpenAlex source id : (short name, per-journal target)
    "S71934726":  ("Coastal Engineering", 90),
    "S4210214080": ("Coastal Engineering Journal", 60),
    "S4210228272": ("J. Waterway Port Coastal Ocean Eng. (ASCE)", 60),
    "S76910236":  ("Ocean Engineering", 60),
    "S4210200322": ("JGR: Oceans", 50),
    "S43867544":  ("Estuarine, Coastal and Shelf Science", 50),
    "S5042006":   ("Marine Geology", 40),
    "S2736865057": ("J. Marine Science and Engineering (MDPI)", 60),
    "S19503097":  ("Applied Ocean Research", 40),
    "S70708404":  ("Natural Hazards and Earth System Sciences", 40),
    "S2596539584": ("Frontiers in Marine Science", 30),
    "S130567056": ("Journal of Coastal Research", 40),
    "S33756829":  ("Ocean Modelling", 30),
    "S181119423": ("Continental Shelf Research", 30),
    "S203530175": ("Geomorphology", 20),
}
SEARCH = ("coastal OR beach OR shoreline OR nearshore OR breakwater OR \"storm surge\" OR "
          "tsunami OR \"wave runup\" OR overtopping OR \"sediment transport\" OR estuary")

def abstract(inv):
    if not inv: return ""
    pos = {p: w for w, ps in inv.items() for p in ps}
    return " ".join(pos[i] for i in sorted(pos))

rows = []
for sid, (name, target) in JOURNALS.items():
    got, cursor = 0, "*"
    while got < target and cursor:
        d = get("https://api.openalex.org/works", {
            "filter": f"primary_location.source.id:{sid},publication_year:2019-2026,type:article",
            "search": SEARCH, "per-page": 100, "cursor": cursor,
            "sort": "cited_by_count:desc",
            "select": "id,doi,title,publication_year,cited_by_count,open_access,abstract_inverted_index,primary_topic"})
        if not d: break
        for w in d["results"]:
            ab = abstract(w.get("abstract_inverted_index"))
            text = (w.get("title") or "") + " " + ab
            if sid not in CORE and not (is_coastal(text) or (not ab and COASTAL_RE.search(text))):
                continue
            rows.append(dict(journal=name, source_id=sid, doi=(w.get("doi") or "").replace("https://doi.org/", ""),
                             title=w.get("title"), year=w["publication_year"], cited_by=w["cited_by_count"],
                             is_oa=w["open_access"]["is_oa"], oa_url=w["open_access"].get("oa_url"),
                             topic=(w.get("primary_topic") or {}).get("display_name"), abstract=ab))
            got += 1
            if got >= target: break
        cursor = d["meta"].get("next_cursor")
    print(f"{name:45s} {got}")

df = pd.DataFrame(rows).drop_duplicates("doi")
df.to_csv(DATA / "papers_metadata.csv", index=False)
print("total", len(df))
