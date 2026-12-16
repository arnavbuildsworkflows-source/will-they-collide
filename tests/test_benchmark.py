import pandas as pd

from will_they_collide.benchmark import match, same_elements


def events(*rows):
    return pd.DataFrame(rows, columns=["id1", "id2", "tca", "miss_km", "rel_speed_kms"]).assign(
        tca=lambda d: pd.to_datetime(d.tca, utc=True)
    )


def test_reversed_pair_matches_and_differences_are_reported():
    ours = events((2, 1, "2026-01-01T00:00:03", 1.05, 10.0), (3, 4, "2026-01-02T00:00:00", 2.0, 9.0))
    ref = events((1, 2, "2026-01-01T00:00:00", 1.0, 10.0), (5, 6, "2026-01-01T00:00:00", 1.0, 8.0))
    result = match(ours, ref, tolerance_s=10)
    assert len(result.matched) == 1
    assert result.matched.dt_s.iloc[0] == 3.0
    assert round(result.matched.d_miss_km.iloc[0], 6) == 0.05
    assert list(result.missed.id1) == [5]
    assert list(result.extra.id1) == [3]


def test_outside_time_tolerance_is_not_matched():
    ours = events((1, 2, "2026-01-01T00:00:30", 1.0, 10.0))
    ref = events((1, 2, "2026-01-01T00:00:00", 1.0, 10.0))
    result = match(ours, ref, tolerance_s=10)
    assert (len(result.matched), len(result.missed), len(result.extra)) == (0, 1, 1)


def test_same_elements_needs_both_epochs_to_agree():
    frame = pd.DataFrame(
        {
            "id1": [1, 1], "id2": [2, 2], "dse1": [1.0, 1.0], "dse2": [2.0, 2.5],
            "tca": pd.to_datetime(["2026-01-03T00:00:00"] * 2, utc=True),
        }
    )
    epochs = pd.Series(pd.to_datetime(["2026-01-02T00:00:30", "2026-01-01T00:00:00"], utc=True), [1, 2])
    assert list(same_elements(frame, epochs)) == [True, False]
