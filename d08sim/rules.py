"""Stopping rules.  decide(...) returns True when the robot should start its safe stop.

Inputs: d_rep = last reported distance (m), age = now - timestamp of that report (s),
v = robot's own current speed (m/s, measured locally, always fresh).
"""
from .params import Params


class Rule:
    name = "base"

    def decide(self, d_rep: float, age: float, v: float, p: Params) -> bool:  # pragma: no cover
        raise NotImplementedError


class StateOnly(Rule):
    """Baseline 2: stop when the last reported distance is within reaction + braking distance + buffer.
    Same braking assumptions as the proposed rule (b, t_r, s) but IGNORES the age of the report."""
    name = "state_only"

    def decide(self, d_rep, age, v, p):
        return d_rep - v * p.t_r - v * v / (2.0 * p.b) - p.s <= 0.0


class FixedTimeout(Rule):
    """Baseline 1: stop if no fresh observation for T seconds, or the state-only condition holds."""
    name = "fixed_timeout"

    def __init__(self, T: float):
        self.T = T

    def decide(self, d_rep, age, v, p):
        if age > self.T:
            return True
        return d_rep - v * p.t_r - v * v / (2.0 * p.b) - p.s <= 0.0


def margin(d_rep: float, age: float, v: float, p: Params) -> float:
    """margin = d - v_max*age - v*t_r - v^2/(2b) - s   (stop when margin <= 0)."""
    return d_rep - p.v_max * age - v * p.t_r - v * v / (2.0 * p.b) - p.s


class StoppingMargin(Rule):
    """Proposed rule: accounts for how far the robot may have travelled since the observation (v_max*age)."""
    name = "stopping_margin"

    def decide(self, d_rep, age, v, p):
        return margin(d_rep, age, v, p) <= 0.0
