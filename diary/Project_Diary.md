# Project Diary: D08 Safe stopping when robot observations become stale

Neela Sri Vaibhav, 24WU0104070, III B.Tech AIML, Whales. Mentor: Dr. C. Rajesh Babu.

## Earlier entries (retained)

> **[Vaibhav: paste your previous diary entries here word for word before sending. I did not have them, so I have not invented any.]**
> Known from the record: Week 1 plan (project choice, research question, baselines, dataset, roadmap) was prepared and submitted on 12 December 2026; project registration confirmed 10 December 2026 (receipt WX-0cbc055a-efc9-4391-bbeb-49d6106083fc).

## Entry: 20 December 2026 (implementation checkpoint)

**Work completed**
- Built the seeded 1D motion and delay simulator (`d08sim/`): exact discrete-time motion and braking equations (`docs/EQUATIONS.md`), a delayed and lossy observation channel, and an actuation delay of 2 steps.
- Implemented three stopping rules: fixed timeout, state-only baseline, and the proposed stopping-margin rule. Baselines use the same braking assumptions as the proposed rule.
- Generated the 200 synthetic scenarios (5 seeds x 5 families x 8) and saved them in `data/scenarios_200.json`. Tuned the fixed timeout on development families only.
- Added the two checks the mentor asked for: feasibility of braking at the trigger moment, and separation of initially unavoidable collisions from controller failures.
- 38 tests pass; saved fixtures with hand-derived expected results and observed outputs in `results/`.

**Observed results** (200 episodes): stopping-margin 19 unsafe entries (all in the reduced-braking stress family, 0 within the declared braking bound), 5 unnecessary stops; state-only 72 unsafe entries; fixed timeout (T = 0.1 s) 1 unsafe entry but 99 unnecessary stops.

**Problems found:** the margin rule fails when real braking is weaker than the assumed value; the tuned timeout collapses to the smallest T; one hand-derived expected value (F2, state-only) was wrong and was corrected. Details in `results/known_failures.md`.

**How the mentor's feedback was addressed**
| Feedback (20 Dec) | Response |
|---|---|
| Send simulator, exact equations, baseline, seeds, saved tests | Delivered in the repository / ZIP (see README) |
| Check a stop is triggered while braking remains feasible | `trigger_feasible` computed by `forward_brake`; test shows a feasible trigger never ends in an unsafe entry |
| Distinguish unavoidable collisions from controller failures | Classification `unavoidable_initial_collision` vs `controller_failure_never_triggered` / `late_trigger`; fixtures F5, F5b |
| README with run commands and architecture | `README.md`, `docs/architecture.svg` |

**Tools used:** I used Claude (AI assistant) to help write the first version of the code, tests and documentation. [Vaibhav: confirm this is accurate and follows the university's AI-use policy, and make sure you can explain every file.]

**Next implementation task (by the 23 December diary review):** sensitivity of the margin rule to the buffer `s`, braking bound `b` and actuation delay; confidence intervals over the five seeds; decide and justify the timeout tuning objective; start the evidence tables for the paper.

**Realistic completion:** the evidence freeze (15 January 2027) is on track for the simulator and baselines; the open dataset check and sensitivity study are the main remaining risks.
