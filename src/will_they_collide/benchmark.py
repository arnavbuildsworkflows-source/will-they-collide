"""Match screened events against a dated SOCRATES report."""

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment


@dataclass(frozen=True)
class Benchmark:
    matched: pd.DataFrame
    missed: pd.DataFrame  # in the reference only
    extra: pd.DataFrame  # ours only


def _keyed(events: pd.DataFrame) -> pd.DataFrame:
    """Add an unordered pair key; the rows keep their own object order and fields."""
    ids = events[["id1", "id2"]]
    keyed = events.assign(low=ids.min(axis=1), high=ids.max(axis=1))
    order = ["low", "high", "tca", "miss_km", "rel_speed_kms", "id1"]
    return keyed.sort_values(order, kind="stable").reset_index(drop=True)


def _assign(candidates: pd.DataFrame, tolerance_s: float) -> pd.DataFrame:
    """Largest one-to-one matching for one pair; least total time error among those."""
    errors = candidates.pivot(index="index", columns="index_ref", values="dt_s").abs().to_numpy()
    rows, columns = candidates["index"].unique(), candidates["index_ref"].unique()
    rows.sort()
    columns.sort()
    # one infeasible assignment costs more than any number of feasible ones
    penalty = (min(errors.shape) + 1) * tolerance_s + 1
    i, j = linear_sum_assignment(np.where(errors <= tolerance_s, errors, penalty))
    keep = errors[i, j] <= tolerance_s
    chosen = pd.MultiIndex.from_arrays([rows[i[keep]], columns[j[keep]]])
    return candidates[pd.MultiIndex.from_frame(candidates[["index", "index_ref"]]).isin(chosen)]


def match(ours: pd.DataFrame, reference: pd.DataFrame, tolerance_s: float = 10.0) -> Benchmark:
    """In `matched`, id1 and id2 (with dse1, dse2) keep the reference row's order.

    Our own order is in id1_ours and id2_ours.
    """
    ours, reference = _keyed(ours), _keyed(reference)
    left = ours.rename(columns={"id1": "id1_ours", "id2": "id2_ours"}).reset_index()
    pairs = left.merge(reference.reset_index(), on=["low", "high"], suffixes=("", "_ref"))
    pairs["dt_s"] = (pairs.tca - pairs.tca_ref).dt.total_seconds()
    chosen = [_assign(group, tolerance_s) for _, group in pairs.groupby(["low", "high"])]
    pairs = pd.concat(chosen) if chosen else pairs
    pairs["d_miss_km"] = pairs.miss_km - pairs.miss_km_ref
    pairs["d_speed_kms"] = pairs.rel_speed_kms - pairs.rel_speed_kms_ref
    return Benchmark(
        matched=pairs.drop(columns=["low", "high"]).reset_index(drop=True),
        missed=reference.drop(pairs.index_ref).drop(columns=["low", "high"]),
        extra=ours.drop(pairs["index"]).drop(columns=["low", "high"]),
    )


def same_elements(report: pd.DataFrame, epochs: pd.Series, tolerance_s: float = 100.0) -> pd.Series:
    """True where our element epochs approximately agree with SOCRATES days-since-epoch.

    DSE is rounded to 0.001 day (86 s), so the implied epoch is approximate. Agreement
    within the tolerance does not show that both sides used identical element sets.
    """
    agree = pd.Series(True, index=report.index)
    for k in (1, 2):
        theirs = report.tca - pd.to_timedelta(report[f"dse{k}"], unit="D")
        agree &= (theirs - report[f"id{k}"].map(epochs)).dt.total_seconds().abs() <= tolerance_s
    return agree


def input_hashes(paths) -> dict[str, str]:
    return {Path(p).name: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}


def stage_inputs(listing: Path, raw: Path, staging: Path) -> list[Path]:
    """Copy exactly the files whose SHA-256 is listed (first field of each line) into staging."""
    wanted = [line.split()[0] for line in Path(listing).read_text().splitlines() if line.strip()]
    found = {digest: name for name, digest in input_hashes(sorted(Path(raw).glob("*.csv"))).items()}
    missing = [digest for digest in wanted if digest not in found]
    if missing:
        raise ValueError(f"no file in {raw} matches: {', '.join(missing)}")
    names = {found[digest] for digest in wanted}
    others = sorted(p.name for p in Path(staging).glob("*") if p.name not in names)
    if others:
        raise ValueError(f"staging folder holds other files: {', '.join(others)}")
    Path(staging).mkdir(parents=True, exist_ok=True)
    staged = [Path(shutil.copyfile(Path(raw) / name, Path(staging) / name)) for name in sorted(names)]
    if sorted(input_hashes(staged).values()) != sorted(wanted):
        raise ValueError("staged copies do not match the recorded hashes")
    return staged


def read_socrates(path) -> pd.DataFrame:
    frame = pd.read_csv(path).rename(
        columns={
            "NORAD_CAT_ID_1": "id1", "NORAD_CAT_ID_2": "id2", "TCA_RANGE": "miss_km",
            "TCA_RELATIVE_SPEED": "rel_speed_kms", "DSE_1": "dse1", "DSE_2": "dse2",
        }
    )
    frame["tca"] = pd.to_datetime(frame.pop("TCA"), utc=True, format="ISO8601")
    return frame
