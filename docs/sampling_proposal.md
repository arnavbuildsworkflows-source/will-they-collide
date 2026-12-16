# Proposal: decide the orbit sample before requesting history

Status: awaiting the founder's decision. Nothing has been submitted or downloaded.

## The problem
The four requests in [data_requirements.md](data_requirements.md) take 200 objects from the
closest benchmark encounters: 100 debris and 100 others. That is a targeted case study of
objects already known to approach closely. It can describe those objects. It cannot support a
claim about covariance realism across the 750-900 km band.

## Recommendation
Request a representative sample for the calibration claim and keep the close-encounter objects
as a separate, labelled group, within the same limits (100 objects per request).

1. Frame: every catalogued object in the band in the archived snapshot, fixed by its checksum.
2. Draw: a random sample with a recorded seed, stratified by object type (debris, rocket body,
   payload) and altitude sub-band. Selection must not use miss distance, probability or
   residuals. Propose 150 representative and 50 close-encounter objects; the split is a choice.
3. Holdout: before looking at any residual, fix the calendar date that separates training from
   holdout, and reserve a later period as a final holdout used once.
4. As-of time: each forecast uses only element sets published by its as-of timestamp, for both
   training history and forecast input. Element epoch is not publication time; if publication
   times are not supplied, state that and apply a fixed delay.
5. Reporting: representative group first, pooled and object-specific coverage side by side,
   by lead bin, with distinct targets and objects. Close-encounter results separate and never
   pooled with the representative ones.
6. Uncertainty: resample by object and time block. Fix the minimum number of objects and
   targets for a claim before the holdout is opened.

## What must be settled first
- The sampling objective: representative calibration, targeted case study, or both.
- The dates. A final holdout after 2026-12-15 needs later collection.
- New ID files for the chosen sample. They replace `history_ids_1.txt` and `history_ids_2.txt`.
