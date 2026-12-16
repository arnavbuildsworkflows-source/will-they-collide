import hashlib
import sys
from pathlib import Path

import pytest
from fixtures_omm import row, write

from will_they_collide.benchmark import stage_inputs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
import benchmark_socrates as script


def recorded(raw: Path, names) -> Path:
    listing = raw.parent / "hashes.txt"
    listing.write_text("".join(
        f"{hashlib.sha256((raw / n).read_bytes()).hexdigest()} 2026-01-01T00:00:00+00:00 url\n" for n in names
    ))
    return listing


def test_only_the_recorded_files_are_staged(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    for name in ("gp_a.csv", "gp_newer.csv", "socrates_a.csv"):
        (raw / name).write_text(name)
    staged = stage_inputs(recorded(raw, ["gp_a.csv", "socrates_a.csv"]), raw, tmp_path / "stage")
    assert sorted(p.name for p in staged) == ["gp_a.csv", "socrates_a.csv"]
    assert sorted(p.name for p in (tmp_path / "stage").iterdir()) == ["gp_a.csv", "socrates_a.csv"]
    assert (raw / "gp_newer.csv").exists()


def test_a_changed_input_stops_and_names_the_missing_hash(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "gp_a.csv").write_text("x")
    listing = recorded(raw, ["gp_a.csv"])
    expected = listing.read_text().split()[0]
    (raw / "gp_a.csv").write_text("newer snapshot")
    with pytest.raises(ValueError, match=expected):
        stage_inputs(listing, raw, tmp_path / "stage")
    assert not (tmp_path / "stage").exists()


def test_a_staging_folder_with_other_files_is_refused(tmp_path):
    raw, stage = tmp_path / "raw", tmp_path / "stage"
    raw.mkdir()
    stage.mkdir()
    (raw / "gp_a.csv").write_text("x")
    (stage / "gp_other.csv").write_text("y")
    with pytest.raises(ValueError, match="gp_other"):
        stage_inputs(recorded(raw, ["gp_a.csv"]), raw, stage)


def test_earlier_benchmark_results_are_never_overwritten(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "out"
    raw.mkdir()
    out.mkdir()
    write(raw / "gp_active_x.csv", row(1, inc=60.0))
    (raw / "socrates_x.csv").write_text("x")
    (out / "events.csv").write_text("earlier")
    with pytest.raises(FileExistsError):
        script.main(0.05, raw, out)
    assert (out / "events.csv").read_text() == "earlier"


@pytest.mark.parametrize("folder", ["web", "docs"])
def test_benchmark_rows_cannot_go_to_a_public_folder(tmp_path, folder):
    with pytest.raises(ValueError, match="public"):
        script.main(0.05, tmp_path, tmp_path / folder / "bench")
