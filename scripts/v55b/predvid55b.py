"""Phase 5.5b qualitative evidence for the face-change finding: held-out face-change candidates (Dev55 decision groups recorded by the T1
teacher, never trained on) are re-executed exactly from their saved decision snapshot with full state logging; the pseudo-record carries the
planning-consistent face head's predicted settled pose with its MOST LIKELY landing face (blue ghost) and its pose prediction GIVEN THE TRUE
landing face (green ghost, privileged), rendered by scripts/v55b/vid55b.py (PredEpisode). Selection rule (fixed): non-lost face-change
candidates of the T1a Dev55 groups in the pc55b held-out cache, ordered by sha256(file|decision|candidate); the first 6 whose exact replay
reproduces the recorded settled end (same landing face, < 3 deg, < 1.5 cm). Face-change outcomes are sensitive to the 5-decimal parameter
rounding of the records (RESULTS_55b section 2), so candidates that fail this check are skipped and listed in selection.json.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v55b/predvid55b.py --out results/phase_5_5b/videos/pred"""
import argparse, hashlib, json, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import pc55b as PC
import predict55b as PB


def wxyz(Rm):
    q = R.from_matrix(np.asarray(Rm, float)).as_quat(); return [float(q[3]), float(q[0]), float(q[1]), float(q[2])]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--n", type=int, default=6); ap.add_argument("--model", default="results/phase_5_5b/models/pc_face"); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    C = torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False); Yv, Xv = C["Yv"], C["Xv"]; Gv = C["Gv"]; G = Gv.groups if hasattr(Gv, "groups") else Gv
    cand = []
    for i, y in enumerate(Yv):
        g = G[y["g"]]
        if y["lost"] or g["tag"] != "T1a" or "dev55" not in g["file"] or PC.face_of(y["Re"]) == PC.face_of(y["R0"]):
            continue
        cand.append((hashlib.sha256(f"{g['file']}|{g['d']}|{y['j']}".encode()).hexdigest(), i))
    order = [i for _, i in sorted(cand)][:4 * a.n]; print(f"{len(cand)} qualifying held-out face changes; trying {order}", flush=True)
    M = torch.load(Path(a.model) / "model.pt", weights_only=False, map_location="cpu"); nets = [PC.Net(M["d_in"], M["head"]) for _ in M["nets"]]
    for n_, sd in zip(nets, M["nets"]):
        n_.load_state_dict(sd); n_.eval()
    with torch.no_grad():
        P = PC.decode(torch.stack([n_(torch.as_tensor(np.clip((Xv[order] - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32)) for n_ in nets]), [Yv[i] for i in order], M["head"])
    P5 = PB.MP.P5; P38 = PB.MP.P38; P311 = PB.MP.P311; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    Cc = P5.Collector5(ns, split, grasp, "B"); slots = []; ticks = []; info = []; skipped = []
    for k, i in enumerate(order):
        if len(slots) >= a.n:
            break
        y = Yv[i]; g = G[y["g"]]; f = Path(g["file"]); r = json.loads(f.read_text()); snap = torch.load(f.parent / r["snapshots"], weights_only=False)[g["d"]]; com_b = np.asarray(json.loads((f.parent / "manifest.json").read_text())["com_b"], float)
        sc = r["scene"]; PB.MP.P39._cur["phys"] = Cc.phys5; fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        env = P38.make_rigid_env(Cc.a.tool, Cc.T_GT, grasp_width=Cc.grasp["width"], tool_collision="coacd", object_spec=Cc.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            uu = {kk: (np.asarray(v, float) if isinstance(v, list) else v) for kk, v in g["cands"][y["j"]].items() if kk not in ("route", "stage", "src")}
            u.set_state_dict(PB.to_torch(snap, u.get_state_dict())); u.agent.controller.reset(); m0 = u.measure(); geom = P311.PhysicalToolGeometry(Cc.a.tool, u.tool_info, m0["T_GT"], working=(0.0, 0.3))
            rec, tr, _ = PB.run_prim_full(env, u, geom, u.obj, bx, dict(uu), saved=None, log=True); m1 = u.measure(); R1 = PB.wxyz_to_R(m1["q"]).as_matrix(); c1 = np.asarray(m1["p"], float) + R1 @ com_b
            e_r = PB.geod(R1, y["Re"]); e_p = 100 * float(np.linalg.norm(c1[:2] - y["ce"][:2])); same = PC.face_of(R1) == PC.face_of(y["Re"])
        finally:
            env.close()
        if not (same and e_r < 3.0 and e_p < 1.5):
            skipped.append(dict(i=int(i), root=int(g["root"]), d=int(g["d"]), j=int(y["j"]), replay_err_deg=e_r, replay_err_cm=e_p, same_face=bool(same))); print("skip", skipped[-1], flush=True); continue
        L = {kk: np.asarray(tr[kk]) for kk in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tokens", "agg_J", "phase")}; n = len(L["phase"]); L["family"] = np.array([uu["family"]] * n); L["decision"] = np.full(n, g["d"])
        Rm0 = R.from_quat(L["cube_q"][0][[1, 2, 3, 0]]); com = L["cube_p"][0] + Rm0.apply(com_b); fn = f"pred_{k}_r{g['root']}_d{g['d']}_c{y['j']}"; np.savez_compressed(out / f"{fn}_log.npz", **L)
        ft = PC.face_of(y["Re"]); fi = PC.FACES.index(ft); fo = PC.face_of(P["R"][k]); f0 = PC.face_of(y["R0"])
        own = dict(kind="full", scored_pos=True, needs_face=False, q_wxyz=wxyz(P["R"][k]), xy=np.asarray(P["com"][k][:2], float).tolist(), face=fo)
        tru = dict(q_wxyz=wxyz(P["Rf"][k][fi]), xy=np.asarray(P["cf"][k][fi][:2], float).tolist(), face=ft)
        row = dict(i=int(i), root=int(g["root"]), task=g["task"], d=int(g["d"]), j=int(y["j"]), family=uu["family"], start_face=f0, true_face=ft, pred_face=fo, p_true_face=float(P["face_prob"][k][fi]), p_change=float(1 - P["face_prob"][k][PC.FACES.index(f0)]), err_own_deg=PB.geod(P["R"][k], y["Re"]), err_true_face_deg=PB.geod(P["Rf"][k][fi], y["Re"]), replay_err_deg=e_r, replay_err_cm=e_p)
        pr = dict(task=g["task"], tag="PredGhost", root=int(g["root"]), arm="sim", goal=own, pred_true=tru, pred_info=row, pool="full", start=dict(p=L["cube_p"][0].tolist(), q=L["cube_q"][0].tolist(), com=com.tolist(), face=f0), decisions=[], n_decisions=int(g["d"]) + 1, success=False, lost=False, face_change=True, log=f"{fn}_log.npz", log_ticks=n, scene=sc, status="DONE")
        (out / f"{fn}.json").write_text(json.dumps(pr)); slots.append(dict(rec=str(out / f"{fn}.json"), style="slimforce", label=f"Dev55 {g['task']} root {g['root']}, decision {g['d']}")); ticks.append(n); info.append(row); print(json.dumps(row), flush=True)
    spec = dict(cols=3, cap=900, episode="pred", slots=[slots], slot_ticks=[min(max(ticks), 901)], rule=f"first {len(slots)} of {len(cand)} held-out non-lost face-change candidates of the T1a Dev55 groups by sha256(file|decision|candidate) whose exact replay reproduces the recorded end ({len(skipped)} skipped)")
    (out / "spec_pred.json").write_text(json.dumps(spec, indent=1)); (out / "selection.json").write_text(json.dumps(dict(rule=spec["rule"], rows=info, skipped=skipped), indent=1)); print("PREDVID_DONE", flush=True)


if __name__ == "__main__":
    main()
