"""Rebuild the canonical results. `--demo` uses synthetic inputs and needs no data."""

import argparse
from pathlib import Path

from will_they_collide.pipeline import ROOT, run

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    result = run(args.out, args.demo)
    print(result["mode"], result["counts"], "pc", result["event"]["pc_2d"], result["realism"]["rating"])
