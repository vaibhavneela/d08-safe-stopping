"""Exact discrete-time motion and braking equations (1D, one robot, static obstacle at x_o).

State: position x (m), speed v >= 0 (m/s).  Distance to obstacle d = x_o - x.
Within one step of length dt the commanded acceleration a is constant (zero-order hold), so:

  if a >= 0 or v + a*dt > 0:      x' = x + v*dt + 0.5*a*dt^2 ,   v' = v + a*dt
  else (braking stops in-step):   x' = x + v^2 / (2*|a|) ,        v' = 0

This is the exact solution of x'' = a, not an Euler approximation, and speed never goes negative.
A command is physically limited to the true braking capability: a_applied = max(a, -b_true).
"""
from typing import List, Tuple

BRAKE = -1e9  # sentinel command: "brake as hard as physically possible"


def advance(x: float, v: float, a: float, dt: float) -> Tuple[float, float]:
    if a >= 0 or v + a * dt > 0:
        return x + v * dt + 0.5 * a * dt * dt, v + a * dt
    return x + v * v / (2.0 * (-a)), 0.0


def apply_cmd(x: float, v: float, cmd: float, b_true: float, dt: float) -> Tuple[float, float]:
    return advance(x, v, max(cmd, -b_true), dt)


def braking_distance(v: float, b: float) -> float:
    return v * v / (2.0 * b)


def forward_brake(x: float, v: float, pending: List[float], x_o: float,
                  b_true: float, dt: float, d_min: float) -> Tuple[bool, float]:
    """Is braking still feasible?  Apply the already-queued commands, then brake at b_true until stopped.
    Returns (safe, final_distance_to_obstacle).  safe means the final distance is >= d_min.
    Distance to the obstacle is non-increasing (v >= 0), so the final distance is the minimum."""
    for cmd in pending:
        x, v = apply_cmd(x, v, cmd, b_true, dt)
    x += braking_distance(v, b_true)
    d_final = x_o - x
    return d_final >= d_min, d_final


def predict_through_queue(x: float, v: float, pending: List[float], b: float, dt: float) -> Tuple[float, float]:
    """State (x, v) after the commands already in flight have taken effect (braking limited to b)."""
    for cmd in pending:
        x, v = apply_cmd(x, v, cmd, b, dt)
    return x, v
