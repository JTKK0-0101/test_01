"""Return-period plot (extreme value analysis) and parametric x–y plots with case markers."""
import numpy as np
from matplotlib.ticker import FuncFormatter

from .. import colors
from ..extremes import plotting_positions, fit_return_levels


def return_period_plot(ax, annual_max, dist="gev", ylabel="Water level (m)", ci=0.95, mark=(10, 50, 100),
                       label="Annual maxima", fit=None):
    """Annual maxima (empirical, Gringorten) + fitted GEV/Gumbel curve and bootstrap CI on a log T axis."""
    fit = fit or fit_return_levels(annual_max, dist=dist, ci=ci)
    xs, T = plotting_positions(annual_max)
    ax.fill_between(fit["T"], fit["lower"], fit["upper"], color=colors.LINES[1], alpha=0.2, lw=0,
                    label=f"{int(ci * 100)}% CI")
    ax.plot(fit["T"], fit["level"], color=colors.LINES[1], lw=1.1, label=dist.upper() + " fit")
    ax.plot(T, xs, "o", mfc="white", mec="k", mew=0.7, ms=3.5, label=label, zorder=5)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_xlim(1, fit["T"].max())
    for Tm in mark or []:
        lv = np.interp(np.log(Tm), np.log(fit["T"]), fit["level"])
        ax.axvline(Tm, color="0.75", lw=0.5, ls=":")
        ax.annotate(f"{lv:.2f}", (Tm, lv), xytext=(2, -8), textcoords="offset points", fontsize="xx-small")
    ax.set_xlabel("Return period (years)"); ax.set_ylabel(ylabel)
    # keep the axis readable: the CI explodes far beyond the record length
    Tref = max(list(mark or []) + [T.max() * 2])
    top = max(np.interp(np.log(Tref), np.log(fit["T"]), fit["upper"]), xs.max())
    lo = min(xs.min(), np.nanmin(fit["lower"]))
    ax.set_ylim(lo - 0.05 * (top - lo), top + 0.05 * (top - lo))
    ax.grid(True, which="major", lw=0.3)
    ax.legend(loc="upper left")
    return fit


def parametric_xy(ax, cases, formula=None, formula_label="Empirical formula", xlabel="", ylabel="",
                  logx=False, logy=False, legend_title=None):
    """Experimental/numerical cases with distinct marker+colour (greyscale safe) and an optional formula.

    cases   : dict {label: (x, y)}
    formula : callable f(x) or list of (label, callable)
    """
    allx = []
    for i, (lab, (x, y)) in enumerate(cases.items()):
        ax.plot(x, y, colors.MARKERS[i % len(colors.MARKERS)], ls="none", mfc=colors.LINES[i % len(colors.LINES)],
                mec="k", mew=0.4, ms=4, label=lab, zorder=5)
        allx.append(np.asarray(x, float))
    allx = np.concatenate(allx)
    fs = formula if isinstance(formula, (list, tuple)) else ([(formula_label, formula)] if formula else [])
    xx = np.geomspace(allx.min(), allx.max(), 200) if logx else np.linspace(allx.min(), allx.max(), 200)
    for j, (lab, f) in enumerate(fs):
        ax.plot(xx, f(xx), color="k", lw=0.9, ls=["-", "--", ":"][j % 3], label=lab, zorder=4)
    if logx: ax.set_xscale("log")
    if logy: ax.set_yscale("log")
    ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    ax.grid(True, which="major", lw=0.3)
    ax.legend(title=legend_title, loc="best")
