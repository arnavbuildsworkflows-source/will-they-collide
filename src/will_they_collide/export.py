"""Write scene3_orbit.json from one internal result."""

from pathlib import Path

from riskcore.web import Meta, write_results

SCHEMA = Path(__file__).resolve().parents[2] / "web" / "scene3_orbit.schema.json"
EVENT_KEYS = ("primary", "secondary", "tca", "miss_km", "rel_speed_kms", "ellipse", "pc_2d",
              "pc_mc", "mc_samples", "approach")
OPTIONAL_EVENT_KEYS = ("tca_precise", "encounter")  # absent from earlier results


def headline(result: dict) -> str:
    event, realism = result["event"], result["realism"]
    prefix = "Synthetic demo: the" if result["mode"] == "demo" else "The"
    support = (
        "not enough independent evidence to validate the uncertainty"
        if realism["evidence"] == "insufficient"
        else "from dependent cases, so not a representative calibration claim"
    )
    return (
        f"{prefix} featured encounter has a single-event collision probability of "
        f"{event['pc_2d']:.1e}, and {realism['share']:.1%} of held-out errors fall inside the "
        f"95% ellipsoid ({support})."
    )


def export(result: dict, out_path: Path, commit: str, release: str = "unreleased") -> Path:
    event, insurance, realism = result["event"], result["insurance"], result["realism"]
    if event["mc_agrees"] is not True:
        raise ValueError("featured event lacks an informative, agreeing simulation check")
    if realism["share"] is None or realism["verdict"] == "unavailable":
        raise ValueError("no held-out realism result")
    demo = result["mode"] == "demo"
    caveats = (
        "Units km, km/s, UTC, TEME. The 2D probability is per encounter, not annual. Approach is "
        "a nominal (uncorrected) encounter-plane projection; the 95% ellipse is centred on the "
        "bias-corrected offset in encounter.center_km, in the same axes. Insurance inputs are assumed "
        "and illustrative, not market pricing."
    )
    meta = Meta(
        schema="scene3_orbit/1.0",
        repo="will-they-collide",
        version="demo" if demo else release,
        commit=commit,
        generated=result["generated"],
        source=result["source"],
        note=("SYNTHETIC sample data. " if demo else "") + caveats,
    )
    fleet = insurance["assumptions"]
    stress = f"collision hazard x{fleet['multiplier']:g} in the {fleet['stress_band']} km band (assumed)"
    pick = lambda d: {"el": d["el"], "var995": d["var995"]}
    payload = {
        "epoch": result["epoch"],
        "objects": result["objects"],
        "event": {k: event[k] for k in EVENT_KEYS}
        | {k: event[k] for k in OPTIONAL_EVENT_KEYS if k in event},
        "realism": {"n": realism["n"], "chi2_pass_rate": realism["share"], "expected_rate": 0.95},
        "insurance": {
            "fleet_size": fleet["fleet_size"],
            "insured_value": fleet["fleet_size"] * fleet["insured_value"],
            **pick(insurance["base"]),
            "stress": {"scenario": stress, **pick(insurance["stress"])},
        },
        "headline": headline(result),
    }
    return write_results(meta, payload, SCHEMA, out_path)
