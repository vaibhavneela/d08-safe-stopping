# D08: Safe stopping when robot observations become stale

Woxsen University in-house internship, project D08. Student: Neela Sri Vaibhav (24WU0104070, III B.Tech AIML, Whales). Mentor: Dr. C. Rajesh Babu.
Status: **20 December 2026 implementation checkpoint** (first implementation task: seeded motion and delay simulator + baseline stopping rule).

A reproducible 1D simulation of a robot that approaches a goal while an obstacle may lie in its path. The robot learns the obstacle distance only from delayed, lossy reports. Three stopping rules are compared:

| Rule | Stops when |
|---|---|
| `fixed_timeout` (baseline 1) | no fresh report for T seconds, or the state-only condition holds |
| `state_only` (baseline 2) | `d_rep - v*t_r - v^2/(2b) - s <= 0`, i.e. ignores how old the report is |
| `stopping_margin` (proposed) | `d_rep - v_max*age - v*t_r - v^2/(2b) - s <= 0` |

Both baselines use the same braking assumptions as the proposed rule (b, t_r, s); the only difference being tested is whether the age of the report is accounted for. Equations and symbols: [docs/EQUATIONS.md](docs/EQUATIONS.md).

## Install and run (tested from a clean copy; Python 3.10+)

```bash
git clone <repo-url> d08 && cd d08          # or: unzip D08_checkpoint_20Dec2026.zip && cd d08
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt             # pytest (required), matplotlib (optional, plots only)

python -m pytest -v                         # 38 tests, ~1 s
python -m d08sim.run_experiment             # regenerates data/ and results/ (~7 s)
python -m d08sim.run_fixtures               # observed outputs for the saved test inputs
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
tests/                    38 pytest tests;  tests/fixtures = saved inputs + hand-derived expected results
data/scenarios_200.json   the saved 200 scenarios (seeds 0-4)
results/                  episodes.csv, summary.json, tuning, trade-off CSV/PNG, observed outputs, test log
```

## Scenario seeds and dataset

Synthetic only (my own simulator). Seeds 0-4; each scenario seed is `seed*100000 + family_index*1000 + episode_index` and the channel has its own stored `channel_seed`, so every episode is exactly repeatable. Families: `constant_delay` (0-2 s), `delay_burst`, `packet_loss` (20-90 %), `reduced_braking` (true braking 50-90 % of the assumed b: a *stress test outside the declared bound*), `combined`. Half of the episodes have an obstacle in the path (hazard), half have the obstacle behind the goal (no hazard, so stopping early is an unnecessary stop). The fixed-timeout T is tuned on the dev families (constant_delay, delay_burst, packet_loss) only; reduced_braking and combined are the held-out test families.

## Checks required by the mentor

* **Stop triggered while braking remains feasible.** At the moment a rule triggers, `forward_brake` applies the commands already in flight and then brakes at the true deceleration; `trigger_feasible` records whether the robot would still end at least `d_min` from the obstacle. Test `test_trigger_feasible_implies_no_boundary_entry` checks that a feasible trigger never ends in an unsafe entry (it held on all runs).
* **Unavoidable collisions vs controller failures.** An episode is `unavoidable_initial_collision` if even an oracle braking at step 0 with perfect information cannot stay `d_min` away (fixtures F5/F5b, started at 2 m/s). Any other collision is a controller failure, split into `never_triggered` and `late_trigger` (stop issued when braking was already infeasible).

## Results (observed; `results/summary.json`, `results/episodes.csv`)

All 200 episodes (100 hazard, 100 no-hazard). T tuned on dev = 0.1 s.

| Rule | Unsafe entries | Unnecessary stops | Completed (no-hazard) |
|---|---|---|---|
| fixed_timeout (T = 0.1 s) | 1 | 99 | 1 of 100 |
| state_only | 72 | 0 | 100 of 100 |
| stopping_margin | 19 | 5 | 95 of 100 |

The 19 unsafe entries of `stopping_margin` are all in `reduced_braking` (braking weaker than the declared bound). In the 160 episodes within the declared bound it had **0 unsafe entries and 5 unnecessary stops**; `state_only` had 52 unsafe entries there. Trade-off plots: `results/tradeoff_inbounds.png`, `results/tradeoff_test.png`.

## Known failures and limitations

See [results/known_failures.md](results/known_failures.md). Short version: the margin rule fails when true braking is weaker than the assumed `b` (19 of 20 reduced_braking episodes); the "tuned" fixed timeout collapses to T = 0.1 s, which stops almost every time (use the swept curve for a fairer comparison); results are one synthetic 1D model, 5 seeds, no confidence intervals yet.

## Reproducibility

`python -m d08sim.run_experiment` regenerates `data/scenarios_200.json` byte-for-byte (checked by a test) and all results except the wall-clock `decision_latency_us` column.
