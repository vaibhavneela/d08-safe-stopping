"""Seeded episode simulator: robot + delayed/lossy observation channel + one stopping rule."""
import json
import random
import time
from typing import Dict, List, Optional

from .dynamics import BRAKE, apply_cmd, forward_brake, predict_through_queue
from .params import Params
from .rules import Rule


def make_channel(scn: Dict, p: Params):
    """Deterministic channel from the scenario: per generation step -> (dropped, delay_steps).
    Uses only scn['channel_seed'] so the same scenario always gives the same channel."""
    rng = random.Random(scn["channel_seed"])
    n = int(p.t_max / p.dt) + 1
    dropped, delay = [], []
    for i in range(n):
        t = i * p.dt
        extra = 0.0
        for (t0, dur, ex) in scn["bursts"]:
            if t0 <= t < t0 + dur:
                extra += ex
        dropped.append(rng.random() < scn["loss_p"])
        delay.append(int(round((scn["base_delay_s"] + extra) / p.dt)))
    return dropped, delay


def initial_unavoidable(scn: Dict, p: Params) -> bool:
    """True if even an oracle with perfect information that brakes at step 0 cannot stay >= d_min."""
    safe, _ = forward_brake(0.0, scn["v0"], [0.0] * p.k_act, scn["x_obs"], scn["b_true"], p.dt, p.d_min)
    return not safe


def run_episode(scn: Dict, rule: Optional[Rule], p: Params = Params(), trace: bool = False) -> Dict:
    """Run one episode.  rule=None is the nominal (never-stops-for-obstacle) controller, used as the
    counterfactual to decide whether a stop was necessary."""
    dt, b_true = p.dt, scn["b_true"]
    x_o, x_g = scn["x_obs"], scn["x_goal"]
    x, v = 0.0, scn["v0"]
    dropped, delay = make_channel(scn, p)
    arrivals: Dict[int, List] = {}
    obs = (0, x_o - x)                      # mission setup: initial distance known at t=0 (age 0)
    queue = [0.0] * p.k_act                 # commands in flight (actuation delay)
    latched, goal_braking, moved = False, False, False
    stop_step, trigger_feasible = None, None
    min_d = x_o - x
    unknown_steps = 0
    lat_total, n_dec = 0.0, 0
    n_steps = int(p.t_max / dt)
    max_speed = v
    rows: List[Dict] = []
    collided, end_reason = False, "timeout"

    for k in range(n_steps):
        d = x_o - x
        # --- observation channel: generate at step k, deliver everything arriving at k
        if not dropped[k]:
            arrivals.setdefault(k + delay[k], []).append((k, d))
        for o in arrivals.pop(k, []):
            if o[0] > obs[0]:
                obs = o
        age = (k - obs[0]) * dt
        if age > p.usable_age:
            unknown_steps += 1
        # --- controller decision
        trig_reason, trig_margin = "", None
        if not latched:
            if rule is not None:
                t0 = time.perf_counter()
                stop, trig_reason, trig_margin = rule.eval(obs[1], age, v, queue, p)
                lat_total += time.perf_counter() - t0
                n_dec += 1
                if stop:
                    latched, stop_step = True, k
                    trigger_feasible, _ = forward_brake(x, v, queue, x_o, b_true, dt, p.d_min)
            if not latched:
                # nominal controller works on the state AFTER the commands already in flight take effect
                x_p, v_p = predict_through_queue(x, v, queue, b_true, dt)
                g = x_g - x_p
                b_eff = min(p.b_nom, b_true)
                if not goal_braking and v_p > 0 and g <= v_p * v_p / (2 * b_eff) + v_p * dt:
                    goal_braking = True
                if goal_braking:
                    cmd = -p.b_nom
                elif v_p < p.v_max:
                    cmd = min(p.a_acc, (p.v_max - v_p) / dt)
                else:
                    cmd = 0.0
            else:
                cmd = BRAKE
        else:
            cmd = BRAKE
        if trace:
            feas, _ = forward_brake(x, v, queue, x_o, b_true, dt, p.d_min)
            rows.append({"k": k, "t_s": round(k * dt, 3), "report_age_s": round(age, 3), "speed_mps": round(v, 4),
                         "d_reported_m": round(obs[1], 3), "d_true_m": round(d, 3),
                         "margin_m": None if trig_margin is None else round(trig_margin, 3),
                         "trigger_reason": trig_reason if (trig_reason != "none" and latched and stop_step == k) else "",
                         "stop_issued": bool(latched and stop_step == k), "latched": latched,
                         "braking_feasible_now": feas, "min_true_clearance_so_far_m": round(min_d, 3)})
        queue.append(cmd)
        x, v = apply_cmd(x, v, queue.pop(0), b_true, dt)
        d = x_o - x
        min_d = min(min_d, d)
        max_speed = max(max_speed, v)
        if v > 0:
            moved = True
        if d < p.d_min:
            collided, end_reason = True, "boundary_entry"
            break
        if moved and v == 0.0:
            end_reason = "stopped"
            break

    stopped_by_rule = latched
    completed = (not latched) and (v == 0.0) and abs(x - x_g) <= p.goal_tol and not collided
    speed_ok = max_speed <= p.v_max + 1e-9
    res = {
        "scenario_id": scn["id"], "family": scn["family"], "rule": rule.name if rule else "nominal",
        "collided": collided, "min_dist": round(min_d, 4), "final_x": round(x, 4),
        "stopped_by_rule": stopped_by_rule, "stop_time_s": None if stop_step is None else round(stop_step * dt, 3),
        "trigger_feasible": trigger_feasible, "completed": completed, "end_reason": end_reason,
        "unknown_state_s": round(unknown_steps * dt, 3),
        "decision_latency_us": (lat_total / n_dec * 1e6) if n_dec else 0.0,
        "max_speed": round(max_speed, 6), "speed_limit_ok": speed_ok,
        "goal_attained": bool(v == 0.0 and abs(x - x_g) <= p.goal_tol and not collided),
    }
    if trace:
        res["trace"] = rows
    return res


_NOMINAL_CACHE: Dict = {}


def nominal_key(scn: Dict, p: Params):
    """Cache key from the FULL scenario content plus the parameters (not just the scenario id), so a scenario
    that is changed while keeping its id can never pick up an old nominal result."""
    return json.dumps(scn, sort_keys=True), p


def nominal_is_hazard(scn: Dict, p: Params = Params()) -> bool:
    """Counterfactual: would the nominal controller (no obstacle-stop rule) enter the unsafe boundary?"""
    key = nominal_key(scn, p)
    if key not in _NOMINAL_CACHE:
        _NOMINAL_CACHE[key] = run_episode(scn, None, p)["collided"]
    return _NOMINAL_CACHE[key]


def evaluate(scn: Dict, rule: Rule, p: Params = Params()) -> Dict:
    """Run one episode and add the outcome classification."""
    r = run_episode(scn, rule, p)
    hazard = nominal_is_hazard(scn, p)
    unavoid = initial_unavoidable(scn, p)
    r["hazard"] = hazard
    r["unnecessary_stop"] = bool(r["stopped_by_rule"] and not hazard)
    r["unavoidable_initial"] = unavoid
    if r["collided"]:
        if unavoid:
            cls = "unavoidable_initial_collision"
        elif not r["stopped_by_rule"]:
            cls = "controller_failure_never_triggered"
        else:
            cls = "controller_failure_late_trigger"
    elif r["unnecessary_stop"]:
        cls = "unnecessary_stop"
    elif r["stopped_by_rule"]:
        cls = "safe_stop"
    elif r["completed"]:
        cls = "completed"
    else:
        cls = "other_no_completion"
    r["classification"] = cls
    return r
