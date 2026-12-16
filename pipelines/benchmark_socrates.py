"""Screen the archived band population and compare with the archived SOCRATES report."""

import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from will_they_collide.benchmark import match, read_socrates, same_elements
from will_they_collide.events import find_events
from will_they_collide.load import latest_in_band, read_omm

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"


def population() -> pd.DataFrame:
    retrieved = datetime.now(UTC)
    return latest_in_band([read_omm(p, retrieved)[0] for p in sorted(RAW.glob("gp_*.csv"))], 750, 900)


def main(days: float = 7.0) -> None:
    elements = population()
    report = read_socrates(max(RAW.glob("socrates_*.csv")))
    start = report.tca.min().floor("min")
    began = time.time()
    ours = find_events(elements, start, days * 86400, 5.0)
    ids = set(elements.NORAD_CAT_ID)
    reference = report[report.id1.isin(ids) & report.id2.isin(ids)]
    reference = reference[reference.tca <= start + pd.Timedelta(days=days)]
    # SOCRATES screens active satellites against everything, so compare like with like
    active = set(pd.read_csv(max(RAW.glob("gp_active_*.csv"))).NORAD_CAT_ID)
    result = match(ours[ours.id1.isin(active) | ours.id2.isin(active)], reference)
    epochs = elements.set_index("NORAD_CAT_ID").EPOCH
    agreeing = same_elements(result.matched.assign(tca=result.matched.tca_ref), epochs)
    OUT.mkdir(parents=True, exist_ok=True)
    ours.to_csv(OUT / "events.csv", index=False)
    result.matched.to_csv(OUT / "benchmark_matched.csv", index=False)
    result.missed.to_csv(OUT / "benchmark_missed.csv", index=False)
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
    main(*map(float, sys.argv[1:]))
