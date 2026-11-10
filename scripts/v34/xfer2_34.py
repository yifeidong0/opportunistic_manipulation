"""Phase 3.4 transfer extension (declared 08:16, before any of its episodes): 4 more objects outside W32 training from the Phase 2.8 'first test set'
(unseen instances of familiar categories, previously evaluated in Phases 2.8-2.10; no pristine object used), 6 tasks each as in XFER_34, primary
selectors only. -> docs/cross_effector_wm_3_4/XFER2_34.json
  python scripts/v34/xfer2_34.py"""
import hashlib, json, os, sys, time
from pathlib import Path
sys.path.insert(0, "scripts/v34")
import build34 as B
from opportunistic_play.envs.scenes29 import load_cfg

OBJ = ["Markings_Letter_Holder", "Vtech_Roll_Learn_Turtle", "BUNNY_RATTLE", "3D_Dollhouse_Sink"]


def main():
    cfg = load_cfg(); O = {o: B.objinfo(o) for o in OBJ}; tasks = []; drop = 0
    for i, o in enumerate(OBJ):
        for j, st in enumerate(B.XFER_MIX):
            t = B.make_task(o, st, "xfer34b", j, O, cfg); t.update(id=f"v34y_{i}{j}_{st}", split="xfer2", obj_i=200 + i)
            if t.pop("_thin_upright", False):
                drop += 1; continue
            t["entry_k"] = int(hashlib.sha256(t["id"].encode()).hexdigest(), 16) % 997; t["tool"] = None; t["n_fix"] = 0; t["boxes"] = None; tasks.append(t)
    body = dict(kind="phase34_transfer_extension", frozen=time.strftime("%Y-%m-%d %H:%M CET"), objects=OBJ, object_status={o: f"{B.TB['test_kind'].get(o)}; {B.TB['test_origin'].get(o)}; not in W32 training" for o in OBJ}, dropped_thin_upright=drop, n=len(tasks), tasks=tasks)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); p = Path("docs/cross_effector_wm_3_4/XFER2_34.json"); tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float, indent=0)); os.replace(tmp, p)
    E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu OPLAY_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src"
    Path("jobs/p34_sy.txt").write_text("".join(f"p34_sy_{i} 4G -- {E} python scripts/v34/score34.py --rep 0 --depth2 --ids {t['id']}\n" for i, t in enumerate(tasks))); print(len(tasks), "tasks, dropped", drop)


if __name__ == "__main__":
    main()
