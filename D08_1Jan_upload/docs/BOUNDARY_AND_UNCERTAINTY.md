# Boundary, uncertainty and reserved scenarios (1 January 2027)

**Status:** diagnostic scenarios only (seeds 0-4). **Commands:** `python -m d08sim.run_evidence`, `python -m d08sim.make_reserved --check`.

## 1. Why the margin rule changes from 0/80 to 80/80

The 30 December table used coarse steps, so the change looked instant. In steps of 0.01 it is gradual (`results/evidence/boundary_sweep.csv`, 80 hazards):

| True / assumed braking | 0.81 | 0.82 | 0.83 | 0.84 | 0.85 | 0.86 | 0.87 |
|---|---|---|---|---|---|---|---|
| Unsafe | 80 | 75 | 57 | 39 | 19 | 7 | 0 |

| Buffer s (m) | 0.20 | 0.22 | 0.24 | 0.26 | 0.28 | 0.29 | 0.30 |
|---|---|---|---|---|---|---|---|
| Unsafe | 80 | 71 | 56 | 39 | 16 | 7 | 0 |

**Calculation.** Motion is `x' = x + v dt + a dt^2 / 2`, `v' = v + a dt`. Braking from v takes `v^2 / (2b)`.

- The rule aims to stop at s = 0.5 m. The unsafe boundary is d_min = 0.3 m, so the spare distance is 0.2 m.
- If true braking is r times the assumed b, the extra distance is `v^2 / (2b) * (1/r - 1)`.
- At v = 2 m/s and b = 1.5 m/s^2 this equals 0.2 m when r = 1/1.15 = **0.8696**. The sweep gives 7 unsafe at 0.86 and 0 at 0.87.
- For the buffer, the spare distance reaches zero at s = d_min = **0.30 m**. The sweep gives 7 unsafe at 0.29 and 0 at 0.30.

**Why it is gradual.** The controller decides every 0.05 s, in which the robot moves up to 0.1 m. Each scenario therefore triggers up to about 0.1 m early, which gives some scenarios a little more room than others.

**Assumptions.** Every braking case with r below 1 violates the declared braking assumption. The buffer cases do not: there, a buffer below d_min is simply a wrong design choice.

### Paired trajectories (scenario `s0_constant_delay_0`, actuation delay 0.1 s)

| Case | Trigger time (s) | True distance at trigger (m) | Braking feasible at trigger | Closest distance (m) | Unsafe |
|---|---|---|---|---|---|
| Braking ratio 0.82 | 11.05 | 2.117 | No | 0.2945 | Yes |
| Braking ratio 0.83 | 11.05 | 2.117 | Yes | 0.3106 | No |
| Buffer 0.28 m | 11.20 | 1.817 | No | 0.2970 | Yes |
| Buffer 0.29 m | 11.15 | 1.917 | Yes | 0.3837 | No |

Step-by-step files are in `results/evidence/traces/`. An unsafe run ends at the first step past the boundary, so its closest distance is not where the robot would finally have stopped.

## 2. Uncertainty when episodes share a seed or family

The earlier Wilson intervals treat each episode as independent. Episodes share generator seeds and families, so `clustered.csv` adds two checks:

- **Cluster bootstrap:** resamples whole clusters, 10,000 times. It cannot be used for 0/80, because every resample is also 0.
- **Cluster-level Wilson:** counts how many clusters had at least one event. It is deliberately cautious.

| Rule, outcome | Episodes | Bootstrap, 20 seed x family clusters | Clusters with an event | Cluster Wilson 95 % |
|---|---|---|---|---|
| stopping_margin, unsafe | 0/80 | not usable | 0/20 | 0-16.1 % |
| state_only, unsafe | 49/80 | 45.0-76.2 % | 17/20 | 64.0-94.8 % |
| fixed_timeout, unsafe | 0/80 | not usable | 0/20 | 0-16.1 % |
| stopping_margin, unnecessary | 2/80 | 0-6.2 % | 2/20 | 2.8-30.1 % |
| fixed_timeout, unnecessary | 79/80 | 96.2-100 % | 20/20 | 83.9-100 % |

The cluster Wilson column is the share of clusters with an event, not the share of episodes. With only the 5 seeds as clusters, 0/5 gives 0-43.4 %. So 0/80 does not show that the underlying risk is zero.

There were no initially unavoidable cases in this set. `per_episode.csv` has a separate column for them.

## 3. Reserved final scenarios (not run)

`data/reserved/` holds 800 new scenarios: seeds 1000-1019, five families, eight each. `manifest.json` records SHA-256 hashes of the scenarios and of the five controller and simulator files. **No rule has been run on them.** They use the same generator as the diagnostic set, so they test new random draws, not new kinds of situation.

Draft protocol, to be confirmed by Vaibhav before the final run:

1. Rules and parameters stay at the hashed versions; fixed timeout T = 0.1 s.
2. Run each of the three rules once on all 800 scenarios.
3. Report unsafe per hazard, unnecessary stops per non-hazard, and unavoidable cases separately, with the reduced_braking family kept apart.
4. Use the uncertainty methods above.
5. Report the results whatever they show. Any later change needs a new reserved set.
