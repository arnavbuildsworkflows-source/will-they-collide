import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
from fixtures_omm import row, write

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
import benchmark_socrates as script


def test_report_saves_both_unmatched_lists_and_input_hashes(tmp_path, monkeypatch):
    raw, out = tmp_path / "raw", tmp_path / "out"
    raw.mkdir()
    write(raw / "gp_active_x.csv", row(1, inc=60.0), row(2, inc=100.0))
    (raw / "socrates_x.csv").write_text(
        "NORAD_CAT_ID_1,NORAD_CAT_ID_2,TCA,TCA_RANGE,TCA_RELATIVE_SPEED,DSE_1,DSE_2\n"
        "1,2,2025-12-31T23:30:00.000,1.0,5.0,0.1,0.1\n"
    )
    monkeypatch.setattr(script, "RAW", raw)
    monkeypatch.setattr(script, "OUT", out)
    script.main(0.05)
    missed, extra = (pd.read_csv(out / f"benchmark_{name}.csv") for name in ("missed", "extra"))
    matched = pd.read_csv(out / "benchmark_matched.csv")
    assert len(matched) + len(missed) == 1 and len(extra) >= 1
    hashes = json.loads((out / "benchmark_inputs.json").read_text())
    for name in ("gp_active_x.csv", "socrates_x.csv"):
        assert hashes[name] == hashlib.sha256((raw / name).read_bytes()).hexdigest()
