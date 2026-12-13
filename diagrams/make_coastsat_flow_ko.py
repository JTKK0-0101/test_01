"""CoastSat 흐름도 (한글 라벨, Noto Sans KR / Noto Sans Mono, mono-print + minimal light).

Output: diagrams/coastsat_flow_ko.svg
Fonts: put NotoSansKR.ttf / NotoSansMono.ttf in diagrams/fonts/ (or pass --fonts DIR) to embed
       a glyph subset into the SVG; otherwise the SVG relies on locally installed fonts.
Source reference: kvos/CoastSat (example.py, coastsat/SDS_*.py)
"""
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1280, 1640
INK, MID, SOFT, RULE, TINT = "#111111", "#555555", "#8a8a8a", "#c8c8c8", "#f3f3f3"
SANS = "'Noto Sans KR', 'Noto Sans', sans-serif"
MONO = "'Noto Sans Mono', monospace"

CX, CW = 400, 480          # centre spine
LX, LW = 60, 270           # left lane (external / optional modules)
RX, RW = 950, 270          # right lane (outputs)

out = []


def t(x, y, s, size=13, fill=INK, font=SANS, weight=400, anchor="start", ls=0):
    if font == MONO and any("\uac00" <= c <= "\ud7a3" for c in s):
        font = SANS  # Hangul -> Noto Sans KR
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
t(204, 64, "— 위성영상 기반 해안선 추출 흐름도", 22, MID, SANS, 300)
t(60, 92, "Landsat 5/7/8/9 · Sentinel-2 영상 → 해안 횡단선별 해안선 위치 시계열", 13, SOFT)
line(60, 112, W - 60, 112, INK, 1.0, arrow=False)
for x, lab in [(LX, "외부 자료 · 선택 모듈"), (CX, "처리 단계"), (RX, "출력 파일")]:
    t(x, 140, lab, 12, SOFT, SANS, 600, ls=0.5)

# ---------------------------------------------------------------- spine
gap = 34
stages = []
y = 162
spec = [
    ("00", "입력 설정", "SDS_tools", [
        ("polygon", "관심영역 · .kml / .geojson → smallest_rectangle()"),
        ("dates", "['1984-01-01', '2025-01-01']"),
        ("sat_list", "위성: L5 · L7 · L8 · L9 · S2"),
        ("sitename, filepath", "사이트명 · 저장 경로"),
    ], False),
    ("01", "영상 수집", "SDS_download", [
        ("authenticate_and_initialize()", "GEE 프로젝트 인증"),
        ("check_images_available()", "위성별 영상 수 확인"),
        ("retrieve_images(inputs)", "→ metadata 생성"),
        ("  get_image_info · remove_cloudy_images", ""),
        ("  download_tif · merge_overlapping_images", ""),
    ], False),
    ("02", "영상 전처리", "SDS_preprocess", [
        ("preprocess_single()", "구름 마스크 · 팬샤프닝 · 다운샘플링"),
        ("save_jpg()", "RGB 미리보기 [선택]"),
        ("get_reference_sl()", "기준 해안선 지정 [선택]"),
    ], False),
    ("03", "해안선 추출", "SDS_shoreline", [
        ("extract_shorelines(metadata, settings)", ""),
        ("  calculate_features()", "픽셀별 분광 특성 계산"),
        ("  classify_image_NN()", "모래 · 물 · 쇄파 · 기타 분류"),
        ("  find_wl_contours2()", "서브픽셀 MNDWI · Otsu 임계값"),
        ("  process_shoreline()", "기준선 버퍼 · 최소 길이 · 구름 필터"),
        ("  show_detection() / adjust_detection()", "육안 검토 · 수동 보정"),
    ], True),
    ("04", "품질 관리", "SDS_tools", [
        ("remove_duplicates(output)", "동일 날짜·위성 중복 제거"),
        ("remove_inaccurate_georef(output, 10)", "기하보정 오차 10 m 초과 제거"),
        ("output_to_gdf(output, 'lines')", "→ GIS 레이어 변환"),
    ], False),
    ("05", "횡단선 교차 계산", "SDS_transects", [
        ("draw_transects() | transects_from_geojson()", ""),
        ("compute_intersection_QC()", "해안 직교 · 육지측 원점 → x(t)"),
    ], False),
    ("06", "조석 보정", "SDS_slope", [
        ("compute_tide() / compute_tide_dates()", "촬영 시각 조위 산정"),
        ("x_corr = x + (z_tide − z_ref) / tanβ", "횡단선별 적용"),
    ], True),
    ("07", "시계열 후처리", "SDS_transects", [
        ("reject_outliers()", "이상치 제거 · Otsu 검토"),
        ("seasonal_average() / monthly_average()", "계절 · 월 평균"),
        ("calculate_trend()", "장기 변화율 [m/yr]"),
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
    "옵션: skip_L7_SLC, include_T2",
])
line(LX + LW, (s + e) / 2, CX - 3, (s + e) / 2)

# classifier -> 03
s, e = side(LX, mid(3) - 66, LW, "SDS_classify  [선택]", [
    "label_images()",
    "load_labels()",
    "format_training_data()",
    "evaluate_classifier()",
    "→ 사용자 분류기 NN_4classes_*.pkl",
], dashed=True)
line(LX + LW, (s + e) / 2, CX - 3, (s + e) / 2, MID, 1.0, "4 3")
t(LX + LW + 10, (s + e) / 2 - 8, "분류기", 10, SOFT)

# tide model -> 06
s, e = side(LX, mid(6) - 52, LW, "조위 자료", [
    "FES2022 전지구 조석모델 (pyfes)",
    "또는 실측 조위 .csv",
    "→ get_closest_datapoint()",
])
line(LX + LW, (s + e) / 2 - 10, CX - 3, (s + e) / 2 - 10)

# slope estimation -> 06
s2, e2 = side(LX, mid(7) - 28, LW, "해빈 경사 추정  [선택]", [
    "x(t)–조위 스펙트럼 분석",
    "→ 횡단선별 tanβ",
], dashed=True)
path(f"M {LX + LW} {(s2 + e2) / 2} H {CX - 40} V {stages[6][1] - 18} H {CX - 3}", MID, 1.0, "4 3")
t(CX - 34, (s2 + e2) / 2 - 8, "tanβ", 10, SOFT)

# ---------------------------------------------------------------- outputs
outs = {
    1: ["data/SITE/<sat>/*.tif", "ms · swir · mask · pan 밴드", "SITE_metadata.txt"],
    2: ["jpg_files/preprocessed/*.jpg", "SITE_reference_shoreline.pkl"],
    3: ["SITE_output.pkl", "날짜 · 해안선 · 위성명", "jpg_files/detection/*.jpg"],
    4: ["SITE_output_lines.geojson"],
    5: ["transect_time_series.csv"],
    6: ["transect_time_series_", "  tidally_corrected.csv"],
    7: ["변화율 [m/yr] · 계절/월 평균", "시계열 그림"],
}
for i, lines in outs.items():
    ny = mid(i) - (20 + 18 * len(lines)) / 2 + 6
    cy = output(ny, lines)
    line(CX + CW, mid(i), RX - 4, mid(i), RULE, 1.0)

# ---------------------------------------------------------------- legend / footer
fy = H - 70
line(60, fy - 22, W - 60, fy - 22, RULE, 0.8, arrow=False)
rect(60, fy - 8, 26, 14, INK, 2.0, TINT)
t(94, fy + 4, "핵심 단계", 11, MID)
rect(180, fy - 8, 26, 14, INK, 1.2)
t(214, fy + 4, "처리 단계", 11, MID)
rect(320, fy - 8, 26, 14, MID, 1.0, dash="4 3")
t(354, fy + 4, "선택 모듈", 11, MID)
line(470, fy - 1, 506, fy - 1)
t(514, fy + 4, "자료 흐름", 11, MID)
out.append(f'<line x1="600" y1="{fy - 8}" x2="600" y2="{fy + 6}" stroke="{INK}" stroke-width="2"/>')
t(610, fy + 4, "저장 파일", 11, MID)
t(W - 60, fy + 4, "출처: kvos/CoastSat · example.py", 11, SOFT, MONO, anchor="end")

def font_css():
    """Embed glyph subsets of Noto Sans KR / Noto Sans Mono (woff2, base64) if the TTFs are found."""
    import argparse, base64, io, re
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", default=str(Path(__file__).with_name("fonts")))
    fdir = Path(ap.parse_args().fonts)
    text = "".join(re.findall(r">([^<]*)</text>", "\n".join(out)))
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">") + " ."
    rules = []
    for fam, fn in [("Noto Sans KR", "NotoSansKR.ttf"), ("Noto Sans Mono", "NotoSansMono.ttf")]:
        fp = fdir / fn
        if not fp.exists():
            print(f"[warn] {fp} not found - {fam} not embedded")
            continue
        from fontTools import subset
        from fontTools.ttLib import TTFont
        opts = subset.Options()
        opts.flavor = "woff2"
        font = TTFont(fp)
        sub = subset.Subsetter(opts)
        sub.populate(text=text)
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        rules.append(f"@font-face{{font-family:'{fam}';font-weight:100 900;"
                     f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
    return f"<style>{''.join(rules)}</style>" if rules else ""


svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0,1 L9,5 L0,9" fill="none" stroke="{INK}" stroke-width="1.4"/></marker></defs>
{font_css()}
<rect width="{W}" height="{H}" fill="#ffffff"/>
{chr(10).join(out)}
</svg>'''
Path(__file__).with_name("coastsat_flow_ko.svg").write_text(svg, encoding="utf-8")
print("stages end at", stages[-1][1])
