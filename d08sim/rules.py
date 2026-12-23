"""Stopping rules (queue-aware version, 21 Dec 2026).

eval(d_rep, age, v, pending, p) -> (stop, reason, margin)
  d_rep   last reported distance (m)          age     now - report timestamp (s)
  v       robot's own current speed (m/s)     pending commands already in flight (they WILL take effect)

Distance travelled before a stop command can take effect (`reach`):
  1. the pending commands, applied exactly (assumed braking limit b);
  2. one more decision step at the largest allowed acceleration (a_acc, never above v_max).
Then braking at the assumed b needs v_e^2/(2b).  With no acceleration in the queue and v = v_max this equals the
original v*t_r + v^2/(2b) of the Week 1 plan, so the rule only changes when the robot is accelerating.
"""
from typing import List, Tuple

from .dynamics import predict_through_queue
from .params import Params


def reach(v: float, pending: List[float], p: Params) -> Tuple[float, float]:
    """(distance travelled before braking can start, speed at that moment)."""
    x1, v1 = predict_through_queue(0.0, v, pending, p.b, p.dt)
    a_e = max(0.0, min(p.a_acc, (p.v_max - v1) / p.dt))
    x2 = x1 + v1 * p.dt + 0.5 * a_e * p.dt * p.dt
    return x2, min(v1 + a_e * p.dt, p.v_max)


def state_margin(d_rep: float, v: float, pending: List[float], p: Params) -> float:
    """Clearance left after reaction travel and braking, using the report as if it were fresh."""
    travel, v_e = reach(v, pending, p)
    return d_rep - travel - v_e * v_e / (2.0 * p.b) - p.s


def margin(d_rep: float, age: float, v: float, pending: List[float], p: Params) -> float:
    """margin = d_rep - v_max*age - reach - v_e^2/(2b) - s   (stop when margin <= 0)."""
    return state_margin(d_rep, v, pending, p) - p.v_max * age


class Rule:
    name = "base"

    def eval(self, d_rep: float, age: float, v: float, pending: List[float], p: Params):  # pragma: no cover
        raise NotImplementedError

    def decide(self, d_rep, age, v, pending, p) -> bool:
        return self.eval(d_rep, age, v, pending, p)[0]


class StateOnly(Rule):
    """Baseline 2: same braking assumptions as the proposed rule, but IGNORES the age of the report."""
    name = "state_only"

    def eval(self, d_rep, age, v, pending, p):
        m = state_margin(d_rep, v, pending, p)
        return m <= 0.0, ("state_margin<=0" if m <= 0.0 else "none"), m


class FixedTimeout(Rule):
    """Baseline 1: stop if no fresh observation for T seconds, or the state-only condition holds."""
    name = "fixed_timeout"

    def __init__(self, T: float):
        self.T = T

    def eval(self, d_rep, age, v, pending, p):
        m = state_margin(d_rep, v, pending, p)
        if age > self.T:
            return True, "age>T", m
        return m <= 0.0, ("state_margin<=0" if m <= 0.0 else "none"), m


class StoppingMargin(Rule):
    """Proposed rule: also accounts for how far the robot may have travelled since the report (v_max*age)."""
    name = "stopping_margin"

    def eval(self, d_rep, age, v, pending, p):
        m = margin(d_rep, age, v, pending, p)
        return m <= 0.0, ("margin<=0" if m <= 0.0 else "none"), m
