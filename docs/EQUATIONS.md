# Equations (exact discrete time, dt = 0.05 s)

Symbols: x position, v speed (>= 0), d = x_obs - x distance to the obstacle, a commanded acceleration (constant within a step), b assumed braking deceleration (1.5 m/s^2), b_true real braking capability (= b except in the reduced_braking family), v_max = 2 m/s, a_acc = 1 m/s^2, t_act = 0.10 s (2 steps) actuation delay, t_r = t_act + dt = 0.15 s decision plus actuation delay, s = 0.5 m safety buffer, d_min = 0.3 m unsafe boundary.

## Motion (dynamics.py)

Applied acceleration `a = max(a_cmd, -b_true)`.

```
if a >= 0 or v + a*dt > 0:   x' = x + v*dt + 0.5*a*dt^2 ;  v' = v + a*dt
else:                        x' = x + v^2/(2|a|) ;          v' = 0     (stops inside the step)
```
This is the exact solution of x'' = a over one step; speed never becomes negative. A command issued at step k is applied at step k + 2 (queue).

## Braking feasibility (forward_brake)

Apply the commands already in flight, then brake at b_true until v = 0. Feasible iff final distance `d_final >= d_min`. Without queued commands and constant speed this is `d - v*t_act - v^2/(2*b_true) >= d_min`.

## Observations

Every step the robot generates a report (timestamp k, true distance d_k). It is dropped with probability `loss_p`, otherwise it arrives after `base_delay + burst extra` seconds. The controller uses the report with the newest timestamp that has arrived; `age = now - timestamp`. At t = 0 the initial distance is known (age 0).

## Rules (queue-aware, corrected 21 Dec 2026)

Let `pending` be the commands already in flight (they will take effect whatever the controller decides now). Reaction travel before a new stop command can act:

```
(x1, v1) = apply pending commands exactly (braking limited to b)        # travel x1, speed v1
a_e      = max(0, min(a_acc, (v_max - v1)/dt))                          # one more decision step, worst case
reach    = x1 + v1*dt + 0.5*a_e*dt^2          ;   v_e = min(v1 + a_e*dt, v_max)
state_margin = d_rep - reach - v_e^2/(2b) - s
margin       = state_margin - v_max*age
stopping_margin : stop when margin <= 0
state_only      : stop when state_margin <= 0                (ignores age)
fixed_timeout   : stop when age > T, or state_margin <= 0
```
When the robot cruises at `v_max` with nothing accelerating in the queue, `reach = v*t_r` and `v_e = v`, so `margin` equals the Week 1 formula `d - v_max*age - v*t_r - v^2/(2b) - s`.
Once a rule triggers the robot brakes until it stops (latched). `v_max*age` assumes the robot may have covered that distance since the report was taken, which is valid because the **speed limit now holds at every step** (nominal controller predicts the speed after the pending commands). The 0 unsafe entries within the declared bound are empirical, not a proof.

## Nominal controller

Predicts `(x_p, v_p)` after the pending commands; accelerates with `a = min(a_acc, (v_max - v_p)/dt)`; starts goal braking at `-b_nom` when `x_goal - x_p <= v_p^2/(2*min(b_nom, b_true)) + v_p*dt`.

## Outcomes

* unsafe boundary entry = `d < d_min` at any step (episode ends there)
* hazard = the nominal controller (no obstacle rule) would enter the unsafe boundary
* unnecessary stop = a rule stopped the robot in a non-hazard episode
* completed = robot stopped within 0.5 m of the goal without a rule stop
* unknown-state duration = time with `age > 0.5 s`
