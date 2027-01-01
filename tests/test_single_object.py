from datetime import UTC, datetime

import numpy as np
import pandas as pd
import pytest
from fixtures_omm import row, write

from will_they_collide import demo
from will_they_collide.analysis import scene_objects
from will_they_collide.events import find_events
from will_they_collide.export import read_scene
from will_they_collide.load import read_omm
from will_they_collide.single_export import export_single
from will_they_collide.single_memo import write_single_memo
from will_they_collide.single_object import (
    lead_table,
    peak_scale,
    reference,
    scale_table,
    study,
)


def test_reissued_epoch_keeps_the_later_row_only_when_asked(tmp_path):
    path = write(tmp_path / "x.csv", row(m=0.0), row(m=1.0))
    frame, removed = read_omm(path, datetime(2026, 1, 3, tzinfo=UTC), keep_last_reissue=True)
    assert frame.MEAN_ANOMALY.tolist() == [1.0] and removed == 1


def test_centred_disc_matches_the_closed_form_at_every_scale():
    rows = scale_table([0.0, 0.0], np.eye(2) * 0.04, 0.1, scales=(0.5, 1.0, 2.0))
    expected = [1 - np.exp(-0.5 * (0.1 / (0.2 * k)) ** 2) for k in (0.5, 1.0, 2.0)]
    assert [r["pc_2d"] for r in rows] == pytest.approx(expected, rel=1e-6)


def test_probability_peaks_where_sigma_is_miss_over_root_two():
    # small disc, isotropic: Pc ~ R^2/(2 s^2) exp(-d^2/(2 s^2)), largest at s = d / sqrt(2)
    peak = peak_scale([1.0, 0.0], np.eye(2) * 0.01, 0.001)
    assert peak["scale"] * 0.1 == pytest.approx(1 / np.sqrt(2), rel=0.02)
    assert peak["pc_2d"] == pytest.approx(0.001**2 / 1.0 * np.exp(-1), rel=0.01)


def test_lead_table_reports_metres_and_skips_manoeuvres():
    cases = pd.DataFrame({"lead_days": [0.5, 0.5, 0.5, 6.0], "radial": [0.001, 0.003, 9.0, 0.0], "along": 0.0,
                          "cross": 0.0, "manoeuvre": [False, False, True, False]})
    first = lead_table(cases)[0]
    assert first["lead_days"] == "0-1" and first["cases"] == 2
    assert first["radial_bias_m"] == pytest.approx(2.0) and first["radial_sd_m"] == pytest.approx(np.sqrt(2))


def test_reference_finds_the_pair_in_either_order(tmp_path):
    path = tmp_path / "s.csv"
    path.write_text("NORAD_CAT_ID_1,NORAD_CAT_ID_2,TCA,TCA_RANGE,TCA_RELATIVE_SPEED,MAX_PROB\n"
                    "5,7,2026-01-01 00:00:00.000,2.0,10.0,1e-6\n7,5,2026-01-02 00:00:00.000,0.5,11.0,1e-4\n")
    assert reference(path, 5, 7)["miss_km"] == 0.5
    assert reference(path, 5, 8) is None and reference(tmp_path / "none.csv", 5, 7) is None


def test_study_runs_end_to_end_on_synthetic_inputs(tmp_path):
    elements = demo.elements()
    event = find_events(elements, demo.EPOCH + pd.Timedelta(days=1), 3600.0, 5.0).sort_values("miss_km").iloc[0]
    pair = elements[elements.NORAD_CAT_ID.isin([event.id1, event.id2])]
    cases = demo.residual_history().assign(id=int(event.id1), older=lambda d: d.newer)
    cases["lead_days"] = np.resize(np.linspace(0.1, 6.9, 50), len(cases))
    result = study(cases, pair, int(event.id1), mc_draws=200_000)
    sides = {side["id"]: side for side in result["event"]["covariance"]}
    assert sides[int(event.id1)]["bias_removed"] and not sides[int(event.id2)]["bias_removed"]
    assert sides[int(event.id2)]["source"].startswith("borrowed")
    assert 0 <= result["event"]["pc_2d"] <= 1 and result["realism"]["objects"] == 1
    assert [r["scale"] for r in result["event"]["scale_sensitivity"]][2] == 1.0
    assert result["event"]["peak"]["pc_2d"] >= result["event"]["pc_2d"]
    result |= {"source": "SYNTHETIC", "reference": None, "object": {
        "id": int(event.id1), "element_sets": 10, "first_epoch": "2026-01-01T00", "last_epoch": "2026-02-01T00"}}
    assert write_single_memo(result, tmp_path / "memo.pdf").read_bytes().count(b"/Type /Page\n") == 2
    result |= {"generated": "2026-01-02T00:00:00Z", "epoch": result["event"]["screened_from"], "headline": "x",
               "objects": scene_objects(elements, demo.EPOCH, [int(event.id1), int(event.id2)])}
    result["event"]["mc_agrees"] = True
    scene = read_scene(export_single(result, tmp_path / "scene3_orbit.json", "abc1234"))
    assert scene["meta"]["schema"] == "scene3_orbit/1.2" and "insurance" not in scene
    assert scene["scope"]["featured_covariance"] == ["object", "borrowed"]
    assert len(scene["event"]["approach"]) == 31 and scene["objects"][0]["id"] in (int(event.id1), int(event.id2))
    assert scene["event"]["scale_sensitivity"][2]["pc_2d"] == scene["event"]["pc_2d"]
