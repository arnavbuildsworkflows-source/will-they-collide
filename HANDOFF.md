# Handoff (will-they-collide)

Run tests: `uv run pytest -q`. riskcore is an editable path dependency, so CI cannot resolve it
on GitHub until it is pinned at release.

Done: package, ignore rules, CI file, snapshot archive (N02), frames note (O08), loader (O09),
SGP4 with published vector (O10), screening (O11), closest approach (O12), SOCRATES benchmark
(O13), data requirements (N10).

Real benchmark, 7 days from 2026-12-15 08:00 UTC, 1645 objects at 750-900 km:
1574 of 1720 SOCRATES events matched; 146 missed; 157 extra. Only 5 matches used identical
element sets (agreement below 1 m, 1 ms); no missed event had identical sets.

Waiting on founder: historical element sets (docs/data_requirements.md).
Next: O14, O15, F02 onward on synthetic fixtures.
