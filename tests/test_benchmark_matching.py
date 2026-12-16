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


@pytest.mark.parametrize("flip_ours,flip_ref", itertools.product([False, True], repeat=2))
def test_swapping_objects_with_their_fields_changes_no_statistic(flip_ours, flip_ref):
    ours, ref = events([0], 10, 20), events([1], 20, 10, dse1=1.0, dse2=2.0)
    epochs = pd.Series({20: T0 - pd.Timedelta(days=1), 10: T0 - pd.Timedelta(days=2)})
    ours, ref = swap(ours) if flip_ours else ours, swap(ref) if flip_ref else ref
    result = match(ours, ref)
    assert len(result.matched) == 1 and result.matched.dt_s.iloc[0] == -1.0
    assert same_elements(result.matched.assign(tca=result.matched.tca_ref), epochs).all()
    assert same_elements(ref, epochs).all()
