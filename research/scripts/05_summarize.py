"""Step 5: aggregate statistics and draw summary charts for the report."""
import json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import DATA, ROOT
import importlib.util
spec = importlib.util.spec_from_file_location("c3", ROOT / "scripts" / "03_classify_captions.py"); c3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(c3)
FIG = ROOT / "report" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "savefig.dpi": 200})
BLUE, GREY = "#2a6f97", "#9aa5b1"
out = {}

meta = pd.read_csv(DATA / "papers_metadata.csv")
fp = pd.read_csv(DATA / "fulltext_papers.csv"); fp = fp[fp.relevant]
f = pd.read_csv(DATA / "figure_classified.csv")
out["n_meta_papers"] = len(meta); out["n_fulltext_papers"] = len(fp); out["n_figures"] = len(f)
out["unique_papers_total"] = len(set(meta.doi.dropna().str.lower()) | set(fp.doi.dropna().str.lower()))
out["meta_by_journal"] = meta.journal.value_counts().to_dict()
out["meta_by_year"] = meta.year.value_counts().sort_index().to_dict()
out["meta_topics_top15"] = meta.topic.value_counts().head(15).to_dict()
out["fulltext_by_journal_top20"] = fp.journal.value_counts().head(20).to_dict()
out["fulltext_by_year"] = fp.year.value_counts().sort_index().to_dict(); out["figs_per_paper"] = fp.n_figs.describe().round(2).to_dict()

# --- figure type frequency (share of papers containing type, and share of figures) ---
tcols = [c for c in f.columns if c.startswith("t_")]
per_paper = f.groupby("doi")[tcols].any().mean().sort_values(ascending=False)
per_fig = f[tcols].mean()
prim = f.primary_type.value_counts(normalize=True)
types = pd.DataFrame({"label_ko": [c3.TAXONOMY[c[2:]][0] for c in per_paper.index],
                      "pct_papers": (per_paper * 100).round(1).values,
                      "pct_figures_multilabel": (per_fig[per_paper.index] * 100).round(1).values,
                      "pct_figures_primary": [round(prim.get(c[2:], 0) * 100, 1) for c in per_paper.index]},
                     index=[c[2:] for c in per_paper.index])
types.to_csv(DATA / "summary_figure_types.csv"); out["figure_types"] = types.to_dict("index")

fig, ax = plt.subplots(figsize=(7.48, 4.2))
t = types.iloc[::-1]
ax.barh(range(len(t)), t.pct_papers, color=BLUE, height=0.7)
ax.set_yticks(range(len(t)), [f"{k}" for k in t.index], fontsize=7)
for i, v in enumerate(t.pct_papers): ax.text(v + 0.8, i, f"{v:.0f}%", va="center", fontsize=6.5)
ax.set_xlabel("Papers containing at least one figure of this type (%)")
ax.set_title(f"Figure types in coastal-engineering papers (n = {f.doi.nunique()} papers, {len(f)} figures)", fontsize=8.5, loc="left")
fig.tight_layout(); fig.savefig(FIG / "fig1_figure_types.png"); plt.close(fig)

# --- panels & layout ---
out["n_panels"] = f.n_panels.describe().round(2).to_dict()
out["multi_panel_pct"] = round((f.n_panels > 1).mean() * 100, 1)
out["panel_dist"] = (f.n_panels.clip(upper=9).value_counts(normalize=True).sort_index() * 100).round(1).to_dict()
cop = f[f.source == "Copernicus"]
out["copernicus_double_column_pct"] = round(cop.double_column.mean() * 100, 1)
out["caption_words"] = f.caption_words.describe().round(1).to_dict()
scols = [c for c in f.columns if c.startswith("s_")]; ccols = [c for c in f.columns if c.startswith("c_")]
out["style_cues_pct_figs"] = (f[scols].mean() * 100).round(1).sort_values(ascending=False).to_dict()
out["colour_words_pct_figs"] = (f[ccols].mean() * 100).round(1).sort_values(ascending=False).to_dict()

fig, axs = plt.subplots(1, 2, figsize=(7.48, 2.4))
pdist = pd.Series(out["panel_dist"])
axs[0].bar(pdist.index.astype(int), pdist.values, color=BLUE, width=0.7)
axs[0].set_xlabel("Number of panels per figure (9 = 9 or more)"); axs[0].set_ylabel("Figures (%)")
axs[0].text(0.02, 0.98, "(a)", transform=axs[0].transAxes, va="top", fontweight="bold")
cw = pd.Series(out["colour_words_pct_figs"]).head(8)
axs[1].bar([c[2:] for c in cw.index], cw.values, color=GREY, width=0.7)
axs[1].set_ylabel("Captions mentioning colour (%)"); axs[1].tick_params(axis="x", rotation=40)
axs[1].text(0.02, 0.98, "(b)", transform=axs[1].transAxes, va="top", fontweight="bold")
fig.tight_layout(); fig.savefig(FIG / "fig2_panels_colours.png"); plt.close(fig)

# --- image metrics ---
try:
    im = pd.read_csv(DATA / "figure_image_metrics.csv")
    out["n_images_analysed"] = len(im); out["n_image_papers"] = im.doi.nunique()
    out["n_colormap_images"] = int((im.colormap != "none/other").sum()) if "colormap" in im else 0
    out["grayscale_pct"] = round(im.grayscale.mean() * 100, 1)
    out["aspect"] = im.aspect.describe().round(2).to_dict()
    out["aspect_by_double_col"] = im.groupby("double_column").aspect.median().round(2).to_dict()
    # Visual spot-check showed the "cmocean" bucket to be unreliable (matched flowcharts/photos/jet maps),
    # so colormaps are re-assigned from the stored per-colormap scores without it.
    sc = [c for c in im.columns if c.startswith("cm_") and c != "cm_cmocean"]
    best = im[sc].fillna(0).idxmax(axis=1).str[3:]
    im["colormap"] = best.where(im[sc].fillna(0).max(axis=1) > 0.35, "none/other")
    im.to_csv(DATA / "figure_image_metrics.csv", index=False)
    cmf = im[im.colormap != "none/other"]
    out["colormap_share_of_images_pct"] = round(len(cmf) / len(im) * 100, 1)
    out["colormap_dist_pct"] = (cmf.colormap.value_counts(normalize=True) * 100).round(1).to_dict()
    out["colormap_by_type"] = cmf.groupby("primary_type").colormap.agg(lambda s: s.value_counts().index[0]).to_dict()
    pcols = [c for c in im.columns if c.startswith("pal_")]
    line = im[(im.colored_frac < 0.15) & (~im.grayscale)].copy()
    def soft(r):
        v = r[pcols].astype(float); top = v.max()
        if top < 2 or (v == top).sum() > 1: return "undetermined"
        return v.idxmax()[4:]
    line["software_palette"] = line.apply(soft, axis=1)
    out["line_plot_palette_pct"] = (line.software_palette.value_counts(normalize=True) * 100).round(1).to_dict()
    out["n_line_plot_images"] = len(line)
    fig, axs = plt.subplots(1, 2, figsize=(7.48, 2.6))
    cd = pd.Series(out["colormap_dist_pct"]).sort_values()
    axs[0].barh(cd.index, cd.values, color=BLUE, height=0.7); axs[0].set_xlabel("Share of colormap figures (%)")
    axs[0].text(-0.02, 1.04, "(a)", transform=axs[0].transAxes, fontweight="bold")
    pd_ = pd.Series(out["line_plot_palette_pct"]).sort_values()
    axs[1].barh(pd_.index, pd_.values, color=GREY, height=0.7); axs[1].set_xlabel("Share of line/scatter figures (%)")
    axs[1].text(-0.02, 1.04, "(b)", transform=axs[1].transAxes, fontweight="bold")
    fig.tight_layout(); fig.savefig(FIG / "fig3_colormaps_palettes.png"); plt.close(fig)
except FileNotFoundError:
    pass

(DATA / "summary_stats.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str))
print(json.dumps(out, indent=1, ensure_ascii=False, default=str)[:6000])
