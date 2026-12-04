"""Generate the eight MVP figure templates with synthetic data for a chosen journal preset.

    python examples/gallery.py --journal elsevier --out examples/output
"""
import argparse, pathlib
import numpy as np
import matplotlib.pyplot as plt
import coastfig as cf
from coastfig import sample_data as sd


def main(journal="elsevier", out="examples/output", fmt="png"):
    out = pathlib.Path(out) / journal
    out.mkdir(parents=True, exist_ok=True)
    cf.use(journal)
    b, s = sd.bay(), sd.storm()
    files = []

    # T1 study-area map with bathymetry, stations, inset, scale bar, north arrow
    fig, ax = cf.figure("single", aspect=0.95)
    cf.study_area_map(ax, b["lon"], b["lat"], depth=b["depth"], land_mask=b["land"], stations=b["stations"],
                      inset_extent=b["region_extent"], inset_coastlines=b["region"], scale_km=10, inset_loc="upper right",
                      depth_levels=np.arange(0, 45, 5), contour_levels=[10, 20, 30])
    files.append(cf.savefig(fig, out / f"T1_study_area.{fmt}"))

    # T2 stacked time series (wind, Hs with model band, Tp, water level)
    fig, axs = cf.figure("double", nrows=4, aspect=0.16, sharex=True)
    cf.stacked_timeseries(axs, s["t"], [
        {"ylabel": "$U_{10}$ (m s$^{-1}$)", "series": [{"y": s["wind"], "label": "Obs.", "obs": True}],
         "direction": s["wdir"], "direction_label": "Dir. (°)"},
        {"ylabel": "$H_s$ (m)", "series": [{"y": s["hs"], "label": "Obs.", "obs": True},
                                            {"y": s["hs_model1"], "label": "SWAN"},
                                            {"y": s["hs_model2"], "label": "WW3", "ls": "--"}], "band": s["hs_band"]},
        {"ylabel": "$T_p$ (s)", "series": [{"y": s["tp"], "label": "Obs.", "obs": True}]},
        {"ylabel": "$\\eta$ (m)", "series": [{"y": s["wl"], "label": "Obs.", "obs": True, "style": "line"},
                                              {"y": s["tide"], "label": "Tide", "ls": ":"},
                                              {"y": s["surge"], "label": "Surge"}]},
    ], highlight=(s["t"][44], s["t"][58]))
    cf.panel_labels(axs)
    files.append(cf.savefig(fig, out / f"T2_time_series.{fmt}"))

    # T3a station comparison grid, T3b scatter 1:1 + Taylor
    fig, axs = cf.figure("double", nrows=2, ncols=2, aspect=0.55, sharex=True, sharey=True)
    cf.station_comparison(axs, sd.stations_wl(), model_labels=["ADCIRC", "Delft3D"])
    cf.panel_labels(axs)
    files.append(cf.savefig(fig, out / f"T3a_station_comparison.{fmt}"))

    obs, mod = sd.scatter_pairs()
    fig = cf.figure("double", aspect=0.45)[0]
    fig.clf()
    ax1 = fig.add_subplot(1, 2, 1)
    cf.scatter_1to1(ax1, obs, mod, label="$H_s$", unit="m", fit=True)
    runs = {"SWAN": (mod.std(), np.corrcoef(obs, mod)[0, 1]), "WW3": (obs.std() * 1.15, 0.86),
            "MIKE 21 SW": (obs.std() * 0.8, 0.9)}
    ax2 = cf.taylor_diagram(fig, 122, obs.std(), runs, normalize=True)
    cf.panel_labels([ax1, ax2], loc="upper left")
    files.append(cf.savefig(fig, out / f"T3b_scatter_taylor.{fmt}"))

    # T4 contour fields: Hs and difference (diverging)
    fig, axs = cf.figure("double", ncols=2, aspect=0.42)
    cf.contour_field(axs[0], b["lon"], b["lat"], b["hs"], land_mask=b["land"], cbar_label="$H_s$ (m)", contour_lines=True)
    diff = b["hs"] - np.nanmean(b["hs"]) * np.tanh(b["depth"] / 15)
    cf.contour_field(axs[1], b["lon"], b["lat"], diff, kind="diverging", land_mask=b["land"], cbar_label="Δ$H_s$ (m)")
    cf.panel_labels(axs)
    files.append(cf.savefig(fig, out / f"T4_contour_field.{fmt}"))

    # T5 vector field
    fig, ax = cf.figure("single", aspect=0.9)
    cf.vector_field(ax, b["LON"], b["LAT"], b["u"], b["v"], land_mask=b["land"], ref=0.5)
    files.append(cf.savefig(fig, out / f"T5_vector_field.{fmt}"))

    # T6 beach profile + Δz
    x, z0, zm, models = sd.profile()
    fig, axs = cf.figure("single", nrows=2, aspect=0.45, sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    cf.beach_profile(axs[0], x, initial=z0, measured=zm, models=models, dz_ax=axs[1])
    cf.panel_labels(axs)
    files.append(cf.savefig(fig, out / f"T6_beach_profile.{fmt}"))

    # T7 return period
    fig, ax = cf.figure("single", aspect=0.75)
    cf.return_period_plot(ax, sd.annual_maxima(), dist="gev", ylabel="Annual max. water level (m)")
    files.append(cf.savefig(fig, out / f"T7_return_period.{fmt}"))

    # T8 parametric x-y (overtopping)
    fig, ax = cf.figure("single", aspect=0.75)
    cf.parametric_xy(ax, sd.overtopping(), formula=lambda r: 0.09 * np.exp(-(1.5 * r) ** 1.3),
                     formula_label="EurOtop (2018), smooth", xlabel="$R_c/H_{m0}$ (–)",
                     ylabel="$q/\\sqrt{g H_{m0}^3}$ (–)", logy=True)
    files.append(cf.savefig(fig, out / f"T8_parametric.{fmt}"))
    plt.close("all")
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--journal", default="elsevier")
    ap.add_argument("--out", default="examples/output")
    ap.add_argument("--fmt", default="png")
    a = ap.parse_args()
    for f in main(a.journal, a.out, a.fmt):
        print(f)
