"""Step 2b: tighten topical relevance (coastal *engineering/physical* science) using
title + abstract from the cached full-text XML; drop biology/chemistry-centred papers."""
import re, html, pandas as pd
from common import DATA, CACHE

STRONG = re.compile(r"wave|surge|sediment|morpho|erosion|hydrodynamic|flood|inundation|tide|tidal|current|runup|"
                    r"run-up|overtopping|breakwater|seawall|revetment|shoreline|bathymetr|beach|dune|tsunami|"
                    r"sea[- ]level|estuar|nearshore|surf zone|longshore|cross-shore|harbou?r|\bports?\b|numerical model|"
                    r"delft3d|xbeach|swan|adcirc|schism|fvcom|telemac|mike 21|funwave|openfoam", re.I)
EXCLUDE = re.compile(r"microb|bacteri|species|fish|salmon|bird|shorebird|foraminif|isotope geochem|toxic|heavy metal|"
                     r"pollutant|contaminat|plankton|phytoplankton|seagrass|macroalga|virus|\bgenes?\b|genom|metabolit|"
                     r"carbon cycl|nutrient|microplastic|pesticide|zooplankton|larva|benthic communit|cancer|patient|clinical|disease|infection|hospital|dissolved oxygen|\bpH\b|heatwave|anxiety|well-being|insect|coleoptera|delphinid|dolphin|whale|turtle|mangrove forest structure", re.I)

def text_for(row):
    key = row.pmcid if isinstance(row.get("pmcid"), str) else str(row.doi).replace("/", "_")
    p = CACHE / f"{key}.xml"
    if not p.exists(): return row.title or ""
    x = p.read_text(errors="ignore")
    ab = re.search(r"<abstract[^>]*>(.*?)</abstract>", x, re.S)
    return (row.title or "") + " " + (html.unescape(re.sub(r"<[^>]+>", " ", ab.group(1))) if ab else "")

p = pd.read_csv(DATA / "fulltext_papers.csv")
txt = p.apply(text_for, axis=1)
n_strong = txt.map(lambda t: len(set(m.lower() for m in STRONG.findall(t))))
excl = p.title.fillna("").str.contains(EXCLUDE) | txt.map(lambda t: len(EXCLUDE.findall(t)) >= 3)
p["relevance_terms"] = n_strong
p["relevant"] = (n_strong >= 2) & ~excl
print(p.groupby("source").relevant.agg(["sum", "count"]))
p.to_csv(DATA / "fulltext_papers.csv", index=False)
f = pd.read_csv(DATA / "figure_captions.csv")
f = f[f.doi.isin(p[p.relevant].doi)]
f.to_csv(DATA / "figure_captions.csv", index=False)
print("relevant papers", p.relevant.sum(), "figures", len(f))
print(p[~p.relevant].title.head(15).to_string())
