# Concepts: what this study shows

## Question
Two objects will pass close to each other. Nobody knows exactly where either one is. What is the probability
that they collide, and what does that number depend on?

## The chain of ideas
**1. Propagation.** An element set is a fitted summary of an orbit at one moment (its epoch). SGP4 moves it
forward in time. The further forward, the worse the prediction, mostly along the direction of travel, because
a small error in drag becomes a timing error that grows with time.

**2. Measuring the error.** Take an older element set, propagate it to the epoch of a newer one, and subtract.
The difference, in radial / along-track / cross-track axes, is a forecast error for that lead time. Many such
differences give a mean (bias) and a covariance per lead time. The newer set is itself an estimate, so this
understates the true error.

**3. Is the covariance realistic?** If errors are Gaussian with covariance C, the squared Mahalanobis distance
e' C^-1 e follows a chi-square distribution with 3 degrees of freedom, so 95% of held-out errors should fall
inside the 95% ellipsoid. Fewer means the covariance is too small (overconfident).

**4. Collision probability.** At closest approach the objects cross at km/s, so the encounter is treated as
instantaneous. Project both covariances onto the plane perpendicular to the relative velocity, add them, and
integrate the 2D Gaussian over a disc whose radius R is the combined size of the objects:

    Pc = 1 / (2 pi sqrt|C|)  *  integral over x^2 + y^2 <= R^2 of  exp( -1/2 (r - m)' C^-1 (r - m) )

m is the predicted miss vector in that plane. When the disc is small compared with the uncertainty:

    Pc ~ R^2 / (2 sqrt|C|)  *  exp( -1/2 m' C^-1 m )

**5. Dilution.** That formula has two opposing parts. Larger uncertainty spreads the probability thin
(R^2 / sqrt|C| falls) but also makes the miss look less unlikely (the exponential rises). So Pc first rises and
then falls as uncertainty grows, and a very small Pc can mean "safe" or "we know too little to say".

## The real data
Object 59779: 96 element sets, 2026-09-15 to 2026-10-14, giving 1,890 forecast-error
cases. Fitted on the first 70% of the period:

| Lead (days) | Cases | Radial bias / spread (m) | Along-track bias / spread (m) | Cross-track bias / spread (m) |
|---|---|---|---|---|
| 0-1 | 215 | -24 / 12 | -1 / 27 | 12 / 8 |
| 1-2 | 205 | -63 / 12 | 6 / 56 | 33 / 9 |
| 2-3 | 189 | -103 / 12 | 29 / 93 | 54 / 9 |
| 3-5 | 372 | -164 / 25 | 93 / 203 | 94 / 19 |
| 5-7 | 319 | -250 / 25 | 307 / 385 | 159 / 23 |

The along-track spread grows about fourteen-fold from under one day to five-to-seven days; the radial spread
barely moves. That is idea 1, measured. The steady radial bias means the model is systematically off, so it is
subtracted before computing a probability.

Held out (the last 30%): 84.6% of 590 errors fall inside the 95% ellipsoid. The project's rule calls that
a fail (more than 8 points from 95%), but the cases come from 26 element sets of one object over two weeks,
and resampling those weeks gives 62% to 89%. The honest reading: probably overconfident, not established.

## One encounter by hand
COSMOS 2251 DEB (37340) and 2024-092G (59779), 2026-12-18T15:32:38 UTC, 14.6 km/s.
- Predicted miss: 45 m. After removing the satellite's measured bias: 99 m.
- Combined one-sigma uncertainty in the encounter plane: 26 m by 87 m, so sqrt|C| = 2,270 m^2.
- Squared Mahalanobis distance of the miss: m' C^-1 m = 8.60.
- Small-disc formula with R = 10 m: 10^2 / (2 x 2,270) x exp(-4.30) = **3.0e-04**.
- Full integral: **3.4e-04**. The shortcut is about 12% low because a 10 m disc is not small next to a 26 m sigma.
- Simulation: 3,375 hits in 10,000,000 draws = 3.4e-04.

Operators commonly consider a manoeuvre above about 1 in 10,000. This estimate is above that line, and:

| Uncertainty scaled by | Pc |
|---|---|
| 0.25x | 6.9e-26 |
| 0.5x | 1.6e-08 |
| 1x | 3.4e-04 |
| 2x | 1.9e-03 |
| 4x | 1.1e-03 |
| 8x | 3.2e-04 |

The peak is 1.9e-03 near 2.1x. Without the bias correction it is 9.1e-03. Changing the
combined radius from 5 m to 20 m moves it from 7.7e-05 to 1.8e-03 (it scales with R^2).
Halving the uncertainty changes the answer by four orders of magnitude. That sensitivity is the result.

## What is assumed
- The fragment has no history here. It borrows the satellite's covariance and gets no bias correction. Debris
  is usually tracked worse than an active satellite, so its real uncertainty is likely larger.
- Error behaviour measured in September and October is applied to a December encounter.
- The two objects' errors are independent, motion is straight during the encounter, errors are Gaussian.
- The simulation check uses the same projected Gaussian. It confirms the integral, not the inputs.

## From one encounter to an insurer's loss (synthetic demo only)
A per-encounter probability is not an annual one. The demo (`pipelines/run.py --demo`) uses assumed annual
collision probabilities, insured values and loss shares to simulate a fleet's yearly loss, and reports the mean
(expected loss) and the 99.5% quantile (the tail an insurer holds capital against). Every input there is
assumed, so it illustrates the method only.

## Limits worth saying out loud
- One object and one encounter: an illustration. The sampling plan for a real calibration is in
  docs/sampling_proposal.md and docs/calibration_plan.md.
- General-perturbations elements are coarse. Operators use tracking-based covariances that are not public.
