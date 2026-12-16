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

**Before submitting**, read [sampling_proposal.md](sampling_proposal.md): the objects below are a
targeted sample and cannot support a claim about the whole band.

Submit four requests, format **CSV**:

| Request | Catalogue numbers (paste the file) | Start | Stop | Save attachments as |
|---|---|---|---|---|
| 1 | `docs/history_ids_1.txt` | 2026-09-15 | 2026-10-31 | `data/raw/history/ids1_a.csv` |
| 2 | `docs/history_ids_1.txt` | 2026-11-01 | 2026-12-15 | `data/raw/history/ids1_b.csv` |
| 3 | `docs/history_ids_2.txt` | 2026-09-15 | 2026-10-31 | `data/raw/history/ids2_a.csv` |
| 4 | `docs/history_ids_2.txt` | 2026-11-01 | 2026-12-15 | `data/raw/history/ids2_b.csv` |

Expected size is roughly 9,000 records per request (assumes about two element sets per object
per day; if a request is truncated at 20,000, halve its date range). Keep the files unedited.
The loader expects the OMM CSV column names used by CelesTrak's `gp.php`; I have not seen an
emailed file, so send one header line back if loading fails.

The 200 objects are those in the closest benchmark encounters of the study band (750-900 km):
100 debris and 100 others, so that featured events have their own history.

Alternative: Space-Track `gp_history`. It needs an account and acceptance of its user
agreement, which restricts redistribution. That is your decision; nothing here assumes it.

## Optional: forward collection
Run `uv run python pipelines/fetch_snapshot.py` by hand once a day. It refuses to repeat a
download inside two hours and stops on any non-200 response. Two to four weeks of snapshots
allow a first, smaller realism test even without the historical request.

## Before publishing
Cite CelesTrak. Confirm that publishing about 1,500 element sets in `scene3_orbit.json` is
acceptable under its terms; the usage policy read on 2026-12-15 governs access and does not
grant redistribution rights.
