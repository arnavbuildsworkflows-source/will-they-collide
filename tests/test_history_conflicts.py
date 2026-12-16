import pytest
from fixtures_omm import row, write

from will_they_collide.pipeline import real_inputs


def test_conflicting_history_records_across_files_stop_the_run(tmp_path):
    (tmp_path / "history").mkdir()
    write(tmp_path / "gp_x.csv", row(1, inc=60.0))
    write(tmp_path / "history" / "a.csv", row(1, inc=60.0))
    write(tmp_path / "history" / "b.csv", row(1, inc=61.0))
    with pytest.raises(ValueError, match="conflicting"):
        real_inputs(tmp_path)


def test_history_for_an_object_outside_the_sample_lists_stops_the_run(tmp_path):
    raw, lists = tmp_path / "raw", tmp_path / "processed" / "sampling"
    (raw / "history").mkdir(parents=True)
    lists.mkdir(parents=True)
    (lists / "representative_ids.txt").write_text("1\n")
    (lists / "targeted_ids.txt").write_text("2\n")
    write(raw / "gp_x.csv", row(1, inc=60.0))
    write(raw / "history" / "a.csv", row(1, inc=60.0), row(3, inc=61.0))
    with pytest.raises(ValueError, match="sample lists"):
        real_inputs(raw)
