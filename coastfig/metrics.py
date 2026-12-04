"""Model-skill metrics commonly reported in coastal-engineering validation figures."""
import numpy as np


def _clean(obs, mod):
    o, m = np.asarray(obs, float).ravel(), np.asarray(mod, float).ravel()
    if o.shape != m.shape:
        raise ValueError("obs and model must have the same length")
    ok = np.isfinite(o) & np.isfinite(m)
    return o[ok], m[ok]


def skill(obs, mod):
    """Return dict of N, bias, RMSE, MAE, R, R2, SI, Willmott d, NSE.

    SI (scatter index) = RMSE / mean(obs); Willmott (1981) index of agreement d;
    NSE = Nash–Sutcliffe efficiency.
    """
    o, m = _clean(obs, mod)
    n = o.size
    if n < 2:
        raise ValueError("need at least two valid pairs")
    e = m - o
    rmse = float(np.sqrt(np.mean(e ** 2)))
    om = o.mean()
    r = float(np.corrcoef(o, m)[0, 1]) if o.std() > 0 and m.std() > 0 else np.nan
    denom = np.sum((np.abs(m - om) + np.abs(o - om)) ** 2)
    return {
        "N": int(n), "Bias": float(e.mean()), "RMSE": rmse, "MAE": float(np.abs(e).mean()),
        "R": r, "R2": r ** 2 if np.isfinite(r) else np.nan,
        "SI": rmse / om if om != 0 else np.nan,
        "d": float(1 - np.sum(e ** 2) / denom) if denom > 0 else np.nan,
        "NSE": float(1 - np.sum(e ** 2) / np.sum((o - om) ** 2)) if np.sum((o - om) ** 2) > 0 else np.nan,
    }


def format_skill(s, keys=("RMSE", "Bias", "R", "SI", "N"), unit="", digits=2):
    """Multi-line text for an in-axes stats box."""
    lines = []
    for k in keys:
        v = s[k]
        if k == "N":
            lines.append(f"N = {v}")
        elif k in ("RMSE", "Bias", "MAE"):
            lines.append(f"{k} = {v:.{digits}f}{(' ' + unit) if unit else ''}")
        else:
            lines.append(f"{k} = {v:.{digits}f}")
    return "\n".join(lines)
