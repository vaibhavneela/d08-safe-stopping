import math
from d08sim.params import Params
from d08sim.rules import FixedTimeout, StateOnly, StoppingMargin, margin, reach

P = Params()
CRUISE = [0.0, 0.0]          # nothing accelerating in the queue


def test_derived_parameters():
    assert P.k_act == 2 and math.isclose(P.t_r, 0.15)


def test_margin_equals_week1_formula_when_cruising_at_vmax():
    # d=10, age=1, v=v_max=2, empty queue: 10 - 2*1 - 2*0.15 - 4/3 - 0.5
    assert math.isclose(margin(10.0, 1.0, 2.0, CRUISE, P), 10 - 2 - 0.3 - 4 / 3 - 0.5)


def test_reach_accounts_for_commands_in_flight():
    travel_c, v_c = reach(1.0, CRUISE, P)
    travel_a, v_a = reach(1.0, [1.0, 1.0], P)       # two acceleration commands still to take effect
    assert v_a > v_c and travel_a > travel_c
    assert v_a <= P.v_max + 1e-12


def test_queued_acceleration_makes_margin_smaller():
    assert margin(8.0, 0.0, 1.0, [1.0, 1.0], P) < margin(8.0, 0.0, 1.0, CRUISE, P)


def test_state_only_ignores_age():
    r = StateOnly()
    assert r.decide(5.0, 0.0, 2.0, CRUISE, P) == r.decide(5.0, 10.0, 2.0, CRUISE, P) == False
    assert r.decide(2.0, 0.0, 2.0, CRUISE, P) is True


def test_margin_rule_reacts_to_age():
    r = StoppingMargin()
    assert r.decide(6.0, 0.0, 2.0, CRUISE, P) is False     # fresh: 6 > 0.3+1.33+0.5
    assert r.decide(6.0, 2.0, 2.0, CRUISE, P) is True      # 2 s stale: robot may have covered 4 m


def test_fixed_timeout_triggers_on_age_only_after_T():
    r = FixedTimeout(1.0)
    assert r.decide(50.0, 1.0, 0.0, [], P) is False
    assert r.decide(50.0, 1.05, 0.0, [], P) is True
    assert r.decide(2.0, 0.0, 2.0, CRUISE, P) is True      # state condition also applies


def test_all_rules_agree_when_age_is_zero():
    for d in (1.0, 2.0, 2.2, 2.5, 5.0):
        a = StateOnly().decide(d, 0.0, 2.0, CRUISE, P)
        assert a == StoppingMargin().decide(d, 0.0, 2.0, CRUISE, P) == FixedTimeout(1.0).decide(d, 0.0, 2.0, CRUISE, P)


def test_eval_returns_reason_and_margin():
    stop, reason, m = StoppingMargin().eval(6.0, 2.0, 2.0, CRUISE, P)
    assert stop and reason == "margin<=0" and m < 0
    stop, reason, m = FixedTimeout(1.0).eval(50.0, 1.5, 0.0, [], P)
    assert stop and reason == "age>T"
