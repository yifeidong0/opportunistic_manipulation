"""Re-verify the acquisition of every bank grasp under the corrected servo (ROT_SIGN fix 01:36): acquire from the nest (one attempt), transport to
the ready pose, settle; record ok / reason / approach residual / realized-vs-requested pose / retention. No object in the scene.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v31/reacquire31.py [--tol-mm 8] -> results/phase_3_1/grasps/reacquire_v2.json"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.bench210.eval210 import atomic_json
from opportunistic_play.envs.physical_tool import make_phys_env
from opportunistic_play.planning.eval28 import settle

BANK = json.load(open("docs/cross_effector_wm_3_1/GRASP_SPLIT_31.json"))


def rel(T_a, T_b):
    d = np.linalg.inv(np.asarray(T_a)) @ np.asarray(T_b); return round(1000 * float(np.linalg.norm(d[:3, 3])), 2), round(float(np.degrees(np.linalg.norm(R.from_matrix(d[:3, :3]).as_rotvec()))), 2)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="results/phase_3_1/grasps/reacquire_v2.json"); a = ap.parse_args(); out = {}; o = Path(a.out)
    if o.exists():
        out = json.loads(o.read_text())
    for gid, g in sorted(BANK["grasps"].items()):
        if gid in out:
            continue
        tool = g["tool"]; env = make_phys_env(tool, tool_collision=BANK["tools"][tool]["collision"]); u = env.unwrapped; env.reset(seed=1000); t0 = time.time()
        acq = u.acquire(np.asarray(g["T_GT_requested"])); r = dict(split=g["split"], family=g["family"], ok=bool(acq["ok"]), reason=acq["reason"], reached=acq.get("reached"), approach_ticks=acq.get("approach_ticks"), ticks=acq["ticks"])
        T_WT = u.tool_state()["T_WT"]; T_WG = T_WT @ np.linalg.inv(np.asarray(g["T_GT_requested"])); _, d, ang = u.action_toward(T_WG); r["approach_residual_mm_deg"] = [round(1000 * d, 2), round(ang, 2)]
        if acq["ok"]:
            r["realized_vs_requested_mm_deg"] = rel(g["T_GT_requested"], acq["T_GT_after_lift"]); r["bank_realized_vs_requested_mm_deg"] = rel(g["T_GT_requested"], g["T_GT_after_lift"]); ok_r, n_r, ret = u.go_ready(); settle(env, u); m = u.measure(); r["ready"] = dict(reached=bool(ok_r), ticks=n_r, retained=bool(ret)); r["retained_after_settle"] = bool(m["retained"]); r["slip_lift_to_ready_mm_deg"] = rel(acq["T_GT_after_lift"], m["T_GT"])
        env.close(); r["wall_s"] = round(time.time() - t0, 1); out[gid] = r; atomic_json(out, o); print(gid, r, flush=True)
    n_ok = sum(r["ok"] for r in out.values()); print(f"{n_ok}/{len(out)} acquired; failures:", {k: r["reason"] for k, r in out.items() if not r["ok"]})


if __name__ == "__main__":
    main()
