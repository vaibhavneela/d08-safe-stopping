import csv
import json
import os

import pytest

from d08sim import make_reserved as mr
from d08sim.params import Params
from d08sim.rules import StoppingMargin
from d08sim.run_evidence import extra_braking_distance, predicted_ratio
from d08sim.run_experiment import ROOT
from d08sim.run_sensitivity import setting
from d08sim.scenarios import generate_all
from d08sim.sim import evaluate

EV = os.path.join(ROOT, "results", "evidence")
RES = os.path.join(ROOT, "data", "reserved")


def rows(name):
    with open(os.path.join(EV, name), newline="") as fh:
        return list(csv.DictReader(fh))


def unsafe(factor, value):
    scns, p = setting(factor, value, [s for s in generate_all() if s["family"] != "reduced_braking"])
    return sum(evaluate(s, StoppingMargin(), p)["collided"] for s in scns)


def test_extra_distance_hand_calculation():
    # v=2, b=1.5: 4/3 m planned; true 1.2 m/s^2: 5/3 m needed; difference 1/3 m
    assert extra_braking_distance(0.8) == pytest.approx(1 / 3)
    assert predicted_ratio() == pytest.approx(1 / 1.15)


def test_no_unsafe_entry_just_above_predicted_braking_boundary():
    assert unsafe("true_braking", 0.87) == 0


def test_unsafe_entries_just_below_predicted_braking_boundary():
    assert unsafe("true_braking", 0.86) == 7


def test_buffer_boundary_is_at_d_min():
    assert unsafe("buffer", Params().d_min) == 0
    assert unsafe("buffer", 0.29) == 7


def test_per_episode_file_matches_the_summary_table():
    ep = rows("per_episode.csv")
    with open(os.path.join(ROOT, "results", "sensitivity", "sensitivity.csv"), newline="") as fh:
        summary = list(csv.DictReader(fh))
    got = {}
    for e in ep:
        if e["study"] == "sensitivity":
            k = (e["factor"], float(e["value"]), e["rule"])
            a = got.setdefault(k, [0, 0, 0])
            a[0] += e["hazard"] == "True"
            a[1] += e["unsafe"] == "True"
            a[2] += e["unnecessary_stop"] == "True"
    assert len(got) == len(summary)
    for s in summary:
        assert got[(s["factor"], float(s["value"]), s["rule"])] == [int(s["hazards"]), int(s["unsafe"]), int(s["unnecessary"])]


def test_boundary_pairs_change_outcome():
    for f in ("true_braking", "buffer"):
        pair = {r["side"]: r for r in rows("boundary_pairs.csv") if r["factor"] == f}
        assert pair["below"]["unsafe"] == "True" and pair["below"]["braking_feasible_at_trigger"] == "False"
        assert pair["above"]["unsafe"] == "False" and pair["above"]["braking_feasible_at_trigger"] == "True"


def test_reserved_hashes_and_no_overlap_with_diagnostic_scenarios():
    assert all(mr.check(RES).values())
    with open(os.path.join(RES, "scenarios_reserved.json")) as fh:
        res = json.load(fh)
    assert res == mr.reserved() and len(res) == 800
    diag = generate_all()
    assert not {s["id"] for s in res} & {s["id"] for s in diag}
    assert not {s["seed"] for s in res} & {s["seed"] for s in diag}
