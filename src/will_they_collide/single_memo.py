"""Two-page memo for the single-object worked example, written only from its result."""

from pathlib import Path

from riskcore.report import Finding, Scorecard, TestResult, render_memo


def show(value: float | None) -> str:
    return "unavailable" if value is None else f"{value:.1e}"


def findings(result: dict) -> list[Finding]:
    event, realism, leads = result["event"], result["realism"], result["residuals"]["by_lead"]
    mc, peak, ref = event["mc"], event["peak"], result.get("reference")
    low, high = realism["interval_by_week"] or (None, None)
    interval = "" if low is None else f"; resampling weeks gives {low:.0%} to {high:.0%}"
    agreement = {True: "pass", False: "fail", None: "unavailable"}
    items = [
        Finding(
            "Forecast error by lead",
            f"along-track spread {leads[0]['along_sd_m']:.0f} m at {leads[0]['lead_days']} days, "
            f"{leads[-1]['along_sd_m']:.0f} m at {leads[-1]['lead_days']} days; radial bias "
            f"{leads[0]['radial_bias_m']:.0f} m to {leads[-1]['radial_bias_m']:.0f} m",
            "watch",
            "Timing error along the orbit grows with lead because drag is only approximated. The newer "
            "element set is a proxy for truth, so its own error is hidden.",
            "Use a covariance per lead time, and check against precise orbits where they exist.",
        ),
        Finding(
            "Covariance realism (held out)",
            f"{realism['share']:.1%} inside the 95% bound against 95% expected (raw rule: {realism['verdict']}), "
            f"n={realism['n']} dependent cases from {realism['targets']} targets of {realism['objects']} object"
            f"{interval}; evidence {realism['evidence']}",
            "unavailable" if realism["evidence"] == "insufficient" else realism["verdict"],
            "One object over two held-out weeks cannot validate or reject the covariance. The share below 95% "
            "suggests the estimated uncertainty is too small.",
            "Repeat on the 150-object sample and the fixed periods in docs/calibration_plan.md.",
        ),
        Finding(
            "Collision probability and its simulation check",
            f"Pc {show(event['pc_2d'])} at the estimated uncertainty ({mc['hits']} hits in {mc['draws']:,} draws, "
            f"so the check is {'informative' if event['mc_agrees'] is not None else 'uninformative'} there); at "
            f"{peak['scale']:.1f}x, Pc {show(peak['pc_2d'])} against simulated {show(peak['mc']['estimate'])}",
            agreement[peak["mc_agrees"]],
            "The simulation samples the same projected Gaussian: it checks the integral, not the geometry or "
            "the covariance.",
            "Keep the separate geometry tests and the realism test.",
        ),
        Finding(
            "Sensitivity to the size of the uncertainty",
            "; ".join(f"{r['scale']:g}x {show(r['pc_2d'])}" for r in event["scale_sensitivity"])
            + f"; without bias correction {show(event['pc_without_bias_correction'])}",
            "watch",
            "With the miss several standard deviations out, the probability is a Gaussian tail value and moves "
            "by orders of magnitude with the covariance, which is not validated here.",
            "Report a range, never a single probability, until the covariance is validated.",
        ),
    ]
    if ref:
        gap = abs(event["miss_km"] - ref["miss_km"])
        items.append(Finding(
            "Closest approach against the archived SOCRATES report",
            f"miss {event['miss_km'] * 1000:.0f} m at {event['tca'][:23]} here; {ref['miss_km'] * 1000:.0f} m at "
            f"{ref['tca']} reported; maximum probability reported {show(ref['max_probability'])}",
            "pass" if gap <= 0.1 else "watch",
            "The report may have used other element sets, so small differences are expected. Its maximum "
            "probability is the largest value over all covariance sizes, not an estimate.",
            "None needed for the geometry.",
        ))
    return items


def write_single_memo(result: dict, path: Path) -> Path:
    realism, event, obj, res = result["realism"], result["event"], result["object"], result["residuals"]
    card = Scorecard(
        f"SGP4 residual covariance, one object (percentage rule only; evidence {realism['evidence']})",
        [TestResult("coverage_95", realism["share"], None, "|share-0.95|<=0.03", realism["verdict"])],
        realism["rating"],
    )
    by_lead = [["Lead (days)", "Cases", "Radial bias / spread (m)", "Along-track bias / spread (m)",
                "Cross-track bias / spread (m)"]] + [
        [r["lead_days"], str(r["cases"])] + [f"{r[f'{a}_bias_m']:.0f} / {r[f'{a}_sd_m']:.0f}"
                                               for a in ("radial", "along", "cross")]
        for r in res["by_lead"]]
    borrowed = next(s for s in event["covariance"] if not s["bias_removed"])
    sections = {
        "Question": "WORKED EXAMPLE, NOT A VALIDATED RESULT. For one real close approach, how large is the "
        "collision probability, and how much does it depend on the assumed position uncertainty?",
        "Data": f"{result['source']}. Object {obj['id']}: {obj['element_sets']} element sets from "
        f"{obj['first_epoch'][:10]} to {obj['last_epoch'][:10]}, giving {res['pairs']} forecast-error cases "
        f"({res['train']} to fit, {res['test']} held out after {res['split_cut'][:10]}).",
        "Forecast error by lead (fitting period)": by_lead,
        "Encounter": f"{event['primary']} ({event['primary_id']}) and {event['secondary']} "
        f"({event['secondary_id']}), closest approach {event['tca'][:19]} UTC, {event['miss_km'] * 1000:.0f} m "
        f"apart at {event['rel_speed_kms']:.1f} km/s. Offset used after bias correction "
        f"{event['offset_km']['bias_corrected'] * 1000:.0f} m; one-sigma uncertainty in the encounter plane "
        f"{event['sigma_km'][0] * 1000:.0f} m by {event['sigma_km'][1] * 1000:.0f} m.",
        "Assumptions": f"Object {borrowed['id']} has no history here and borrows the other object's covariance "
        "with no bias correction. Error behaviour measured in September and October is assumed to hold in "
        f"December. Independent errors, straight relative motion, {event['radius_km'] * 1000:.0f} m combined "
        "radius. The probability is for this one encounter.",
    }
    return render_memo("Will they collide? One worked encounter", [card], findings(result), sections, path,
                       compact=True)
