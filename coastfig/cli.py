"""Command-line interface: make figures straight from CSV files.

    coastfig presets
    coastfig timeseries data.csv --time time --cols "Hs_obs:obs,Hs_swan" --ylabel "Hs (m)" -o fig.pdf
    coastfig scatter data.csv --obs Hs_obs --model Hs_swan --label "H_s" --unit m -o scatter.pdf
    coastfig return-period amax.csv --col water_level --dist gev -o rp.pdf
"""
import argparse, csv
import numpy as np

from . import style
from .presets import PRESETS
from .plots import stacked_timeseries, scatter_1to1, return_period_plot


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit(f"{path}: no data rows")
    return {k: [r[k] for r in rows] for k in rows[0]}


def num(col):
    return np.array([float(v) if v.strip() not in ("", "nan", "NaN", "NA") else np.nan for v in col])


def times(col):
    return np.array([np.datetime64(v.strip().replace(" ", "T")) for v in col])


def need(data, name):
    if name not in data:
        raise SystemExit(f"column {name!r} not found; available: {', '.join(data)}")
    return data[name]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="coastfig", description="Coastal-engineering paper figures from CSV")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("presets", help="list journal presets")

    def common(p):
        p.add_argument("csv"); p.add_argument("-o", "--out", required=True)
        p.add_argument("--journal", default="elsevier", choices=sorted(PRESETS))
        p.add_argument("--width", default="single", help="single | onehalf | double | width in mm")
        p.add_argument("--kind", default="combo", choices=["photo", "combo", "line"], help="resolution class")

    p = sub.add_parser("timeseries", help="time series (obs as black dots, models as lines)")
    common(p)
    p.add_argument("--time", required=True, help="time column (ISO dates)")
    p.add_argument("--cols", required=True, help='comma list; suffix ":obs" marks observations, e.g. "Hs:obs,SWAN"')
    p.add_argument("--ylabel", default="")
    p = sub.add_parser("scatter", help="observed vs modelled with 1:1 line and skill box")
    common(p)
    p.add_argument("--obs", required=True); p.add_argument("--model", required=True)
    p.add_argument("--label", default=""); p.add_argument("--unit", default="m")
    p = sub.add_parser("return-period", help="annual maxima + GEV/Gumbel fit with 95% CI")
    common(p)
    p.add_argument("--col", required=True); p.add_argument("--dist", default="gev", choices=["gev", "gumbel"])
    p.add_argument("--ylabel", default="Annual maximum")

    a = ap.parse_args(argv)
    if a.cmd == "presets":
        for k, v in sorted(PRESETS.items()):
            w = v.widths_mm
            print(f"{k:11s} {w['single']:>4} / {w['double']} mm  {'' if v.verified else '(verify)':9s} {', '.join(v.journals)}")
        return
    style.use(a.journal)
    width = float(a.width) if a.width.replace(".", "").isdigit() else a.width
    d = read_csv(a.csv)
    if a.cmd == "timeseries":
        t = times(need(d, a.time))
        series = []
        for c in a.cols.split(","):
            name, _, tag = c.strip().partition(":")
            series.append({"y": num(need(d, name)), "label": name, "obs": tag == "obs"})
        fig, ax = style.figure(width, aspect=0.4)
        stacked_timeseries([ax], t, [{"ylabel": a.ylabel, "series": series}])
    elif a.cmd == "scatter":
        fig, ax = style.figure(width, aspect=1.0)
        s = scatter_1to1(ax, num(need(d, a.obs)), num(need(d, a.model)), label=a.label, unit=a.unit)
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in s.items()})
    elif a.cmd == "return-period":
        fig, ax = style.figure(width, aspect=0.75)
        fit = return_period_plot(ax, num(need(d, a.col)), dist=a.dist, ylabel=a.ylabel)
        for T in (10, 50, 100):
            print(f"{T:>4}-yr: {np.interp(np.log(T), np.log(fit['T']), fit['level']):.3f}")
    style.savefig(fig, a.out, kind=a.kind)
    print("saved", a.out)


if __name__ == "__main__":
    main()
