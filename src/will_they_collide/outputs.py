"""Rebuild every output from a single run."""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

from riskcore.web import require_private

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


def withdraw(paths: list[Path], keep_in: Path | None) -> None:
    """Remove earlier outputs from where they look current; real ones are moved, not deleted."""
    present = [p for p in paths if p.exists()]
    if keep_in is None:
        for path in present:
            path.unlink()
    elif present:
        store = keep_in / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        store.mkdir(parents=True)
        for path in present:
            path.replace(store / f"{path.parent.name}_{path.name}")


def build(
    out: Path, demo: bool, web: Path = ROOT / "web",
    mc_draws: int = DRAWS, loss_draws: int = 200_000,
) -> tuple[dict, dict[str, Path]]:
    folder = out / ("demo" if demo else "production")
    if not demo:
        require_private(folder)
    scene = folder / "scene3_orbit.json"
    # withdraw earlier outputs first, so a failed rebuild cannot pass off stale ones as current
    stale = [folder / "result.json", folder / "memo.pdf", scene]
    if not demo:
        stale.append(web / "scene3_orbit.json")  # earlier versions published real scenes there
    withdraw(stale, None if demo else folder / "previous")
    release = release_version(ROOT, demo)
    result = run(out, demo, mc_draws=mc_draws, loss_draws=loss_draws)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    return result, {
        "result": folder / "result.json",
        "scene": export(result, scene, commit, release),
        "memo": write_memo(result, folder / "memo.pdf"),
    }
