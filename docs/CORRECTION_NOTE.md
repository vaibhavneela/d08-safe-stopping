# Correction note, 21 December 2026: speed limit and queued commands

**Finding (Dr. Rajesh, after running commit fde0016 on macOS, Python 3.12).** In `s0_constant_delay_0` the speed reached 2.00 m/s and then rose to 2.05 and 2.10 m/s as two queued acceleration commands took effect, exceeding the declared limit `v_max = 2.00 m/s`. The stopping-margin rule multiplies report age by `v_max`, so travel since the last report could be underestimated.

**Reproduced.** I re-ran the original code with a per-step speed check: peak speed 2.10 m/s, above 2.00 m/s in **200 of 200** `stopping_margin` runs, 200 of 200 `state_only` runs and 48 of 200 `fixed_timeout` runs (the timeout stops early, so it often never reaches the limit).

**Cause.** The nominal controller chose its acceleration from the *current* speed and ignored the two commands (2 steps = actuation delay 0.10 s) already in flight. The rules also used the current speed, not the speed the robot would have when a new stop command could first act.

**Fix (all in code, tested).**
1. Nominal controller (`sim.py`) predicts the state after the pending commands (`dynamics.predict_through_queue`) and limits its next command so the speed cannot exceed `v_max` at the moment that command takes effect. The goal-braking decision uses the same predicted state.
2. All three rules (`rules.py`) are queue-aware: reaction travel = the pending commands applied exactly, plus one more decision step at the largest allowed acceleration, then braking at the assumed `b`. When the robot cruises at `v_max` this equals the original `v*t_r + v^2/(2b)`.
3. The speed limit is tested at **every step** for all 200 scenarios and all three rules, and the maximum speed and a `speed_limit_ok` flag are saved per episode (`results/episodes.csv`). Test: `test_speed_limit_holds_at_every_step_for_all_rules_and_scenarios`.
4. All three rules were re-run on the **same saved scenarios** (`data/scenarios_200.json` is unchanged). The timeout T was re-tuned on the development families only (result is again T = 0.1 s).

**Original results are preserved** in `results/v1_original_fde0016/` (summary, per-episode CSV, tuning, plots, test log, original known-failures note).

## Before and after (200 episodes: 160 within the declared braking bound incl. 80 hazards, and 40 reduced-braking incl. 20 hazards)

| Rule | Unsafe, all 200 (v1 → corrected) | Unsafe, 160 within bound | Unsafe, reduced braking (40 eps, 20 hazards) | Unnecessary stops | Completed without intervention | Goal attained (any way) | Speed > 2.00 m/s (v1 → corrected) |
|---|---|---|---|---|---|---|---|
| stopping_margin | 19 → 16 | 0 → 0 | 19 → 16 | 5 → 2 | 95 → 98 | 100 | 200 → 0 episodes |
| state_only | 72 → 69 | 52 → 49 | 20 → 20 | 0 → 0 | 100 → 100 | 100 | 200 → 0 episodes |
| fixed_timeout (T = 0.1 s) | 1 → 1 | 0 → 0 | 1 → 1 | 99 → 99 | 1 → 1 | 1 | 48 → 0 episodes |

Goal attainment is now reported separately from completion without intervention. For `stopping_margin` all 100 non-hazard episodes end within the 0.5 m goal tolerance: 98 without intervention and the 2 unnecessary stops (both `constant_delay`) that stopped inside the tolerance. The corrected maximum speed over all runs is exactly 2.00 m/s.

## Honest reading

* The headline did not change: 0 unsafe entries in the 160 within-bound episodes (80 hazards) is still a **simulation result under explicit assumptions** (declared `v_max`, `b`, `t_act`, bounded buffer, noiseless reports), not a proof.
* The earlier 19 of 20 reduced-braking failures become 16 of 20; the rule still fails when real braking is weaker than assumed.
* Variation across the five seeds within the bound (`results/summary.json`, `per_seed_within_bound`): stopping_margin unsafe 0/0/0/0/0 and unnecessary 0/0/0/1/1 per 32 episodes; state_only unsafe 9/9/9/10/12.
