"""Sensitivity study on the 200 inspected (diagnostic) scenarios. Nothing here is a final evaluation.

One factor is varied at a time; everything else stays at the declared defaults in params.py:
  buffer          s, the safety buffer used by all three rules
  assumed_braking b, the braking the controller assumes (true braking stays 1.5 m/s^2)
  true_braking    true braking as a fraction of the assumed 1.5 m/s^2 (below 1.0 breaks the declared bound)
  actuation_delay t_act, changed in the robot AND known to the controller (matched, not a mismatch)
The first three sets use the 160 episodes outside the reduced_braking family. T stays at 0.1 s (not re-tuned).

Unsafe entries are counted out of hazard episodes, unnecessary stops out of non-hazard episodes. Hazard status is
recomputed for each setting. Intervals are 95 % Wilson intervals and treat episodes as independent.

Usage:  python -m d08sim.run_sensitivity        -> results/sensitivity/
"""
import csv
import math
import os
from dataclasses import replace

from .params import Params
from .rules import FixedTimeout, StateOnly, StoppingMargin
from .run_experiment import ROOT, T_GRID
from .scenarios import DEV_FAMILIES, SEEDS, generate_all
from .sim import evaluate

T_FIXED = 0.1
WEIGHTS = [1, 2, 3, 5, 10, 20, 50, 100]
GRID = {
    "buffer": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0, 1.5, 2.0],
    "assumed_braking": [0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0],
    "true_braking": [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.25],
    "actuation_delay": [0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8],
}


def wilson(k, n, z=1.959964):
    """95 % Wilson score interval for k out of n, as fractions."""
    if n == 0:
        return (0.0, 1.0)
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def setting(factor, value, scns, p=Params()):
    if factor == "buffer":
        return scns, replace(p, s=value)
    if factor == "assumed_braking":
        return scns, replace(p, b=value)
    if factor == "actuation_delay":
        return scns, replace(p, t_act=value)
    if factor == "true_braking":
        return [dict(s, b_true=round(value * p.b, 6)) for s in scns], p
    raise ValueError(factor)


def counts(rows):
    haz = [r for r in rows if r["hazard"]]
    non = [r for r in rows if not r["hazard"]]
    u, n = sum(r["collided"] for r in haz), sum(r["unnecessary_stop"] for r in non)
    assert u == sum(r["collided"] for r in rows)      # a collision always implies a hazard episode
    ul, uh = wilson(u, len(haz))
    nl, nh = wilson(n, len(non))
    return {"episodes": len(rows), "hazards": len(haz), "unsafe": u,
            "unsafe_pct": round(100 * u / len(haz), 1), "unsafe_lo": round(100 * ul, 1), "unsafe_hi": round(100 * uh, 1),
            "unavoidable_initial": sum(r["classification"] == "unavoidable_initial_collision" for r in rows),
            "non_hazards": len(non), "unnecessary": n,
            "unnecessary_pct": round(100 * n / len(non), 1), "unnecessary_lo": round(100 * nl, 1),
            "unnecessary_hi": round(100 * nh, 1)}


def write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main(out_dir=None):
    out = out_dir or os.path.join(ROOT, "results", "sensitivity")
    os.makedirs(out, exist_ok=True)
    rules = [FixedTimeout(T_FIXED), StateOnly(), StoppingMargin()]
    allsc = generate_all()
    inb = [s for s in allsc if s["family"] != "reduced_braking"]
    stress = [s for s in allsc if s["family"] == "reduced_braking"]

    sweep = []
    for factor, values in GRID.items():
        for val in values:
            scns, p = setting(factor, val, inb)
            for r in rules:
                sweep.append({"factor": factor, "value": val, "rule": r.name} |
                             counts([evaluate(s, r, p) for s in scns]))
    write(os.path.join(out, "sensitivity.csv"), sweep)

    comp, seeds = [], []
    for name, sub in (("within_bound", inb), ("reduced_braking_stress", stress)):
        for r in rules:
            rows = [(s["seed"], evaluate(s, r)) for s in sub]
            comp.append({"set": name, "rule": r.name} | counts([x for _, x in rows]))
            for sd in SEEDS:
                seeds.append({"set": name, "seed": sd, "rule": r.name} | counts([x for q, x in rows if q == sd]))
    write(os.path.join(out, "comparison.csv"), comp)
    write(os.path.join(out, "per_seed.csv"), seeds)

    dev = [s for s in allsc if s["family"] in DEV_FAMILIES]
    curve = [{"T": T} | counts([evaluate(s, FixedTimeout(T)) for s in dev]) for T in T_GRID]
    write(os.path.join(out, "timeout_curve_dev.csv"), curve)
    weights = []
    for w in WEIGHTS:
        b = min(curve, key=lambda c: (w * c["unsafe"] + c["unnecessary"], c["T"]))
        weights.append({"unsafe_weight": w, "best_T": b["T"], "dev_unsafe": b["unsafe"], "dev_hazards": b["hazards"],
                        "dev_unnecessary": b["unnecessary"], "dev_non_hazards": b["non_hazards"]})
    write(os.path.join(out, "timeout_weights_dev.csv"), weights)
    plot(sweep, out)
    return sweep, comp, seeds, weights


def plot(sweep, out):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return print("plot skipped: matplotlib not installed")
    style = {"fixed_timeout": ("#777777", "o"), "state_only": ("#d62728", "s"), "stopping_margin": ("#1f77b4", "^")}
    label = {"buffer": "buffer s (m)", "assumed_braking": "assumed braking b (m/s²)",
             "true_braking": "true / assumed braking", "actuation_delay": "actuation delay (s)"}
    default = {"buffer": 0.5, "assumed_braking": 1.5, "true_braking": 1.0, "actuation_delay": 0.1}
    fig, ax = plt.subplots(2, 4, figsize=(13, 6), sharey=True)
    for j, f in enumerate(GRID):
        for i, m in enumerate(("unsafe", "unnecessary")):
            for r, (c, mk) in style.items():
                rr = [x for x in sweep if x["factor"] == f and x["rule"] == r]
                xs = [x["value"] for x in rr]
                ax[i][j].plot(xs, [x[m + "_pct"] for x in rr], color=c, marker=mk, ms=4, label=r)
                ax[i][j].fill_between(xs, [x[m + "_lo"] for x in rr], [x[m + "_hi"] for x in rr], color=c, alpha=.15)
            ax[i][j].axvline(default[f], color="k", ls=":", lw=1)
            ax[i][j].set_ylim(-3, 103)
        ax[1][j].set_xlabel(label[f])
    ax[0][0].set_ylabel("unsafe entries (% of hazard episodes)")
    ax[1][0].set_ylabel("unnecessary stops (% of non-hazard)")
    ax[0][0].legend(fontsize=8)
    fig.suptitle("Sensitivity on diagnostic scenarios. Bands: 95% Wilson intervals. Dotted line: declared default.", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "sensitivity.png"), dpi=130)


if __name__ == "__main__":
    main()
    print("saved to results/sensitivity/")
