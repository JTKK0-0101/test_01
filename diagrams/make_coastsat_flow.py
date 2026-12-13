"""Generate a mono-print / minimal-light flow diagram of the CoastSat workflow.

Output: diagrams/coastsat_flow.svg
Source reference: kvos/CoastSat (example.py, coastsat/SDS_*.py)
"""
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1280, 1640
INK, MID, SOFT, RULE, TINT = "#111111", "#555555", "#8a8a8a", "#c8c8c8", "#f3f3f3"
SANS = "'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace"

CX, CW = 400, 480          # centre spine
LX, LW = 60, 270           # left lane (external / optional modules)
RX, RW = 950, 270          # right lane (outputs)

out = []


def t(x, y, s, size=13, fill=INK, font=SANS, weight=400, anchor="start", ls=0):
    out.append(
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{ls}">{escape(s)}</text>'
    )


def rect(x, y, w, h, stroke=INK, sw=1.2, fill="#ffffff", dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def line(x1, y1, x2, y2, stroke=INK, sw=1.2, dash=None, arrow=True):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-end="url(#arr)"' if arrow else ""
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}{m}/>')


def path(d, stroke=INK, sw=1.2, dash=None, arrow=True):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-end="url(#arr)"' if arrow else ""
    out.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}"{ds}{m}/>')


def stage(y, num, title, module, rows, key=False):
    """rows: list of (func, note). Returns (top, bottom)."""
    h = 54 + 22 * len(rows) + 10
    rect(CX, y, CW, h, sw=2.0 if key else 1.2, fill=TINT if key else "#ffffff")
    t(CX + 18, y + 30, num, 12, MID, MONO, 500, ls=1)
    t(CX + 52, y + 30, title, 16, INK, SANS, 600)
    t(CX + CW - 18, y + 30, module, 11, SOFT, MONO, anchor="end")
    line(CX + 18, y + 44, CX + CW - 18, y + 44, RULE, 0.8, arrow=False)
    for i, (fn, note) in enumerate(rows):
        yy = y + 66 + 22 * i
        if fn.startswith("  "):
            t(CX + 34, yy, "└ " + fn.strip(), 12, MID, MONO)
        else:
            t(CX + 18, yy, fn, 12, INK, MONO)
        if note:
            t(CX + CW - 18, yy, note, 11, MID, SANS, anchor="end")
    return y, y + h


def side(x, y, w, label, lines, dashed=False, mono_first=False):
    h = 38 + 18 * len(lines)
    rect(x, y, w, h, MID if dashed else INK, 1.0, "#ffffff", "4 3" if dashed else None)
    t(x + 14, y + 22, label, 12, INK, SANS, 600)
    for i, s in enumerate(lines):
        t(x + 14, y + 42 + 18 * i, s, 11, MID, MONO if (mono_first or s.endswith(")")) else SANS)
    return y, y + h


def output(y, lines):
    h = 20 + 18 * len(lines)
    out.append(f'<line x1="{RX}" y1="{y}" x2="{RX}" y2="{y + h - 6}" stroke="{INK}" stroke-width="2"/>')
    for i, s in enumerate(lines):
        t(RX + 14, y + 14 + 18 * i, s, 11, INK if i == 0 else MID, MONO)
    return y + h / 2 - 6


# ---------------------------------------------------------------- header
t(60, 64, "CoastSat", 30, INK, SANS, 700)
t(204, 64, "— satellite-derived shoreline workflow", 22, MID, SANS, 300)
t(60, 92, "Landsat 5/7/8/9 · Sentinel-2 → shoreline position time-series along cross-shore transects", 13, SOFT)
line(60, 112, W - 60, 112, INK, 1.0, arrow=False)
for x, lab in [(LX, "EXTERNAL DATA / OPTIONAL MODULES"), (CX, "PROCESSING PIPELINE"), (RX, "OUTPUTS")]:
    t(x, 140, lab, 10.5, SOFT, SANS, 600, ls=1.6)

# ---------------------------------------------------------------- spine
gap = 34
stages = []
y = 162
spec = [
    ("00", "Inputs", "SDS_tools", [
        ("polygon", "ROI · .kml / .geojson → smallest_rectangle()"),
        ("dates", "['1984-01-01', '2025-01-01']"),
        ("sat_list", "L5 · L7 · L8 · L9 · S2"),
        ("sitename, filepath", "output folder"),
    ], False),
    ("01", "Image retrieval", "SDS_download", [
        ("authenticate_and_initialize()", "GEE project"),
        ("check_images_available()", "count per mission"),
        ("retrieve_images(inputs)", "→ metadata"),
        ("  get_image_info · remove_cloudy_images", ""),
        ("  download_tif · merge_overlapping_images", ""),
    ], False),
    ("02", "Pre-processing", "SDS_preprocess", [
        ("preprocess_single()", "cloud mask · pan-sharpen · down-sample"),
        ("save_jpg()", "RGB quick-looks [optional]"),
        ("get_reference_sl()", "reference shoreline [optional]"),
    ], False),
    ("03", "Shoreline extraction", "SDS_shoreline", [
        ("extract_shorelines(metadata, settings)", ""),
        ("  calculate_features()", "spectral features per pixel"),
        ("  classify_image_NN()", "sand · water · white-water · other"),
        ("  find_wl_contours2()", "sub-pixel MNDWI · Otsu threshold"),
        ("  process_shoreline()", "ref. buffer · min. length · cloud"),
        ("  show_detection() / adjust_detection()", "manual QC"),
    ], True),
    ("04", "Quality control", "SDS_tools", [
        ("remove_duplicates(output)", "same date & mission"),
        ("remove_inaccurate_georef(output, 10)", "georef. RMSE > 10 m"),
        ("output_to_gdf(output, 'lines')", "→ GIS layer"),
    ], False),
    ("05", "Transect intersection", "SDS_transects", [
        ("draw_transects() | transects_from_geojson()", ""),
        ("compute_intersection_QC()", "shore-normal, origin landward → x(t)"),
    ], False),
    ("06", "Tidal correction", "SDS_slope", [
        ("compute_tide() / compute_tide_dates()", "z_tide at image time"),
        ("x_corr = x + (z_tide − z_ref) / tanβ", "per transect"),
    ], True),
    ("07", "Post-processing", "SDS_transects", [
        ("reject_outliers()", "despiking · Otsu check"),
        ("seasonal_average() / monthly_average()", ""),
        ("calculate_trend()", "long-term rate [m/yr]"),
    ], False),
]
for num, title, mod, rows, key in spec:
    top, bot = stage(y, num, title, mod, rows, key)
    stages.append((top, bot))
    y = bot + gap
for (_, b), (nt, _) in zip(stages, stages[1:]):
    line(CX + CW / 2, b, CX + CW / 2, nt - 3)

# ---------------------------------------------------------------- left lane
def mid(i):
    return (stages[i][0] + stages[i][1]) / 2

# GEE -> 01
s, e = side(LX, mid(1) - 46, LW, "Google Earth Engine", [
    "Landsat Collection 2 (T1, TOA)",
    "Sentinel-2 L1C (+ s2cloudless)",
    "optional: skip_L7_SLC, include_T2",
])
line(LX + LW, (s + e) / 2, CX - 3, (s + e) / 2)

# classifier -> 03
s, e = side(LX, mid(3) - 66, LW, "SDS_classify  [optional]", [
    "label_images()",
    "load_labels()",
    "format_training_data()",
    "evaluate_classifier()",
    "→ custom NN_4classes_*.pkl",
], dashed=True)
line(LX + LW, (s + e) / 2, CX - 3, (s + e) / 2, MID, 1.0, "4 3")
t(LX + LW + 10, (s + e) / 2 - 8, "classifier", 10, SOFT)

# tide model -> 06
s, e = side(LX, mid(6) - 52, LW, "Tide levels", [
    "FES2022 global model (pyfes)",
    "or measured tides .csv",
    "→ get_closest_datapoint()",
])
line(LX + LW, (s + e) / 2 - 10, CX - 3, (s + e) / 2 - 10)

# slope estimation -> 06
s2, e2 = side(LX, mid(7) - 28, LW, "Beach-slope estimation", [
    "spectral analysis of x(t) vs tide",
    "→ tanβ per transect",
], dashed=True)
path(f"M {LX + LW} {(s2 + e2) / 2} H {CX - 40} V {stages[6][1] - 18} H {CX - 3}", MID, 1.0, "4 3")
t(CX - 34, (s2 + e2) / 2 - 8, "tanβ", 10, SOFT)

# ---------------------------------------------------------------- outputs
outs = {
    1: ["data/SITE/<sat>/*.tif", "ms · swir · mask · pan", "SITE_metadata.txt"],
    2: ["jpg_files/preprocessed/*.jpg", "SITE_reference_shoreline.pkl"],
    3: ["SITE_output.pkl", "dates · shorelines · satname", "jpg_files/detection/*.jpg"],
    4: ["SITE_output_lines.geojson"],
    5: ["transect_time_series.csv"],
    6: ["transect_time_series_", "  tidally_corrected.csv"],
    7: ["trend [m/yr] · seasonal / monthly", "time-series figures"],
}
for i, lines in outs.items():
    ny = mid(i) - (20 + 18 * len(lines)) / 2 + 6
    cy = output(ny, lines)
    line(CX + CW, mid(i), RX - 4, mid(i), RULE, 1.0)

# ---------------------------------------------------------------- legend / footer
fy = H - 70
line(60, fy - 22, W - 60, fy - 22, RULE, 0.8, arrow=False)
rect(60, fy - 8, 26, 14, INK, 2.0, TINT)
t(94, fy + 4, "core step", 11, MID)
rect(180, fy - 8, 26, 14, INK, 1.2)
t(214, fy + 4, "pipeline step", 11, MID)
rect(320, fy - 8, 26, 14, MID, 1.0, dash="4 3")
t(354, fy + 4, "optional module", 11, MID)
line(470, fy - 1, 506, fy - 1)
t(514, fy + 4, "data flow", 11, MID)
out.append(f'<line x1="600" y1="{fy - 8}" x2="600" y2="{fy + 6}" stroke="{INK}" stroke-width="2"/>')
t(610, fy + 4, "files written", 11, MID)
t(W - 60, fy + 4, "after kvos/CoastSat · example.py", 11, SOFT, MONO, anchor="end")

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0,1 L9,5 L0,9" fill="none" stroke="{INK}" stroke-width="1.4"/></marker></defs>
<rect width="{W}" height="{H}" fill="#ffffff"/>
{chr(10).join(out)}
</svg>'''
Path(__file__).with_name("coastsat_flow.svg").write_text(svg, encoding="utf-8")
print("stages end at", stages[-1][1])
