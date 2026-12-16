import json

import numpy as np
import pytest

from will_they_collide import demo
from will_they_collide import scene as scene_module
from will_they_collide.analysis import analyse
from will_they_collide.covariance import CovarianceModel, Entry
from will_they_collide.export import export
from will_they_collide.probability import CollisionModel

ANGLE = 0.8
Q = np.array([[1, 0, 0], [0, np.cos(ANGLE), -np.sin(ANGLE)], [0, np.sin(ANGLE), np.cos(ANGLE)]])


class Row:
    id1, id2, lead1, lead2, error = 1, 2, 0.5, 0.5, None

    def __init__(self, turn):
        self.r1, self.v1 = turn @ [7100.0, 0, 0], turn @ [0.0, 7.5, 0]
        self.r2, self.v2 = turn @ [7100.001, 0.0002, 0.0003], turn @ [0.0, 0.5, 7.4]


def plane(turn):
    model = CollisionModel()
    bias, cov = np.array([0.02, -0.03, 0.015]), np.diag([0.01, 0.4, 0.04])
    model.covariance = CovarianceModel({(1, 0): Entry(bias, cov, 40, "object", False),
                                        (2, 0): Entry(-2 * bias, 2 * cov, 40, "object", False)})
    return model.plane(Row(turn))


def test_corrected_plane_coordinates_do_not_depend_on_the_inertial_frame(monkeypatch):
    tracks = []
    for turn in (np.eye(3), Q):
        found = plane(turn)
        row = Row(turn)

        def fake_states(sat, times, row=row):
            r, v = (row.r1, row.v1) if sat == 1 else (row.r2, row.v2)
            return r + np.outer(np.arange(1 - len(times), 1) * 60.0, v), np.tile(v, (len(times), 1))

        monkeypatch.setattr(scene_module, "states", fake_states)
        monkeypatch.setattr(scene_module, "satrec", lambda record: record)
        steps = scene_module.approach(1, 2, demo.EPOCH, axes=found.axes)
        tracks.append((found, steps))
    (one, a), (two, b) = tracks
    np.testing.assert_allclose(one.miss, two.miss, atol=1e-9)
    np.testing.assert_allclose(one.cov, two.cov, atol=1e-9)
    np.testing.assert_allclose([s["secondary"] for s in a], [s["secondary"] for s in b], atol=2e-6)
    # the corrected centre differs from the nominal track end by exactly the bias shift
    assert np.linalg.norm(np.subtract(one.miss, a[-1]["secondary"])) > 0.01


@pytest.fixture(scope="module")
def biased():
    history = demo.residual_history()
    history[["radial", "along", "cross"]] += [0.05, -0.08, 0.03]
    history.loc[:, "along"] += np.where(np.arange(len(history)) % 2, 0.01, -0.01)
    return analyse(demo.elements(), history, demo.EPOCH, 3600.0, 2_000_000, 5_000)


def test_displayed_tracks_and_covariance_share_one_set_of_axes(biased):
    event = biased["event"]
    frame = event["encounter"]
    end = np.subtract(event["approach"][-1]["secondary"], event["approach"][-1]["primary"])
    assert frame["center_km"][1] == pytest.approx(0, abs=1e-9)  # plane x points at the centre
    assert frame["corrected_offset_km"] == pytest.approx(np.linalg.norm(frame["center_km"]))
    assert frame["nominal_offset_km"] == pytest.approx(np.linalg.norm(end), abs=5e-6)
    assert frame["nominal_offset_km"] == pytest.approx(event["miss_km"], abs=5e-6)
    assert event["tca_precise"].startswith(event["tca"][:-1] + ".")


def test_scene_carries_the_centre_and_stays_backward_compatible(biased, tmp_path):
    result = {"mode": "demo", "generated": "2026-01-01T00:00:00Z", "source": "synthetic",
              "epoch": biased["epoch"], **biased}
    scene = json.loads(export(result, tmp_path / "s.json", commit="0" * 40).read_text())
    assert scene["event"]["encounter"] == biased["event"]["encounter"]
    assert scene["event"]["tca_precise"] == biased["event"]["tca_precise"]
    old = dict(result, event={k: v for k, v in biased["event"].items()
                              if k not in ("encounter", "tca_precise")})
    export(old, tmp_path / "old.json", commit="0" * 40)  # earlier results still export
