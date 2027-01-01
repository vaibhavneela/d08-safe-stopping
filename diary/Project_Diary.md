# Project Diary: D08 Safe stopping when robot observations become stale

Neela Sri Vaibhav, 24WU0104070, III B.Tech AIML, Whales. Mentor: Dr. C. Rajesh Babu.

## Earlier entries (retained)

**10-12 December 2026 (project selection and Week 1 plan):** Registered for project D08 (receipt WX-0cbc055a-efc9-4391-bbeb-49d6106083fc, confirmed 10 December 2026). Prepared and submitted the Week 1 plan covering the problem, research question, baselines, dataset, evaluation measures, demonstration criteria and the four-week roadmap. Mentor acknowledged receipt.

## Entry: 20 December 2026 (implementation checkpoint)

**Work completed**
- Built the seeded 1D motion and delay simulator (`d08sim/`): exact discrete-time motion and braking equations (`docs/EQUATIONS.md`), a delayed and lossy observation channel, and an actuation delay of 2 steps.
- Implemented three stopping rules: fixed timeout, state-only baseline, and the proposed stopping-margin rule. Baselines use the same braking assumptions as the proposed rule.
- Generated the 200 synthetic scenarios (5 seeds x 5 families x 8) and saved them in `data/scenarios_200.json`. Tuned the fixed timeout on development families only.
- Added the two checks the mentor asked for: feasibility of braking at the trigger moment, and separation of initially unavoidable collisions from controller failures.
- 38 tests pass; saved fixtures with hand-derived expected results and observed outputs in `results/`.

**Observed results, original run (200 episodes; later corrected, see the 21 December entry):** stopping-margin 19 unsafe entries (all in the reduced-braking stress family, 0 within the declared braking bound), 5 unnecessary stops; state-only 72 unsafe entries; fixed timeout (T = 0.1 s) 1 unsafe entry but 99 unnecessary stops.

**Problems found:** the margin rule fails when real braking is weaker than the assumed value; the tuned timeout collapses to the smallest T; one hand-derived expected value (F2, state-only) was wrong and was corrected. Details in `results/known_failures.md`.

**How the mentor's feedback was addressed**
| Feedback (20 Dec) | Response |
|---|---|
| Send simulator, exact equations, baseline, seeds, saved tests | Delivered in the repository / ZIP (see README) |
| Check a stop is triggered while braking remains feasible | `trigger_feasible` computed by `forward_brake`; test shows a feasible trigger never ends in an unsafe entry |
| Distinguish unavoidable collisions from controller failures | Classification `unavoidable_initial_collision` vs `controller_failure_never_triggered` / `late_trigger`; fixtures F5, F5b |
| README with run commands and architecture | `README.md`, `docs/architecture.svg` |

**Tools used:** Python standard library, pytest, matplotlib, Git.
**Next implementation task (by the 23 December diary review):** sensitivity of the margin rule to the buffer `s`, braking bound `b` and actuation delay; confidence intervals over the five seeds; decide and justify the timeout tuning objective; start the evidence tables for the paper.

**Realistic completion:** the evidence freeze (15 January 2027) is on track for the simulator and baselines; the open dataset check and sensitivity study are the main remaining risks.

## Entry: 21 December 2026 (response to mentor feedback)

**Feedback received:** Dr. Rajesh ran commit fde0016 (macOS, Python 3.12): all 38 tests passed and all 200 scenarios matched my saved results. He found that the robot's speed exceeded the declared 2.00 m/s limit (2.05 and 2.10 m/s) because two queued acceleration commands took effect after the speed check, so `v_max * age` could underestimate travel. He asked me to account for queued commands, test the speed limit at every step, rerun all three rules on the same saved scenarios, preserve the original results, add decision traces, report goal attainment separately, and align the repository documents and diary.

**How it was addressed**
| Request | Response |
|---|---|
| Account for commands in the queue | Nominal controller and all three rules now use the state after the pending commands (`predict_through_queue`, `reach`); equations in `docs/EQUATIONS.md` |
| Test the speed limit at every step | Per-step maximum speed saved for every episode; new test over all 200 scenarios x 3 rules; I reproduced his finding first (peak 2.10 m/s, above 2.00 m/s in 200 of 200 margin runs) and the corrected maximum is 2.00 m/s |
| Rerun all three rules on the same saved scenarios | Done on the unchanged `data/scenarios_200.json`; timeout re-tuned on development families only (T = 0.1 s again) |
| Preserve the original results | `results/v1_original_fde0016/` |
| Decision traces (fresh, benign delay, increasing delay) | `docs/DECISION_TRACES.md` and `results/decision_traces/*.csv`, with report age, speed, margin, trigger reason, braking feasibility and minimum true clearance |
| Corrected results; goal attainment separate | `docs/CORRECTION_NOTE.md`; goal attained 100 / 100 and completed without intervention 98 / 100 for the stopping-margin rule |
| Reproducible package, documents under docs/, diary without drafting notes | Equations, architecture diagram, correction note and traces are under `docs/`; this diary has no drafting notes; ZIP built from the same tree |

**Corrected results (200 episodes):** stopping-margin rule 0 unsafe entries in the 160 episodes within the braking bound (80 hazards) and 16 unsafe entries in the 40 reduced-braking episodes (20 hazards; originally 19), 2 unnecessary stops (originally 5), both within the 0.5 m goal tolerance. State-only 49 unsafe entries within the bound; fixed timeout 99 unnecessary stops. The zero within the bound is a simulation result under explicit assumptions (declared v_max, braking bound, delays, noiseless reports), not a proof.

**Next implementation task (sensitivity study):** vary the buffer `s`, assumed braking `b` and actuation delay; justify the timeout objective and show the full trade-off curve; report variation across the five seeds; keep tuning on development families only.

## Entry: 27 December 2026 (runnable corrected checkpoint)

**Mentor feedback received on 23 December:** commit c0261c3 was run independently; all 44 tests passed and all 600 episode records matched apart from latency. The speed-limit correction was verified. Requested next: sensitivity study, justified timeout objective, per-seed variation, a stronger nominal-result cache, and a fresh final evaluation set. The revised schedule is first draft by 3 January, final evaluation by 10 January and submission by 15 January 2027.

**Correction made (base commit c0261c3)**

- Problem: the saved nominal result was looked up by scenario ID and parameters. If a scenario was changed but kept its ID, an old result could be reused and the outcome mislabelled.
- Fix: the lookup key in `d08sim/sim.py` now uses the full scenario content plus the parameters.
- Tests: 14 new test cases in `tests/test_nominal_cache.py`.

**Run commands**

```
python -m pytest -v
python -m d08sim.run_experiment
python -m d08sim.run_fixtures
```

**Expected and observed results**

| Check | Expected | Observed |
|---|---|---|
| New tests on the old code | Fail where the stale result is reused | 11 of 14 failed |
| All tests after the fix | All pass | 58 of 58 passed |
| Rerun of 200 scenarios x 3 rules | Same as c0261c3, because no saved scenario shares an ID | 600 of 600 records identical apart from latency |
| Stopping-margin rule, 160 within-bound episodes (80 hazards) | 0 unsafe entries | 0 |
| Stopping-margin rule, 40 reduced-braking episodes (20 hazards) | 16 unsafe entries | 16 |

**Limitations:** these are simulation findings under the declared speed, braking and delay assumptions, not a safety proof. The reduced-braking and combined families have now been inspected, so they are not an untouched final test set. The sensitivity study, timeout justification and uncertainty analysis are not done yet.

**Next tasks**

| Date | Task |
|---|---|
| 28-30 December | Sensitivity study (buffer, assumed braking, actuation delay) on development scenarios; timeout objective; per-seed variation; initial comparison tables; independent label checks; related-work comparison |
| 3 January | Complete first manuscript draft with evidence folder |
| 4-10 January | Mentor comments; final evaluation on fresh reserved seeds; evidence freeze |
| 11-15 January | Venue checks, mentor clearance and submission |

## Entry: 30 December 2026 (sensitivity study, partly complete)

**Work done (base commit cab3753):** added `d08sim/run_sensitivity.py`, `tests/test_sensitivity.py` and `docs/SENSITIVITY.md`. No existing rule, scenario or earlier result was changed.

**Run commands**

```
python -m pytest -v
python -m d08sim.run_sensitivity
```

| Check | Expected | Observed |
|---|---|---|
| All tests | All pass | 65 of 65 passed (58 earlier + 7 new) |
| Sweeps at default values | Same as the 27 December result | Margin rule 0 unsafe, 2 unnecessary in all four sweeps |
| Margin rule, buffer 0.2 m or less | Not known beforehand | 80/80 unsafe |
| Margin rule, true braking 80 % of assumed | Not known beforehand | 80/80 unsafe |

**Assistance:** Claude (an AI assistant) wrote and ran the sensitivity script and its tests, and drafted `docs/SENSITIVITY.md` and this entry.

**Still to do:** timeout-weight justification, related-work table, correction-to-evidence table, reserved final scenarios.

## Entry: 1 January 2027 (evidence for the 30 December review)

**Work done (base commit 4533cb6):** per-episode outputs, a fine sweep and paired trajectories at the 0/80 to 80/80 change, clustered uncertainty, reserved scenarios with hashes, and the correction-to-evidence table. The 31 December update was not sent on time.

**Commands**

```
python -m pytest -v
python -m d08sim.run_evidence
python -m d08sim.make_reserved --check
```

| Check | Expected | Observed |
|---|---|---|
| Braking boundary | 0.8696 from the calculation | 7/80 unsafe at 0.86, 0/80 at 0.87 |
| Buffer boundary | 0.30 m (= d_min) | 7/80 unsafe at 0.29 m, 0/80 at 0.30 m |
| Per-episode totals | Same as `sensitivity.csv` | Match |
| All tests | Pass | 72 of 72 passed |

**Correction to the 30 December entry:** the change from 0/80 to 80/80 looked instant only because the steps were coarse. In 0.01 steps it is gradual.

**Assistance:** Claude (an AI assistant) wrote and ran this code and its tests, and drafted the notes and this entry.

**Still to do:** timeout-weight justification, related-work comparison, and confirming the final protocol.

### Update, 1 January 2027 (evening)

- **Timeout weight:** I chose w = 3 and gave my reasons in `docs/SENSITIVITY.md`. Any weight above about 2.3 selects T = 0.1 s, so the earlier results do not change.
- **Assistance:** Claude explained the options and worded the paragraph. The reasons and the weight are my choices.
- **Still to do:** related-work comparison, and confirming the final protocol.
