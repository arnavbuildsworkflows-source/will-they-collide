"""Two-page validation memo generated from the internal result."""

from pathlib import Path

from riskcore.report import Finding, Scorecard, TestResult, render_memo

from will_they_collide.export import coverage_95


def share_text(share: float | None) -> str:
    return "unavailable" if share is None else f"{share:.1%}"


def realism_counts(realism: dict) -> str:
    bins = ", ".join(f"{r['bin']}: {r['n']}/{r['targets']}" for r in realism["by_bin"]) or "none"
    scopes = ", ".join(f"{r['scope']} {r['share']:.1%} of {r['n']}" for r in realism["by_scope"]) or "none"
    return (
        f"{realism['n_newer']} distinct target{'' if realism['n_newer'] == 1 else 's'} from "
        f"{realism['n_objects']} object(s); cases/targets by lead bin {bins}; coverage by covariance "
        f"used (pooled or object) {scopes}; excluded {realism['excluded_manoeuvre']} manoeuvre and "
        f"{realism['unscored']} unscored cases"
    )


def pooled_text(realism: dict) -> str:
    share = coverage_95(realism, "pooled")
    if share is None:
        return ""
    unmet = [c["criterion"] for c in realism["sufficiency"] if not c["met"]]
    return f"; pooled estimator {share:.1%}; provisional minima unmet: {', '.join(unmet) or 'none'}"


def radius_text(event: dict) -> str:
    rows = event.get("radius_sensitivity", [])
    values = ", ".join(
        f"{r['radius_m']} m " + ("unavailable" if r["pc_2d"] is None else f"{r['pc_2d']:.1e}") for r in rows
    )
    return f"; by combined radius {values}" if rows else ""


def findings(result: dict) -> list[Finding]:
    event, realism, insurance = result["event"], result["realism"], result["insurance"]
    base, stress, mc = insurance["base"], insurance["stress"], event["mc"]
    spread = {
        name: max(r["el"] for r in rows) - min(r["el"] for r in rows)
        for name, rows in insurance["sensitivity"].items()
    }
    driver = max(spread, key=spread.get)
    agreement = {True: "pass", False: "fail", None: "unavailable"}[event["mc_agrees"]]
    frame = event.get("encounter")
    offsets = (
        f"; nominal offset {frame['nominal_offset_km'] * 1000:.2f} m, bias-corrected "
        f"{frame['corrected_offset_km'] * 1000:.2f} m"
        if frame else ""
    )
    scopes = [c["scope"] for c in event["covariance"]]
    counts = result["counts"]
    unavailable = ", ".join(f"{k}: {n}" for k, n in counts.get("events_without_probability", {}).items())
    return [
        Finding(
            "Covariance source for the featured event",
            f"{scopes.count('object')} object-specific, {scopes.count('pooled')} pooled (training cases "
            f"{' and '.join(str(c['cases']) for c in event['covariance'])}, from "
            f"{' and '.join(str(c.get('targets', 'n/a')) for c in event['covariance'])} distinct targets); "
            f"events without a probability: {unavailable or 'none'}; "
            f"{counts.get('events_at_window_endpoint', 0)} at a screening-window endpoint",
            "watch" if "pooled" in scopes else "pass",
            "Pooled covariance is used where an object has fewer than 30 training cases in the lead "
            "bin (decision D13), so it may not describe this object.",
            "Collect more history for the featured objects.",
        ),
        Finding(
            "Covariance realism (held out)",
            f"{share_text(realism['share'])} inside the 95% bound (raw rule: {realism['verdict']}), "
            f"n={realism['n']}; evidence {realism['evidence']}; {realism_counts(realism)}{pooled_text(realism)}",
            "unavailable" if realism["evidence"] == "insufficient" else realism["verdict"],
            "The newer element set is a proxy for truth and overlapping leads are dependent, so the "
            "effective sample is smaller than n. The chi-square(3) bound treats the covariance as known, "
            "ignoring its estimation error.",
            "Compare with independent precise ephemerides.",
        ),
        Finding(
            "Simulation cross-check of the 2D integral",
            f"objects {event['primary_id']} and {event['secondary_id']}: Pc {event['pc_2d']:.2e}, "
            f"simulated {event['pc_mc']:.2e}, 99% interval {mc['low']:.2e} to {mc['high']:.2e}, "
            f"{mc['draws']:,} draws{offsets}{radius_text(event)}",
            agreement,
            "Samples the same projected Gaussian, so it cannot detect errors in geometry or covariance.",
            "Keep the separate geometry tests and the realism test.",
        ),
        Finding(
            "Fleet loss tail (illustrative)",
            f"expected {base['el']:,.0f}, 99.5% {base['var995']:,.0f} CAD; stressed "
            f"{stress['el']:,.0f} and {stress['var995']:,.0f}",
            "watch",
            "Annual probability, values, loss share and dependence are assumed; the quantile is "
            "discrete and can stay flat under stress.",
            "Obtain an accepted annual hazard model and policy data before any use.",
        ),
        Finding(
            "Largest source of fleet loss uncertainty",
            f"{driver.replace('_', ' ').replace('pc', 'collision probability')} moves expected loss by {spread[driver]:,.0f} CAD across its grid",
            "watch",
            "The range reflects the grids chosen, not a fitted uncertainty.",
            "Justify each grid with external evidence.",
        ),
    ]


def write_memo(result: dict, path: Path) -> Path:
    realism, counts = result["realism"], result["counts"]
    label = "SYNTHETIC DEMONSTRATION. " if result["mode"] == "demo" else ""
    card = Scorecard(
        f"SGP4 residual covariance (percentage rule only; evidence {realism['evidence']})",
        [TestResult("coverage_95", realism["share"], None, "|share-0.95|<=0.03", realism["verdict"])],
        "watch" if realism["verdict"] == "unavailable" else realism["rating"],
    )
    sections = {
        "Question": f"{label}What is the highest single-encounter collision probability found, is the uncertainty behind "
        "it realistic, and what loss would an illustrative fleet carry?",
        "Data": f"{result['source']}. Run generated {result['generated']}; screening epoch "
        f"{result['epoch']}. {counts['objects']} objects, {counts['events']} events, "
        f"{counts['train_cases']} training and {counts['test_cases']} held-out residual cases.",
        "Method": "SGP4 (TEME), screening to 5 km, residual covariance by forecast lead from the "
        "training period only, chi-square(3) coverage on later cases, 2D encounter-plane integral "
        "with 10 m combined radius, fixed-budget Monte Carlo check, one-factor fleet loss simulation.",
        "Assumptions and limitations": "Independent object errors, straight relative motion, no "
        "manoeuvre planning. A per-encounter probability is not an annual probability. Insurance "
        "figures are not observed pricing.",
        "Thresholds": "Coverage within 3 points of 95% passes, up to 8 watches, beyond fails.",
    }
    return render_memo("Will they collide? Validation memo", [card], findings(result), sections, path)
