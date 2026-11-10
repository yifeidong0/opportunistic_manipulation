"""Phase 3.4 confirmatory block C (declared 07:27, before any episode): 96 NEW tasks (same design as test blocks A/B, salt 'confirm34'), configurations
(1) dev-outcome universal screwdriver :014 + wall -y (falls back to no wall when inadmissible), (2) WM-average universal mug :037 no wall,
(3) screwdriver :014 no wall (secondary). -> docs/cross_effector_wm_3_4/CONFIRM_34.json and jobs/p34_cf.txt
  python scripts/v34/confirm34.py"""
import hashlib, json, os, sys, time
from pathlib import Path
sys.path.insert(0, "scripts/v34")
import build34 as B
from opportunistic_play.envs.scenes29 import load_cfg

D4 = Path("docs/cross_effector_wm_3_4"); CONFIGS = ["043_phillips_screwdriver|014|wall_my", "025_mug|037|none", "043_phillips_screwdriver|014|none"]


def main():
    cfg = load_cfg(); O = {o: B.objinfo(o) for o in B.OBJECTS}; tasks = []; drop = 0
    for i, o in enumerate(B.OBJECTS):
        for j, st in enumerate(B.TEST_MIX):
            t = B.make_task(o, st, "confirm34", j, O, cfg); t.update(id=f"v34c_{i}{j:02d}_{st}", split="confirm", block="C", obj_i=i)
            if t.pop("_thin_upright", False):
                drop += 1; continue
            t["entry_k"] = int(hashlib.sha256(t["id"].encode()).hexdigest(), 16) % 997; t["tool"] = None; t["n_fix"] = 0; t["boxes"] = None; tasks.append(t)
    body = dict(kind="phase34_confirm", frozen=time.strftime("%Y-%m-%d %H:%M CET"), hypothesis="WM-average universal configuration (mug :037, no wall) > dev-outcome universal configuration (screwdriver :014 + wall -y); two-sided exact McNemar, alpha 0.05, single test", configs=CONFIGS, dropped_thin_upright=drop, n=len(tasks), tasks=tasks)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); p = D4 / "CONFIRM_34.json"; tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float, indent=0)); os.replace(tmp, p)
    E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu OPLAY_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src"; L = []
    for c in CONFIGS:                                                          # config-major order: an interruption leaves complete pairs of the primary two first
        for t in tasks:
            cc = c if t["fixture_options"][c.split("|")[2]]["ok"] else c.rsplit("|", 1)[0] + "|none"; x = f"{t['id']}__{cc.replace('|', '-')}"
            L.append(f"p34_cf_{hashlib.sha1(x.encode()).hexdigest()[:10]} 3G -- {E} python scripts/v34/eval34.py --set confirm --ids {x}")
    L = list(dict.fromkeys(L)); Path("jobs/p34_cf.txt").write_text("".join(x + "\n" for x in L)); print(len(tasks), "tasks,", len(L), "episodes, dropped", drop, body["sha256"][:12])


if __name__ == "__main__":
    main()
