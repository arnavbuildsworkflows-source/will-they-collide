from datetime import datetime, timezone

import pytest
from fixtures_omm import row, write

from will_they_collide.load import read_omm

RETRIEVED = datetime(2026, 1, 3, tzinfo=timezone.utc)


def test_keeps_two_epochs_and_flags_exact_duplicate(tmp_path):
    a = row(epoch="2026-01-01T00:00:00.000000")
    b = row(epoch="2026-01-02T00:00:00.000000")
    frame, duplicates = read_omm(write(tmp_path / "x.csv", a, b, a), RETRIEVED)
    assert list(frame.NORAD_CAT_ID) == [100001, 100001]
    assert duplicates == 1
    assert str(frame.EPOCH.iloc[0]) == "2026-01-01 00:00:00+00:00"
    assert frame.retrieved.iloc[0] == RETRIEVED


@pytest.mark.parametrize("bad", [row(n=""), row(n="abc"), row(epoch="not-a-date"), row(n=-1)])
def test_rejects_corrupt_records(tmp_path, bad):
    with pytest.raises(ValueError):
        read_omm(write(tmp_path / "x.csv", row(), bad), RETRIEVED)


def test_conflicting_records_for_one_epoch_raise(tmp_path):
    with pytest.raises(ValueError, match="conflicting"):
        read_omm(write(tmp_path / "x.csv", row(m=0.0), row(m=1.0)), RETRIEVED)
