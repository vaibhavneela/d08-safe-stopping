"""Evidence requested in the mentor review of 30 December 2026. Diagnostic scenarios only (seeds 0-4).

  results/evidence/per_episode.csv        every sensitivity episode: setting, scenario id, seed, parameters, outcome
  results/evidence/clustered.csv          uncertainty that respects shared seeds and families
  results/evidence/boundary_sweep.csv     fine sweep through the 0/80 -> 80/80 change
  results/evidence/boundary_pairs.csv     one scenario, just above and just below each boundary
  results/evidence/traces/*.csv           step-by-step trajectories for those pairs

Usage:  python -m d08sim.run_evidence
"""
import csv
import os
import random

from .dynamics import braking_distance
from .params import Params
from .rules import FixedTimeout, StateOnly, StoppingMargin
from .run_experiment import ROOT
from .run_sensitivity import GRID, T_FIXED, setting, wilson, write
from .scenarios import generate_all
from .sim import evaluate, run_episode

FINE = {"true_braking": [round(0.80 + 0.01 * i, 2) for i in range(11)],
        "buffer": [round(0.20 + 0.01 * i, 2) for i in range(11)]}
PAIR_SCENARIO = "s0_constant_delay_0"
BOOT, BOOT_SEED = 10000, 20270101


def rules():
    return [FixedTimeout(T_FIXED), StateOnly(), StoppingMargin()]


def extra_braking_distance(ratio, v=None, p=Params()):
    """Extra distance needed from speed v when the true braking is ratio * assumed braking."""
    v = p.v_max if v is None else v
    return braking_distance(v, ratio * p.b) - braking_distance(v, p.b)


def predicted_ratio(p=Params()):
    """Braking ratio at which the extra distance from v_max equals the spare distance s - d_min."""
    return 1.0 / (1.0 + 2.0 * p.b * (p.s - p.d_min) / p.v_max ** 2)


def cluster_rows(name, rule, rows):
    """rows: (seed, family, hazard, bad) for the relevant denominator. Two cluster definitions."""
    out = []
    for level, key in (("seed", lambda r: r[0]), ("seed x family", lambda r: (r[0], r[1]))):
        groups = {}
        for r in rows:
            groups.setdefault(key(r), []).append(r[2])
        g = list(groups.values())
        k, n = sum(map(sum, g)), sum(map(len, g))
        rng = random.Random(BOOT_SEED)
        boot = []
        for _ in range(BOOT):
            s = [g[rng.randrange(len(g))] for _ in g]
            boot.append(sum(map(sum, s)) / sum(map(len, s)))
        boot.sort()
        bad = sum(any(x) for x in g)
        lo, hi = wilson(bad, len(g))
        out.append({"outcome": name, "rule": rule, "cluster": level, "clusters": len(g), "events": k, "episodes": n,
                    "pct": round(100 * k / n, 1),
                    "boot_lo": round(100 * boot[int(.025 * BOOT)], 1), "boot_hi": round(100 * boot[int(.975 * BOOT) - 1], 1),
                    "clusters_with_event": bad, "cluster_wilson_lo": round(100 * lo, 1),
                    "cluster_wilson_hi": round(100 * hi, 1)})
    return out


def main(out_dir=None):
    out = out_dir or os.path.join(ROOT, "results", "evidence")
    os.makedirs(os.path.join(out, "traces"), exist_ok=True)
    allsc = generate_all()
    inb = [s for s in allsc if s["family"] != "reduced_braking"]

    episodes = []

    def record(study, factor, value, scns, p):
        for s in scns:
            for r in rules():
                e = evaluate(s, r, p)
                episodes.append({
                    "study": study, "factor": factor, "value": value, "scenario_id": s["id"], "seed": s["seed"],
                    "family": s["family"], "channel_seed": s["channel_seed"], "rule": r.name, "T": T_FIXED if r.name == "fixed_timeout" else "",
                    "s": p.s, "b_assumed": p.b, "b_true": s["b_true"], "t_act": p.t_act,
                    "braking_assumption_violated": s["b_true"] < p.b, "hazard": e["hazard"],
                    "unavoidable_initial": e["unavoidable_initial"], "unsafe": e["collided"],
                    "unnecessary_stop": e["unnecessary_stop"], "classification": e["classification"],
                    "stop_time_s": e["stop_time_s"], "trigger_feasible": e["trigger_feasible"],
                    "min_dist": e["min_dist"], "final_x": e["final_x"]})

    record("defaults", "none", "", allsc, Params())
    for f, vals in GRID.items():
        for v in vals:
            record("sensitivity", f, v, *setting(f, v, inb))
    write(os.path.join(out, "per_episode.csv"), episodes)

    clustered = []
    base = [e for e in episodes if e["study"] == "defaults" and e["family"] != "reduced_braking"]
    for r in rules():
        rr = [e for e in base if e["rule"] == r.name]
        clustered += cluster_rows("unsafe per hazard", r.name,
                                  [(e["seed"], e["family"], e["unsafe"]) for e in rr if e["hazard"]])
        clustered += cluster_rows("unnecessary per non-hazard", r.name,
                                  [(e["seed"], e["family"], e["unnecessary_stop"]) for e in rr if not e["hazard"]])
    write(os.path.join(out, "clustered.csv"), clustered)

    sweep, pairs = [], []
    rule = StoppingMargin()
    for f, vals in FINE.items():
        for v in vals:
            scns, p = setting(f, v, inb)
            e = [evaluate(s, rule, p) for s in scns]
            hz = [x for x in e if x["hazard"]]
            sweep.append({"factor": f, "value": v, "spare_s_minus_dmin_m": round(p.s - p.d_min, 3),
                          "extra_braking_needed_m": round(extra_braking_distance(v), 3) if f == "true_braking" else 0.0,
                          "hazards": len(hz), "unsafe": sum(x["collided"] for x in hz),
                          "stops_with_infeasible_trigger": sum(x["trigger_feasible"] is False for x in hz),
                          "closest_min_dist_m": min(x["min_dist"] for x in hz),
                          "largest_min_dist_m": max(x["min_dist"] for x in hz)})
        scn = [s for s in inb if s["id"] == PAIR_SCENARIO]
        res = []
        for v in vals:
            sc, p = setting(f, v, scn)
            res.append((v, sc[0], p, run_episode(sc[0], rule, p)))
        i = max(j for j, x in enumerate(res) if x[3]["collided"])
        for side, (v, sc, p, _) in (("below", res[i]), ("above", res[i + 1])):
            t = run_episode(sc, rule, p, trace=True)
            write(os.path.join(out, "traces", f"{f}_{side}_{v:.2f}.csv"), t["trace"])
            k = next(q for q in t["trace"] if q["stop_issued"])
            pairs.append({"factor": f, "side": side, "value": v, "scenario_id": sc["id"], "s": p.s, "b_assumed": p.b,
                          "b_true": sc["b_true"], "t_act": p.t_act, "trigger_time_s": k["t_s"], "report_age_s": k["report_age_s"],
                          "speed_mps": k["speed_mps"], "margin_m": k["margin_m"], "d_true_at_trigger_m": k["d_true_m"],
                          "braking_feasible_at_trigger": k["braking_feasible_now"], "min_dist_m": t["min_dist"],
                          "unsafe": t["collided"]})
    write(os.path.join(out, "boundary_sweep.csv"), sweep)
    write(os.path.join(out, "boundary_pairs.csv"), pairs)
    return episodes, clustered, sweep, pairs


if __name__ == "__main__":
    main()
    print("predicted braking-ratio boundary:", round(predicted_ratio(), 4))
