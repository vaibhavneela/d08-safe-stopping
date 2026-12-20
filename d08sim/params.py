"""Declared model parameters (SI units). All episodes share these unless a scenario overrides b_true."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    dt: float = 0.05        # simulation step (s)
    v_max: float = 2.0      # declared speed limit (m/s)
    a_acc: float = 1.0      # nominal acceleration (m/s^2)
    b: float = 1.5          # braking deceleration the controller ASSUMES is guaranteed (m/s^2)
    b_nom: float = 1.0      # comfortable braking used by the nominal goal-stopping behaviour (m/s^2)
    t_act: float = 0.10     # actuation delay: a command takes effect t_act seconds later (s)
    s: float = 0.5          # safety buffer in the stopping-margin rule (m)
    d_min: float = 0.3      # unsafe boundary: distance to obstacle below this = unsafe entry (m)
    goal_tol: float = 0.5   # robot "completes" if it stops within this distance of the goal (m)
    t_max: float = 60.0     # episode time limit (s)
    usable_age: float = 0.5 # an observation older than this counts as "not usable" (s)

    @property
    def k_act(self) -> int:
        """Actuation delay in whole steps."""
        return int(round(self.t_act / self.dt))

    @property
    def t_r(self) -> float:
        """Decision + actuation delay used by the margin rule: one decision step plus actuation delay."""
        return self.k_act * self.dt + self.dt
