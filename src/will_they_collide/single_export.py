"""Scene file for the website from the single-object worked example."""

import subprocess
from pathlib import Path

from riskcore.web import Meta, write_results

from will_they_collide.export import SCHEMA

EVENT_KEYS = ("primary", "secondary", "primary_id", "secondary_id", "miss_km", "rel_speed_kms", "ellipse", "pc_2d",
              "sigma_km", "radius_km", "scale_sensitivity", "pc_without_bias_correction", "approach")


def commit_of(root: Path) -> str:
    return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()


def export_single(result: dict, out_path: Path, commit: str) -> Path:
    event, realism = result["event"], result["realism"]
    if event["pc_2d"] is None or event["mc_agrees"] is not True:
        raise ValueError("the worked encounter lacks an informative, agreeing simulation check")
    borrowed = {side["id"]: "object" if side["bias_removed"] else "borrowed" for side in event["covariance"]}
    payload = {
        "epoch": result["epoch"],
        "objects": result["objects"],
        "event": {k: event[k] for k in EVENT_KEYS} | {
            "tca": event["tca"][:19] + "Z", "tca_precise": event["tca"],
            "pc_mc": event["mc"]["estimate"], "mc_samples": event["mc"]["draws"],
            "encounter": {"center_km": event["miss_plane_km"], "nominal_offset_km": event["offset_km"]["nominal"],
                          "corrected_offset_km": event["offset_km"]["bias_corrected"]},
            "peak": {"scale": event["peak"]["scale"], "pc_2d": event["peak"]["pc_2d"]},
        },
        "realism": {
            "n": realism["n"], "chi2_pass_rate": realism["share"], "expected_rate": 0.95,
            "evidence": {
                "level": realism["evidence"], "reason": realism["evidence_reason"], "rule_rating": realism["rating"],
                "distinct_targets": realism["targets"], "distinct_objects": realism["objects"],
                "minimum_evidence_met": all(c["met"] for c in realism["sufficiency"]),
                "unmet_criteria": [c["criterion"] for c in realism["sufficiency"] if not c["met"]],
            },
        },
        "scope": {
            "data": "observed", "sample": "unlabelled",
            "population": "one object's own element-set history; background objects are the archived snapshot "
                          "at 750-900 km",
            "featured_covariance": [borrowed[event["primary_id"]], borrowed[event["secondary_id"]]],
            "featured_probability_validated": False,
        },
        "headline": result["headline"],
    }
    meta = Meta("scene3_orbit/1.2", "will-they-collide", "unreleased", commit, result["generated"], result["source"],
                "Worked example, not a validated result. Units km, km/s, UTC. The probability is for one encounter. "
                "One object borrows the other's covariance.")
    return write_results(meta, payload, SCHEMA, out_path)
