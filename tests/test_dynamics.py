import math
from d08sim.dynamics import advance, apply_cmd, forward_brake, BRAKE

DT = 0.05


def test_constant_velocity_step():
    x, v = advance(0.0, 2.0, 0.0, DT)
    assert math.isclose(x, 0.1) and v == 2.0


def test_exact_acceleration_from_rest():
    x, v = advance(0.0, 0.0, 1.0, DT)
    assert math.isclose(x, 0.5 * 1.0 * DT ** 2) and math.isclose(v, 0.05)


def test_many_steps_match_closed_form():
    x, v = 0.0, 0.0
    for _ in range(20):                      # 1 s at a=1
        x, v = advance(x, v, 1.0, DT)
    assert math.isclose(x, 0.5, rel_tol=1e-12) and math.isclose(v, 1.0, rel_tol=1e-12)


def test_braking_distance_is_exact_and_speed_never_negative():
    x, v = 0.0, 2.0
    for _ in range(200):
        x, v = advance(x, v, -1.5, DT)
        assert v >= 0.0
    assert v == 0.0 and math.isclose(x, 2.0 ** 2 / (2 * 1.5), rel_tol=1e-12)


def test_command_is_limited_by_true_braking():
    # commanded -10 but the brakes only deliver 0.75 m/s^2
    x, v = apply_cmd(0.0, 2.0, BRAKE, 0.75, DT)
    assert math.isclose(v, 2.0 - 0.75 * DT)


def test_forward_brake_feasible_and_infeasible():
    safe, d = forward_brake(0.0, 2.0, [0.0, 0.0], 3.0, 1.5, DT, 0.3)   # needs 0.2 + 1.333
    assert safe and math.isclose(d, 3.0 - 0.2 - 4.0 / 3.0)
    safe, d = forward_brake(0.0, 2.0, [0.0, 0.0], 1.0, 1.5, DT, 0.3)
    assert not safe and d < 0.3
