import csv
import os

import pytest

from d08sim.params import Params
from d08sim.rules import StoppingMargin
from d08sim.run_experiment import ROOT
from d08sim.run_sensitivity import setting, wilson
from d08sim.scenarios import generate_all
from d08sim.sim import evaluate


def test_wilson_known_values():
    lo, hi = wilson(0, 80)
    assert lo == 0.0 and hi == pytest.approx(0.0458, abs=2e-4)
    lo, hi = wilson(16, 20)
    assert (lo, hi) == (pytest.approx(0.584, abs=1e-3), pytest.approx(0.919, abs=1e-3))


@pytest.mark.parametrize("factor,value", [("buffer", 0.5), ("assumed_braking", 1.5),
                                          ("true_braking", 1.0), ("actuation_delay", 0.1)])
def test_default_setting_reproduces_main_experiment(factor, value):
    """Each sweep must pass through the already-published result at the default value."""
    scns = [s for s in generate_all() if s["family"] != "reduced_braking"]
    sub, p = setting(factor, value, scns)
    rows = [evaluate(s, StoppingMargin(), p) for s in sub]
    assert (sum(r["collided"] for r in rows), sum(r["unnecessary_stop"] for r in rows)) == (0, 2)


def test_setting_does_not_change_the_saved_scenarios():
    scns = generate_all()
    setting("true_braking", 0.5, scns)
    assert all(s == t for s, t in zip(scns, generate_all()))


def test_speed_limit_holds_in_every_setting():
    scns = generate_all()[::7]
    for f, v in (("actuation_delay", 0.0), ("actuation_delay", 0.8), ("assumed_braking", 3.0), ("true_braking", 0.5)):
        sub, p = setting(f, v, scns)
        assert all(evaluate(s, StoppingMargin(), p)["speed_limit_ok"] for s in sub)
