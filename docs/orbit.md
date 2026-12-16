# Frames, units and study definitions

Fixed before any residual or probability result was computed.

## Time and frames
- All epochs and times are UTC. GP `EPOCH` is the observation epoch of the element set; the
  retrieval time is stored separately and is never used as an orbital time.
- SGP4 (WGS-72 constants) returns position (km) and velocity (km/s) in TEME.
  States are only compared or differenced in TEME at the same instant.
- Local RIC axes from a reference state (r, v): radial R = r/|r|, cross-track C = (r x v)/|r x v|,
  along-track I = C x R. Vectors are ordered (radial, along-track, cross-track).

## Sizes and screening
- Combined hard-body radius: 10 m = 0.010 km (assumption D17, sensitivity 5 m to 20 m).
- Study band: mean altitude a - 6378.135 km within 750 km to 900 km. Objects whose mean
  altitude is outside the band are not screened, even if an eccentric orbit crosses it.
- Screening horizon 7 days, report threshold 5 km (matching SOCRATES).

## Benchmark tolerances
Match on the unordered catalogue-number pair with TCA within 10 s. Reported differences: miss
distance (km) and relative speed (km/s). Agreement target for matched events: miss within 0.1 km
and speed within 0.01 km/s, when both sides use the same element sets. The report gives only
days since epoch rounded to 0.001 day, so we can test approximate epoch agreement (within 100 s),
not that the element sets are identical. Differences are reported, not tuned away.

## Forecast residuals
- Residual = older element set propagated to the newer epoch, minus the newer set's state at its
  own epoch, in RIC of the newer state. The newer GP state is a proxy, not truth.
- Lead bins (days): (0, 1], (1, 2], (2, 3], (3, 5], (5, 7].
- Exclusion fixed in advance: a newer/older pair whose semi-major axis differs by more than 1 km
  is treated as a suspected manoeuvre or reboost and excluded, and counted.
- Split: by time. Cases whose newer epoch is before the cut date train; later cases are held out.
  The cut is the date that places 70% of the observation span in training.
- Bias: the training mean residual is removed; covariance uses the unbiased (n-1) estimator.
- A bin needs at least 30 training cases, otherwise it is unavailable (not promoted).
- Cases share older and newer element sets, so they are dependent: the 30-case minimum counts
  dependent pairs and the effective sample is smaller. Realism reports distinct newer sets too.
- The bias is applied the same way everywhere uncertainty is used: realism subtracts it from
  held-out errors, and collision probability subtracts it from each forecast state before
  projecting the miss vector. Screening distances, `miss_km` and the plotted approach are raw
  SGP4 values, so the miss used for probability can differ from `miss_km`.
- The displayed tracks and the covariance ellipse use the axes of the bias-corrected plane. The
  scene records both offsets (`event.encounter`) and the unrounded time (`event.tca_precise`).
  Both fields are optional additions to `scene3_orbit/1.0`.
- The chi-square(3) bound treats the estimated covariance as exact. With n dependent training
  cases the true reference distribution is heavier-tailed (Hotelling-type), so expected coverage
  is somewhat below 95% when effective n is small.

## Rating and strength of evidence
- The rating applies only the percentage rule (within 3 points of 95% passes, up to 8 watches).
- Evidence level is "insufficient" below 30 distinct (object, newer set) targets, otherwise
  "limited". It is never "validated", because dependence is not modelled. An insufficient result
  makes no validation claim in the headline, memo or app.
- Coverage at 50/90/95/99% by lead bin is reported for the covariance as applied, for
  object-specific entries and for the pooled estimate on every held-out case, with counts and
  intervals from resampling objects or 7-day blocks. The provisional minima are listed in
  [calibration_plan.md](calibration_plan.md); they do not change the rating.
- `scene3_orbit/1.1` carries `realism.evidence`, `realism.coverage` and `scope`;
  `featured_probability_validated` is always false. 1.0 files are still accepted by
  `export.read_scene`.

## Hard-body radius sensitivity
The featured probability is also computed for 5 m and 20 m combined radius, on the same miss
vector and covariance, and shown in the memo and app.

## Private outputs
A real run writes results, memo and scene to `output/production/` only and refuses `web`, `docs`,
`public` and `static` folders. Earlier real outputs are moved to `output/production/previous/`,
not deleted.

## Exclusions
Records with missing or non-finite elements, decayed objects and SGP4 errors are rejected and
counted. Missing values are never filled.

## Covariance fallback and export conditions
- An object with fewer than 30 training cases in a lead bin uses the pooled band covariance (D13).
- An element set whose epoch is after closest approach has no forecast lead: that event gets no
  probability and is counted.
- Export refuses unless the simulation check is informative (at least 100 hits in 10,000,000
  draws, so probabilities below about 1e-5 are refused) and agrees with the integral.

## Insurance
Fleet size, insured values, loss share and annual collision probability are all assumed,
illustrative inputs. A per-encounter probability is never converted into an annual probability.
