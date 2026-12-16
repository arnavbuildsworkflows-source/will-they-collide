from pathlib import Path

from streamlit.testing.v1 import AppTest

from will_they_collide.pipeline import run

APP = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"


def start(path, monkeypatch) -> AppTest:
    monkeypatch.setenv("WTC_RESULT", str(path))
    return AppTest.from_file(str(APP), default_timeout=60).run()


def test_event_view_shows_probability_and_synthetic_label(tmp_path, monkeypatch):
    result = run(tmp_path, demo=True, mc_draws=100_000, loss_draws=5_000)
    app = start(tmp_path / "demo" / "result.json", monkeypatch)
    assert not app.exception
    assert any("SYNTHETIC" in w.value for w in app.warning)
    assert f"{result['event']['pc_2d']:.2e}" in [m.value for m in app.metric]


def test_missing_result_explains_how_to_build_it(tmp_path, monkeypatch):
    app = start(tmp_path / "none.json", monkeypatch)
    assert not app.exception and "pipelines/run.py" in app.error[0].value


def test_realism_view_reports_share_and_rating(tmp_path, monkeypatch):
    result = run(tmp_path, demo=True, mc_draws=100_000, loss_draws=5_000)
    app = start(tmp_path / "demo" / "result.json", monkeypatch)
    values = {m.label: m.value for m in app.metric}
    assert values["Inside 95% bound"] == f"{result['realism']['share']:.1%}"
    assert values["Rating"] == result["realism"]["rating"]


def test_fleet_view_shows_base_and_stress_and_labels_assumptions(tmp_path, monkeypatch):
    result = run(tmp_path, demo=True, mc_draws=100_000, loss_draws=5_000)
    app = start(tmp_path / "demo" / "result.json", monkeypatch)
    table = app.table[0].value
    assert table.loc["stress", "expected loss"] == f"{result['insurance']['stress']['el']:,.0f}"
    assert any("assumed" in i.value for i in app.info)
    assert not app.exception
