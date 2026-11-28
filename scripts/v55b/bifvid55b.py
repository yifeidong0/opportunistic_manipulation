"""Phase 5.5b qualitative evidence for H2 (physical predictability): re-simulates, with full state logging, runs of the predictability test
(scripts/v55b/predict55b.py) for two recorded face-change candidates and writes pseudo-records for the Phase 5.5 renderer (scripts/v55b/vid55b.py).
Selection rule (fixed): A = the recorded face change whose 17 runs are most mixed (largest count of the second most frequent landing face; ties
by key); shown: the first three runs (in run order) landing on the most frequent face, then the first three on the second. B = the first recorded
face change (key order) made by a tipping primitive (edge flip, table pivot, fixture pivot) whose 17 runs all land on one face; shown: runs 0-5
(the first version took any family and picked a transport-to-rail primitive whose block the gripper hid from the camera; replaced 12:46). Run 0 = exact replay, runs 1-16 = the SAME seeded nudges
(dx, dy ~ U(-1, 1) mm, yaw ~ U(-0.5, 0.5) deg) as the test; each re-simulated landing face is checked against the recorded one (mismatch = error).
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v55b/bifvid55b.py --out results/phase_5_5b/videos/bif"""
import argparse, glob, json, os, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "scripts/v55b")
import predict55b as PB

COLS = [(120, 200, 255), (255, 190, 90)]


def pick():
    rows = [json.loads(Path(p).read_text()) for p in sorted(glob.glob("results/phase_5_5b/analysis/predictability/cand_*.json"))]; face = sorted([r for r in rows if r["cat"] == "face"], key=lambda r: r["key"])
    def second(r):
        c = sorted([r["faces"].count(f) for f in set(r["faces"])], reverse=True); return c[1] if len(c) > 1 else 0
    A = max(face, key=lambda r: (second(r), [-ord(ch) for ch in r["key"]])); B = next(r for r in face if len(set(r["faces"])) == 1 and r["family"] in ("eflip5", "tpivot", "hpivot"))
    fa = sorted(set(A["faces"]), key=lambda f: -A["faces"].count(f)); runs_A = [k for k in range(17) if A["faces"][k] == fa[0]][:3] + [k for k in range(17) if A["faces"][k] == fa[1]][:3]
    return [("A", A, runs_A, fa[:2]), ("B", B, list(range(6)), [B["faces"][0]])]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    P5 = PB.MP.P5; P38 = PB.MP.P38; P311 = PB.MP.P311; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); com_b = None; summary = []
    for name, c, show, faces_shown in pick():
        r = json.loads(Path(c["file"]).read_text()); snap = torch.load(Path(c["file"]).parent / r["snapshots"], weights_only=False)[c["d"]]; man = json.loads((Path(c["file"]).parent / "manifest.json").read_text()); com_b = np.asarray(man["com_b"], float)
        sc = r["scene"]; PB.MP.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"])); slots = []; ticks = []
        try:
            dec = next(x for x in r["decisions"] if int(x["decision"]) == c["d"]); uu = {k: (np.asarray(v, float) if isinstance(v, list) else v) for k, v in dec["cands"][c["ci"]]["u"].items() if k not in ("route", "stage", "src")}
            rng = np.random.default_rng(int(c["key"][:8], 16)); nudges = [(0.0, 0.0, 0.0)]
            for k in range(1, 17):
                dxy = rng.uniform(-0.001, 0.001, 2); yaw = rng.uniform(-0.5, 0.5); nudges.append((float(dxy[0]), float(dxy[1]), float(yaw)))
            for k in show:
                from mani_skill.utils.structs.pose import Pose
                u.set_state_dict(PB.to_torch(snap, u.get_state_dict())); u.agent.controller.reset()
                if k > 0:
                    m = u.measure(); p = np.asarray(m["p"], float).copy(); p[:2] += np.array(nudges[k][:2]); Rm = R.from_euler("z", nudges[k][2], degrees=True) * PB.wxyz_to_R(m["q"]); qx = Rm.as_quat(); qw = np.array([qx[3], qx[0], qx[1], qx[2]])
                    u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(p, dtype=torch.float32)[None], torch.as_tensor(qw, dtype=torch.float32)[None]))
                m0 = u.measure(); geom = P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m0["T_GT"], working=(0.0, 0.3))
                rec, tr, _ = PB.run_prim_full(env, u, geom, u.obj, bx, dict(uu), saved=None, log=True); m1 = u.measure(); f1 = PB.face_of(PB.wxyz_to_R(m1["q"]).as_matrix())
                assert f1 == c["faces"][k], f"{name} run {k}: re-simulated face {f1} != recorded {c['faces'][k]}"
                L = {kk: np.asarray(tr[kk]) for kk in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tokens", "agg_J", "phase")}; n = len(L["phase"]); L["family"] = np.array([c["family"]] * n); L["decision"] = np.full(n, c["d"])
                Rm0 = R.from_quat(L["cube_q"][0][[1, 2, 3, 0]]); com = L["cube_p"][0] + Rm0.apply(com_b); fn = f"bif{name}_run{k:02d}"; np.savez_compressed(out / f"{fn}_log.npz", **L)
                lab = "exact replay of the recorded candidate" if k == 0 else f"nudge dx {1000 * nudges[k][0]:+.2f} mm · dy {1000 * nudges[k][1]:+.2f} mm · yaw {nudges[k][2]:+.2f}°"
                col = COLS[faces_shown.index(f1)] if f1 in faces_shown else (220, 220, 220); n_same = c["faces"].count(f1)
                pr = dict(task=c["task"], tag="Bif", root=int(c["root"]), arm="sim", goal=r["goal"], pool="full", start=dict(p=L["cube_p"][0].tolist(), q=L["cube_q"][0].tolist(), com=com.tolist(), face=None), decisions=[], n_decisions=int(c["d"]) + 1, success=False, lost=False, face_change=True, log=f"{fn}_log.npz", log_ticks=n, scene=sc, status="DONE",
                          status_text=f"run {k} → face {f1} · {n_same}/17", status_color=list(col))
                (out / f"{fn}.json").write_text(json.dumps(pr)); slots.append(dict(rec=str(out / f"{fn}.json"), style="slimforce", label=lab)); ticks.append(n)
        finally:
            env.close()
        spec = dict(cols=3, cap=900, slots=[slots], slot_ticks=[min(max(ticks), 901)], rule=f"{name}: {c['task']} training root {c['root']}, decision {c['d']}, candidate {c['ci']} ({c['family']}); landing faces over 17 runs: " + ", ".join(f"{f} {c['faces'].count(f)}" for f in sorted(set(c['faces']), key=lambda f: -c['faces'].count(f))))
        (out / f"spec_bif{name}.json").write_text(json.dumps(spec, indent=1)); summary.append(spec["rule"]); print(spec["rule"], flush=True)
    (out / "selection.json").write_text(json.dumps(summary, indent=1)); print("BIFVID_DONE", flush=True)


if __name__ == "__main__":
    main()
