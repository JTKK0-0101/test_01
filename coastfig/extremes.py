"""Extreme-value fitting for return-period plots (annual maxima: GEV / Gumbel)."""
import numpy as np
from scipy import stats


def plotting_positions(x, a=0.44):
    """Gringorten plotting positions -> (sorted values, empirical return periods in years)."""
    x = np.sort(np.asarray(x, float)[np.isfinite(x)])
    n = x.size
    i = np.arange(1, n + 1)
    p_ne = (i - a) / (n + 1 - 2 * a)          # non-exceedance probability
    return x, 1.0 / (1.0 - p_ne)


def fit_return_levels(annual_max, dist="gev", return_periods=None, ci=0.95, n_boot=500, seed=0):
    """Fit GEV or Gumbel to annual maxima; return levels with bootstrap confidence bounds."""
    x = np.asarray(annual_max, float)
    x = x[np.isfinite(x)]
    if x.size < 5:
        raise ValueError("need at least 5 annual maxima")
    T = np.asarray(return_periods if return_periods is not None else np.logspace(np.log10(1.01), 3, 80))
    model = {"gev": stats.genextreme, "gumbel": stats.gumbel_r}[dist]
    params = model.fit(x)
    level = model.isf(1.0 / T, *params)
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        try:
            boots.append(model.isf(1.0 / T, *model.fit(rng.choice(x, x.size, replace=True))))
        except Exception:
            continue
    boots = np.array(boots)
    lo, hi = np.nanpercentile(boots, [(1 - ci) / 2 * 100, (1 + ci) / 2 * 100], axis=0)
    return {"T": T, "level": level, "lower": lo, "upper": hi, "params": params, "dist": dist}
