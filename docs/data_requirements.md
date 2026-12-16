# Data you need to obtain

## Already archived (2026-12-16 01:38 UTC, `data/raw/`, gitignored, checksums in `manifest.jsonl`)
CelesTrak GP CSV for `active`, `fengyun-1c-debris`, `iridium-33-debris`, `cosmos-2251-debris`,
and the SOCRATES Plus CSV. These give current orbits and one benchmark week. They do not give
history, so forecast errors, covariance realism and every collision probability built on them
are **not yet validated on real data**.

## Required: historical element sets (only you can request them)
Form: https://celestrak.org/NORAD/archives/request.php. It needs your name, your email and a
CAPTCHA, so it must be filled in by a person. Limits: 100 objects and 20,000 records per
request, 10 requests per 24 hours.

Do not script the form. Requested data arrives by email, normally within two hours.

Access rules (usage policy and data pages, read 2026-12-15): download each GP update only once
(repeating a `GROUP=active` request returns HTTP 403), use CSV, and on any response other than
200 stop all querying and investigate. No redistribution terms were stated on the pages read,
which is not permission.

**Before submitting**, read [sampling_proposal.md](sampling_proposal.md) and
[calibration_plan.md](calibration_plan.md) and approve the sample and dates. The ID lists are in
gitignored `data/processed/sampling/` (create them with
`uv run python pipelines/sample_history.py`; it refuses to replace an existing sample).

### Step 1: a one-object, one-month loader test
Request only the first number in `targeted_ids.txt` (a targeted object, so no representative data
is exposed), format **CSV**, 2026-09-15 to 2026-10-14. Save the attachment unedited as
`data/raw/loader_test/one.csv` (not under `history/`, which real runs read). Then:

    uv run python -c "from datetime import UTC,datetime; from pathlib import Path; from will_they_collide.load import read_omm; f,d=read_omm(Path('data/raw/loader_test/one.csv'), datetime.now(UTC)); print(len(f),'records',d,'duplicates',f.EPOCH.min(),f.EPOCH.max()); print(list(f.columns))"

It should print a record count and dates inside the month. If it fails, send back the header line
and the error. Check also whether a creation or publication time column is present.

### Step 2: six requests, format **CSV**, only after step 1 works
| Request | Paste the file | Start | Stop | Save as |
|---|---|---|---|---|
| 1 | `representative_ids_1.txt` | 2026-09-15 | 2026-11-15 | `data/raw/history/rep1_dev.csv` |
| 2 | `representative_ids_2.txt` | 2026-09-15 | 2026-11-15 | `data/raw/history/rep2_dev.csv` |
| 3 | `targeted_ids.txt` | 2026-09-15 | 2026-11-15 | `data/raw/history/targeted_dev.csv` |
| 4 | `representative_ids_1.txt` | 2026-11-23 | 2026-12-15 | `data/raw/history/rep1_holdout.csv` |
| 5 | `representative_ids_2.txt` | 2026-11-23 | 2026-12-15 | `data/raw/history/rep2_holdout.csv` |
| 6 | `targeted_ids.txt` | 2026-11-23 | 2026-12-15 | `data/raw/history/targeted_holdout.csv` |

Do not request 2027 dates until the final period has ended. If a request is truncated at 20,000
records, halve its date range. Keep the files unedited. Do not run the real pipeline on them until
the fixed periods in the calibration plan are implemented.

Alternative: Space-Track `gp_history`. It needs an account and acceptance of its user
agreement, which restricts redistribution. That is your decision; nothing here assumes it.

## Optional: forward collection
Run `uv run python pipelines/fetch_snapshot.py` by hand once a day. It refuses to repeat a
download inside two hours and stops on any non-200 response. Two to four weeks of snapshots
allow a first, smaller realism test even without the historical request.

## Before publishing
Cite CelesTrak. Confirm that publishing about 1,500 element sets in `scene3_orbit.json` is
acceptable (real scenes are now written only to gitignored `output/production/`) under its terms; the usage policy read on 2026-12-15 governs access and does not
grant redistribution rights.
