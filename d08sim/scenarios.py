"""Seeded synthetic scenario generator.  200 episodes = 5 seeds x 5 families x 8 episodes."""
import json
import random
from typing import Dict, List

from .params import Params

FAMILIES = ["constant_delay", "delay_burst", "packet_loss", "reduced_braking", "combined"]
DEV_FAMILIES = ["constant_delay", "delay_burst", "packet_loss"]    # used to tune the fixed timeout T
TEST_FAMILIES = ["reduced_braking", "combined"]                    # unseen during tuning
SEEDS = [0, 1, 2, 3, 4]
EPISODES_PER_FAMILY_PER_SEED = 8


def make_scenario(seed: int, family: str, idx: int, p: Params = Params()) -> Dict:
    fi = FAMILIES.index(family)
    rng = random.Random(seed * 100000 + fi * 1000 + idx)
    hazard_intended = idx % 2 == 0              # half the episodes have an obstacle in the path
    x_goal = round(rng.uniform(20.0, 30.0), 3)
    if hazard_intended:
        x_obs = round(x_goal - rng.uniform(1.5, 8.0), 3)   # obstacle before the goal
    else:
        x_obs = round(x_goal + rng.uniform(1.5, 5.0), 3)   # obstacle behind the goal
    scn = {"id": f"s{seed}_{family}_{idx}", "seed": seed, "family": family, "idx": idx,
           "x_goal": x_goal, "x_obs": x_obs, "v0": 0.0, "b_true": p.b,
           "base_delay_s": 0.1, "loss_p": 0.0, "bursts": [], "channel_seed": rng.randrange(10**9)}
    if family == "constant_delay":
        scn["base_delay_s"] = round(rng.uniform(0.0, 2.0), 3)
    elif family == "delay_burst":
        for _ in range(rng.choice([1, 2])):
            scn["bursts"].append([round(rng.uniform(3.0, 12.0), 2), round(rng.uniform(0.5, 2.0), 2),
                                  round(rng.uniform(0.5, 3.0), 2)])
    elif family == "packet_loss":
        scn["loss_p"] = round(rng.uniform(0.2, 0.9), 3)
    elif family == "reduced_braking":      # violates the declared braking bound: stress test, not in scope claim
        scn["base_delay_s"] = round(rng.uniform(0.0, 0.5), 3)
        scn["loss_p"] = 0.1
        scn["b_true"] = round(p.b * rng.uniform(0.5, 0.9), 3)
    elif family == "combined":
        scn["base_delay_s"] = round(rng.uniform(0.0, 1.0), 3)
        scn["loss_p"] = round(rng.uniform(0.1, 0.5), 3)
        scn["bursts"].append([round(rng.uniform(3.0, 12.0), 2), round(rng.uniform(0.5, 2.0), 2),
                              round(rng.uniform(0.5, 2.0), 2)])
    return scn


def generate_all(p: Params = Params()) -> List[Dict]:
    return [make_scenario(s, f, i, p) for s in SEEDS for f in FAMILIES
            for i in range(EPISODES_PER_FAMILY_PER_SEED)]


def save(scns: List[Dict], path: str) -> None:
    with open(path, "w") as fh:
        json.dump(scns, fh, indent=1)


def load(path: str) -> List[Dict]:
    with open(path) as fh:
        return json.load(fh)
