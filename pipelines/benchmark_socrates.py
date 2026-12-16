"""Screen the archived band population and compare with the archived SOCRATES report.

With --inputs, only the files matching the recorded checksums are copied to <out>/inputs and
used. Results are row level and private: they never go to a public folder or replace earlier ones.
"""

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from riskcore.web import require_private

from will_they_collide.benchmark import (
    input_hashes,
    match,
    read_socrates,
    same_elements,
    stage_inputs,
)
from will_they_collide.events import find_events
from will_they_collide.load import latest_in_band, read_omm

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"


def population(raw: Path) -> pd.DataFrame:
    retrieved = datetime.now(UTC)
    return latest_in_band([read_omm(p, retrieved)[0] for p in sorted(raw.glob("gp_*.csv"))], 750, 900)


def main(days: float = 7.0, raw: Path | None = None, out: Path | None = None) -> None:
    raw, out = Path(raw or RAW), Path(out or OUT)
    require_private(out)
    earlier = sorted(p.name for p in out.glob("*") if p.name == "events.csv" or p.name.startswith("benchmark_"))
    if earlier:
        raise FileExistsError(f"{out} already holds results ({', '.join(earlier)}); choose another --out")
    elements = population(raw)
    socrates, active_file = max(raw.glob("socrates_*.csv")), max(raw.glob("gp_active_*.csv"))
    report = read_socrates(socrates)
    start = report.tca.min().floor("min")
    began = time.time()
    ours = find_events(elements, start, days * 86400, 5.0)
    ids = set(elements.NORAD_CAT_ID)
    reference = report[report.id1.isin(ids) & report.id2.isin(ids)]
    reference = reference[reference.tca <= start + pd.Timedelta(days=days)]
    # SOCRATES screens active satellites against everything, so compare like with like
    active = set(pd.read_csv(active_file).NORAD_CAT_ID)
    result = match(ours[ours.id1.isin(active) | ours.id2.isin(active)], reference)
    epochs = elements.set_index("NORAD_CAT_ID").EPOCH
    agreeing = same_elements(result.matched.assign(tca=result.matched.tca_ref), epochs)
    out.mkdir(parents=True, exist_ok=True)
    ours.to_csv(out / "events.csv", index=False)
    result.matched.to_csv(out / "benchmark_matched.csv", index=False)
    result.missed.to_csv(out / "benchmark_missed.csv", index=False)
    result.extra.to_csv(out / "benchmark_extra.csv", index=False)
    hashes = input_hashes([*sorted(raw.glob("gp_*.csv")), socrates])
    (out / "benchmark_inputs.json").write_text(json.dumps(hashes, indent=1))
    print(f"objects {len(elements)}  start {start}  days {days}  seconds {time.time() - began:.0f}")
    print(f"ours {len(ours)}  socrates {len(reference)}  matched {len(result.matched)}")
    print(f"missed {len(result.missed)}  extra {len(result.extra)}")
    print(f"matched with element epochs within 100 s of rounded days-since-epoch {agreeing.sum()}; "
          f"missed {same_elements(result.missed, epochs).sum()} (approximate agreement only)")
    if agreeing.any():
        print(result.matched[agreeing][["dt_s", "d_miss_km", "d_speed_kms"]].abs().max())
    for column in ["dt_s", "d_miss_km", "d_speed_kms"]:
        print(column, result.matched[column].abs().quantile([0.5, 0.95, 1.0]).round(4).to_dict())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("days", nargs="?", type=float, default=7.0)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--inputs", type=Path, help="file of recorded SHA-256 checksums")
    args = parser.parse_args()
    raw = args.raw
    if args.inputs:
        require_private(args.out)
        raw = args.out / "inputs"
        stage_inputs(args.inputs, args.raw, raw)
    main(args.days, raw, args.out)
