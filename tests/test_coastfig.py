import numpy as np
import pytest
import matplotlib
matplotlib.use("Agg")
import coastfig as cf
from coastfig import sample_data as sd
from coastfig.cli import main as cli_main


def test_presets_widths():
    p = cf.get_preset("elsevier")
    assert p.widths_mm == {"single": 90, "onehalf": 140, "double": 190}
    fig, ax = cf.figure("single", journal="elsevier")
    assert abs(fig.get_size_inches()[0] * 25.4 - 90) < 0.01
    with pytest.raises(ValueError):
        cf.get_preset("unknown")


def test_panel_labels_styles():
    cf.use("nature")
    fig, axs = cf.figure("double", ncols=2)
    labs = cf.panel_labels(axs)
    assert [t.get_text() for t in labs] == ["a", "b"]
    cf.use("elsevier")
    fig, axs = cf.figure("double", ncols=3)
    assert [t.get_text() for t in cf.panel_labels(axs)] == ["(a)", "(b)", "(c)"]


def test_skill_metrics():
    o = np.array([1.0, 2.0, 3.0, 4.0])
    s = cf.skill(o, o + 0.5)
    assert s["Bias"] == pytest.approx(0.5) and s["RMSE"] == pytest.approx(0.5)
    assert s["R"] == pytest.approx(1.0) and s["SI"] == pytest.approx(0.2)
    perfect = cf.skill(o, o)
    assert perfect["d"] == pytest.approx(1.0) and perfect["NSE"] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        cf.skill([1, 2], [1])
    with pytest.raises(ValueError):          # only one valid pair after dropping NaNs
        cf.skill([1, np.nan, 3], [1, 2, np.nan])


def test_skill_nan_pairs():
    s = cf.skill([1, 2, np.nan, 4], [1.1, 2.1, 5, 3.9])
    assert s["N"] == 3


def test_return_levels_monotonic():
    fit = cf.fit_return_levels(sd.annual_maxima(), dist="gumbel", n_boot=50)
    assert np.all(np.diff(fit["level"]) > 0)
    assert np.all(fit["lower"] <= fit["level"] + 1e-9) and np.all(fit["upper"] >= fit["level"] - 1e-9)


@pytest.mark.parametrize("journal", sorted(cf.PRESETS))
def test_gallery_all_presets(tmp_path, journal):
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("gallery", pathlib.Path(__file__).parents[1] / "examples" / "gallery.py")
    g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    files = g.main(journal, tmp_path)
    assert len(files) == 9 and all(pathlib.Path(f).stat().st_size > 10_000 for f in files)


def test_cli_scatter_and_rp(tmp_path, capsys):
    obs, mod = sd.scatter_pairs(50)
    p = tmp_path / "d.csv"
    p.write_text("obs,mod\n" + "\n".join(f"{a},{b}" for a, b in zip(obs, mod)))
    cli_main(["scatter", str(p), "--obs", "obs", "--model", "mod", "-o", str(tmp_path / "s.png")])
    am = tmp_path / "am.csv"
    am.write_text("wl\n" + "\n".join(map(str, sd.annual_maxima())))
    cli_main(["return-period", str(am), "--col", "wl", "--dist", "gumbel", "-o", str(tmp_path / "r.pdf")])
    s = sd.storm(24)
    ts = tmp_path / "ts.csv"
    ts.write_text("time,hs,swan\n" + "\n".join(f"{t},{a},{b}" for t, a, b in zip(s["t"], s["hs"], s["hs_model1"])))
    cli_main(["timeseries", str(ts), "--time", "time", "--cols", "hs:obs,swan", "-o", str(tmp_path / "t.png")])
    assert (tmp_path / "s.png").exists() and (tmp_path / "r.pdf").exists() and (tmp_path / "t.png").exists()
    with pytest.raises(SystemExit):
        cli_main(["scatter", str(p), "--obs", "nope", "--model", "mod", "-o", str(tmp_path / "x.png")])
