"""Figure creation, styling, panel labels and saving according to a journal preset."""
import string
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from cycler import cycler

from .presets import get_preset, MM
from . import colors

_current = {"preset": get_preset("elsevier")}


def current_preset():
    return _current["preset"]


def rc_params(preset):
    p = preset
    return {
        "font.family": "sans-serif", "font.sans-serif": list(p.font_family),
        "font.size": p.font_size, "axes.labelsize": p.font_size, "axes.titlesize": p.font_size,
        "xtick.labelsize": p.small_size, "ytick.labelsize": p.small_size,
        "legend.fontsize": p.small_size, "legend.title_fontsize": p.small_size,
        "axes.linewidth": p.axes_linewidth, "lines.linewidth": p.line_width, "lines.markersize": 3.5,
        "xtick.major.width": p.axes_linewidth, "ytick.major.width": p.axes_linewidth,
        "xtick.minor.width": p.axes_linewidth * 0.7, "ytick.minor.width": p.axes_linewidth * 0.7,
        "xtick.major.size": 3, "ytick.major.size": 3, "xtick.minor.size": 1.8, "ytick.minor.size": 1.8,
        "xtick.direction": "out", "ytick.direction": "out",
        "axes.prop_cycle": cycler(color=colors.LINES), "axes.spines.top": True, "axes.spines.right": True,
        "legend.frameon": True, "legend.framealpha": 0.9, "legend.edgecolor": "0.7", "legend.fancybox": False,
        "legend.handlelength": 1.8, "legend.borderaxespad": 0.4,
        "grid.linewidth": 0.4, "grid.color": "0.85",
        "mathtext.default": "regular", "axes.formatter.use_mathtext": True,
        "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "figure.dpi": 150,
        "image.cmap": "viridis", "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
    }


def use(journal="elsevier", **overrides):
    """Activate a journal preset globally (matplotlib rcParams) and return it."""
    p = get_preset(journal, **overrides)
    _current["preset"] = p
    mpl.rcParams.update(rc_params(p))
    return p


def figure(width="single", height=None, nrows=1, ncols=1, aspect=0.75, journal=None, **kw):
    """Create a figure sized for the journal.

    width  : 'single' | 'onehalf' | 'double' or a number in mm
    height : height in mm; if None, height = width * aspect * nrows/ncols (clipped to max height)
    Extra keywords go to ``plt.subplots`` (sharex, sharey, gridspec_kw, ...).
    """
    p = use(journal) if journal else current_preset()
    mpl.rcParams.update(rc_params(p))
    w = p.width_in(width)
    if height is None:
        h = min(w * aspect * nrows / max(ncols, 1) ** 0.5 if ncols > 1 else w * aspect * nrows,
                p.max_height_mm * MM)
    else:
        h = height * MM
    kw.setdefault("layout", "constrained")
    fig, axes = plt.subplots(nrows, ncols, figsize=(w, h), **kw)
    return fig, axes


def panel_labels(axes, start=0, loc="upper left", inside=True, preset=None, **text_kw):
    """Add (a), (b), ... labels. Style follows the preset ('(a)' or bold 'a' for Nature)."""
    p = preset or current_preset()
    axes = np.atleast_1d(axes).ravel()
    xy = {"upper left": (0.025, 0.975, "left", "top"), "upper right": (0.975, 0.975, "right", "top"),
          "lower left": (0.025, 0.025, "left", "bottom"), "lower right": (0.975, 0.025, "right", "bottom")}[loc]
    out = []
    for i, ax in enumerate(axes):
        lab = p.panel_label.format(string.ascii_lowercase[start + i])
        x, y, ha, va = xy
        if not inside:
            x, y, ha, va = -0.02, 1.02, "right", "bottom"
        kw = dict(transform=ax.transAxes, ha=ha, va=va, fontsize=p.label_size,
                  fontweight="bold" if p.panel_label_bold else "normal", zorder=20)
        if inside:
            kw["bbox"] = dict(boxstyle="square,pad=0.15", fc="white", ec="none", alpha=0.75)
        kw.update(text_kw)
        out.append(ax.text(x, y, lab, **kw))
    return out


def savefig(fig, path, kind="combo", preset=None, **kw):
    """Save with the journal resolution: kind = 'photo' (300 dpi), 'combo' (500), 'line' (1000).

    Vector formats (pdf/eps/svg) keep text as text; raster formats get the dpi.
    """
    p = preset or current_preset()
    dpi = {"photo": p.dpi_photo, "combo": p.dpi_combo, "line": p.dpi_line}[kind]
    kw.setdefault("dpi", dpi)
    fig.savefig(path, **kw)
    return path


def check_size(fig, preset=None):
    """Return a short report comparing figure size with the preset widths."""
    p = preset or current_preset()
    w, h = fig.get_size_inches() / MM
    fits = [k for k, v in p.widths_mm.items() if abs(v - w) < 1]
    return {"width_mm": round(w, 1), "height_mm": round(h, 1), "matches": fits,
            "too_tall": h > p.max_height_mm}


use("elsevier")
