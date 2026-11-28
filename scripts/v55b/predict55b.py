"""Phase 5.5b H2: physical predictability of primitive outcomes. Recorded candidates (T1 recovery groups, training roots) are re-executed from
their saved decision snapshot (canonical restore, as in every MPC simulation): once exactly (rounded recorded parameters; compares with the
recorded settled end) and N times with the block nudged in the plane (dx, dy ~ U(-1, 1) mm, yaw ~ U(-0.5, 0.5) deg; z and tilt unchanged, so no
penetration). Per candidate: settled-end rotation / position spread across runs, the fraction of runs whose support face differs from the
majority outcome, and the recorded-vs-replayed difference. Sample: stratified by the recorded outcome category (face change / refinement /
other motion), fixed order by sha256 of (root, decision, candidate); worker k of K takes every K-th candidate.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v55b/predict55b.py --worker 0 --workers 6"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import mpc55 as MP
from play36gr import to_torch
from opportunistic_play.phase311.exec311 import run_prim_full
from opportunistic_play.common import wxyz_to_R


def face_of(Rm):
    v = -np.asarray(Rm)[2, :]; k = int(np.argmax(np.abs(v))); return f"{'+' if v[k] >= 0 else '-'}c{k}"


def geod(a, b):
    return float(np.degrees((R.from_matrix(np.asarray(a, float)) * R.from_matrix(np.asarray(b, float)).inv()).magnitude()))


def candidates(src, per_cat):
    out = {"face": [], "refine": [], "other": []}
    for f in sorted(glob.glob(f"{src}/*/T1rec/root_*.json")):
        if not Path(f).stem.split("_")[-1].isdigit():
            continue
        r = json.loads(Path(f).read_text())
        if not r.get("record") or not r.get("snapshots"):
            continue
        z = np.load(Path(f).parent / r["record"]); decs = {int(x["decision"]): x for x in r["decisions"]}
        for d, x in decs.items():
            if f"d{d}/valid" not in z.files:
                continue
            valid = z[f"d{d}/valid"]; ok = z[f"d{d}/ok"]; R0 = z[f"d{d}/st_cR"][0]; c0 = z[f"d{d}/st_com"][0]
            for j, ci in enumerate(valid):
                if not ok[j] or bool(z[f"d{d}/lost"][j]):
                    continue
                Re = z[f"d{d}/end_R"][j]; ce = z[f"d{d}/end_com"][j]; mv = geod(Re, R0); mc = 100 * np.linalg.norm(ce[:2] - c0[:2])
                cat = "face" if face_of(Re) != face_of(R0) else ("refine" if (mv < 10 and mc < 2) else "other")
                key = hashlib.sha256(f"{r['root']}|{r['task']}|{d}|{ci}".encode()).hexdigest()
                out[cat].append(dict(key=key, file=f, task=r["task"], root=int(r["root"]), d=d, ci=int(ci), cat=cat, family=x["cands"][int(ci)]["family"], end_R=Re.tolist(), end_com=ce.tolist()))
    sel = []
    for c in out:
        sel += sorted(out[c], key=lambda x: x["key"])[:per_cat]
    return sel


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", default="results/phase_5_5/data/t1"); ap.add_argument("--per-cat", type=int, default=30); ap.add_argument("--runs", type=int, default=16); ap.add_argument("--worker", type=int, default=0); ap.add_argument("--workers", type=int, default=1); ap.add_argument("--out", default="results/phase_5_5b/analysis/predictability"); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); sel = candidates(a.src, a.per_cat); sel = sel[a.worker::a.workers]
    P5 = MP.P5; P38 = MP.P38; P311 = MP.P311; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B")
    for c in sel:
        fo = out / f"cand_{c['key'][:16]}.json"
        if fo.exists():
            continue
        t0 = time.time(); r = json.loads(Path(c["file"]).read_text()); snap = torch.load(Path(c["file"]).parent / r["snapshots"], weights_only=False)[c["d"]]
        sc = r["scene"]; MP.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            dec = next(x for x in r["decisions"] if int(x["decision"]) == c["d"]); uu = {k: (np.asarray(v, float) if isinstance(v, list) else v) for k, v in dec["cands"][c["ci"]]["u"].items() if k not in ("route", "stage", "src")}
            rng = np.random.default_rng(int(c["key"][:8], 16)); runs = []
            for k in range(a.runs + 1):
                u.set_state_dict(to_torch(snap, u.get_state_dict())); u.agent.controller.reset()
                if k > 0:
                    from mani_skill.utils.structs.pose import Pose
                    m = u.measure(); p = np.asarray(m["p"], float).copy(); p[:2] += rng.uniform(-0.001, 0.001, 2); Rm = R.from_euler("z", rng.uniform(-0.5, 0.5), degrees=True) * wxyz_to_R(m["q"]); qx = Rm.as_quat(); qw = np.array([qx[3], qx[0], qx[1], qx[2]])
                    u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(p, dtype=torch.float32)[None], torch.as_tensor(qw, dtype=torch.float32)[None]))
                m0 = u.measure(); geom = P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m0["T_GT"], working=(0.0, 0.3))
                rec, tr, _ = run_prim_full(env, u, geom, u.obj, bx, dict(uu), saved=None, log=False); m1 = u.measure(); Rm1 = wxyz_to_R(m1["q"]).as_matrix()
                runs.append(dict(endpoint=rec["endpoint"], R=Rm1.tolist(), p=np.asarray(m1["p"], float).tolist(), face=face_of(Rm1)))
        finally:
            env.close()
        Rs = [np.asarray(x["R"]) for x in runs]; ps = [np.asarray(x["p"]) for x in runs]; faces = [x["face"] for x in runs]; maj = max(set(faces[1:]), key=faces[1:].count) if len(faces) > 1 else faces[0]
        Rref = R.from_matrix(np.stack(Rs[1:])).mean().as_matrix() if len(Rs) > 1 else Rs[0]
        res = dict(c, exact_vs_record_deg=geod(Rs[0], c["end_R"]), exact_vs_record_cm=float(100 * np.linalg.norm(ps[0][:2] - np.asarray(c["end_com"])[:2])), exact_face=faces[0], record_face=face_of(c["end_R"]),
                   spread_rot_med=float(np.median([geod(x, Rref) for x in Rs[1:]])), spread_rot_max=float(max(geod(x, Rref) for x in Rs[1:])), spread_pos_cm_med=float(np.median([100 * np.linalg.norm(x[:2] - np.mean(ps[1:], 0)[:2]) for x in ps[1:]])),
                   face_disagree=float(np.mean([f != maj for f in faces[1:]])), faces=faces, endpoints=[x["endpoint"] for x in runs], wall=round(time.time() - t0, 1))
        tmp = Path(str(fo) + ".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, fo); print(json.dumps({k: res[k] for k in ("cat", "family", "exact_vs_record_deg", "spread_rot_med", "spread_rot_max", "face_disagree", "wall")}), flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
