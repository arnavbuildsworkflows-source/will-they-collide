import hashlib
import json
import sys
from pathlib import Path

import pytest
from fixtures_omm import row, write

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
import sample_history as script

GROUPS = ("active", "fengyun1c", "iridium33", "cosmos2251")


def snapshot(tmp_path):
    """SYNTHETIC files named like the archived ones."""
    raw = tmp_path / "raw"
    raw.mkdir()
    for start, group in zip((100, 200, 300, 400), GROUPS):
        write(raw / f"gp_{group}_x.csv", *(row(start + i, inc=60.0 + i) for i in range(6)))
    pairs = "".join(f"{100 + i},{200 + i},2025-12-31T23:30:00.000,{i + 1}.0,5.0,0.1,0.1\n" for i in range(6))
    (raw / "socrates_x.csv").write_text(
        "NORAD_CAT_ID_1,NORAD_CAT_ID_2,TCA,TCA_RANGE,TCA_RELATIVE_SPEED,DSE_1,DSE_2\n" + pairs)
    listing = tmp_path / "hashes.txt"
    listing.write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}\n" for p in raw.iterdir()))
    return raw, listing


def test_lists_are_disjoint_recorded_and_never_replaced(tmp_path):
    raw, listing = snapshot(tmp_path)
    out = tmp_path / "private"
    script.main(raw, listing, out, representative=8, close=4, seed=1)
    lists = {p.stem: [int(x) for x in p.read_text().split(",")] for p in out.glob("*ids*.txt")}
    chosen = lists["representative_ids"]
    assert len(chosen) == 8 and len(lists["targeted_ids"]) == 4
    assert not set(chosen) & set(lists["targeted_ids"])
    design = json.loads((out / "design.json").read_text())
    assert design["seed"] == 1 and len(design["inputs"]) == 5
    assert sum(s["sampled"] for s in design["strata"]) == 8
    assert sum(s["frame"] for s in design["strata"]) == design["frame_size"] == 24
    digest = hashlib.sha256((out / "representative_ids.txt").read_bytes()).hexdigest()
    assert design["lists"]["representative_ids.txt"] == digest
    with pytest.raises(FileExistsError):
        script.main(raw, listing, out, representative=8, close=4, seed=2)


def test_id_lists_cannot_be_written_to_a_committed_folder(tmp_path):
    raw, listing = snapshot(tmp_path)
    with pytest.raises(ValueError, match="public"):
        script.main(raw, listing, tmp_path / "docs" / "ids")
