"""Synthetic coastal data for examples and tests (no real observations)."""
import numpy as np


def bay(nx=120, ny=100, seed=0):
    """Idealised embayment on a lon/lat grid: depth, land mask, Hs field, currents, stations."""
    rng = np.random.default_rng(seed)
    lon = np.linspace(126.30, 126.80, nx)
    lat = np.linspace(35.80, 36.15, ny)
    LON, LAT = np.meshgrid(lon, lat)
    coast = 126.62 + 0.06 * np.sin((LAT - 35.8) * 18) - 0.07 * np.exp(-((LAT - 35.97) / 0.05) ** 2)
    land = LON > coast
    dist = np.clip(coast - LON, 0, None)                       # degrees offshore
    depth = 2 + 160 * dist + 3 * np.sin(LAT * 40) * dist * 10
    depth = np.where(land, np.nan, depth)
    hs = 3.2 * np.tanh(depth / 12) * (1 + 0.08 * np.sin(LAT * 60)) + rng.normal(0, 0.03, depth.shape)
    hs = np.where(land, np.nan, hs)
    u = -0.4 * np.sin((LAT - 35.8) * 12) * np.exp(-dist * 8)
    v = 0.5 * np.cos((LON - 126.3) * 9) * np.exp(-dist * 6)
    u, v = np.where(land, np.nan, u), np.where(land, np.nan, v)
    stations = [dict(x=126.45, y=36.05, name="W1", kind="wave"), dict(x=126.52, y=35.88, name="W2", kind="wave"),
                dict(x=126.60, y=35.97, name="TG1", kind="tide"), dict(x=126.55, y=36.10, name="A1", kind="adcp")]
    region = [np.array([[126.6, 35.0], [129.5, 35.0], [129.5, 38.5], [126.1, 38.5], [126.9, 37.2], [126.3, 36.4],
                        [126.6, 35.0]])]
    return dict(lon=lon, lat=lat, LON=LON, LAT=LAT, land=land, depth=depth, hs=hs, u=u, v=v,
                stations=stations, region=region, region_extent=(124.5, 130.0, 34.0, 39.0))


def storm(n_hours=96, seed=1):
    """Hourly storm time series: wind, Hs, Tp, direction, surge; observations + 2 model runs."""
    rng = np.random.default_rng(seed)
    t = np.datetime64("2023-08-08T00:00") + np.arange(n_hours).astype("timedelta64[h]")
    k = np.arange(n_hours)
    peak = np.exp(-((k - 50) / 14) ** 2)
    wind = 6 + 18 * peak + rng.normal(0, 1, n_hours)
    hs = 0.8 + 4.2 * peak + rng.normal(0, 0.12, n_hours)
    tp = 6 + 5 * peak + rng.normal(0, 0.3, n_hours)
    wdir = (200 + 80 * np.tanh((k - 50) / 10) + rng.normal(0, 8, n_hours)) % 360
    tide = 1.8 * np.sin(2 * np.pi * k / 12.42)
    surge = 0.9 * np.exp(-((k - 52) / 10) ** 2)
    wl = tide + surge + rng.normal(0, 0.04, n_hours)
    m1 = 0.85 + 4.0 * np.exp(-((k - 49) / 13) ** 2)
    m2 = 0.7 + 4.5 * np.exp(-((k - 51) / 15) ** 2)
    return dict(t=t, wind=wind, hs=hs, tp=tp, wdir=wdir, wl=wl, tide=tide, surge=surge,
                hs_model1=m1, hs_model2=m2, hs_band=(m1 - 0.35, m1 + 0.35))


def stations_wl(n=4, n_hours=72, seed=2):
    rng = np.random.default_rng(seed)
    t = np.datetime64("2023-08-09T00:00") + np.arange(n_hours).astype("timedelta64[h]")
    k = np.arange(n_hours)
    out = []
    for i in range(n):
        amp = 1.2 + 0.4 * i
        obs = amp * np.sin(2 * np.pi * k / 12.42 + 0.3 * i) + 0.6 * np.exp(-((k - 40) / 8) ** 2) + rng.normal(0, 0.05, n_hours)
        m1 = amp * 0.95 * np.sin(2 * np.pi * k / 12.42 + 0.3 * i + 0.05) + 0.5 * np.exp(-((k - 41) / 8) ** 2)
        m2 = amp * 1.05 * np.sin(2 * np.pi * k / 12.42 + 0.3 * i - 0.08) + 0.7 * np.exp(-((k - 39) / 9) ** 2)
        out.append(dict(name=f"TG{i + 1}", t=t, obs=obs, models=[m1, m2]))
    return out


def scatter_pairs(n=600, seed=3):
    rng = np.random.default_rng(seed)
    obs = rng.gamma(2.2, 0.7, n)
    mod = 0.93 * obs + 0.08 + rng.normal(0, 0.18 + 0.05 * obs, n)
    return obs, np.clip(mod, 0, None)


def profile(seed=4):
    rng = np.random.default_rng(seed)
    x = np.linspace(0, 200, 401)
    z0 = 4.0 - 0.04 * x + 1.5 * np.exp(-((x - 35) / 10) ** 2)          # dune at x≈35 m
    bar = 0.6 * np.exp(-((x - 140) / 18) ** 2)
    meas = z0 - 1.3 * np.exp(-((x - 45) / 14) ** 2) + bar + rng.normal(0, 0.02, x.size)
    xb = 0.5 * np.exp(-((x - 130) / 20) ** 2)
    xbeach = z0 - 1.1 * np.exp(-((x - 47) / 15) ** 2) + xb
    return x, z0, meas, {"XBeach": xbeach, "XBeach (calibrated)": z0 - 1.25 * np.exp(-((x - 45) / 14) ** 2) + 0.55 * np.exp(-((x - 137) / 18) ** 2)}


def annual_maxima(n=40, seed=5):
    rng = np.random.default_rng(seed)
    return 2.6 + rng.gumbel(0, 0.25, n)


def overtopping(seed=6):
    """Dimensionless overtopping q* vs relative freeboard Rc/Hm0 for three test series."""
    rng = np.random.default_rng(seed)
    out = {}
    for lab, gf in [("Smooth slope", 1.0), ("Rock armour", 0.5), ("Recurve wall", 0.4)]:
        x = rng.uniform(0.5, 2.5, 18)
        out[lab] = (x, 0.09 * np.exp(-(1.5 * x / gf) ** 1.3) * np.exp(rng.normal(0, 0.35, x.size)))
    return out
