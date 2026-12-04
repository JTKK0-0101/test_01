"""Model-validation templates: 1:1 scatter with skill box, and Taylor diagram."""
import numpy as np

from .. import colors
from ..metrics import skill, format_skill


def scatter_1to1(ax, obs, mod, unit="m", label="", keys=("RMSE", "Bias", "R", "SI", "N"), lims=None,
                 band=0.1, density=None, color=None, fit=False, stats_loc="upper left"):
    """Observed (x) vs modelled (y) with 1:1 line, ±band lines and a statistics box.

    density : None -> auto (hexbin when N > 2000); True/False to force.
    """
    o, m = np.asarray(obs, float), np.asarray(mod, float)
    ok = np.isfinite(o) & np.isfinite(m)
    o, m = o[ok], m[ok]
    if lims is None:
        lo, hi = min(o.min(), m.min()), max(o.max(), m.max())
        pad = 0.05 * (hi - lo)
        lims = (min(0, lo - pad) if lo >= 0 else lo - pad, hi + pad)
    dens = (o.size > 2000) if density is None else density
    if dens:
        hb = ax.hexbin(o, m, gridsize=45, extent=(*lims, *lims), mincnt=1, bins="log", cmap=colors.cmap("sequential"))
        ax.figure.colorbar(hb, ax=ax, label="Count", shrink=0.8, pad=0.02)
    else:
        ax.plot(o, m, "o", ms=2.5, mfc=color or colors.LINES[1], mec="none", alpha=0.6, label=label or None)
    xx = np.array(lims)
    ax.plot(xx, xx, "k-", lw=0.8, zorder=5)
    if band:
        ax.plot(xx, xx * (1 + band), "k--", lw=0.5, zorder=5)
        ax.plot(xx, xx * (1 - band), "k--", lw=0.5, zorder=5)
    if fit:
        a, b = np.polyfit(o, m, 1)
        ax.plot(xx, a * xx + b, color=colors.LINES[0], lw=0.9, zorder=6, label=f"y = {a:.2f}x {b:+.2f}")
        ax.legend(loc="lower right")
    ax.set_xlim(lims); ax.set_ylim(lims); ax.set_aspect("equal")
    q = f" ({unit})" if unit else ""
    if label:
        ax.set_xlabel(f"Observed {label}{q}"); ax.set_ylabel(f"Modelled {label}{q}")
    s = skill(o, m)
    xy = (0.04, 0.88, "left", "top") if stats_loc == "upper left" else (0.96, 0.04, "right", "bottom")
    ax.text(xy[0], xy[1], format_skill(s, keys, unit), transform=ax.transAxes, ha=xy[2], va=xy[3],
            fontsize="x-small", bbox=dict(fc="white", ec="0.6", lw=0.4, pad=2), zorder=10)
    return s


def taylor_diagram(fig, rect, ref_std, models, ref_label="Obs.", std_max=None, normalize=False, markers=None):
    """Taylor (2001) diagram on a quarter-polar axis.

    models : dict {label: (std, R)}  — e.g. from metrics on several runs/stations.
    """
    ax = fig.add_subplot(rect, projection="polar")
    ax.set_thetamin(0); ax.set_thetamax(90)
    sref = 1.0 if normalize else ref_std
    stds = {k: (v[0] / ref_std if normalize else v[0], v[1]) for k, v in models.items()}
    smax = std_max or 1.5 * max([sref] + [s for s, _ in stds.values()])
    ax.set_rlim(0, smax)
    rt = np.array([0, 0.2, 0.4, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0])
    ax.set_thetagrids(np.degrees(np.arccos(rt)), labels=[f"{r:g}" for r in rt], fontsize="x-small")
    ax.text(np.radians(45), smax * 1.12, "Correlation", rotation=-45, ha="center", va="center", fontsize="small")
    ax.set_xlabel("Normalised SD" if normalize else "Standard deviation", labelpad=14)
    # centred-RMS contours
    th, rr = np.meshgrid(np.linspace(0, np.pi / 2, 100), np.linspace(0, smax, 100))
    crms = np.sqrt(sref ** 2 + rr ** 2 - 2 * sref * rr * np.cos(th))
    cs = ax.contour(th, rr, crms, levels=np.linspace(0, smax, 6)[1:], colors="0.6", linewidths=0.4, linestyles="--")
    ax.clabel(cs, fontsize="xx-small", fmt="%.2g")
    t = np.linspace(0, np.pi / 2, 100)
    ax.plot(t, np.full_like(t, sref), "k:", lw=0.7)
    ax.plot(0, sref, "k*", ms=8, label=ref_label, clip_on=False, zorder=10)
    for i, (k, (s, r)) in enumerate(stds.items()):
        mk = (markers or ["o", "s", "^", "D", "v", "P", "X"])[i % 7]
        ax.plot(np.arccos(np.clip(r, 0, 1)), s, mk, color=colors.LINES[i % len(colors.LINES)], mec="k", mew=0.4,
                ms=5, label=k, zorder=10, clip_on=False)
    ax.grid(True, lw=0.3)
    ax.legend(loc="upper right", bbox_to_anchor=(1.35, 1.05), fontsize="x-small")
    return ax
