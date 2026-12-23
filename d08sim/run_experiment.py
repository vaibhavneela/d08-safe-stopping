"""Generate scenarios, tune the fixed timeout on DEV families only, evaluate all rules, save results.

Usage:  python -m d08sim.run_experiment            (from the repository root)
"""
import csv
import json
import os
import sys
from collections import Counter

from .params import Params
from .rules import FixedTimeout, StateOnly, StoppingMargin
from .scenarios import DEV_FAMILIES, TEST_FAMILIES, generate_all, save
from .sim import evaluate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T_GRID = [round(0.1 * i, 1) for i in range(1, 41)]   # 0.1 .. 4.0 s


def score(rows):
    unsafe = sum(r["collided"] for r in rows)
    unnec = sum(r["unnecessary_stop"] for r in rows)
    return unsafe, unnec


def summarise(rows):
    n = len(rows)
    cls = Counter(r["classification"] for r in rows)
    stopped_safe = [r["min_dist"] for r in rows if r["stopped_by_rule"] and not r["collided"]]
    return {
        "episodes": n,
        "unsafe_boundary_entries": sum(r["collided"] for r in rows),
        "unnecessary_stops": sum(r["unnecessary_stop"] for r in rows),
        "hazard_episodes": sum(r["hazard"] for r in rows),
        "completed_without_intervention": sum(r["completed"] for r in rows),
        "goal_attained_any_way": sum(r["goal_attained"] for r in rows),
        "unnecessary_stops_that_still_reached_goal": sum(r["unnecessary_stop"] and r["goal_attained"] for r in rows),
        "speed_limit_violations": sum(not r["speed_limit_ok"] for r in rows),
        "max_speed_mps": max(r["max_speed"] for r in rows),
        "mean_final_margin_m_when_stopped_safely": round(sum(stopped_safe) / len(stopped_safe), 3) if stopped_safe else None,
        "mean_decision_latency_us": round(sum(r["decision_latency_us"] for r in rows) / n, 3),
        "mean_unknown_state_s": round(sum(r["unknown_state_s"] for r in rows) / n, 3),
        "classification": dict(sorted(cls.items())),
    }


def main(out_dir=None):
    p = Params()
    out = out_dir or os.path.join(ROOT, "results")
    os.makedirs(out, exist_ok=True)
    scns = generate_all(p)
    save(scns, os.path.join(ROOT, "data", "scenarios_200.json"))
    dev = [s for s in scns if s["family"] in DEV_FAMILIES]

    # --- tune T on development families only (objective: 10*unsafe + unnecessary)
    tune = []
    for T in T_GRID:
        rows = [evaluate(s, FixedTimeout(T), p) for s in dev]
        u, n = score(rows)
        tune.append({"T": T, "dev_unsafe": u, "dev_unnecessary": n, "objective": 10 * u + n})
    best = min(tune, key=lambda r: (r["objective"], r["T"]))
    T_star = best["T"]
    with open(os.path.join(out, "timeout_tuning_dev.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(tune[0])); w.writeheader(); w.writerows(tune)

    rules = [FixedTimeout(T_star), StateOnly(), StoppingMargin()]
    all_rows = []
    for s in scns:
        for r in rules:
            row = evaluate(s, r, p)
            row["split"] = "dev" if s["family"] in DEV_FAMILIES else "test"
            all_rows.append(row)
    cols = ["scenario_id", "family", "split", "rule", "hazard", "collided", "classification", "min_dist",
            "stopped_by_rule", "stop_time_s", "trigger_feasible", "unnecessary_stop", "completed", "goal_attained",
            "max_speed", "speed_limit_ok",
            "unavoidable_initial", "unknown_state_s", "decision_latency_us", "end_reason", "final_x"]
    with open(os.path.join(out, "episodes.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
        for r in all_rows:
            w.writerow({c: r[c] for c in cols})

    summary = {"params": p.__dict__ | {"k_act": p.k_act, "t_r": p.t_r}, "fixed_timeout_T_tuned_on_dev": T_star,
               "tuning_objective": "10*unsafe + unnecessary on dev families (constant_delay, delay_burst, packet_loss)",
               "dev_families": DEV_FAMILIES, "test_families": TEST_FAMILIES, "by_rule": {}}
    for r in rules:
        rr = [x for x in all_rows if x["rule"] == r.name]
        summary["by_rule"][r.name] = {
            "all": summarise(rr),
            "dev": summarise([x for x in rr if x["split"] == "dev"]),
            "test": summarise([x for x in rr if x["split"] == "test"]),
            "per_family": {f: summarise([x for x in rr if x["family"] == f]) for f in
                           DEV_FAMILIES + TEST_FAMILIES},
            "within_declared_braking_bound": summarise([x for x in rr if x["family"] != "reduced_braking"]),
            "reduced_braking_only": summarise([x for x in rr if x["family"] == "reduced_braking"]),
            "per_seed_within_bound": {str(sd): {"unsafe": sum(x["collided"] for x in rr if x["family"] != "reduced_braking" and x["scenario_id"].startswith(f"s{sd}_")),
                                                 "unnecessary": sum(x["unnecessary_stop"] for x in rr if x["family"] != "reduced_braking" and x["scenario_id"].startswith(f"s{sd}_")),
                                                 "episodes": sum(1 for x in rr if x["family"] != "reduced_braking" and x["scenario_id"].startswith(f"s{sd}_"))}
                                      for sd in range(5)}}
    # trade-off curves: (a) the two TEST families; (b) the four families where the declared braking bound holds
    sets = {"tradeoff_test": [s for s in scns if s["family"] in TEST_FAMILIES],
            "tradeoff_inbounds": [s for s in scns if s["family"] != "reduced_braking"]}
    for name, subset in sets.items():
        curve = []
        for T in T_GRID:
            u, n = score([evaluate(s, FixedTimeout(T), p) for s in subset])
            curve.append({"rule": "fixed_timeout", "T": T, "unsafe": u, "unnecessary": n})
        for r in (StateOnly(), StoppingMargin()):
            u, n = score([evaluate(s, r, p) for s in subset])
            curve.append({"rule": r.name, "T": "", "unsafe": u, "unnecessary": n})
        with open(os.path.join(out, name + ".csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["rule", "T", "unsafe", "unnecessary"]); w.writeheader(); w.writerows(curve)
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(6, 4))
            ft = [c for c in curve if c["rule"] == "fixed_timeout"]
            ax.plot([c["unnecessary"] for c in ft], [c["unsafe"] for c in ft], "o-", label="fixed timeout (T swept 0.1-4.0 s)", color="#888")
            for c in curve:
                if c["rule"] == "state_only":
                    ax.plot(c["unnecessary"], c["unsafe"], "s", ms=11, color="#d62728", label="state_only")
                if c["rule"] == "stopping_margin":
                    ax.plot(c["unnecessary"], c["unsafe"], "*", ms=14, color="#1f77b4", label="stopping_margin")
            ax.set_xlabel(f"unnecessary stops ({len(subset)} episodes)"); ax.set_ylabel("unsafe boundary entries")
            ax.set_title("Safety vs unnecessary stops: " + ("test families" if name == "tradeoff_test"
                         else "families within the declared braking bound"), fontsize=9)
            ax.legend(); fig.tight_layout(); fig.savefig(os.path.join(out, name + ".png"), dpi=130)
        except Exception as e:  # plotting is optional
            print("plot skipped:", e, file=sys.stderr)
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    return summary


if __name__ == "__main__":
    s = main()
    print("T* (tuned on dev) =", s["fixed_timeout_T_tuned_on_dev"])
    for rname, d in s["by_rule"].items():
        for split in ("dev", "test", "all"):
            m = d[split]
            print(f"{rname:16s} {split:4s} n={m['episodes']:3d} unsafe={m['unsafe_boundary_entries']:3d} "
                  f"unnecessary={m['unnecessary_stops']:3d} completed={m['completed_without_intervention']:3d} goal={m['goal_attained_any_way']:3d} speedviol={m['speed_limit_violations']} {m['classification']}")
