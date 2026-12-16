import numpy as np
import pandas as pd
import pytest
from test_covariance import synthetic

from will_they_collide import demo
from will_they_collide.analysis import analyse, event_table
from will_they_collide.events import find_events
from will_they_collide.probability import CollisionModel

FAST = {
    "id1": 1, "id2": 2, "lead1": 0.5, "lead2": 0.5,
    "r1": np.array([7100.0, 0, 0]), "v1": np.array([0.0, 7.5, 0]),
    "r2": np.array([7100.02, 0, 0]), "v2": np.array([0.0, -7.5, 0]),
}
BAD = {
    "slow_relative_velocity": {"v2": np.array([0.0, 7.49, 0])},
    "no_forecast_lead": {"lead1": np.nan},
    "no_covariance": {"lead1": 6.0},
    "propagation_error": {"r1": np.full(3, np.nan), "error": "propagation_error"},
}


def test_valid_events_survive_and_the_rest_carry_reasons():
    X = pd.DataFrame([FAST] + [FAST | change for change in BAD.values()])
    model = CollisionModel().fit(synthetic(100))
    scored = model.score(X)
    assert scored.pc_2d.iloc[0] > 0 and pd.isna(scored.reason.iloc[0])
    assert scored.pc_2d.iloc[1:].isna().all()
    assert list(scored.reason.iloc[1:]) == list(BAD)
    pd.testing.assert_series_equal(model.predict(X), scored.pc_2d)


def test_a_batch_with_nothing_scorable_is_unavailable_not_zero():
    X = pd.DataFrame([FAST | change for change in BAD.values()])
    scored = CollisionModel().fit(synthetic(100)).score(X)
    assert scored.pc_2d.isna().all() and scored.reason.notna().all()


def test_run_with_nothing_scorable_names_the_reasons():
    history = demo.residual_history(200).assign(lead_days=6.0)
    with pytest.raises(ValueError, match="no_covariance: [0-9]+"):
        analyse(demo.elements().head(4), history, demo.EPOCH, 3600.0, 1000, 100)


def test_propagation_failure_marks_the_event_only(monkeypatch):
    import will_they_collide.analysis as analysis

    real = analysis.states

    def fail_for_one(sat, times):
        if sat.satnum == 100003:
            raise ValueError("SGP4 error 6")
        return real(sat, times)

    monkeypatch.setattr(analysis, "states", fail_for_one)
    events = pd.DataFrame(
        {"id1": [100001, 100003], "id2": [100002, 100004], "tca": [demo.EPOCH + pd.Timedelta(hours=1)] * 2}
    )
    table = event_table(demo.elements().head(4), events)
    assert list(table.error.fillna("")) == ["", "propagation_error"]


def test_closest_approach_endpoint_flag_reaches_the_events():
    elements = demo.elements().head(2)
    whole = find_events(elements, demo.EPOCH - pd.Timedelta(minutes=10), 1200.0, 5.0)
    assert not whole.at_endpoint.any()
    best = whole.iloc[whole.miss_km.argmin()]
    cut = find_events(elements, demo.EPOCH - pd.Timedelta(minutes=10),
                      (best.tca - demo.EPOCH + pd.Timedelta(minutes=10)).total_seconds() - 0.05, 5.0)
    assert cut.at_endpoint.any()


def test_one_unpropagatable_scene_object_is_skipped(monkeypatch):
    import will_they_collide.analysis as analysis

    real = analysis.states

    def fail_for_one(sat, times):
        if sat.satnum == 100003:
            raise ValueError("SGP4 error 6")
        return real(sat, times)

    monkeypatch.setattr(analysis, "states", fail_for_one)
    objects = analysis.scene_objects(demo.elements().head(4), demo.EPOCH, [100001, 100002])
    assert [o["id"] for o in objects] == [100001, 100002, 100004]


def test_memo_states_how_many_events_are_unavailable_and_why():
    from will_they_collide.memo import findings

    result = analyse(demo.elements().head(4), demo.residual_history(200), demo.EPOCH, 3600.0, 1000, 100)
    result["counts"] |= {"events_without_probability": {"slow_relative_velocity": 3},
                         "events_at_window_endpoint": 2}
    text = " ".join(f.number for f in findings(result))
    assert "slow_relative_velocity: 3" in text and "2 at a screening-window endpoint" in text
