import pandas as pd
import pytest
from fixtures_omm import row, write

from will_they_collide import pipeline
from will_they_collide.periods import split_fixed, within_periods


def at(*days):
    return pd.DatetimeIndex([pd.Timestamp(d, tz="UTC") for d in days])


def history(*days):
    return pd.DataFrame({"NORAD_CAT_ID": 1, "EPOCH": at(*days)})


def test_only_development_and_holdout_epochs_reach_the_residuals():
    kept = within_periods(history(
        "2026-09-14 23:59", "2026-09-15", "2026-11-15 23:59", "2026-11-16", "2026-11-22 23:59",
        "2026-11-23", "2026-12-15 23:59", "2026-12-16", "2027-01-01", "2027-02-28",
    ))
    assert list(kept.EPOCH) == list(at("2026-09-15", "2026-11-15 23:59", "2026-11-23", "2026-12-15 23:59"))


def test_pairs_are_split_by_the_period_holding_both_sets():
    pairs = pd.DataFrame({
        "older": at("2026-10-01", "2026-12-01", "2026-11-15", "2026-12-15"),
        "newer": at("2026-10-02", "2026-12-02", "2026-11-23", "2027-01-01"),
    })
    train, test, cut = split_fixed(pairs)
    assert list(train.index) == [0] and list(test.index) == [1]  # crossing pairs are unused
    assert cut == pd.Timestamp("2026-11-23", tz="UTC")


@pytest.mark.parametrize("day,empty", [("2026-10-01", "holdout"), ("2026-12-01", "development")])
def test_an_empty_period_is_refused_instead_of_splitting_by_share(day, empty):
    pairs = pd.DataFrame({"older": at(day, day), "newer": at(day, day)})
    with pytest.raises(ValueError, match=empty):
        split_fixed(pairs)


def test_a_real_run_passes_no_final_period_set_to_the_residuals_and_waits_one_day(tmp_path, monkeypatch):
    (tmp_path / "history").mkdir()
    write(tmp_path / "gp_x.csv", row(1, inc=60.0))
    days = ["2026-10-01T00:00:00", "2026-11-18T00:00:00", "2027-01-05T00:00:00"]
    write(tmp_path / "history" / "a.csv", *(row(1, inc=60.0, epoch=d) for d in days))
    seen = []
    monkeypatch.setattr(pipeline, "residuals", lambda h: seen.extend(h.EPOCH) or pd.DataFrame({"id": []}))
    elements, _, start, _, _ = pipeline.real_inputs(tmp_path)
    assert seen == list(at("2026-10-01"))
    assert start >= elements.EPOCH.max() + pd.Timedelta(days=1)
