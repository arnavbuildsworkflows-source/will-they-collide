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
