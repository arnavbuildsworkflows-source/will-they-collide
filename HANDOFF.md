# Handoff (will-they-collide)

Run: `uv run pytest -q`; `uv run python pipelines/run.py --demo`. riskcore is an editable path
dependency, so CI cannot resolve it on GitHub until it is pinned at release.

Done: N02, N09, N10, O02-O06, O08-O15, F02-F05, F07-F21 (release workflow written, never run).
`web/export_web.py` and `memo/render.py` were not created: `pipelines/run.py` builds both.

Real data: snapshot of 2026-12-16 and SOCRATES benchmark (README). Everything using forecast
residuals is tested on synthetic data only, including the real-mode path (on synthetic files).

Open: founder history download (O07), annual model approval (F06), pin riskcore (F01),
tag/deploy (F22, F23), redistribution rights, project licence, independent peer review (A1).

After history arrives: check the loader on the emailed CSV header, run `pipelines/run.py`,
inspect realism by lead bin and the manoeuvre exclusion count, then update README and memo.

## Audit remediation (O1 to O6)
Repaired with synthetic tests.

## Phase 4: data readiness
Done: benchmark replayed on the five checksum-matched files (`output/benchmark_replay/`,
1,574 matched, 146 missed, 157 extra); sampling frame checked and seeded sample drawn
(`data/processed/sampling/`); request instructions; coverage by estimator and lead with
provisional minima; scene 1.1; radius sensitivity; real outputs private.

Before any run on real history:
- implement the fixed periods and as-of availability in `docs/calibration_plan.md`
  (the pipeline still splits at 70% and has no publication time);
- founder approval of sample, dates and minima.

Also open: design weights are recorded but not applied in reports; the covariance minimum still
counts dependent rows; a fuller frame needs a full catalogue; redistribution of the committed
`docs/history_ids_*.txt` and of aggregate counts is unconfirmed; riskcore is not pinned.
