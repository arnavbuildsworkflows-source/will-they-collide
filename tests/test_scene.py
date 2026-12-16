import numpy as np
import pandas as pd
import pytest
from fixtures_omm import row, write

from will_they_collide.events import find_events
from will_they_collide.load import read_omm
from will_they_collide.scene import approach, ellipse, elements_from_state


@pytest.mark.parametrize("e,i,raan,argp,nu", [(0.1, 51.6, 40.0, 70.0, 100.0), (0.01, 98.0, 300.0, 250.0, 310.0)])
def test_elements_from_a_constructed_state(e, i, raan, argp, nu):
    a, mu = 7200.0, 398600.8
    i_, raan_, argp_, nu_ = np.radians([i, raan, argp, nu])

    def rz(x):
        return np.array([[np.cos(x), -np.sin(x), 0], [np.sin(x), np.cos(x), 0], [0, 0, 1]])

    rx = np.array([[1, 0, 0], [0, np.cos(i_), -np.sin(i_)], [0, np.sin(i_), np.cos(i_)]])
    q = rz(raan_) @ rx @ rz(argp_)
    p = a * (1 - e**2)
    r = q @ (p / (1 + e * np.cos(nu_)) * np.array([np.cos(nu_), np.sin(nu_), 0]))
    v = q @ (np.sqrt(mu / p) * np.array([-np.sin(nu_), e + np.cos(nu_), 0]))
    anomaly = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu_ / 2))
    mean = np.degrees(anomaly - e * np.sin(anomaly)) % 360
    got = elements_from_state(r, v)
    expected = {"a_km": a, "e": e, "i_deg": i, "raan_deg": raan, "argp_deg": argp, "M0_deg": mean}
    assert got == pytest.approx(expected, rel=1e-6)


def test_approach_ends_at_the_miss_distance(tmp_path):
    rows = [row(1, inc=60.0), row(2, inc=100.0)]
    elements, _ = read_omm(write(tmp_path / "x.csv", *rows), pd.Timestamp("2026-01-01", tz="UTC"))
    found = find_events(elements, pd.Timestamp("2025-12-31T23:30Z"), 3600, 5.0).iloc[0]
    steps = approach(elements.iloc[0], elements.iloc[1], found.tca)
    assert [s["t_s"] for s in steps] == list(range(-1800, 1, 60))
    last = np.subtract(steps[-1]["secondary"], steps[-1]["primary"])
    assert np.linalg.norm(last) == pytest.approx(found.miss_km, abs=1e-3)


def test_ellipse_of_a_diagonal_covariance():
    got = ellipse(np.diag([1.0, 4.0]))  # 95% chi-square(2) quantile is -2 ln 0.05
    k = np.sqrt(-2 * np.log(0.05))
    assert got["a_km"] == pytest.approx(2 * k) and got["b_km"] == pytest.approx(k)
    assert got["rot_deg"] == pytest.approx(90.0)
