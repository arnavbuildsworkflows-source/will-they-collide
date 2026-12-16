"""Propose which objects to request history for. Reads only checksum-matched archived files.

ID lists are derived from CelesTrak data, whose redistribution terms are unconfirmed, so they
are written to a gitignored folder. The seed, checksums and counts reproduce them.
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from riskcore.web import require_private

from will_they_collide.benchmark import input_hashes, read_socrates, stage_inputs
from will_they_collide.load import read_omm
from will_they_collide.sampling import SUB_BANDS, draw, frame, targeted

ROOT = Path(__file__).resolve().parents[1]
RAW, LISTING = ROOT / "data" / "raw", ROOT / "docs" / "benchmark_inputs.txt"
OUT = ROOT / "data" / "processed" / "sampling"
SEED = 20261215
KINDS = {"active": "payload", "fengyun1c": "debris", "iridium33": "debris", "cosmos2251": "debris"}
PER_REQUEST = 100  # CelesTrak archive limit on objects


def main(
    raw: Path = RAW, listing: Path = LISTING, out: Path = OUT,
    representative: int = 150, close: int = 50, seed: int = SEED,
) -> None:
    require_private(out)
    if (Path(out) / "design.json").exists():
        raise FileExistsError(f"{out} already holds a sample; choose another --out")
    staged = stage_inputs(listing, raw, Path(out) / "inputs")
    retrieved = datetime.now(UTC)
    groups: dict[str, list] = {}
    for group, kind in KINDS.items():
        path = next(p for p in staged if p.name.startswith(f"gp_{group}_"))
        groups.setdefault(kind, []).append(read_omm(path, retrieved)[0])
    latest = {
        kind: pd.concat(files).sort_values("EPOCH").drop_duplicates("NORAD_CAT_ID", keep="last")
        for kind, files in groups.items()
    }
    people = frame(latest)
    sample = draw(people, representative, seed)
    report = read_socrates(next(p for p in staged if p.name.startswith("socrates_")))
    members = set(people.id)
    report = report[report.id1.isin(members) & report.id2.isin(members)]
    others = targeted(report, set(sample.id), members, close)

    lists = {"representative_ids.txt": list(sample.id), "targeted_ids.txt": others}
    # request files: representative and targeted objects are never mixed in one request
    for name, ids in list(lists.items()):
        parts = [ids[i : i + PER_REQUEST] for i in range(0, len(ids), PER_REQUEST)]
        if len(parts) > 1:
            lists |= {name.replace(".txt", f"_{k}.txt"): part for k, part in enumerate(parts, 1)}
    for name, ids in lists.items():
        (Path(out) / name).write_text(",".join(str(i) for i in ids) + "\n")
    sample.to_csv(Path(out) / "representative_design.csv", index=False)

    sizes, taken = people.groupby("stratum").size(), sample.groupby("stratum").size()
    strata = [
        {"stratum": s, "frame": int(sizes[s]), "sampled": int(taken[s]),
         "probability": float(taken[s] / sizes[s]), "weight": float(sizes[s] / taken[s])}
        for s in sizes.index
    ]
    design = {
        "seed": seed, "frame_size": len(people), "sub_bands_km": SUB_BANDS,
        "inclusion": "latest element set per object with mean altitude a - 6378.135 km inside the band; "
        "type is the source group (active = payload, three fragmentation clouds = debris)",
        "inputs": input_hashes(staged), "strata": strata, "targeted": len(others),
        "lists": input_hashes([Path(out) / name for name in lists]),
    }
    (Path(out) / "design.json").write_text(json.dumps(design, indent=1))
    print(pd.DataFrame(strata).to_string(index=False))
    print(f"frame {len(people)}  representative {len(sample)}  targeted {len(others)}  seed {seed}")
    for name, digest in design["lists"].items():
        print(digest, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    main(args.raw, LISTING, args.out)
