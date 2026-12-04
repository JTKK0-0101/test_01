"""Map templates: study-area map (with inset, scale bar, north arrow), contour fields, vector fields.

Works on plain lon/lat (or projected x/y in metres) arrays with matplotlib only —
no cartopy required. For lon/lat axes the aspect is corrected with 1/cos(latitude).
"""
import numpy as np
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, FancyArrow
from matplotlib.ticker import FuncFormatter

from .. import colors

# ---------------------------------------------------------------- helpers

def colorbar(ax, mappable, label="", width=0.035, pad=0.03, **kw):
    """Vertical colorbar exactly as tall as the (aspect-locked) map axes."""
    cax = ax.inset_axes([1 + pad, 0, width, 1])
    cb = ax.figure.colorbar(mappable, cax=cax, **kw)
    cb.set_label(label)
    cb.ax.tick_params(length=2)
    return cb


def nice_levels(vmin, vmax, n=10, symmetric=False):
    """Round contour levels (MaxNLocator) — avoids labels such as 0.0037, 0.1087 ..."""
    from matplotlib.ticker import MaxNLocator
    if symmetric:
        a = max(abs(vmin), abs(vmax))
        return MaxNLocator(n, symmetric=True).tick_values(-a, a)
    return MaxNLocator(n).tick_values(vmin, vmax)

def _lon_fmt(v, _):
    return f"{abs(v):g}°{'E' if v > 0 else 'W' if v < 0 else ''}"


def _lat_fmt(v, _):
    return f"{abs(v):g}°{'N' if v > 0 else 'S' if v < 0 else ''}"


def format_lonlat(ax, lonlat=True):
    """Degree tick labels (°E/°W, °N/°S) and equal-distance aspect for lon/lat axes."""
    if lonlat:
        ax.xaxis.set_major_formatter(FuncFormatter(_lon_fmt))
        ax.yaxis.set_major_formatter(FuncFormatter(_lat_fmt))
        lat0 = np.mean(ax.get_ylim())
        ax.set_aspect(1.0 / np.cos(np.deg2rad(lat0)))
    else:
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")


def draw_land(ax, coastlines=None, land_mask=None, x=None, y=None, color=colors.LAND, edge=colors.COAST, lw=0.5):
    """Fill land from polygons (list of (N,2) arrays) or from a boolean grid mask."""
    if land_mask is not None:
        ax.contourf(x, y, land_mask.astype(float), levels=[0.5, 1.5], colors=[color], zorder=3)
        ax.contour(x, y, land_mask.astype(float), levels=[0.5], colors=[edge], linewidths=lw, zorder=4)
    for poly in coastlines or []:
        poly = np.asarray(poly)
        ax.fill(poly[:, 0], poly[:, 1], fc=color, ec=edge, lw=lw, zorder=3)


def add_scale_bar(ax, length_km, loc="lower left", lonlat=True, segments=2, pad=0.05):
    """Alternating black/white scale bar with a 'km' label."""
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    lat = np.mean([y0, y1])
    unit = 111.32 * np.cos(np.deg2rad(lat)) if lonlat else 1e-3   # km per x-unit
    L = length_km / unit
    h = (y1 - y0) * 0.012
    xs = x0 + pad * (x1 - x0) if "left" in loc else x1 - pad * (x1 - x0) - L
    ys = y0 + pad * (y1 - y0) if "lower" in loc else y1 - pad * (y1 - y0) - 4 * h
    for i in range(segments):
        ax.add_patch(Rectangle((xs + i * L / segments, ys), L / segments, h, fc="k" if i % 2 == 0 else "w",
                               ec="k", lw=0.5, zorder=15))
    for i in range(segments + 1):
        val = length_km * i / segments
        ax.text(xs + i * L / segments, ys + 1.6 * h, f"{val:g}" + (" km" if i == segments else ""),
                ha="left" if i == segments else "center", va="bottom", fontsize="x-small", zorder=15,
                transform_rotates_text=False)


def add_north_arrow(ax, x=0.93, y=0.86, size=0.08):
    """Simple north arrow in axes coordinates."""
    ax.add_patch(FancyArrow(x, y, 0, size, width=size * 0.18, head_width=size * 0.45, head_length=size * 0.45,
                            length_includes_head=True, transform=ax.transAxes, fc="k", ec="k", zorder=15))
    ax.text(x, y - 0.01, "N", transform=ax.transAxes, ha="center", va="top", fontweight="bold", zorder=15)


INSET_LOCS = {"upper left": (0.02, 0.62, 0.3, 0.36), "upper right": (0.68, 0.62, 0.3, 0.36),
              "lower left": (0.02, 0.12, 0.3, 0.36), "lower right": (0.68, 0.02, 0.3, 0.36)}


def add_inset(ax, extent, coastlines=None, loc="upper right", box_extent=None, lonlat=True):
    """Locator inset: wide-area coastline with a red rectangle around the study area."""
    ins = ax.inset_axes(INSET_LOCS.get(loc, loc) if isinstance(loc, str) else loc)
    draw_land(ins, coastlines, lw=0.3)
    ins.set_xlim(extent[0], extent[1]); ins.set_ylim(extent[2], extent[3])
    ins.set_facecolor("white"); ins.set_xticks([]); ins.set_yticks([])
    if lonlat:
        ins.set_aspect(1.0 / np.cos(np.deg2rad(np.mean(extent[2:]))))
    b = box_extent or (*ax.get_xlim(), *ax.get_ylim())
    ins.add_patch(Rectangle((b[0], b[2]), b[1] - b[0], b[3] - b[2], fc="none", ec="#D55E00", lw=1.0, zorder=10))
    for s in ins.spines.values():
        s.set_linewidth(0.6)
    return ins

# ---------------------------------------------------------------- templates

STATION_STYLES = {"tide": ("^", "Tide gauge"), "wave": ("o", "Wave buoy"), "adcp": ("s", "ADCP"),
                  "other": ("D", "Station")}


def study_area_map(ax, x=None, y=None, depth=None, coastlines=None, land_mask=None, stations=None,
                   inset_extent=None, inset_coastlines=None, scale_km=None, north=True, lonlat=True,
                   depth_levels=None, depth_label="Depth (m)", contour_levels=None, cbar=True,
                   inset_loc="upper right", north_xy=(0.07, 0.80), legend_loc="lower right"):
    """Study-area / location map (70% of surveyed papers contain one).

    depth     : 2-D bathymetry (positive down) on (x, y) grid -> filled with the 'depth' colormap
    stations  : list of dicts {x, y, name, kind in tide|wave|adcp|other}
    inset_extent : (xmin, xmax, ymin, ymax) for a locator inset with a red box
    """
    out = {}
    if depth is not None:
        d = np.ma.masked_invalid(depth)
        if land_mask is not None:
            d = np.ma.masked_where(land_mask, d)
        levels = depth_levels if depth_levels is not None else nice_levels(0, float(np.nanmax(d)), 10)
        out["field"] = ax.contourf(x, y, d, levels=levels, cmap=colors.cmap("depth"), extend="max", zorder=1)
        if contour_levels is not None:
            cs = ax.contour(x, y, d, levels=contour_levels, colors="0.35", linewidths=0.35, zorder=2)
            ax.clabel(cs, fontsize="xx-small", fmt="%g")
        if cbar:
            out["cbar"] = colorbar(ax, out["field"], depth_label)
            out["cbar"].ax.invert_yaxis()
    else:
        ax.set_facecolor("white")
    draw_land(ax, coastlines, land_mask, x, y)
    if x is not None and y is not None:
        ax.set_xlim(np.min(x), np.max(x)); ax.set_ylim(np.min(y), np.max(y))
    handles = {}
    for s in stations or []:
        m, lab = STATION_STYLES.get(s.get("kind", "other"), STATION_STYLES["other"])
        h = ax.plot(s["x"], s["y"], m, mfc="#D55E00" if s.get("kind") == "tide" else "#F0E442" if s.get("kind") == "wave" else "#56B4E9",
                    mec="k", mew=0.6, ms=5, zorder=12, ls="none")[0]
        handles[lab] = h
        if s.get("name"):
            ax.annotate(s["name"], (s["x"], s["y"]), xytext=(3, 3), textcoords="offset points",
                        fontsize="x-small", zorder=13,
                        bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.7))
    if handles:
        out["legend"] = ax.legend(handles.values(), handles.keys(), loc=legend_loc)
    format_lonlat(ax, lonlat)
    if scale_km:
        add_scale_bar(ax, scale_km, lonlat=lonlat)
    if north:
        add_north_arrow(ax, *north_xy)
    if inset_extent is not None:
        out["inset"] = add_inset(ax, inset_extent, inset_coastlines or coastlines, loc=inset_loc, lonlat=lonlat)
    return out


def contour_field(ax, x, y, z, kind="sequential", levels=None, n_levels=12, land_mask=None, coastlines=None,
                  cbar_label="", lonlat=True, contour_lines=False, extend="neither", cmap=None, cbar=True):
    """Filled contour field (Hs, inundation depth, surge, bed-level change ...).

    kind='diverging' gives a zero-centred symmetric range (differences, erosion/deposition).
    """
    z = np.ma.masked_invalid(np.asarray(z, float))
    if land_mask is not None:
        z = np.ma.masked_where(land_mask, z)
    if levels is None:
        if kind == "diverging":
            a = float(np.nanpercentile(np.abs(z.compressed()), 98)) or 1.0
            levels = nice_levels(-a, a, n_levels, symmetric=True)
            if extend == "neither":
                extend = "both"            # values beyond the symmetric range stay coloured
        else:
            levels = nice_levels(float(z.min()), float(z.max()), n_levels)
    cm = cmap or colors.cmap(kind)
    norm = mcolors.TwoSlopeNorm(0, levels[0], levels[-1]) if kind == "diverging" else None
    cf = ax.contourf(x, y, z, levels=levels, cmap=cm, norm=norm, extend=extend, zorder=1)
    out = {"field": cf}
    if contour_lines:
        cs = ax.contour(x, y, z, levels=levels[::2], colors="k", linewidths=0.3, zorder=2)
        ax.clabel(cs, fontsize="xx-small", fmt="%.2g")
    draw_land(ax, coastlines, land_mask, x, y)
    ax.set_xlim(np.min(x), np.max(x)); ax.set_ylim(np.min(y), np.max(y))
    format_lonlat(ax, lonlat)
    if cbar:
        out["cbar"] = colorbar(ax, cf, cbar_label)
    return out


def vector_field(ax, x, y, u, v, skip=None, ref=None, ref_label="m s$^{-1}$", background=True,
                 land_mask=None, coastlines=None, lonlat=True, cbar_label="Speed (m s$^{-1}$)", scale=None):
    """Thinned quiver plot over a speed background with a reference arrow."""
    x, y, u, v = map(np.asarray, (x, y, u, v))
    if x.ndim == 1:
        x, y = np.meshgrid(x, y)
    spd = np.hypot(u, v)
    out = {}
    if background:
        out.update(contour_field(ax, x, y, spd, kind="speed", land_mask=land_mask, coastlines=coastlines,
                                 cbar_label=cbar_label, lonlat=lonlat, extend="max"))
    else:
        draw_land(ax, coastlines, land_mask, x, y); format_lonlat(ax, lonlat)
    if skip is None:
        skip = max(1, int(round(max(x.shape) / 22)))
    s = (slice(None, None, skip), slice(None, None, skip))
    uu, vv = np.ma.masked_invalid(u[s]), np.ma.masked_invalid(v[s])
    if land_mask is not None:
        uu = np.ma.masked_where(land_mask[s], uu); vv = np.ma.masked_where(land_mask[s], vv)
    ref = ref or float(np.round(np.nanpercentile(spd, 90), 1)) or 0.1
    q = ax.quiver(x[s], y[s], uu, vv, color="k", scale=scale or ref * 18, width=0.0035, headwidth=3.5,
                  headlength=4, zorder=5)
    qk = ax.quiverkey(q, 0.1, 0.96, ref, f"{ref:g} {ref_label}", labelpos="E", coordinates="axes",
                      fontproperties={"size": "x-small"}, zorder=12)
    qk.text.set_bbox(dict(fc="white", ec="none", alpha=0.8, pad=1))
    out["quiver"] = q
    return out
