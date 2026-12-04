"""Colour defaults: colour-vision-deficiency-safe palettes and perceptually uniform colormaps.

The survey found ~30% of colormap figures still use rainbow (jet) maps and pure RGB line
colours dominate; coastfig defaults to accessible alternatives, keeping 'observations = black'.
"""
import matplotlib as mpl

OKABE_ITO = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]
# Line order used for model runs (observations are drawn in black separately)
LINES = ["#D55E00", "#0072B2", "#009E73", "#E69F00", "#CC79A7", "#56B4E9", "#F0E442"]
OBS = "#000000"
LAND = "#d9d9d9"
COAST = "#4d4d4d"
MARKERS = ["o", "s", "^", "D", "v", "P", "X"]

_CMO = {"sequential": "thermal", "speed": "speed", "depth": "deep", "diverging": "balance",
        "topo": "topo", "amplitude": "amp"}
_FALLBACK = {"sequential": "viridis", "speed": "viridis", "depth": "Blues", "diverging": "RdBu_r",
             "topo": "terrain", "amplitude": "magma_r"}


def cmap(kind="sequential"):
    """Colormap by purpose: sequential, speed, depth, diverging, topo, amplitude.

    Uses cmocean when installed, otherwise matplotlib equivalents. Any matplotlib
    colormap name (e.g. 'jet') is passed through unchanged for users who need it.
    """
    if kind in _CMO:
        try:
            import cmocean
            return getattr(cmocean.cm, _CMO[kind])
        except ImportError:
            return mpl.colormaps[_FALLBACK[kind]]
    return mpl.colormaps[kind]
