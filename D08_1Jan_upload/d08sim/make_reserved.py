"""Create the reserved final scenarios and a SHA-256 manifest. This never runs a controller on them.

Usage:  python -m d08sim.make_reserved            create data/reserved/ (refuses to overwrite)
        python -m d08sim.make_reserved --check    verify the saved hashes
"""
import hashlib
import json
import os
import sys

from .run_experiment import ROOT
from .scenarios import EPISODES_PER_FAMILY_PER_SEED, FAMILIES, make_scenario

RESERVED_SEEDS = list(range(1000, 1020))
SOURCES = ["d08sim/params.py", "d08sim/dynamics.py", "d08sim/rules.py", "d08sim/scenarios.py", "d08sim/sim.py"]


def reserved():
    return [make_scenario(s, f, i) for s in RESERVED_SEEDS for f in FAMILIES
            for i in range(EPISODES_PER_FAMILY_PER_SEED)]


def text(scns):
    return json.dumps(scns, indent=1, sort_keys=True) + "\n"


def sha(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def file_sha(rel):
    with open(os.path.join(ROOT, rel), "rb") as fh:
        return sha(fh.read())


def check(folder):
    with open(os.path.join(folder, "manifest.json")) as fh:
        m = json.load(fh)
    with open(os.path.join(folder, "scenarios_reserved.json"), "rb") as fh:
        ok = {"scenarios": sha(fh.read()) == m["scenarios_sha256"]}
    return ok | {f: file_sha(f) == h for f, h in m["source_sha256"].items()}


def main(argv):
    folder = os.path.join(ROOT, "data", "reserved")
    if "--check" in argv:
        res = check(folder)
        print("\n".join(f"{'OK  ' if v else 'FAIL'} {k}" for k, v in res.items()))
        return 0 if all(res.values()) else 1
    if os.path.exists(os.path.join(folder, "manifest.json")):
        print("reserved set already exists; not overwritten")
        return 1
    os.makedirs(folder, exist_ok=True)
    t = text(reserved())
    with open(os.path.join(folder, "scenarios_reserved.json"), "w", newline="\n") as fh:
        fh.write(t)
    with open(os.path.join(folder, "manifest.json"), "w", newline="\n") as fh:
        json.dump({"seeds": RESERVED_SEEDS, "families": FAMILIES, "scenarios": len(reserved()),
                   "scenarios_sha256": sha(t.encode()), "source_sha256": {f: file_sha(f) for f in SOURCES}}, fh, indent=1)
        fh.write("\n")
    print("saved data/reserved/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
