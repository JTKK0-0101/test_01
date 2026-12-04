"""Time-series templates: stacked multi-variable panels and per-station obs/model comparison."""
import numpy as np
import matplotlib.dates as mdates

from .. import colors
from ..metrics import skill


def _date_axis(ax, t):
    if np.issubdtype(np.asarray(t).dtype, np.datetime64) or hasattr(t[0], "year"):
        loc = mdates.AutoDateLocator(minticks=3, maxticks=9)
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))


def stacked_timeseries(axes, t, panels, highlight=None, xlabel="Time (UTC)", legend_loc="upper right"):
    """Vertically stacked panels sharing the time axis (54% of surveyed papers).

    panels : list (one per axis) of dicts
        {"ylabel": "Hs (m)", "series": [{"y": arr, "label": "Obs.", "obs": True}, {"y": arr2, "label": "SWAN"}],
         "band": (lower, upper) optional uncertainty band for the first model series,
         "direction": arr optional -> plotted as dots on a 0-360° twin axis}
    highlight : (t0, t1) grey span (e.g. storm peak) on every panel
    """
    axes = np.atleast_1d(axes).ravel()
    for ax, pnl in zip(axes, panels):
        ci = 0
        for s in pnl["series"]:
            if s.get("obs"):
                kw = dict(color=colors.OBS, lw=0, marker="o", ms=1.8, label=s.get("label", "Obs."), zorder=4) \
                    if s.get("style", "dots") == "dots" else dict(color=colors.OBS, lw=0.9, label=s.get("label", "Obs."), zorder=4)
            else:
                kw = dict(color=s.get("color", colors.LINES[ci % len(colors.LINES)]), lw=s.get("lw", 1.0),
                          ls=s.get("ls", "-"), label=s.get("label"), zorder=3)
                ci += 1
            ax.plot(t, s["y"], **kw)
        if pnl.get("band") is not None:
            lo, hi = pnl["band"]
            ax.fill_between(t, lo, hi, color=colors.LINES[0], alpha=0.2, lw=0, zorder=2)
        if pnl.get("direction") is not None:
            tw = ax.twinx()
            tw.plot(t, pnl["direction"], ".", ms=1.5, color=colors.OKABE_ITO[2])
            tw.set_ylim(0, 360); tw.set_yticks([0, 90, 180, 270, 360])
            tw.set_ylabel(pnl.get("direction_label", "Dir. (°)"), color=colors.OKABE_ITO[2])
            tw.tick_params(axis="y", colors=colors.OKABE_ITO[2])
        if highlight is not None:
            ax.axvspan(*highlight, color="0.88", zorder=0, lw=0)
        ax.set_ylabel(pnl.get("ylabel", ""))
        if len(pnl["series"]) > 1 and pnl.get("legend", True):
            ax.legend(loc=pnl.get("legend_loc", legend_loc), ncol=min(len(pnl["series"]), 3))
        ax.set_xlim(t[0], t[-1])
        ax.grid(True, axis="y")
    for ax in axes[:-1]:
        ax.tick_params(labelbottom=False)
    axes[-1].set_xlabel(xlabel)
    _date_axis(axes[-1], t)
    return axes


def station_comparison(axes, stations, ylabel="Water level (m)", stats=("RMSE", "R"), unit="m",
                       model_labels=None, xlabel="Time (UTC)"):
    """Grid of per-station obs (black) vs model (colour) time series with skill in the title.

    stations : list of dicts {"name": str, "t": arr, "obs": arr, "models": [arr, ...]}
    """
    axes = np.atleast_1d(axes).ravel()
    for ax, st in zip(axes, stations):
        ax.plot(st["t"], st["obs"], color=colors.OBS, lw=0.9, label="Obs.", zorder=4)
        txt = []
        for i, m in enumerate(st["models"]):
            lab = model_labels[i] if model_labels else f"Model {i + 1}"
            ax.plot(st["t"], m, color=colors.LINES[i], lw=0.9, ls=["-", "--", ":"][i % 3], label=lab, zorder=3)
            sk = skill(st["obs"], m)
            txt.append(f"{lab}: " + ", ".join(f"{k} {sk[k]:.2f}" for k in stats))
        ax.set_title(st["name"], fontsize="small", pad=2)
        ax.text(0.02, 0.04, "\n".join(txt), transform=ax.transAxes, fontsize="xx-small", va="bottom",
                bbox=dict(fc="white", ec="none", alpha=0.75, pad=1))
        ax.set_xlim(st["t"][0], st["t"][-1])
        _date_axis(ax, st["t"])
        ax.grid(True, axis="y")
    for ax in axes[len(stations):]:
        ax.set_visible(False)
    fig = axes[0].figure
    fig.supylabel(ylabel, fontsize="medium"); fig.supxlabel(xlabel, fontsize="medium")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="outside upper center", ncol=len(l), frameon=False)
    return axes
