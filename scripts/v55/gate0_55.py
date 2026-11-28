"""Phase 5.5 Gate 0 (PLAN_55 §3): action-interface contract and replay audit -> results/phase_5_5/registry/contracts55.json and
results/phase_5_5/analysis/replay_audit55.json.
Per root (Phase 5.5 replay roots, Collector5 seed 5590) and primitive family (slide, table pivot, yaw arc) from the same state:
  A  live execution (run_prim_full without restore; controller keeps its drive targets)          — the uninterrupted reference
  B  canonical restore (Phase 5.4 restore_canonical_v1: state dict + controller reset), executed
  C  full restore (state dict + controller internals + drive targets; snap55), executed — twice (C, C2: replay variance)
  D  full restore, then the RECORDED native post-reflex actions of A stepped directly (no executor, no second reflex)
  E  canonical restore, then the recorded actions of B stepped directly
Final object pose differences (mm, deg) and outcome flags are reported for A–C, C–C2, D–A, E–B.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v55/gate0_55.py --roots 1-12"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import mpc54 as MP
from play36gr import to_np, to_torch
from opportunistic_play.phase311.exec311 import run_prim_full, EXEC311_SHA
from opportunistic_play.phase55 import snap55 as SN
from opportunistic_play.envs import robot_controller as RC
from opportunistic_play.contacts.extract import PAIR_IDX as PI, aggregate_pairs


def pose_diff(pa, qa, pb, qb):
    ra = R.from_quat(np.asarray(qa)[[1, 2, 3, 0]]); rb = R.from_quat(np.asarray(qb)[[1, 2, 3, 0]]); return round(1000 * float(np.linalg.norm(np.asarray(pa) - np.asarray(pb))), 3), round(float(np.degrees((ra * rb.inv()).magnitude())), 3)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def contracts(u):
    c = u.agent.controller; arm = getattr(c, "controllers", {}).get("arm"); cfg = getattr(arm, "config", None)
    return dict(action_dim=7, layout="a in [-1, 1]^7 = (delta_xyz / 0.03 m, delta_rotvec / 0.15 rad, jaw) per 10 Hz control tick", control_mode="pd_ee_delta_pose",
                arm_config={k: str(getattr(cfg, k)) for k in ("use_target", "use_delta", "interpolate", "normalize_action", "frame", "pos_lower", "pos_upper", "rot_lower", "rot_upper") if cfg is not None and hasattr(cfg, k)},
                POS_STEP=RC.POS_STEP, ROT_STEP=RC.ROT_STEP, ROT_SIGN=RC.ROT_SIGN, REALIZE=RC.REALIZE, DT=RC.DT, sim_hz=500, control_hz=10,
                increment_semantics="delta relative to the MEASURED end-effector pose (use_target False); hidden controller memory = joint drive targets of the last command",
                gripper="rigid grasp: SAPIEN 6-DoF drive between TCP and tool with zero limits (physical_tool.freeze_tool); action[6] (jaw) is OVERWRITTEN in env.step by the env attribute jaw_cmd (constant while the tool is held), so the learned action space is 6-D; jaw_cmd is part of the snap55 snapshot",
                logged_action="post-reflex command actually passed to env.step (phase38 TickLog: a = reflex(a, m); env.step(a); actions.append(a))", reflex="MedianReflex applied inside the executor only; direct replay steps the logged actions without a second reflex",
                alignment="tr['action'][k] is applied between logged states k and k+1 (len(action) = len(states) - 1)", exec311=EXEC311_SHA,
                registry={p: sha(p) for p in ("results/phase_5_4/registry/layout54.json", "results/phase_5_4/registry/physics54.json", "scripts/v54/scene54.py", "src/opportunistic_play/phase311/exec311.py", "src/opportunistic_play/phase38/exec38.py", "src/opportunistic_play/envs/robot_controller.py", "scripts/v54/mpc54.py")},
                outcome_flags=dict(tool_contact_lost="executor endpoint 'lost' (tool lost contact)", physical_object_loss="mpc54.phys_lost: settled COM |dz| > 12 cm, beyond table edge, |xy| > 0.6 m", safety_abort="endpoint 'safety'", entry_failure="endpoint 'entry_fail' (no execution)", timeout="endpoint 'timeout'"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", default="1-12"); ap.add_argument("--seed", type=int, default=5590); a = ap.parse_args()
    P5 = MP.P5; P38 = MP.P38; P39 = MP.P39; P311 = MP.P311; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=a.seed, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); rows = []; con = None; t0 = time.time()
    for r in MP.M.parse_roots(a.roots):
        sc = C.scene5(r); rng = np.random.default_rng(sc["seed"] + 311); P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            if con is None:
                con = contracts(u)
            RG = P5.RootGen5(env, u, u.obj, C.entry, bx, C.T_GT, rng, pose_i=C.sysd["start_pose_index"]); snap0 = None
            for _ in range(8):
                _, snap0 = RG.sample("ordinary", C.a.tool)
                if snap0 is not None:
                    break
            if snap0 is None:
                rows.append(dict(root=r, status="NO_ROOT")); continue
            # warm the controller into a 'used' state (as after a previous primitive): one short slide executed live
            m = u.measure(); geom = P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); C._u_env = u; C._in_c = bool(aggregate_pairs(m)["active"][PI["robot"]]); us = C.one("slide", m, geom, u.obj, bx, rng)
            if us:
                run_prim_full(env, u, geom, u.obj, bx, dict(us[0], L=0.03), saved=None, log=False)
            for fam in ("slide", "tpivot", "yawarc", "slide_small"):
                m = u.measure(); C._in_c = bool(aggregate_pairs(m)["active"][PI["robot"]]); us = C.one(fam.replace("_small", ""), m, geom, u.obj, bx, rng)
                if not us:
                    continue
                uu = dict(us[0], L=0.008) if fam == "slide_small" else dict(us[0]); snap = SN.full_snapshot(u); out = {}
                out["A0"] = (m["p"], m["q"], "start")
                recA, trA, _ = run_prim_full(env, u, geom, u.obj, bx, uu, saved=None, log=True); mA = u.measure(); out["A"] = (mA["p"], mA["q"], recA["endpoint"])
                SN.canonical_restore(u, snap["state"]); recB, trB, _ = run_prim_full(env, u, geom, u.obj, bx, uu, saved=None, log=True); mB = u.measure(); out["B"] = (mB["p"], mB["q"], recB["endpoint"])
                for tag in ("C", "C2", "C3"):
                    SN.full_restore(u, snap); recC, trC, _ = run_prim_full(env, u, geom, u.obj, bx, uu, saved=None, log=False); mC = u.measure(); out[tag] = (mC["p"], mC["q"], recC["endpoint"])
                if trA is not None:
                    SN.full_restore(u, snap)
                    for act in trA["action"]:
                        env.step(torch.as_tensor(act)[None])
                    mD = u.measure(); out["D"] = (mD["p"], mD["q"], "replay")
                if trB is not None:
                    SN.canonical_restore(u, snap["state"])
                    for act in trB["action"]:
                        env.step(torch.as_tensor(act)[None])
                    mE = u.measure(); out["E"] = (mE["p"], mE["q"], "replay")
                d = lambda x, y: pose_diff(out[x][0], out[x][1], out[y][0], out[y][1]) if x in out and y in out else None
                row = dict(root=r, family=fam, u={k: (np.asarray(v, float).round(4).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in uu.items()}, endpoints={k: v[2] for k, v in out.items()}, n_actions=int(len(trA["action"])) if trA is not None else 0, live_vs_canonical=d("A", "B"), live_vs_full=d("A", "C"), full_vs_full=d("C", "C2"), full_vs_full3=d("C", "C3"), object_motion=d("A0", "A"), replay_full_vs_live=d("D", "A"), replay_canonical_vs_canonical=d("E", "B"))
                rows.append(row); print(json.dumps(row), flush=True); SN.full_restore(u, snap)
        finally:
            env.close()
    def agg(key):
        v = [x[key] for x in rows if x.get(key)]; return dict(n=len(v), mm_median=float(np.median([x[0] for x in v])) if v else None, mm_max=float(np.max([x[0] for x in v])) if v else None, deg_median=float(np.median([x[1] for x in v])) if v else None, deg_max=float(np.max([x[1] for x in v])) if v else None)
    summ = {k: agg(k) for k in ("object_motion", "live_vs_canonical", "live_vs_full", "full_vs_full", "full_vs_full3", "replay_full_vs_live", "replay_canonical_vs_canonical")}
    Path("results/phase_5_5/registry").mkdir(parents=True, exist_ok=True); Path("results/phase_5_5/analysis").mkdir(parents=True, exist_ok=True)
    tmp = Path("results/phase_5_5/registry/contracts55.json.tmp"); tmp.write_text(json.dumps(con, indent=1, default=str)); os.replace(tmp, "results/phase_5_5/registry/contracts55.json")
    tmp = Path("results/phase_5_5/analysis/replay_audit55.json.tmp"); tmp.write_text(json.dumps(dict(rows=rows, summary=summ, wall_s=time.time() - t0, rule="final object pose difference (mm, deg) between executions of the same primitive from the same state"), indent=1)); os.replace(tmp, "results/phase_5_5/analysis/replay_audit55.json")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
