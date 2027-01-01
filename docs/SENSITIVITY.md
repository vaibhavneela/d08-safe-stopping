# Sensitivity study (30 December 2026)

**Status:** diagnostic. It uses the 200 scenarios that have already been inspected (seeds 0-4), so it is not a final evaluation.
**Base commit:** cab3753. **Command:** `python -m d08sim.run_sensitivity` (about 30 s). **Outputs:** `results/sensitivity/`.

One factor changes at a time. The timeout stays at T = 0.1 s and is not re-tuned. Unsafe entries are counted out of hazard episodes and unnecessary stops out of non-hazard episodes. Intervals are 95 % Wilson intervals, which treat episodes as independent.

![sensitivity](../results/sensitivity/sensitivity.png)

## Comparison at the declared defaults (`comparison.csv`)

| Set | Rule | Unsafe / hazards (95 % interval) | Unnecessary / non-hazards (95 % interval) |
|---|---|---|---|
| Within bound, 160 | fixed_timeout | 0/80 (0-4.6 %) | 79/80 (93.3-99.8 %) |
| | state_only | 49/80 (50.3-71.2 %) | 0/80 (0-4.6 %) |
| | stopping_margin | 0/80 (0-4.6 %) | 2/80 (0.7-8.7 %) |
| Reduced-braking stress, 40 | fixed_timeout | 1/20 (0.9-23.6 %) | 20/20 (83.9-100 %) |
| | state_only | 20/20 (83.9-100 %) | 0/20 (0-16.1 %) |
| | stopping_margin | 16/20 (58.4-91.9 %) | 0/20 (0-16.1 %) |

Per seed, within bound (16 hazards and 16 non-hazards each, seeds 0 to 4; `per_seed.csv`):

| Rule | Unsafe | Unnecessary |
|---|---|---|
| fixed_timeout | 0, 0, 0, 0, 0 | 15, 16, 16, 16, 16 |
| state_only | 9, 9, 9, 10, 12 | 0, 0, 0, 0, 0 |
| stopping_margin | 0, 0, 0, 0, 0 | 0, 0, 0, 1, 1 |

## Margin rule when one setting changes (160 within-bound scenarios, 80 hazards; `sensitivity.csv`)

| Factor | 0/80 unsafe at | 80/80 unsafe at | Unnecessary stops out of 80 |
|---|---|---|---|
| Buffer s (default 0.5 m) | 0.3 m and above | 0.2 m and below | 1 at 0.3 m, 2 at 0.5 m, 31 at 2.0 m |
| Assumed braking b (default 1.5 m/s², true 1.5) | 1.75 and below | 2.0 and above | 2 throughout |
| True / assumed braking (default 1.0) | 0.9 and above | 0.8 and below | 2 to 4 |
| Actuation delay (default 0.1 s, known to the controller) | 0 to 0.8 s | none | 2 to 3 |

**Why it changes.** (Finer steps show a gradual change: see [BOUNDARY_AND_UNCERTAINTY.md](BOUNDARY_AND_UNCERTAINTY.md).) The rule plans to stop at distance s from the obstacle, and the unsafe boundary is d_min = 0.3 m. The spare distance is therefore s - d_min = 0.2 m. From 2 m/s, braking at 80 % of the assumed value needs about 0.33 m more than planned, which is over 0.2 m. At 90 % it needs about 0.15 m, which fits.

With true braking at 80 % of the assumed value, the fixed timeout had 10/80 unsafe entries against 80/80 for the margin rule. It also stopped unnecessarily in 79/80 non-hazard episodes.

## Timeout chosen under different weights (development families only; `timeout_weights_dev.csv`)

Objective: `w * unsafe + unnecessary`, on 60 hazards and 60 non-hazards.

| w | Best T (s) | Unsafe | Unnecessary |
|---|---|---|---|
| 1 | 2.0 | 29/60 | 0/60 |
| 2 | 1.0 | 14/60 | 27/60 |
| 3, 5, 10, 20, 50, 100 | 0.1 | 0/60 | 59/60 |

The full curve is in `timeout_curve_dev.csv`. T = 0.1 s is also the smallest value in the tested grid.

**Justification of the weight:** _to be written by Vaibhav._

## Limitations

- Actuation delay is always known to the controller. An unexpected delay is not tested.
- Factors are varied one at a time, so combinations are not covered.
- Hazard and non-hazard counts come from a synthetic generator, not from real driving data.
- These are simulation findings under stated assumptions, not a safety proof.
