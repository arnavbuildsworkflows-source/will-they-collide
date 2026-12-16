# Sampling frame and proposed history sample

Status: proposed, awaiting the founder. Nothing has been submitted or downloaded.

## What the archived files can support
The frame is every object in the five checksum-matched files whose latest element set has mean
altitude a - 6378.135 km inside 750-900 km: the `active` group and the Fengyun-1C, Iridium-33 and
Cosmos-2251 debris groups. 1,645 objects.

The files carry no object-type field. Type is the source group: `active` is read as payload, the
three groups as debris (they include the few parent bodies).

**It is not the 750-900 km population.** It omits rocket bodies, debris from other events,
inactive payloads and anything outside these four groups, and eccentric orbits whose mean
altitude is outside the band. As an indication: in the replayed week the archived SOCRATES report
lists 4,224 approaches between in-frame band objects and 2,083 objects that are in none of the four
files (by name: 1,576 debris, 159 rocket bodies, 348 others), against 1,720 approaches within the
frame. Those objects' own altitudes are unknown here, so this shows the size of the omission only.

Claims are therefore limited to "active payloads and debris of three fragmentation events in the
2026-12-16 snapshot". A claim about the band needs a fuller frame: the full catalogue with object
type and operational status (CelesTrak SATCAT) joined to current element sets for every catalogued
object in the band (for example Space-Track `gp`, which needs an account and terms you accept).

## Design
- Strata: type x sub-band (750-800, 800-850, 850-900 km; upper edge included).
- Allocation: proportional, largest remainder, at least one per stratum. 150 objects.
- Draw: simple random sample without replacement in each stratum, seed **20261215**, numpy
  `default_rng`, IDs sorted first. It sees only ID, type and altitude: no miss distance,
  probability or residual.
- Targeted: 50 further objects, disjoint, from the closest pairs of the archived report within the
  frame. Labelled separately and never pooled into calibration.
- Objects with old element sets stay in the frame (96 older than 7 days, none older than 30).
  Objects that return no history are to be counted as non-response, not replaced.

| Stratum | Frame N | Sampled n | Inclusion probability | Weight N/n |
|---|---:|---:|---:|---:|
| debris 750-800 | 437 | 40 | 0.0915 | 10.93 |
| debris 800-850 | 526 | 48 | 0.0913 | 10.96 |
| debris 850-900 | 399 | 36 | 0.0902 | 11.08 |
| payload 750-800 | 145 | 13 | 0.0897 | 11.15 |
| payload 800-850 | 67 | 6 | 0.0896 | 11.17 |
| payload 850-900 | 71 | 7 | 0.0986 | 10.14 |

The design is close to self-weighting. Population statements about objects use the weights
(sum of weight x per-object value / sum of weights); the current reports pool cases and do not
apply them. The payload strata are small (26 objects), too few for a separate payload claim.

## Feasibility
Archive limit: 100 objects and 20,000 records per request. 200 objects make three ID files
(100 representative, 50 representative, 50 targeted); two date ranges make six requests, within
ten a day. At an assumed two element sets per object per day, 100 objects over two months is
about 12,000 records.

## Reproduce
    uv run python pipelines/sample_history.py --out data/processed/sampling-check

Lists and design are written to gitignored `data/processed/sampling/`, because redistribution of
CelesTrak-derived lists is unconfirmed. SHA-256:

    7b3689a8e6526674a8b5a5440acb11333258a714e7c4fae9f4c98173e3a4c04b  representative_ids.txt
    32297ee457c40639a29a892271efefa28fd56209f112f454f519b415e6f06c62  representative_ids_1.txt
    dee9a00f4b6274f34e8e7a779fa7622c632aca4025ab7017266d14d8a75ea10a  representative_ids_2.txt
    88fb23803def95d186c494be566ef741b1f1b2ceed236f72b6a1e0a56b56f77a  targeted_ids.txt

The older `history_ids_1.txt` and `history_ids_2.txt` (200 closest objects) are superseded. They
were committed earlier and are left in place for the founder to decide.
