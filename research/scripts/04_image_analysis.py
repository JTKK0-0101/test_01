"""Step 4: quantitative style analysis of figure images (sample of papers).
Per image: size/aspect, colour usage, colormap family, default line-colour palette
(MATLAB / matplotlib / Excel / pure RGB) as a proxy for the plotting software."""
import io, re, sys, numpy as np, pandas as pd, matplotlib, cmocean
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from common import get, DATA, CACHE

IMG = CACHE / "img"; IMG.mkdir(exist_ok=True)
N_PAPERS = int(sys.argv[1]) if len(sys.argv) > 1 else 200

def lut(name, n=64):
    cm = getattr(cmocean.cm, name[3:]) if name.startswith("cm_") else matplotlib.colormaps[name]
    return cm(np.linspace(0, 1, n))[:, :3]
# MATLAB parula approximated from anchor points (sufficient for nearest-colour matching)
PARULA = np.array([[.2422,.1504,.6603],[.2810,.3228,.9579],[.1786,.5289,.9682],[.0689,.6948,.8394],
                   [.2161,.7843,.5923],[.6720,.7793,.2227],[.9970,.7659,.2199],[.9769,.9839,.0805]])
def interp(a, n=64):
    x = np.linspace(0, 1, len(a)); xi = np.linspace(0, 1, n)
    return np.stack([np.interp(xi, x, a[:, i]) for i in range(3)], 1)
CMAPS = {"jet": lut("jet"), "turbo": lut("turbo"), "rainbow/hsv": lut("rainbow"), "parula(MATLAB)": interp(PARULA),
         "viridis": lut("viridis"), "plasma/inferno/magma": np.vstack([lut("plasma"), lut("magma")]),
         "RdBu/coolwarm(diverging)": np.vstack([lut("RdBu"), lut("coolwarm"), lut("bwr")]),
         "Spectral/RdYlBu": np.vstack([lut("Spectral"), lut("RdYlBu")]),
         "cmocean": np.vstack([lut("cm_thermal"), lut("cm_haline"), lut("cm_deep"), lut("cm_balance"), lut("cm_topo"), lut("cm_speed")]),
         "Blues/sequential-1hue": np.vstack([lut("Blues"), lut("YlGnBu"), lut("YlOrRd"), lut("Reds")]),
         "terrain/earth": np.vstack([lut("terrain"), lut("gist_earth")])}
PALETTES = {
 "MATLAB default": ["#0072BD", "#D95319", "#EDB120", "#7E2F8E", "#77AC30", "#4DBEEE", "#A2142F"],
 "matplotlib tab10": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf"],
 "Excel/Office": ["#4472C4", "#ED7D31", "#FFC000", "#5B9BD5", "#70AD47"],
 "pure RGB (r,g,b,m,c)": ["#FF0000", "#0000FF", "#00FF00", "#FF00FF", "#00FFFF"],
}
hex2 = lambda h: np.array([int(h[i:i+2], 16) for i in (1, 3, 5)]) / 255

def analyse(path):
    im = Image.open(path).convert("RGB"); w, h = im.size
    st = max(1, int(np.sqrt(w * h / 6e5)))             # stride sampling keeps true pixel colours (no blur)
    a = np.asarray(im)[::st, ::st].reshape(-1, 3).astype(float) / 255
    mx, mn = a.max(1), a.min(1); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    white = (mn > 0.93).mean(); colored = (sat > 0.25) & (mx > 0.2); cf = colored.mean()
    out = dict(width_px=w, height_px=h, aspect=w / h, white_frac=white, colored_frac=cf, grayscale=cf < 0.005)
    c = a[colored]
    if cf > 0.05 and len(c) > 200:
        c = c[np.random.default_rng(0).choice(len(c), min(len(c), 20000), replace=False)]
        best, bestscore = None, 0
        for name, L in CMAPS.items():
            d = np.sqrt(((c[:, None, :] - L[None]) ** 2).sum(-1)); idx = d.argmin(1); ok = d.min(1) < 0.06
            span = len(np.unique(idx[ok] % 64 // 8)) / 8          # fraction of the colormap range used
            score = ok.mean() * (span >= 0.75)
            out["cm_" + name] = round(float(score), 3)
            if score > bestscore: best, bestscore = name, score
        out["colormap"] = best if bestscore > 0.35 else "none/other"
    else:
        out["colormap"] = "none/other"
    for pname, cols in PALETTES.items():
        hits = sum((np.abs(a - hex2(hx)).max(1) < 0.035).sum() >= 25 for hx in cols)
        out["pal_" + pname] = hits
    return out

def fetch(url):
    """Use an already-downloaded original if present, otherwise the smaller '-web' rendition."""
    orig = IMG / url.split("/")[-1]
    if orig.exists(): return orig
    web = re.sub(r"(-f\d+)\.(png|jpg)$", r"\1-web.\2", url) if "-web." not in url else url
    fn = IMG / web.split("/")[-1]
    if not fn.exists():
        b = get(web, as_json=False)
        if not b: return None
        fn.write_bytes(b)
    return fn

if __name__ == "__main__":
    f = pd.read_csv(DATA / "figure_classified.csv")
    # Europe PMC blocks automated image downloads -> images come from Copernicus (openly served)
    cop = f[f.source == "Copernicus"][["doi"]].drop_duplicates()
    papers = cop.sample(min(len(cop), N_PAPERS), random_state=1)
    s = f[f.doi.isin(papers.doi) & f.img.notna()].copy()
    print("papers", papers.doi.nunique(), "images", len(s), flush=True)
    def job(r):
        try:
            p = fetch(r.img)
            if not p: return None
            d = analyse(p); p.unlink()          # keep only the metrics, free disk space
            return (r.Index, d)
        except Exception as e:
            print("ERR", r.img, e, flush=True); return None
    with ThreadPoolExecutor(8) as ex:
        res = [x for x in ex.map(job, s.itertuples()) if x]
    m = pd.DataFrame([dict(idx=i, **d) for i, d in res]).set_index("idx")
    out = s.join(m, how="inner")
    out.to_csv(DATA / "figure_image_metrics.csv", index=False)
    print("analysed", len(out)); print(out.colormap.value_counts())
