"""Write per-step decision traces for three cases (fresh reports, benign delay, increasing delay near the
braking boundary) and a Markdown digest.   Usage: python -m d08sim.make_traces"""
import csv
import json
import os

from .params import Params
from .rules import FixedTimeout, StateOnly, StoppingMargin
from .sim import evaluate, run_episode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = {"T1_fresh_observations": "Fresh observations (no delay, no loss)",
         "T2_benign_constant_delay": "Benign constant delay of 0.3 s",
         "T3_increasing_delay_near_boundary": "Delay stepping up from 0.1 s to 1.7 s while the robot nears the obstacle"}


def main():
    p = Params()
    scns = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "tests", "fixtures", "trace_scenarios.json")))}
    outdir = os.path.join(ROOT, "results", "decision_traces")
    os.makedirs(outdir, exist_ok=True)
    md = ["# Decision traces (stopping-margin rule, queue-aware)", "",
          "Scenario geometry for all three: obstacle at 14 m, goal at 20 m (so the obstacle is a hazard), b_true = b = 1.5 m/s^2.",
          "Columns: t = time; age = age of the newest report; v = speed; d_rep = reported distance; d_true = true distance; "
          "margin = stopping margin (stop when <= 0); feasible = would braking still keep >= d_min = 0.3 m if a stop were issued now; "
          "clearance = minimum true distance to the obstacle so far.", ""]
    for sid, title in CASES.items():
        s = scns[sid]
        r = run_episode(s, StoppingMargin(), p, trace=True)
        rows = r.pop("trace")
        with open(os.path.join(outdir, sid + "_stopping_margin.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        ks = next(i for i, x in enumerate(rows) if x["stop_issued"])
        keep = {i for i in range(len(rows)) if i <= ks and (i % 10 == 0 and rows[i]['t_s'] >= 4.5)} | set(range(max(0, ks - 3), ks + 1))
        sel = [rows[i] for i in sorted(keep)]
        ev = {n: evaluate(s, ru, p) for n, ru in (("stopping_margin", StoppingMargin()), ("state_only", StateOnly()),
                                                    ("fixed_timeout T=0.1", FixedTimeout(0.1)))}
        md += [f"## {sid}: {title}", "",
               "| t (s) | age (s) | v (m/s) | d_rep (m) | d_true (m) | margin (m) | feasible | decision |", "|---|---|---|---|---|---|---|---|"]
        for x in sel:
            dec = f"STOP ({x['trigger_reason']})" if x["stop_issued"] else "continue"
            md.append(f"| {x['t_s']:.2f} | {x['report_age_s']:.2f} | {x['speed_mps']:.2f} | {x['d_reported_m']:.2f} | "
                      f"{x['d_true_m']:.2f} | {x['margin_m']:.2f} | {x['braking_feasible_now']} | {dec} |")
        md += ["", f"Trigger reason: **{rows[ks]['trigger_reason']}** at t = {rows[ks]['t_s']} s; braking feasible at the trigger: "
               f"**{r['trigger_feasible']}**; minimum true clearance: **{r['min_dist']:.3f} m** (unsafe boundary 0.3 m); "
               f"peak speed {r['max_speed']:.2f} m/s.", "",
               "Same scenario, other rules: " + "; ".join(
                   f"{n}: {e['classification']} (min clearance {e['min_dist']:.2f} m)" for n, e in ev.items() if n != "stopping_margin") + ".", ""]
    open(os.path.join(ROOT, "docs", "DECISION_TRACES.md"), "w").write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
