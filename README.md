# will-they-collide

Screening 1,645 real objects at 750-900 km for seven days from 2026-12-15 08:00 UTC reproduces
1,574 of the 1,720 close approaches (within 5 km) that CelesTrak SOCRATES reported for those
objects. 146 were missed and 157 extra events involve an active satellite. These counts predate
a correction to how repeated encounters of one pair are matched, and have not been rerun. An
earlier statement about how many matches used the same element sets is withdrawn: the
comparison detached object ages from their identifiers, and the report's rounded ages can show
approximate epoch agreement only. The cause of the differences is not established.

**Not yet validated on real data:** covariance realism, collision probability and everything
built on them. They need historical element sets ([what to obtain](docs/data_requirements.md)).
The chart and demo below use synthetic data.

![Synthetic demo: held-out distances against chi-square(3)](docs/realism_demo.svg)

## Question
How likely is a collision between tracked objects, is the uncertainty behind that number
realistic, and what would an illustrative insured fleet lose?

## Method
OMM element sets, SGP4 (TEME), screening to 5 km, forecast-error covariance by lead time from a
training period, chi-square(3) coverage on later cases, 2D encounter-plane integral with a 10 m
combined radius, Monte Carlo cross-check, and a one-factor annual fleet loss simulation.
Definitions are fixed in [docs/orbit.md](docs/orbit.md).

## Run
Needs Python 3.12, [uv](https://docs.astral.sh/uv/) and the sibling repository
`../diversification-fails` (provides `riskcore`).

    uv sync
    uv run pytest -q
    uv run python pipelines/run.py --demo      # output/demo/: result, scene JSON, memo
    uv run streamlit run app/streamlit_app.py
    uv run python pipelines/fetch_snapshot.py   # real snapshot; read the CelesTrak policy first
    uv run python pipelines/benchmark_socrates.py 7

`uv run python pipelines/run.py` (real data) stops until the history files exist. The app and
memo are local; nothing is published or deployed. The benchmark inputs are not redistributed;
their SHA-256 checksums are in [docs/benchmark_inputs.txt](docs/benchmark_inputs.txt).

## Limitations
- A newer element set is a proxy for truth. Manoeuvres are excluded by a simple rule.
- The realism rating is a percentage rule. Evidence strength is reported separately and is at
  most "limited": dependence between cases is not modelled.
- Errors of the two objects are assumed independent; relative motion straight at encounter.
- The simulation check cannot detect wrong geometry or covariance.
- The probability is for one encounter. It is never turned into an annual probability.
- Fleet, values, loss share, annual probability and dependence are **assumed and illustrative**,
  not observed pricing. The 99.5% loss is discrete and may not move under stress.
- Objects whose mean altitude is outside the band are not screened.

## Sources and licences
Orbital data and close-approach reports: CelesTrak (celestrak.org), Dr. T.S. Kelso. Usage policy
governs access; redistribution of element sets has not been cleared. SGP4 check values:
Vallado et al. (2006), AIAA 2006-6753. Dependencies: numpy, pandas, scipy (BSD-3), sgp4 (MIT),
plotly (MIT), streamlit (Apache-2.0), reportlab (BSD), jsonschema (MIT). The project's own
licence has not been chosen.
