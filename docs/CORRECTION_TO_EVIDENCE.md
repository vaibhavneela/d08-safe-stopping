# Correction-to-evidence table (1 January 2027)

| Mentor request | What was done | Evidence | Check | Status |
|---|---|---|---|---|
| Speed above 2.00 m/s (21 Dec) | Queued commands included in the speed limit | `docs/CORRECTION_NOTE.md`, `results/v2_corrected_c0261c3/` | `tests/test_experiment_properties.py` | Verified by mentor 23 Dec |
| Nominal cache used scenario ID only (23 Dec) | Key uses full scenario and parameters | `d08sim/sim.py`, commit cab3753 | `tests/test_nominal_cache.py` | Verified by mentor 27 Dec |
| Buffer, braking and actuation sensitivity | Four one-factor sweeps, three rules | `docs/SENSITIVITY.md`, `results/sensitivity/` | `tests/test_sensitivity.py` | Done, awaiting review |
| Per-episode outputs with IDs and seeds | 16,440 rows | `results/evidence/per_episode.csv` | Totals match the summary table in `tests/test_evidence.py` | Done, awaiting review |
| Explain 0/80 to 80/80 | Calculation, 0.01-step sweep, paired trajectories | `docs/BOUNDARY_AND_UNCERTAINTY.md`, `results/evidence/` | `tests/test_evidence.py` | Done, awaiting review |
| Clustered uncertainty | Seed and seed x family clusters | `results/evidence/clustered.csv` | Re-run `python -m d08sim.run_evidence` | Done, awaiting review |
| Full timeout trade-off | T from 0.1 to 4.0 s, weights 1 to 100 | `results/sensitivity/timeout_curve_dev.csv`, `timeout_weights_dev.csv` | Re-run `python -m d08sim.run_sensitivity` | Done, awaiting review |
| Fixed-timeout advantage under weak braking, with its cost | Braking ratio 0.8: 10/80 unsafe against 80/80, but 79/80 unnecessary stops | `results/sensitivity/sensitivity.csv` | `per_episode.csv` | Done, awaiting review |
| Reserved seeds with hashes | 800 scenarios, seeds 1000-1019, not run | `data/reserved/` | `python -m d08sim.make_reserved --check` | Set created; protocol is a draft |
| Timeout-weight justification | w = 3 chosen on development scenarios, with reasons | `docs/SENSITIVITY.md` | `timeout_weights_dev.csv` | Done, awaiting review |
| Related-work comparison | - | - | - | **Not done** |
| Earlier results unchanged | v1 and v2 folders kept | `results/v1_original_fde0016/`, `results/v2_corrected_c0261c3/` | `git diff cab3753 -- results/v1_original_fde0016 results/v2_corrected_c0261c3` is empty | Done |
