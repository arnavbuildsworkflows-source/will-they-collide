"""Match screened events against a dated SOCRATES report."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Benchmark:
    matched: pd.DataFrame
    missed: pd.DataFrame  # in the reference only
    extra: pd.DataFrame  # ours only


def _ordered(events: pd.DataFrame) -> pd.DataFrame:
    low, high = events[["id1", "id2"]].min(axis=1), events[["id1", "id2"]].max(axis=1)
    return events.assign(id1=low, id2=high).reset_index(drop=True)


def match(ours: pd.DataFrame, reference: pd.DataFrame, tolerance_s: float = 10.0) -> Benchmark:
    ours, reference = _ordered(ours), _ordered(reference)
    pairs = ours.reset_index().merge(reference.reset_index(), on=["id1", "id2"], suffixes=("", "_ref"))
    pairs["dt_s"] = (pairs.tca - pairs.tca_ref).dt.total_seconds()
    pairs = pairs[pairs.dt_s.abs() <= tolerance_s].sort_values("dt_s", key=abs, kind="stable")
    pairs = pairs.drop_duplicates("index").drop_duplicates("index_ref")
    pairs["d_miss_km"] = pairs.miss_km - pairs.miss_km_ref
    pairs["d_speed_kms"] = pairs.rel_speed_kms - pairs.rel_speed_kms_ref
    return Benchmark(
        matched=pairs.reset_index(drop=True),
        missed=reference.drop(pairs.index_ref),
        extra=ours.drop(pairs["index"]),
    )


def same_elements(report: pd.DataFrame, epochs: pd.Series, tolerance_s: float = 100.0) -> pd.Series:
    """True where our element epochs equal those implied by SOCRATES days-since-epoch.

    DSE is rounded to 0.001 day (86 s), hence the tolerance.
    """
    agree = pd.Series(True, index=report.index)
    for k in (1, 2):
        theirs = report.tca - pd.to_timedelta(report[f"dse{k}"], unit="D")
        agree &= (theirs - report[f"id{k}"].map(epochs)).dt.total_seconds().abs() <= tolerance_s
    return agree


def read_socrates(path) -> pd.DataFrame:
    frame = pd.read_csv(path).rename(
        columns={
            "NORAD_CAT_ID_1": "id1", "NORAD_CAT_ID_2": "id2", "TCA_RANGE": "miss_km",
            "TCA_RELATIVE_SPEED": "rel_speed_kms", "DSE_1": "dse1", "DSE_2": "dse2",
        }
    )
    frame["tca"] = pd.to_datetime(frame.pop("TCA"), utc=True, format="ISO8601")
    return frame
