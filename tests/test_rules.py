import math
from d08sim.params import Params
from d08sim.rules import FixedTimeout, StateOnly, StoppingMargin, margin

P = Params()


def test_derived_parameters():
    assert P.k_act == 2 and math.isclose(P.t_r, 0.15)


def test_margin_formula_hand_value():
    # d=10, age=1, v=2: 10 - 2*1 - 2*0.15 - 4/3 - 0.5
    assert math.isclose(margin(10.0, 1.0, 2.0, P), 10 - 2 - 0.3 - 4 / 3 - 0.5)


def test_state_only_ignores_age():
    r = StateOnly()
    assert r.decide(5.0, 0.0, 2.0, P) == r.decide(5.0, 10.0, 2.0, P) == False
    assert r.decide(2.0, 0.0, 2.0, P) is True


def test_margin_rule_reacts_to_age():
    r = StoppingMargin()
    assert r.decide(6.0, 0.0, 2.0, P) is False     # fresh: 6 > 0.3+1.33+0.5
    assert r.decide(6.0, 2.0, 2.0, P) is True      # 2 s stale: robot may have covered 4 m


def test_fixed_timeout_triggers_on_age_only_after_T():
    r = FixedTimeout(1.0)
    assert r.decide(50.0, 1.0, 0.0, P) is False
    assert r.decide(50.0, 1.05, 0.0, P) is True
    assert r.decide(2.0, 0.0, 2.0, P) is True      # state condition also applies


def test_all_rules_agree_when_age_is_zero():
    for d in (1.0, 2.0, 2.2, 2.5, 5.0):
        a = StateOnly().decide(d, 0.0, 2.0, P)
        assert a == StoppingMargin().decide(d, 0.0, 2.0, P) == FixedTimeout(1.0).decide(d, 0.0, 2.0, P)
