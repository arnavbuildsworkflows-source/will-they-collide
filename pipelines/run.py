"""Rebuild results, scene JSON and memo. `--demo` uses synthetic inputs and needs no data."""

import argparse
from pathlib import Path

from will_they_collide.outputs import build
from will_they_collide.pipeline import ROOT
from will_they_collide.single_export import commit_of, export_single
from will_they_collide.single_memo import write_single_memo
from will_they_collide.single_object import run_single

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    parser.add_argument("--single-object", type=Path, metavar="FILE", help="one object's element-set history")
    parser.add_argument("--partner", type=int, help="catalogue number of the other object (default: closest reported)")
    args = parser.parse_args()
    if args.single_object:
        folder = args.out / "single_object"
        result = run_single(args.single_object, ROOT / "data" / "raw", folder, args.partner)
        print(result["headline"])
        print("memo", write_single_memo(result, folder / "memo.pdf"))
        print("scene", export_single(result, folder / "scene3_orbit.json", commit_of(ROOT)))
        raise SystemExit
    result, paths = build(args.out, args.demo)
    print(result["mode"], result["counts"], "pc", result["event"]["pc_2d"], result["realism"]["rating"])
    for name, path in paths.items():
        print(name, path)
