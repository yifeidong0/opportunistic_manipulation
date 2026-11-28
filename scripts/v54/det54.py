"""Phase 5.4 snapshot-restore determinism test (Gate 0 integrity; added after the 15:05 observation that the same controller diverges with and
without the simulate-and-restore ranking pass). From a canonical root state and one candidate primitive:
  A  execute live (no restore)                     B  restore the snapshot taken before A, execute
  C  restore the same snapshot again, execute      D  restore, step 0 ticks idle (controller reset only), execute
Reports the final object pose differences (mm / deg) between A, B, C, D and which state-dict fields differ after a restore.
  P39_CTX=p54 ... PYTHONPATH=src python scripts/v54/det54.py --roots 100-103"""
import argparse, json, sys
import numpy as np
import torch
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import mpc54 as MP
from play36gr import to_np, to_torch
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase311.exec311 import make_prim, run_prim_full


def flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, pre + k + "/"))
        else:
            out[pre + k] = np.asarray(v.cpu() if torch.is_tensor(v) else v)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", default="100-103"); ap.add_argument("--out", default="results/phase_5_4/registry/restore_determinism.json"); a = ap.parse_args()
    P5 = MP.P5; P38 = MP.P38; P39 = MP.P39; P311 = MP.P311; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5290, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); res = []
    for r in MP.M.parse_roots(a.roots):
        sc = C.scene5(r); rng = np.random.default_rng(sc["seed"] + 311); P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            RG = P5.RootGen5(env, u, u.obj, C.entry, bx, C.T_GT, rng, pose_i=C.sysd["start_pose_index"]); RG.sample("ordinary", C.a.tool); m = u.measure(); geom = P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = u.obj
            cands = []
            for fam in ("slide", "tpivot", "yawarc"):
                us = C.one(fam, m, geom, obj, bx, rng)
                if us:
                    cands.append(us[0])
            for uu in cands:
                saved = to_np(u.get_state_dict()); f0 = flat(saved)
                recA, trA, _ = run_prim_full(env, u, geom, obj, bx, uu, saved=None, log=False); mA = u.measure()
                outs = {"A_live": (np.asarray(mA["p"]), np.asarray(mA["q"]), recA["endpoint"], int(recA["charged"]))}
                for tag in ("B_restore", "C_restore_again"):
                    recX, trX, _ = run_prim_full(env, u, geom, obj, bx, uu, saved=to_torch(saved, u.get_state_dict()), log=False); mX = u.measure(); outs[tag] = (np.asarray(mX["p"]), np.asarray(mX["q"]), recX["endpoint"], int(recX["charged"]))
                u.set_state_dict(to_torch(saved, u.get_state_dict())); u.agent.controller.reset(); f1 = flat(to_np(u.get_state_dict())); diff_fields = [k for k in f0 if k in f1 and f0[k].shape == f1[k].shape and np.abs(f0[k].astype(float) - f1[k].astype(float)).max() > 1e-9]
                def dpose(x, y):
                    from scipy.spatial.transform import Rotation as R
                    ra = R.from_quat(np.asarray(x[1])[[1, 2, 3, 0]]); rb = R.from_quat(np.asarray(y[1])[[1, 2, 3, 0]]); return round(1000 * float(np.linalg.norm(x[0] - y[0])), 3), round(float(np.degrees((ra * rb.inv()).magnitude())), 3)
                row = dict(root=r, family=uu["family"], endpoints={k: v[2] for k, v in outs.items()}, ticks={k: v[3] for k, v in outs.items()}, A_vs_B=dpose(outs["A_live"], outs["B_restore"]), B_vs_C=dpose(outs["B_restore"], outs["C_restore_again"]), A_vs_C=dpose(outs["A_live"], outs["C_restore_again"]), fields_changed_by_restore=diff_fields[:12])
                res.append(row); print(json.dumps(row), flush=True)
                u.set_state_dict(to_torch(saved, u.get_state_dict())); u.agent.controller.reset()
        finally:
            env.close()
    from pathlib import Path
    Path(a.out).write_text(json.dumps(dict(rows=res, rule="pose difference (mm, deg) of the final object pose between executions of the same primitive from the same snapshot"), indent=1)); print("written", a.out)


if __name__ == "__main__":
    main()
