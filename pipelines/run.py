"""Rebuild results, scene JSON and memo. `--demo` uses synthetic inputs and needs no data."""

import argparse
from pathlib import Path

from will_they_collide.outputs import build
from will_they_collide.pipeline import ROOT

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    result, paths = build(args.out, args.demo)
    print(result["mode"], result["counts"], "pc", result["event"]["pc_2d"], result["realism"]["rating"])
    for name, path in paths.items():
        print(name, path)
