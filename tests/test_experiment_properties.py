import json
import os
from d08sim.params import Params
from d08sim.rules import FixedTimeout, StateOnly, StoppingMargin
from d08sim.scenarios import generate_all, load
from d08sim.sim import evaluate

ROOT = os.path.dirname(os.path.dirname(__file__))
P = Params()
SCNS = generate_all(P)
IN_BOUNDS = {"constant_delay", "delay_burst", "packet_loss", "combined"}   # braking bound holds


def test_scenario_set_size_and_saved_file_matches_generator():
    assert len(SCNS) == 200 and len({s["id"] for s in SCNS}) == 200
    assert load(os.path.join(ROOT, "data", "scenarios_200.json")) == json.loads(json.dumps(SCNS))


def test_trigger_feasible_implies_no_boundary_entry():
    """If braking was still feasible at the trigger step, the robot must not enter the boundary."""
    n = 0
    for s in SCNS:
        for rule in (FixedTimeout(0.5), StateOnly(), StoppingMargin()):
            r = evaluate(s, rule, P)
            if r["trigger_feasible"]:
                assert not r["collided"], (s["id"], rule.name)
                n += 1
    assert n > 100


def test_collision_after_trigger_means_trigger_was_infeasible():
    for s in SCNS:
        r = evaluate(s, StoppingMargin(), P)
        if r["collided"] and r["stopped_by_rule"]:
            assert r["trigger_feasible"] is False


def test_margin_rule_never_enters_boundary_when_braking_bound_holds():
    bad = [(s["id"]) for s in SCNS if s["family"] in IN_BOUNDS and evaluate(s, StoppingMargin(), P)["collided"]]
    assert bad == []


def test_margin_rule_fails_when_braking_bound_is_violated_known_failure():
    fails = sum(evaluate(s, StoppingMargin(), P)["collided"] for s in SCNS if s["family"] == "reduced_braking")
    assert fails > 0     # documented limitation: guarantee only holds under the declared braking bound


def test_state_only_baseline_is_unsafe_under_delay():
    fails = sum(evaluate(s, StateOnly(), P)["collided"] for s in SCNS if s["family"] == "constant_delay")
    assert fails > 0


def test_unavoidable_collisions_are_not_counted_as_controller_failures():
    s = dict(SCNS[0]); s.update({"id": "u", "v0": 2.0, "x_obs": 1.0, "x_goal": 15.0, "base_delay_s": 0.0,
                                 "loss_p": 0.0, "bursts": []})
    r = evaluate(s, StoppingMargin(), P)
    assert r["collided"] and r["classification"] == "unavoidable_initial_collision"


def test_reproducible_same_seed_same_results():
    def strip(r):
        r = dict(r); r.pop("decision_latency_us"); return r
    a = [strip(evaluate(s, StoppingMargin(), P)) for s in SCNS[:40]]
    b = [strip(evaluate(s, StoppingMargin(), P)) for s in generate_all(P)[:40]]
    assert a == b


def test_speed_limit_holds_at_every_step_for_all_rules_and_scenarios():
    """Regression for the 21 Dec finding: queued acceleration commands used to push speed to 2.10 m/s."""
    from d08sim.sim import run_episode
    for s in SCNS:
        for rule in (FixedTimeout(0.1), StateOnly(), StoppingMargin(), None):
            r = run_episode(s, rule, P)
            assert r["max_speed"] <= P.v_max + 1e-9, (s["id"], rule)
            assert r["speed_limit_ok"]


def test_trace_matches_untraced_run_and_has_expected_columns():
    from d08sim.sim import run_episode
    s = SCNS[0]
    a = run_episode(s, StoppingMargin(), P)
    b = run_episode(s, StoppingMargin(), P, trace=True)
    tr = b.pop("trace")
    for k in ("decision_latency_us",):
        a.pop(k), b.pop(k)
    assert a == b
    for col in ("report_age_s", "speed_mps", "margin_m", "trigger_reason", "braking_feasible_now",
                "min_true_clearance_so_far_m"):
        assert col in tr[0]


def test_goal_attained_is_reported_separately_from_completion():
    from d08sim.sim import run_episode
    seen = False
    for s in SCNS:
        r = evaluate(s, StoppingMargin(), P)
        if r["unnecessary_stop"]:
            assert not r["completed"]          # intervened, so not "completed without intervention"
            seen = seen or r["goal_attained"]
    assert seen
