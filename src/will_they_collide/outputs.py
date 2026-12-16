"""Rebuild every output from a single run."""

import subprocess
from pathlib import Path

from will_they_collide.crosscheck import DRAWS
from will_they_collide.export import export
from will_they_collide.memo import write_memo
from will_they_collide.pipeline import ROOT, run


def release_version(root: Path, demo: bool) -> str:
    """The exact git tag, or "unreleased". Real runs need a committed tree."""
    if demo:
        return "demo"

    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    if git("status", "--porcelain"):
        raise RuntimeError("commit all changes before a real-data run")
    return git("tag", "--points-at", "HEAD").split("\n")[0] or "unreleased"


def build(
    out: Path, demo: bool, web: Path = ROOT / "web",
    mc_draws: int = DRAWS, loss_draws: int = 200_000,
) -> tuple[dict, dict[str, Path]]:
    folder = out / ("demo" if demo else "production")
    scene = (folder if demo else web) / "scene3_orbit.json"
    # withdraw earlier outputs first, so a failed rebuild cannot pass off stale ones as current
    for path in (folder / "result.json", folder / "memo.pdf", scene):
        path.unlink(missing_ok=True)
    release = release_version(ROOT, demo)
    result = run(out, demo, mc_draws=mc_draws, loss_draws=loss_draws)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    return result, {
        "result": folder / "result.json",
        "scene": export(result, scene, commit, release),
        "memo": write_memo(result, folder / "memo.pdf"),
    }
