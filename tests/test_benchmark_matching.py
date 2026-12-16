import itertools

import numpy as np
import pandas as pd
import pytest

from will_they_collide.benchmark import match, same_elements

T0 = pd.Timestamp("2026-01-01", tz="UTC")


def events(seconds, id1=1, id2=2, **extra):
    return pd.DataFrame(
        {"id1": id1, "id2": id2, "tca": T0 + pd.to_timedelta(seconds, unit="s"),
         "miss_km": 1.0, "rel_speed_kms": 8.0, **extra}
    )


def swap(frame):
    pairs = {"id1": "id2", "id2": "id1", "dse1": "dse2", "dse2": "dse1"}
    return frame.rename(columns=pairs)[list(frame.columns)]


@pytest.mark.parametrize("flip_ours,flip_ref", list(itertools.product([False, True], repeat=2)))
def test_swapping_objects_with_their_fields_changes_no_statistic(flip_ours, flip_ref):
    ours, ref = events([0], 10, 20), events([1], 20, 10, dse1=1.0, dse2=2.0)
    epochs = pd.Series({20: T0 - pd.Timedelta(days=1), 10: T0 - pd.Timedelta(days=2)})
    ours, ref = swap(ours) if flip_ours else ours, swap(ref) if flip_ref else ref
    result = match(ours, ref)
    assert len(result.matched) == 1 and result.matched.dt_s.iloc[0] == -1.0
    assert same_elements(result.matched.assign(tca=result.matched.tca_ref), epochs).all()
    assert same_elements(ref, epochs).all()


def test_each_pair_gets_the_largest_matching():
    result = match(events([0, 6]), events([1, 12]), tolerance_s=10)
    assert sorted(result.matched.dt_s) == [-6.0, -1.0]


def test_total_time_error_breaks_ties_between_largest_matchings():
    result = match(events([0, 4]), events([3, 5]), tolerance_s=10)
    assert result.matched.dt_s.abs().sum() == 4.0  # 0 with 3 and 4 with 5, not 5 + 1


def test_tolerance_boundary_is_inclusive():
    assert len(match(events([10]), events([0]), tolerance_s=10).matched) == 1
    assert len(match(events([10.001]), events([0]), tolerance_s=10).matched) == 0


def test_row_order_is_irrelevant_and_totals_reconcile():
    rng = np.random.default_rng(3)
    ours = pd.concat([events(rng.integers(0, 80, 9), 1, 2), events([5, 500], 3, 4)])
    ref = pd.concat([events(rng.integers(0, 80, 7), 2, 1), events([900], 3, 4)])
    first = match(ours, ref)
    second = match(ours.sample(frac=1, random_state=1), ref.sample(frac=1, random_state=2))
    for name in ("matched", "missed", "extra"):
        one, two = (getattr(r, name).reset_index(drop=True) for r in (first, second))
        pd.testing.assert_frame_equal(one, two)
    assert len(first.matched) + len(first.missed) == len(ref)
    assert len(first.matched) + len(first.extra) == len(ours)
