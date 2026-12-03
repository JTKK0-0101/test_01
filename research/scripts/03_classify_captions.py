"""Step 3: rule-based classification of figure captions into a coastal-engineering
figure taxonomy (multi-label), plus extraction of style cues mentioned in captions."""
import re, warnings, pandas as pd
warnings.filterwarnings("ignore", "This pattern")
from common import DATA

TAXONOMY = {  # code : (Korean label, regex)
 "map_study_area":   ("연구지역/위치도", r"location of|overview (map|of the (study|area|region|site))|\bsites?\b (used|of|in)|maps? showing|study (area|site|region|domain)|location (map|of the)|site map|map of|locations? of (the )?(station|gauge|buoy|tide|measurement|sampling)|geographic"),
 "bathymetry":       ("수심/지형도", r"bathymetr|topograph|digital elevation|\bdem\b|elevation map|depth contour"),
 "schematic":        ("모식도/실험 배치도", r"schematic|sketch|set-?up|experimental (layout|arrangement|configuration)|flume|wave tank|basin layout|layout of|definition|illustrat|conceptual|cross-section of the (structure|breakwater|seawall)|model geometry"),
 "flowchart":        ("흐름도/프레임워크", r"diagram of the (model|method|approach)|structural diagram|flow diagram|overview of the (work|approach|method|study)|concept\b|flow ?chart|workflow|framework|methodolog|procedure|architecture|pipeline|structure of the (model|network)"),
 "mesh_grid":        ("계산격자/모델영역", r"\bmesh\b|computational (grid|domain)|model (grid|domain)|nested grid|unstructured grid|grid resolution"),
 "time_series":      ("시계열", r"\bseries\b|recorded at|forecasts?|hindcast|(event|storm|flood) of \d|through time|over time|time[ -]series|temporal (evolution|variation)|time history|hourly|daily|monthly|annual (mean|maximum)|during the (storm|event|typhoon|hurricane)|water level (record|variation)|evolution (of|over)|records? (of|at)"),
 "model_validation": ("모델 검증(관측 vs 계산)", r"comparisons? (between|of)|compared (to|with)|(observ|measur)\w* (and|vs\.?|versus|with) (the )?(simulat|model|predict|comput|calculat)|(simulat|model|predict|comput)\w* (and|vs\.?|versus|with|against) (the )?(observ|measur)|validat|calibrat|comparison (between|of) (measured|observed|simulated|modelled|modeled|predicted)|taylor diagram|skill|goodness"),
 "scatter_1to1":     ("산점도(1:1)", r"scatter|1:1|one-to-one|perfect agreement|identity line"),
 "spatial_field":    ("공간분포(contour/색상장)", r"\bmaps?\b of (the )?(ensemble|maximum|mean|simulated|modelled|modeled|predicted)|inundated area|velocity distribution|(linear )?trends? (in|of|per)|global distribution|spatial (distribution|pattern|variation|map)|contour|distribution of (the )?(significant wave|wave height|surge|water level|velocity|current|inundation|flood|bed shear)|maximum (inundation|flood|surge|water level|wave height)|inundation (map|extent|depth)|flood (map|extent|depth)|snapshot|field of"),
 "vector_field":     ("벡터/유속장", r"vector|velocity field|current field|flow field|arrows?|quiver|streamline|circulation pattern|residual current"),
 "profile":          ("단면/횡단면", r"profile|cross[- ]shore|cross[- ]section|transect|along[- ]?shore distribution|alongshore variation"),
 "morph_change":     ("지형변화(침식/퇴적)", r"erosion|accretion|deposition|bed[- ]level change|morpholog\w* (change|evolution)|volume (change|loss)|elevation (change|difference)|dem of difference|scour"),
 "shoreline":        ("해안선 변화", r"shoreline|coastline (change|position|evolution)|beach width"),
 "spectrum":         ("스펙트럼/주파수", r"spectr|frequency domain|wavelet|power density|fourier|harmonic"),
 "directional_rose": ("파향/풍향 장미도", r"\brose\b|directional (distribution|spread)|polar"),
 "statistics":       ("통계분포/극치", r"histogram|probability|cumulative|distribution function|\bpdf\b|\bcdf\b|return (period|level|value)|exceedance|box ?plot|violin|extreme value|quantile|percentile|joint distribution|copula"),
 "parametric":       ("변수 관계(x-y)/민감도", r"effects? of|influence of|sensitivity|for different|impact of (the )?(\w+ )?(height|angle|period|slope|width|length|depth|ratio)|variations? of .{0,40} with|as a function of|relationship between|relation between|versus|\bvs\.?\b|dependence (of|on)|against|correlation between|regression|fitted|empirical formula|dimensionless"),
 "photo":            ("사진/현장·실험 영상", r"photo|picture|image(s)? (of|from|taken)|aerial|satellite (image|imagery|view)|uav|drone|camera|video|snapshots? (from|of) the (experiment|video)|field (view|survey) photo|google earth"),
 "hovmoller_stack":  ("시공간도(Hovmöller/timestack)", r"hovm|timestack|time[- ]stack|space[- ]time|time[- ]space|x[- ]t diagram"),
 "heatmap_matrix":   ("히트맵/행렬", r"heat ?map|matrix|confusion"),
 "bar_chart":        ("막대/성능비교", r"\brmse|\bmae\b|\bnse\b|performance|\bbar\b|bar (chart|plot|graph)|bars|feature importance|ranking|performance (of|comparison)|error metrics"),
 "risk_map":         ("위험/취약성 지도", r"vulnerab|risk|hazard (map|index)|exposure|damage|susceptib|resilien"),
 "projection":       ("미래전망/시나리오", r"projection|scenario|rcp ?\d|ssp\d|sea[- ]level rise|future|climate change"),
 "three_d":          ("3D 시각화", r"\b3[- ]?d\b|three[- ]dimensional|perspective view|isometric"),
 "wave_kinematics":  ("파형/수면변위·압력", r"free surface|surface elevation|wave (profile|form|train)|pressure (distribution|time)|wave force|overtopping (discharge|rate|volume)|run-?up"),
}
TAX_RE = {k: re.compile(v[1], re.I) for k, v in TAXONOMY.items()}
PRIORITY = ["photo","flowchart","schematic","mesh_grid","hovmoller_stack","model_validation","scatter_1to1","spectrum",
            "directional_rose","statistics","shoreline","morph_change","profile","vector_field","risk_map","spatial_field",
            "bathymetry","map_study_area","time_series","wave_kinematics","heatmap_matrix","bar_chart","three_d","projection","parametric"]

STYLE_CUES = {
 "dashed_line": r"dash", "dotted_line": r"dotted", "solid_line": r"solid", "shading_uncertainty": r"shad|envelope|confidence (interval|band)|standard deviation|spread|uncertainty|error bar",
 "colorbar_mention": r"colou?r ?bar|colou?r scale|colou?r(ed|s)? (indicate|represent|denote|show)", "inset": r"\binset\b",
 "one_to_one_line": r"1:1|one-to-one|identity line|perfect agreement", "legend_in_caption": r"(red|blue|black|green|grey|gray|orange|magenta|cyan|purple) (line|dot|circle|square|triangle|cross|marker|curve|star|symbol|dash)",
 "markers": r"circle|dot|triangle|square|marker|cross|star|diamond", "arrows": r"arrow", "stations": r"station|gauge|buoy|adcp|adv|tide gauge",
}
STYLE_RE = {k: re.compile(v, re.I) for k, v in STYLE_CUES.items()}
COLORS = ["black","red","blue","green","grey|gray","orange","magenta","cyan","purple","yellow","brown","pink"]

def n_panels(c):
    """Highest panel letter referenced in the caption, e.g. (a)...(f) -> 6."""
    letters = set(re.findall(r"\(\s*([a-l])\s*[),;:–-]", c))                 # (a)  ( a )  (a,  (a–
    letters |= set(re.findall(r"[,;]\s*([a-l])\s*\)", c))                    # (a, b)  -> b
    letters |= set(re.findall(r"(?:^|\.\s)([a-l])[,.]?\s+[A-Z]", c))         # Nature style "a Depth-averaged"
    for a, b in re.findall(r"\(\s*([a-l])\s*[–-]\s*([a-l])\s*\)", c):
        letters |= {chr(i) for i in range(ord(a), ord(b) + 1)}
    return max([ord(x) - 96 for x in letters], default=1)

if __name__ == "__main__":
    f = pd.read_csv(DATA / "figure_captions.csv")
    cap = f.caption.fillna("")
    for k, r in TAX_RE.items(): f["t_" + k] = cap.str.contains(r)
    def primary(row):
        for k in PRIORITY:
            if row["t_" + k]: return k
        return "other"
    f["primary_type"] = f.apply(primary, axis=1)
    for k, r in STYLE_RE.items(): f["s_" + k] = cap.str.contains(r)
    for c in COLORS: f["c_" + c.split("|")[0]] = cap.str.contains(r"\b(" + c + r")\b", case=False)
    f["n_panels"] = cap.map(n_panels)
    f["caption_words"] = cap.str.split().str.len()
    f.to_csv(DATA / "figure_classified.csv", index=False)
    print(f.primary_type.value_counts())
