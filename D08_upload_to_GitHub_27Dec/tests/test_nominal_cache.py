"""The saved nominal (counterfactual) result must never be reused for a different scenario or parameter set."""
import copy
import json
from dataclasses import replace

import pytest

from d08sim import sim
from d08sim.params import Params
from d08sim.rules import FixedTimeout
from d08sim.scenarios import generate_all

P = Params()


@pytest.fixture(autouse=True)
def empty_cache():
    sim._NOMINAL_CACHE.clear()
    yield
    sim._NOMINAL_CACHE.clear()


def base():
    return {"id": "same_id", "seed": 0, "family": "fixture", "idx": 0, "x_goal": 15.0, "x_obs": 12.0, "v0": 0.0,
            "b_true": 1.5, "base_delay_s": 0.0, "loss_p": 0.0, "bursts": [], "channel_seed": 1}


def test_same_id_with_moved_obstacle_is_recomputed():
    a = base()                                   # obstacle before the goal: hazard
    b = dict(base(), x_obs=20.0)                 # same id, obstacle 5 m behind the goal: no hazard
    assert sim.nominal_is_hazard(a, P) is True
    assert sim.nominal_is_hazard(b, P) is False
    assert sim.nominal_is_hazard(a, P) is True


def test_editing_a_scenario_in_place_is_recomputed():
    s = base()
    assert sim.nominal_is_hazard(s, P) is True
    s["x_obs"] = 20.0
    assert sim.nominal_is_hazard(s, P) is False


def test_stale_hazard_would_change_the_outcome_label():
    """A stop with no hazard is 'unnecessary_stop'; a stale hazard flag would relabel it 'safe_stop'."""
    rule = FixedTimeout(0.1)
    sim.evaluate(dict(base(), base_delay_s=1.0), rule, P)
    r = sim.evaluate(dict(base(), x_obs=20.0, base_delay_s=1.0), rule, P)
    assert r["hazard"] is False and r["classification"] == "unnecessary_stop"


@pytest.mark.parametrize("field,value", [("x_goal", 16.0), ("x_obs", 12.5), ("v0", 0.5), ("b_true", 1.0),
                                         ("base_delay_s", 0.3), ("loss_p", 0.2), ("bursts", [[1.0, 1.0, 1.0]]),
                                         ("channel_seed", 2)])
def test_every_scenario_field_is_part_of_the_key(field, value):
    sim.nominal_is_hazard(base(), P)
    sim.nominal_is_hazard(dict(base(), **{field: value}), P)
    assert len(sim._NOMINAL_CACHE) == 2


def test_changed_parameters_are_recomputed():
    sim.nominal_is_hazard(base(), P)
    sim.nominal_is_hazard(base(), replace(P, t_act=0.2))
    assert len(sim._NOMINAL_CACHE) == 2


def test_identical_content_is_still_reused():
    s = base()
    sim.nominal_is_hazard(s, P)
    sim.nominal_is_hazard(json.loads(json.dumps(copy.deepcopy(s))), P)          # round trip through JSON
    sim.nominal_is_hazard(dict(reversed(list(s.items()))), P)                   # different key order
    assert len(sim._NOMINAL_CACHE) == 1


def test_cached_values_match_a_fresh_run_on_all_200_scenarios():
    scns = generate_all(P)
    first = [sim.nominal_is_hazard(s, P) for s in scns]
    fresh = [sim.run_episode(s, None, P)["collided"] for s in scns]
    again = [sim.nominal_is_hazard(s, P) for s in scns]
    assert first == fresh == again and sum(first) == 100
