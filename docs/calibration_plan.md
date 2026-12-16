# Calibration and holdout plan

Written on 2026-12-15, before any real forecast residual has been computed or seen. Status:
proposed. Changes after data arrives must be dated and listed at the end.

## Periods (UTC)
| Period | Element epochs | Use |
|---|---|---|
| Development | 2026-09-15 to 2026-11-15 | fit bias and covariance; any scaling choice |
| Embargo | 2026-11-16 to 2026-11-22 | unused (longest lead is 7 days) |
| Internal holdout | 2026-11-23 to 2026-12-15 | check development choices |
| Final untouched | 2027-01-01 to 2027-02-28 | requested after it ends, opened once |

A residual pair belongs to a period only if both element sets do. Real runs enforce this
(`periods.py`): records outside development and internal holdout are dropped before any residual
is computed, and a run is refused if either period has no pair. There is no fallback to a share of
the span; demo runs still split at 70%. Opening the final period needs a reviewed code change.

## As-of time
A forecast made at time T may use only element sets available by T. Epoch is not publication
time, so a set is taken as available one day after its epoch: a real run's screening starts no
earlier than one day after the newest element set it uses. The provider's creation time should
replace this if the history files carry one; the loader does not read it. Covariance comes from
development data only, which predates the holdout by the embargo. Within a period, the residual
lead is measured from the element epoch, as for the featured forecast.

## Fitting
- Fit on development data from the representative sample only. Targeted objects never enter a
  pooled estimate and are reported separately.
- A scale factor, if any, is chosen on development data, per lead bin, and reported with the
  unscaled result. No single universal correction is assumed to hold across types, altitudes,
  leads or times, and none is applied without held-out support.
- Exclusion rules (semi-major axis change above 1 km) are fixed now.

## Reporting
50/90/95/99% coverage by lead bin, for the covariance as applied, for object-specific entries and
for the pooled estimate on every held-out case, each with case, target and object counts;
intervals from resampling objects and 7-day blocks. The percentage rating (95% within 3 points
passes, within 8 watches) is unchanged and applies to the as-applied estimate.

## Minimum evidence (provisional except where derived)
| Criterion | Minimum | Basis |
|---|---:|---|
| Distinct targets | 203 | 95% normal interval of +/-3 points at 95% if independent: a lower bound |
| Distinct targets in every lead bin | 73 | same with +/-5 points; the width is a choice |
| Distinct objects | 30 | rule of thumb for resampling clusters |
| 7-day time blocks | 8 | judgement |

Meeting them does not validate anything by itself: targets remain dependent. The development
minimum of 30 cases per covariance entry counts dependent rows.

## Precision-orbit reference check
The newer element set is a proxy. For an overlapping subset with published precise orbits (for
example altimetry or geodetic missions; availability, licence and overlap with the band are
unverified), compare the same forecasts against the precise orbit after converting time system and
frame to TEME, with the conversion tested on a published example. Choose the subset before seeing
errors. It says nothing about debris, which has no such reference.

## What cannot be claimed
One object's coverage says nothing about the featured event's probability. Results for the sample
do not extend beyond the frame in [sampling_proposal.md](sampling_proposal.md).
