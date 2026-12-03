"""Shared helpers for the coastal-engineering figure survey."""
import json, time, re, pathlib, requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CACHE = ROOT / ".cache"          # raw downloads (git-ignored)
DATA.mkdir(exist_ok=True); CACHE.mkdir(exist_ok=True)

S = requests.Session()
S.headers["User-Agent"] = "coastal-figure-survey/0.1 (academic research script)"

def get(url, params=None, tries=4, as_json=True, timeout=60):
    for k in range(tries):
        try:
            r = S.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.json() if as_json else r.content
            if r.status_code in (404, 410):
                return None
        except requests.RequestException:
            pass
        time.sleep(2 * (k + 1))
    return None

# Keywords that make a paper "coastal engineering" relevant
COASTAL_TERMS = [
    "coastal", "coast", "beach", "shoreline", "nearshore", "surf zone", "breakwater",
    "seawall", "revetment", "dune", "storm surge", "tsunami", "wave runup", "run-up",
    "overtopping", "sediment transport", "longshore", "estuar", "tidal inlet", "harbor",
    "harbour", "port", "sea level", "coastal flooding", "wave breaking", "littoral",
    "mangrove", "salt marsh", "barrier island", "sandbar", "morphodynamic", "swan model",
    "xbeach", "delft3d", "wave energy", "wave height", "significant wave",
]
COASTAL_RE = re.compile("|".join(re.escape(t) for t in COASTAL_TERMS), re.I)

def is_coastal(text):
    return len(set(m.lower() for m in COASTAL_RE.findall(text or ""))) >= 2
