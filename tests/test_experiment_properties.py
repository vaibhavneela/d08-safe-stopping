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
