"""Cross-shore beach profile with optional bed-level change (Δz) panel."""
import numpy as np

from .. import colors


def beach_profile(ax, x, initial=None, measured=None, models=None, swl=0.0, dz_ax=None, structure=None,
                  xlabel="Cross-shore distance (m)", ylabel="Elevation (m)", sand_fill=True):
    """Initial (black dashed) → measured final (black solid) → model results (colour).

    models : dict {label: z}; dz_ax : second axis for Δz = final - initial
             (red = erosion, blue = deposition).
    structure : optional (N,2) polygon (e.g. revetment/breakwater) filled grey.
    """
    x = np.asarray(x, float)
    if initial is not None:
        ax.plot(x, initial, "k--", lw=0.9, label="Initial", zorder=4)
        if sand_fill:
            ax.fill_between(x, initial, np.nanmin(initial) - 0.5, color="#f3e2b3", zorder=1, lw=0)
    if measured is not None:
        ax.plot(x, measured, "k-", lw=1.1, label="Measured", zorder=5)
    for i, (lab, z) in enumerate((models or {}).items()):
        ax.plot(x, z, color=colors.LINES[i % len(colors.LINES)], lw=1.0, label=lab, zorder=6)
    if swl is not None:
        ax.axhline(swl, color="#0072B2", lw=0.6, ls="-.", zorder=2)
        ax.text(x.max(), swl, " SWL", color="#0072B2", va="bottom", ha="right", fontsize="x-small")
    if structure is not None:
        s = np.asarray(structure)
        ax.fill(s[:, 0], s[:, 1], fc="0.6", ec="k", lw=0.5, zorder=7)
    ax.set_xlim(x.min(), x.max()); ax.set_ylabel(ylabel)
    ax.legend(loc="upper right")
    ax.grid(True, lw=0.3)
    if dz_ax is not None and initial is not None:
        ref = measured if measured is not None else next(iter((models or {}).values()))
        dz = np.asarray(ref) - np.asarray(initial)
        dz_ax.fill_between(x, 0, dz, where=dz < 0, color="#D55E00", lw=0, label="Erosion", interpolate=True)
        dz_ax.fill_between(x, 0, dz, where=dz >= 0, color="#0072B2", lw=0, label="Deposition", interpolate=True)
        for i, (lab, z) in enumerate((models or {}).items()):
            dz_ax.plot(x, np.asarray(z) - initial, color=colors.LINES[i % len(colors.LINES)], lw=0.8)
        dz_ax.axhline(0, color="k", lw=0.5)
        dz_ax.set_ylabel("Δz (m)"); dz_ax.set_xlabel(xlabel); dz_ax.set_xlim(x.min(), x.max())
        dz_ax.legend(loc="lower right", ncol=2)
        ax.tick_params(labelbottom=False)
    else:
        ax.set_xlabel(xlabel)
