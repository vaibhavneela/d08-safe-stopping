"""Run the saved test inputs and write the OBSERVED outputs next to the expected results.
Usage: python -m d08sim.run_fixtures"""
import json
import os

from .params import Params
from .rules import FixedTimeout, StateOnly, StoppingMargin
from .sim import evaluate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def observe(T=1.0):
    p = Params()
    scns = json.load(open(os.path.join(ROOT, "tests", "fixtures", "scenarios.json")))
    out = {}
    for s in scns:
        out[s["id"]] = {}
        for r in (FixedTimeout(T), StateOnly(), StoppingMargin()):
            e = evaluate(s, r, p)
            e.pop("decision_latency_us")
            out[s["id"]][r.name] = e
    return out


if __name__ == "__main__":
    o = observe()
    path = os.path.join(ROOT, "results", "observed_fixture_outputs.json")
    json.dump(o, open(path, "w"), indent=1)
    for sid, d in o.items():
        for rn, e in d.items():
            print(f"{sid:28s} {rn:16s} collided={e['collided']!s:5} stop={e['stopped_by_rule']!s:5} "
                  f"completed={e['completed']!s:5} min_dist={e['min_dist']:7.3f} {e['classification']}")
