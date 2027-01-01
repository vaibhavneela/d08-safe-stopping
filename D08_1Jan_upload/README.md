# D08: Safe stopping when robot observations become stale

Woxsen University in-house internship, project D08. Student: Neela Sri Vaibhav (24WU0104070, III B.Tech AIML, Whales). Mentor: Dr. C. Rajesh Babu.
Status: **21 December 2026, corrected checkpoint** (speed-limit/queued-command fix after mentor feedback; see [docs/CORRECTION_NOTE.md](docs/CORRECTION_NOTE.md)). Original 20 December results are kept in `results/v1_original_fde0016/`. The 23 December corrected results are kept in `results/v2_corrected_c0261c3/`. **27 December checkpoint:** the saved nominal (counterfactual) result is now looked up by full scenario content and parameters, not by scenario ID; no reported result changed. **30 December:** sensitivity study on the diagnostic scenarios added ([docs/SENSITIVITY.md](docs/SENSITIVITY.md)); final evaluation still pending. **1 January:** boundary, clustered uncertainty and reserved scenarios ([docs/BOUNDARY_AND_UNCERTAINTY.md](docs/BOUNDARY_AND_UNCERTAINTY.md)) and [correction-to-evidence table](docs/CORRECTION_TO_EVIDENCE.md).

A reproducible 1D simulation of a robot that approaches a goal while an obstacle may lie in its path. The robot learns the obstacle distance only from delayed, lossy reports. Three stopping rules are compared:

| Rule | Stops when |
|---|---|
| `fixed_timeout` (baseline 1) | no fresh report for T seconds, or the state-only condition holds |
| `state_only` (baseline 2) | `state_margin <= 0`, i.e. ignores how old the report is |
| `stopping_margin` (proposed) | `state_margin - v_max*age <= 0` |

where `state_margin = d_rep - reach - v_e^2/(2b) - s` and `reach` is the distance travelled before a stop command can act, **computed from the commands already in the queue** (equals `v*t_r` when cruising at `v_max`; see the equations file).

Both baselines use the same braking assumptions as the proposed rule (b, t_r, s); the only difference being tested is whether the age of the report is accounted for. Equations and symbols: [docs/EQUATIONS.md](docs/EQUATIONS.md).

## Install and run (tested from a clean copy; Python 3.10+)

```bash
git clone https://github.com/vaibhavneela/d08-safe-stopping.git d08 && cd d08
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt             # pytest (required), matplotlib (optional, plots only)

python -m pytest -v                         # 72 tests, ~10 s
python -m d08sim.run_experiment             # regenerates data/ and results/ (~7 s)
python -m d08sim.run_fixtures               # observed outputs for the saved test inputs
python -m d08sim.make_traces                # per-step decision traces -> results/decision_traces/, docs/DECISION_TRACES.md
python -m d08sim.run_sensitivity            # sensitivity study -> results/sensitivity/ (~30 s), see docs/SENSITIVITY.md
python -m d08sim.run_evidence               # boundary, per-episode and clustered evidence -> results/evidence/ (~20 s)
python -m d08sim.make_reserved --check      # verify hashes of the reserved final scenarios (never run yet)
```

No other dependencies: the simulator uses only the Python standard library.

## Architecture

![architecture](docs/architecture.svg)

```
d08sim/params.py          declared parameters (dt, v_max, b, t_act, s, d_min ...)
d08sim/dynamics.py        exact discrete-time motion/braking + forward_brake feasibility check
d08sim/rules.py           fixed_timeout, state_only, stopping_margin
d08sim/scenarios.py       seeded scenario generator (200 = 5 seeds x 5 families x 8)
d08sim/sim.py             episode loop, delayed/lossy channel, outcome classification
d08sim/run_experiment.py  tune T on dev families, evaluate all rules, write results/
d08sim/run_fixtures.py    observed outputs for tests/fixtures
d08sim/make_traces.py     decision traces (fresh, benign delay, increasing delay)
tests/                    72 pytest tests;  tests/fixtures = saved inputs + hand-derived expected results
data/scenarios_200.json   the saved 200 scenarios (seeds 0-4)
results/                  episodes.csv, summary.json, tuning, trade-off CSV/PNG, observed outputs, test log
```

## Scenario seeds and dataset

Synthetic only (my own simulator). Seeds 0-4; each scenario seed is `seed*100000 + family_index*1000 + episode_index` and the channel has its own stored `channel_seed`, so every episode is exactly repeatable. Families: `constant_delay` (0-2 s), `delay_burst`, `packet_loss` (20-90 %), `reduced_braking` (true braking 50-90 % of the assumed b: a *stress test outside the declared bound*), `combined`. Half of the episodes have an obstacle in the path (hazard), half have the obstacle behind the goal (no hazard, so stopping early is an unnecessary stop). The fixed-timeout T is tuned on the dev families (constant_delay, delay_burst, packet_loss) only; reduced_braking and combined were not used for tuning, but their results have been inspected during correction, so they are **not an untouched final test set**. Fresh seeds or scenario families are reserved for the final evaluation.

## Checks required by the mentor

* **Stop triggered while braking remains feasible.** At the moment a rule triggers, `forward_brake` applies the commands already in flight and then brakes at the true deceleration; `trigger_feasible` records whether the robot would still end at least `d_min` from the obstacle. Test `test_trigger_feasible_implies_no_boundary_entry` checks that a feasible trigger never ends in an unsafe entry (it held on all runs). Per-step traces with report age, speed, margin, trigger reason, feasibility and clearance are in `docs/DECISION_TRACES.md`.
* **Unavoidable collisions vs controller failures.** An episode is `unavoidable_initial_collision` if even an oracle braking at step 0 with perfect information cannot stay `d_min` away (fixtures F5/F5b, started at 2 m/s). Any other collision is a controller failure, split into `never_triggered` and `late_trigger` (stop issued when braking was already infeasible).

## Results (observed after the 21 Dec correction; `results/summary.json`, `results/episodes.csv`)

200 episodes: 160 within the declared braking bound (80 hazards) + 40 reduced-braking stress episodes (20 hazards). T tuned on dev families only = 0.1 s. Speed never exceeds 2.00 m/s in any run (tested at every step).

| Rule | Unsafe, 160 within bound | Unsafe, 40 reduced braking | Unnecessary stops | Completed without intervention | Goal attained (any way) |
|---|---|---|---|---|---|
| stopping_margin | **0** | 16 (of 20 hazards) | 2 | 98 / 100 | 100 / 100 |
| state_only | 49 | 20 | 0 | 100 / 100 | 100 / 100 |
| fixed_timeout (T = 0.1 s) | 0 | 1 | 99 | 1 / 100 | 1 / 100 |

Both unnecessary stops of `stopping_margin` ended within the 0.5 m goal tolerance, which is why goal attainment (100) is reported separately from completion without intervention (98). The 0 unsafe entries within the bound are a **simulation result under explicit assumptions**, not a proof. Before/after comparison with the first version: [docs/CORRECTION_NOTE.md](docs/CORRECTION_NOTE.md). Decision traces: [docs/DECISION_TRACES.md](docs/DECISION_TRACES.md). Trade-off plots: `results/tradeoff_inbounds.png`, `results/tradeoff_test.png`.

## Known failures and limitations

See [results/known_failures.md](results/known_failures.md). Short version: the margin rule fails when true braking is weaker than the assumed `b` (16 unsafe entries in the 40 reduced_braking episodes); the "tuned" fixed timeout collapses to T = 0.1 s, which stops almost every time (use the swept curve for a fairer comparison); results are one synthetic 1D model, 5 seeds, no confidence intervals yet (per-seed variation is in `summary.json`).

## Reproducibility

`python -m d08sim.run_experiment` regenerates `data/scenarios_200.json` byte-for-byte (checked by a test) and all results except the wall-clock `decision_latency_us` column.
