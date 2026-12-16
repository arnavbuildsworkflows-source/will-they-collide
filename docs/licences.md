# Dependency licences

Direct dependencies, read from installed package metadata (versions as locked in `uv.lock`).
Transitive dependencies are not listed.

| Package | Version | Licence |
|---|---|---|
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| pandas | 3.1.2 | BSD-3-Clause |
| scipy | 1.18.1 | BSD |
| sgp4 | 2.27 | MIT |
| plotly | 7.2.0 | MIT |
| streamlit | 1.68.0 | Apache-2.0 |
| diversification-fails (riskcore, sibling repository) | 0.1.0 | none declared |
| pytest (development) | 9.2.0 | MIT |

`riskcore.web` and `riskcore.report`, which this project calls, use jsonschema 4.26.0 (MIT) and
reportlab 5.1.3 (BSD). The build backend, setuptools, is not installed in the environment, so its
metadata was not read.

This project has not chosen a licence. Orbital data terms are separate; see
`data_requirements.md`.
