"""coastfig — publication-quality figures for coastal-engineering papers.

    import coastfig as cf
    cf.use("elsevier")                      # journal preset (sizes, fonts, dpi, panel labels)
    fig, ax = cf.figure("single")           # 90 mm wide
    cf.scatter_1to1(ax, obs, model, label="$H_s$")
    cf.savefig(fig, "fig5.pdf")
"""
from .presets import PRESETS, get_preset, JournalPreset
from .style import use, figure, panel_labels, savefig, check_size, current_preset
from .metrics import skill, format_skill
from .extremes import fit_return_levels, plotting_positions
from . import colors, sample_data
from .plots import *  # noqa: F401,F403

__version__ = "0.1.0"
