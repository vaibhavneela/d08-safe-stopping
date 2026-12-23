# Decision traces (stopping-margin rule, queue-aware)

Scenario geometry for all three: obstacle at 14 m, goal at 20 m (so the obstacle is a hazard), b_true = b = 1.5 m/s^2.
Columns: t = time; age = age of the newest report; v = speed; d_rep = reported distance; d_true = true distance; margin = stopping margin (stop when <= 0); feasible = would braking still keep >= d_min = 0.3 m if a stop were issued now; clearance = minimum true distance to the obstacle so far.

## T1_fresh_observations: Fresh observations (no delay, no loss)

| t (s) | age (s) | v (m/s) | d_rep (m) | d_true (m) | margin (m) | feasible | decision |
|---|---|---|---|---|---|---|---|
| 4.50 | 0.00 | 2.00 | 7.20 | 7.20 | 5.07 | True | continue |
| 5.00 | 0.00 | 2.00 | 6.20 | 6.20 | 4.07 | True | continue |
| 5.50 | 0.00 | 2.00 | 5.20 | 5.20 | 3.07 | True | continue |
| 6.00 | 0.00 | 2.00 | 4.20 | 4.20 | 2.07 | True | continue |
| 6.50 | 0.00 | 2.00 | 3.20 | 3.20 | 1.07 | True | continue |
| 6.90 | 0.00 | 2.00 | 2.40 | 2.40 | 0.27 | True | continue |
| 6.95 | 0.00 | 2.00 | 2.30 | 2.30 | 0.17 | True | continue |
| 7.00 | 0.00 | 2.00 | 2.20 | 2.20 | 0.07 | True | continue |
| 7.05 | 0.00 | 2.00 | 2.10 | 2.10 | -0.03 | True | STOP (margin<=0) |

Trigger reason: **margin<=0** at t = 7.05 s; braking feasible at the trigger: **True**; minimum true clearance: **0.567 m** (unsafe boundary 0.3 m); peak speed 2.00 m/s.

Same scenario, other rules: state_only: safe_stop (min clearance 0.57 m); fixed_timeout T=0.1: safe_stop (min clearance 0.57 m).

## T2_benign_constant_delay: Benign constant delay of 0.3 s

| t (s) | age (s) | v (m/s) | d_rep (m) | d_true (m) | margin (m) | feasible | decision |
|---|---|---|---|---|---|---|---|
| 4.50 | 0.30 | 2.00 | 7.80 | 7.20 | 5.07 | True | continue |
| 5.00 | 0.30 | 2.00 | 6.80 | 6.20 | 4.07 | True | continue |
| 5.50 | 0.30 | 2.00 | 5.80 | 5.20 | 3.07 | True | continue |
| 6.00 | 0.30 | 2.00 | 4.80 | 4.20 | 2.07 | True | continue |
| 6.50 | 0.30 | 2.00 | 3.80 | 3.20 | 1.07 | True | continue |
| 6.90 | 0.30 | 2.00 | 3.00 | 2.40 | 0.27 | True | continue |
| 6.95 | 0.30 | 2.00 | 2.90 | 2.30 | 0.17 | True | continue |
| 7.00 | 0.30 | 2.00 | 2.80 | 2.20 | 0.07 | True | continue |
| 7.05 | 0.30 | 2.00 | 2.70 | 2.10 | -0.03 | True | STOP (margin<=0) |

Trigger reason: **margin<=0** at t = 7.05 s; braking feasible at the trigger: **True**; minimum true clearance: **0.567 m** (unsafe boundary 0.3 m); peak speed 2.00 m/s.

Same scenario, other rules: state_only: controller_failure_late_trigger (min clearance 0.27 m); fixed_timeout T=0.1: safe_stop (min clearance 13.98 m).

## T3_increasing_delay_near_boundary: Delay stepping up from 0.1 s to 1.7 s while the robot nears the obstacle

| t (s) | age (s) | v (m/s) | d_rep (m) | d_true (m) | margin (m) | feasible | decision |
|---|---|---|---|---|---|---|---|
| 4.50 | 0.10 | 2.00 | 7.40 | 7.20 | 5.07 | True | continue |
| 5.00 | 0.10 | 2.00 | 6.40 | 6.20 | 4.07 | True | continue |
| 5.50 | 0.50 | 2.00 | 6.20 | 5.20 | 3.07 | True | continue |
| 6.00 | 0.50 | 2.00 | 5.20 | 4.20 | 2.07 | True | continue |
| 6.50 | 0.90 | 2.00 | 5.00 | 3.20 | 1.07 | True | continue |
| 6.90 | 0.90 | 2.00 | 4.20 | 2.40 | 0.27 | True | continue |
| 6.95 | 0.90 | 2.00 | 4.10 | 2.30 | 0.17 | True | continue |
| 7.00 | 0.90 | 2.00 | 4.00 | 2.20 | 0.07 | True | continue |
| 7.05 | 0.90 | 2.00 | 3.90 | 2.10 | -0.03 | True | STOP (margin<=0) |

Trigger reason: **margin<=0** at t = 7.05 s; braking feasible at the trigger: **True**; minimum true clearance: **0.567 m** (unsafe boundary 0.3 m); peak speed 2.00 m/s.

Same scenario, other rules: state_only: controller_failure_never_triggered (min clearance 0.20 m); fixed_timeout T=0.1: safe_stop (min clearance 4.47 m).
