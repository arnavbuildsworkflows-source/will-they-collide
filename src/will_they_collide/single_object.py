"""One real object and one real encounter, worked end to end.

Forecast error is measured from the object's own history; the other object has no history and
borrows that covariance (an assumption). One object cannot support a calibration claim, so the
result is an illustration with its evidence level stated (docs/concepts.md).
"""

import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from riskcore.web import require_private

from will_they_collide.analysis import event_table, radius_sensitivity, scene_objects
from will_they_collide.covariance import AXES, LEAD_EDGES, lead_bin, split_by_time
from will_they_collide.crosscheck import DRAWS, simulate
from will_they_collide.events import find_events
from will_they_collide.evidence import assess_evidence
from will_they_collide.load import latest_in_band, read_omm
from will_they_collide.periods import AVAILABILITY_DELAY
from will_they_collide.plane import Unsupported, encounter
from will_they_collide.probability import CollisionModel, pc_2d
from will_they_collide.realism import assess
from will_they_collide.residuals import residuals, ric_basis
from will_they_collide.scene import approach, ellipse

SCALES = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0)  # multiples of the estimated standard deviations
SCREEN_DAYS, THRESHOLD_KM = 7, 5.0
BAND_KM = (750.0, 900.0)  # objects shown on the site; the two featured ones come first


def lead_table(cases: pd.DataFrame) -> list[dict]:
    """Bias and spread of the forecast error (metres) by forecast lead, manoeuvres excluded."""
    usable = cases[~cases.manoeuvre]
    usable = usable.assign(bin=usable.lead_days.map(lead_bin)).dropna(subset=["bin"])
    rows = []
    for index, group in usable.groupby("bin"):
        row = {"lead_days": f"{LEAD_EDGES[int(index)]:g}-{LEAD_EDGES[int(index) + 1]:g}", "cases": len(group)}
        for axis in AXES:
            row |= {f"{axis}_bias_m": float(group[axis].mean() * 1000), f"{axis}_sd_m": float(group[axis].std() * 1000)}
        rows.append(row)
    return rows


def probability(miss, cov, radius_km: float) -> float | None:
    try:
        return float(pc_2d(miss, cov, radius_km))
    except Unsupported:
        return None


def scale_table(miss, cov, radius_km: float, scales=SCALES) -> list[dict]:
    """The same encounter with every standard deviation multiplied by `scale`."""
    return [{"scale": k, "pc_2d": probability(miss, k * k * np.asarray(cov), radius_km)} for k in scales]


def peak_scale(miss, cov, radius_km: float) -> dict:
    """The scale at which the probability is largest: too little or too much uncertainty both lower it."""
    grid = np.geomspace(0.05, 200, 400)
    values = [probability(miss, k * k * np.asarray(cov), radius_km) or 0.0 for k in grid]
    best = int(np.argmax(values))
    return {"scale": float(grid[best]), "pc_2d": float(values[best])}


def reference(report: Path, id1: int, id2: int) -> dict | None:
    """The same pair in an archived SOCRATES report, if present. For comparison only."""
    if not report.is_file():
        return None
    rows = pd.read_csv(report)
    pair = rows[(rows.NORAD_CAT_ID_1.isin([id1, id2])) & (rows.NORAD_CAT_ID_2.isin([id1, id2]))]
    if pair.empty:
        return None
    row = pair.sort_values("TCA_RANGE").iloc[0]
    return {"tca": str(row.TCA), "miss_km": float(row.TCA_RANGE), "rel_speed_kms": float(row.TCA_RELATIVE_SPEED),
            "max_probability": float(row.MAX_PROB)}


def worked_encounter(model: CollisionModel, pair: pd.DataFrame, object_id: int, mc_draws: int) -> dict:
    """Closest approach of the two objects and its probability under stated assumptions."""
    start = (pair.EPOCH.max() + AVAILABILITY_DELAY).ceil("h")
    events = find_events(pair.reset_index(drop=True), start, SCREEN_DAYS * 86400.0, THRESHOLD_KM)
    if events.empty:
        raise ValueError(f"no approach within {THRESHOLD_KM} km in {SCREEN_DAYS} days from {start}")
    event = events.loc[[events.miss_km.idxmin()]]
    row = next(event_table(pair, event).itertuples())
    sides, used = [], []
    for cat_id, lead, r, v in ((row.id1, row.lead1, row.r1, row.v1), (row.id2, row.lead2, row.r2, row.v2)):
        entry = model.covariance.lookup(object_id, lead)  # the partner borrows the object's covariance
        if entry is None or entry.singular or not np.isfinite(lead):
            raise ValueError(f"no usable covariance for {cat_id} at a lead of {lead} days")
        own = int(cat_id) == object_id
        # The measured bias belongs to the object with history; nothing is known about the partner's.
        sides.append((r - ric_basis(r, v).T @ entry.mean if own else r, v, entry.cov))
        used.append({"id": int(cat_id), "lead_days": float(lead), "cases": entry.n,
                     "source": "own history" if own else "borrowed from the other object", "bias_removed": own})
    plane = encounter(*sides[0], *sides[1])
    nominal = plane.axes @ (row.r2 - row.r1)
    radius = model.radius_km
    value = probability(plane.miss, plane.cov, radius)
    check = simulate(plane.miss, plane.cov, radius, draws=mc_draws)
    peak = peak_scale(plane.miss, plane.cov, radius)
    at_peak = simulate(plane.miss, peak["scale"] ** 2 * plane.cov, radius, draws=mc_draws)
    by_id = pair.set_index("NORAD_CAT_ID", drop=False)
    names = by_id.OBJECT_NAME
    first = event.iloc[0]
    return {
        "primary_id": int(row.id1), "secondary_id": int(row.id2),
        "primary": str(names[row.id1]), "secondary": str(names[row.id2]),
        "tca": first.tca.strftime("%Y-%m-%dT%H:%M:%S.%fZ"), "miss_km": float(first.miss_km),
        "rel_speed_kms": float(first.rel_speed_kms), "screened_from": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "covariance": used, "radius_km": radius,
        "offset_km": {"nominal": float(np.linalg.norm(nominal)), "bias_corrected": float(np.linalg.norm(plane.miss))},
        "miss_plane_km": plane.miss.tolist(), "cov_plane_km2": plane.cov.tolist(),
        "sigma_km": np.sqrt(np.linalg.eigvalsh(plane.cov)).tolist(), "ellipse": ellipse(plane.cov),
        "pc_2d": value, "pc_without_bias_correction": probability(nominal, plane.cov, radius),
        "mc": asdict(check), "mc_agrees": None if value is None else check.agrees(value),
        "scale_sensitivity": scale_table(plane.miss, plane.cov, radius),
        "peak": peak | {"mc": asdict(at_peak), "mc_agrees": at_peak.agrees(peak["pc_2d"])},
        "radius_sensitivity": radius_sensitivity(plane.miss, plane.cov),
        "approach": approach(by_id.loc[row.id1], by_id.loc[row.id2], first.tca, axes=plane.axes),
    }


def study(cases: pd.DataFrame, pair: pd.DataFrame, object_id: int, mc_draws: int = DRAWS) -> dict:
    """Fit on the first 70% of the history span, test on the rest, then score the encounter."""
    train, test, cut = split_by_time(cases)
    model = CollisionModel().fit(train)
    realism, support = assess(model.covariance, test), assess_evidence(model.covariance, test)
    overall = [c for c in support["coverage"] if (c["estimator"], c["lead_bin"]) == ("as_used", "all")]
    return {
        "residuals": {"pairs": len(cases), "manoeuvre_excluded": int(cases.manoeuvre.sum()),
                      "train": len(train), "test": len(test), "split_cut": cut.isoformat(),
                      "by_lead": lead_table(train)},
        "realism": {
            "n": realism.n, "share": realism.share, "verdict": realism.scorecard.tests[0].verdict,
            "rating": realism.scorecard.rating, "evidence": realism.evidence,
            "evidence_reason": realism.evidence_reason, "targets": realism.n_newer, "objects": realism.n_objects,
            "by_bin": realism.by_bin.to_dict("records"),
            "coverage": [{"level": c["level"], "share": c["share"]} for c in overall],
            "interval_by_week": support["uncertainty"]["by_time_block"], "sufficiency": support["sufficiency"],
        },
        "event": worked_encounter(model, pair, object_id, mc_draws),
    }


def headline(result: dict) -> str:
    event, realism = result["event"], result["realism"]
    low, peak = event["scale_sensitivity"][0], event["peak"]
    show = lambda p: "unavailable" if p is None else f"{p:.1e}"
    return (
        f"Worked example, not a validated result: objects {event['primary_id']} and {event['secondary_id']} pass "
        f"{event['miss_km'] * 1000:.0f} m apart with an estimated collision probability of {show(event['pc_2d'])}. "
        f"With the position uncertainty at {low['scale']:g}x the estimate it is {show(low['pc_2d'])}, and it peaks at "
        f"{show(peak['pc_2d'])} near {peak['scale']:.1f}x. {realism['share']:.0%} of held-out forecast errors fall "
        f"inside the 95% ellipsoid (evidence {realism['evidence']})."
    )


def run_single(history: Path, raw: Path, out: Path, partner: int | None = None, mc_draws: int = DRAWS) -> dict:
    """Read one object's history and the archived snapshot, run the study and save one result."""
    require_private(out)
    now = datetime.now(UTC)
    sets, removed = read_omm(history, now, keep_last_reissue=True)
    if sets.NORAD_CAT_ID.nunique() != 1:
        raise ValueError("the history file must hold exactly one object")
    object_id = int(sets.NORAD_CAT_ID.iloc[0])
    snapshots = sorted(raw.glob("gp_*.csv"))
    if not snapshots:
        raise SystemExit("no archived snapshot (gp_*.csv); see docs/data_requirements.md")
    latest = pd.concat([read_omm(p, now)[0] for p in snapshots]).sort_values("EPOCH")
    latest = latest.drop_duplicates("NORAD_CAT_ID", keep="last")
    reports = sorted(raw.glob("socrates_*.csv"))
    if partner is None:  # default: the closest reported approach whose partner is in the snapshot
        rows = pd.read_csv(reports[-1]) if reports else pd.DataFrame(columns=["NORAD_CAT_ID_1", "NORAD_CAT_ID_2"])
        rows = rows[(rows.NORAD_CAT_ID_1 == object_id) | (rows.NORAD_CAT_ID_2 == object_id)].sort_values("TCA_RANGE")
        others = rows.NORAD_CAT_ID_1.where(rows.NORAD_CAT_ID_1 != object_id, rows.NORAD_CAT_ID_2)
        known = others[others.isin(latest.NORAD_CAT_ID)]
        if known.empty:
            raise SystemExit("no partner found in the archived report; pass --partner")
        partner = int(known.iloc[0])
    pair = latest[latest.NORAD_CAT_ID.isin([object_id, partner])]
    if len(pair) != 2:
        raise SystemExit(f"objects {object_id} and {partner} must both be in the archived snapshot")
    result = study(residuals(sets.drop(columns="retrieved")), pair, object_id, mc_draws)
    files = [history, *snapshots, *reports[-1:]]
    result = {
        "mode": "single_object", "generated": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "CelesTrak GP data (celestrak.org): one object's element-set history and one archived snapshot",
        "inputs": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "object": {"id": object_id, "element_sets": len(sets), "superseded_records_dropped": removed,
                   "first_epoch": sets.EPOCH.min().isoformat(), "last_epoch": sets.EPOCH.max().isoformat()},
        **result,
        "reference": reference(reports[-1], object_id, partner) if reports else None,
    }
    band = latest_in_band([latest], *BAND_KM)
    result["epoch"] = result["event"]["screened_from"]
    result["objects"] = scene_objects(band, pd.Timestamp(result["epoch"]), [object_id, partner])
    result["headline"] = headline(result)
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(result, indent=1, allow_nan=False))
    return result
