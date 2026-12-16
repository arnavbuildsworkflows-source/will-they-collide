import json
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


def edited(tmp_path, change):
    run(tmp_path, demo=True, mc_draws=100_000, loss_draws=5_000)
    path = tmp_path / "demo" / "result.json"
    result = json.loads(path.read_text())
    change(result)
    path.write_text(json.dumps(result))
    return path


def test_an_empty_realism_sample_shows_unavailable_without_a_plot(tmp_path, monkeypatch):
    def empty(result):
        result["realism"] |= {"n": 0, "n_newer": 0, "share": None, "d2_sample": [], "by_bin": [],
                              "evidence": "insufficient"}

    app = start(edited(tmp_path, empty), monkeypatch)
    assert not app.exception
    assert any("No held-out case" in i.value for i in app.info)
    assert {m.label: m.value for m in app.metric}["Inside 95% bound"] == "n/a"


def test_any_screened_event_can_be_selected(tmp_path, monkeypatch):
    path = edited(tmp_path, lambda result: None)
    events = json.loads(path.read_text())["events"]
    app = start(path, monkeypatch)
    app.selectbox[0].select_index(1).run()
    assert not app.exception
    assert f"{events[1]['pc_2d']:.2e}" in [m.value for m in app.metric]


def test_results_without_the_newer_fields_still_open(tmp_path, monkeypatch):
    def old(result):
        del result["events"], result["event"]["encounter"], result["event"]["tca_precise"]
        for key in ("evidence", "evidence_reason", "by_bin", "n_objects"):
            del result["realism"][key]

    assert not start(edited(tmp_path, old), monkeypatch).exception
