"""Phase 6.2 DAgger round 1 (DECISIONS_62 E45, user 12-01 21:50): on-policy data for the matched OMO-WM. The planner itself (matched OMO-WM
O62m_s0, Phase 6.1 Ours controller, H = 1, v3 generator) drives MPC on TRAINING combinations with NEW roots (960000+, disjoint from collection,
checks and TEST62); --rank-all simulates every candidate of every visited decision, so the decision records carry the simulated outcomes of the
whole pool at the states the planner actually visits (outcome-model training rows exactly as the teacher data, via pc55b.build; --record
writes the root_XXX_dec.npz state tensors that rank55.Groups needs; smoke test DAG62_SMOKE 12-01 21:57: all candidates carry sim + wm).
  python scripts/v62/dagger62.py trials --n 600            -> docs/cross_effector_wm_6_2/DAGGER62_R1.json (frozen once written)
  python scripts/v61/wscheck61.py --method wm --tag DAG62_R1 --model results/phase_6_2/models/O62m_s0 --trials docs/cross_effector_wm_6_2/DAGGER62_R1.json \\
      --decisions 16 --contact3 --extra "--rank-all --record" --units N --collect 0 --restore 0      (resumable)
  python scripts/v62/dagger62.py link                      -> results/phase_6_2/dagger/rec/<cell>/<task>/T61 -> the run's W61 dirs (shard61 layout)"""
import argparse, json, os, random, sys
from pathlib import Path

CELLS = "docs/cross_effector_wm_6_1/CELLS_61.json"; OUT = Path("docs/cross_effector_wm_6_2/DAGGER62_R1.json"); ROOT0 = 960000; TASKS = ("reorient", "reposition", "repose")


def trials(n):
    if OUT.exists():
        raise SystemExit(f"{OUT} exists (frozen)")
    C = json.loads(Path(CELLS).read_text())["cells"]; rng = random.Random(6201)
    by_obj = {}
    for k, v in sorted(C.items()):
        if v.get("active", True):
            by_obj.setdefault(v["system"], []).append(dict(cell=k, tool=v["tool"], grasp=v["grasp"], system=v["system"]))
    for v in by_obj.values():
        rng.shuffle(v)
    objs = sorted(by_obj); T = []
    for i in range(n):                                                                              # round-robin over objects, then over each object's cells
        o = objs[i % len(objs)]; e = by_obj[o][(i // len(objs)) % len(by_obj[o])]
        T.append(dict(e, group="dagger_r1", suite="dagger_r1", task=TASKS[i % 3], root=ROOT0 + i, phys="train"))
    OUT.write_text(json.dumps(dict(kind="DAgger round 1 trials (training combinations, new roots)", rule=__doc__.split("\n")[1], n=len(T), trials=T), indent=0)); print(OUT, len(T), "trials,", len({t['cell'] for t in T}), "cells,", len(objs), "objects")


def link(tag="DAG62_R1"):
    src = Path("results/phase_6_1/checks") / tag / "dagger_r1"; dst = Path("results/phase_6_2/dagger/rec"); n = 0
    for d in sorted(src.glob("*/*/W61")):
        cell, task = d.parent.parent.name, d.parent.name; t = dst / cell / task / "T61"; t.parent.mkdir(parents=True, exist_ok=True)
        if not t.exists():
            os.symlink(d.resolve(), t); n += 1
    print("linked", n, "task dirs ->", dst)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["trials", "link"]); ap.add_argument("--n", type=int, default=600); a = ap.parse_args()
    trials(a.n) if a.mode == "trials" else link()
