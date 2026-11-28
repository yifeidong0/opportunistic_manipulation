"""Phase 5.5 frozen evaluation / training panels (PLAN_55 §4) -> results/phase_5_5/registry/panels55.json.
Root IDs are namespaced by the Phase 5.5 salt (Collector5 seed 5590: scene seed = sha256("5590:asset:tool:i:phase5")). Independence: every panel
scene seed is checked against every integer "seed" recorded in Phase 5.0-5.4 result JSONs (scene seeds of all earlier roots, play scenes and
branches); start-pose independence is re-checked from the mpc55 records (root_sha, start pose) by scripts/v55/audit55.py.
  P39_CTX=p55 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v55/manifest55.py"""
import argparse, hashlib, json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import mpc54 as MP

SEED55 = 5590
PANELS = dict(train=(1000, 1999, "T0/T1 collection, recovery and DAgger roots (training only)"), smoke=(100, 107, "Smoke55: 8 roots x 3 tasks"),
              dev=(200, 223, "Dev55: 24 roots x 3 tasks (model selection, repairs)"), valpred=(300, 363, "ValPred55: 64 decision roots with complete candidate groups (checkpoint selection, calibration)"),
              recdev=(400, 423, "RecoveryDev55: 24 roots from which disturbed, still-recoverable states are generated"), test=(500, 595, "Test55: 96 roots x 3 tasks, sealed until the frozen comparison"))


def main():
    P5 = MP.P5; P38 = MP.P38; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=SEED55, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B")
    old = set()
    for d in ("results/phase_5", "results/phase_5_1", "results/phase_5_2", "results/phase_5_3", "results/phase_5_4"):
        if Path(d).exists():
            out = subprocess.run(["grep", "-rhoE", "--include=*.json", '"seed": [0-9]+', d], capture_output=True, text=True).stdout
            old |= {int(l.split(":")[1]) for l in out.splitlines() if l.strip()}
    panels = {}; clash = []
    for name, (lo, hi, purpose) in PANELS.items():
        seeds = {r: int(C.scene5(r)["seed"]) for r in range(lo, hi + 1)}; c = sorted(r for r, s in seeds.items() if s in old); clash += [(name, r) for r in c]
        panels[name] = dict(roots=f"{lo}-{hi}", n=hi - lo + 1, purpose=purpose, scene_seed_sha=hashlib.sha256(json.dumps(seeds, sort_keys=True).encode()).hexdigest()[:16], clashes_with_phase5_seeds=c)
    allseeds = [int(C.scene5(r)["seed"]) for _, (lo, hi, _) in PANELS.items() for r in range(lo, hi + 1)]
    res = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %Z"), salt=f"Collector5 seed {SEED55} (scene seed = sha256('{SEED55}:asset:tool:i:phase5') mod 2^31)", panels=panels, n_phase5_seeds_checked=len(old), within_phase55_unique=len(set(allseeds)) == len(allseeds), clashes=clash,
               rule="ancestor = scene root; every sibling, branch, recovery continuation, DAgger query and goal relabel inherits its ancestor's panel; Dev55 / ValPred55 / RecoveryDev55 / Test55 learner states never enter training",
               tasks="reorient, reposition, repose (Phase 5.4 goal generators and success rules, mpc54 GOAL54 / SUCCESS54)")
    Path("results/phase_5_5/registry").mkdir(parents=True, exist_ok=True); tmp = Path("results/phase_5_5/registry/panels55.json.tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, "results/phase_5_5/registry/panels55.json")
    print(json.dumps(dict(n_old=len(old), clashes=clash, unique=res["within_phase55_unique"]), indent=1))


if __name__ == "__main__":
    main()
