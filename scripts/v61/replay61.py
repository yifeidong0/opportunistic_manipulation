"""Phase 6.1 replay check (EXECUTION_61 §5): re-simulate a random sample of recorded transitions and compare with the recorded per-tick data.
Sample: random branch-store transitions (results/phase_6_1/data/br/<cell>/<task>/j*/registry/transition.jsonl; perturbation branches excluded).
Parameters: the registry's full_action_parameters (full float precision; the decision records round to 5 decimals, which is not used here).
Environment: rebuilt exactly as the collection runner built it -- object / tool / grasp of the cell, the root's recorded fixture boxes and
Phase 6.1 physics variant (scene and phase61 fields of root_XXXXX.json) -- then the decision snapshot (root_XXXXX_snap.pt[d]) is restored and
the candidate is executed with run_prim_full. Compared with the recorded trajectory's last tick (sc_*.npz cube_p / cube_q): agreement =
same support face, rotation < 3 deg and planar position < 1.5 cm (Phase 5.5b rule); also the tick count.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v61/replay61.py --n 40 --seed 0  -> results/phase_6_1/replay/replay_<seed>.json"""
import argparse, glob, json, os, random, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import mpc61 as X  # noqa: E402  (installs the Phase 6.1 hooks on mpc57sd)

M7 = X.M7; P5 = X.P5; P38 = X.P38


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=40); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--twice", action="store_true"); a = ap.parse_args()
    import pc55b as PC
    from opportunistic_play.common import wxyz_to_R
    X.inject_grasps(); cells = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; rng = random.Random(a.seed); split = json.loads(P38.P31.split_file().read_text())
    jdirs = [p for p in glob.glob("results/phase_6_1/data/br/*/*/j*") if Path(p, "index.json").exists()]; rng.shuffle(jdirs); out = []; t0 = time.time()
    for jd in jdirs:
        if len(out) >= a.n:
            break
        jd = Path(jd); cell = jd.parents[1].name; task = jd.parent.name; cd = cells.get(cell); I = json.loads((jd / "index.json").read_text())
        tf = jd / "registry" / "transition.jsonl"
        T = [json.loads(l) for l in open(tf) if l.strip()] if tf.exists() else []; T = [t for t in T if not t.get("pert")]
        if cd is None or not T:
            continue
        t = rng.choice(T); tid = t["transition_id"]; r = int(tid[1:].split("d")[0]); d = int(tid.split("d")[1].split("b")[0])
        if str(r) not in I["roots"]:
            continue
        k = I["roots"][str(r)]; recs = json.loads((jd / f"rec_{k:05d}.json").read_text()); e = next((x for x in recs if x["transition_id"] == tid), None)
        rf = Path(f"results/phase_6_1/data/rec/{cell}/{task}/T61/root_{r:03d}.json")
        if e is None or not rf.exists():
            continue
        R = json.loads(rf.read_text())
        if not R.get("snapshots") or not R.get("phase61"):
            continue
        z = np.load(jd / f"sc_{k:05d}.npz"); cp = z[f"{e['traj']}/cube_p"][-1]; cq = z[f"{e['traj']}/cube_q"][-1]; n_rec = len(z[f"{e['traj']}/cube_p"])
        M7.M52.GOAL["pivot_shift_m"] = M7.PIVOT57["base_m"]; ns = type("A", (), dict(assets="docs/cross_effector_wm_6_1/ASSETS_61.json", system=cd["system"], grasp=cd["grasp"]))(); sysd, grasp = M7.load_system57(ns, split)
        args = argparse.Namespace(asset=sysd["asset"], tool=grasp["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
        C = P5.Collector5(args, split, grasp, cd["system"]); X.apply_variant(C, R["phase61"]["variant"]); M7.P39._cur["phys"] = C.phys5; sc = R["scene"]
        fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            snap = torch.load(rf.parent / R["snapshots"], weights_only=False)[d]; u.set_state_dict(M7.to_torch(snap, u.get_state_dict())); u.agent.controller.reset(); m0 = u.measure()
            geom = M7.P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m0["T_GT"], working=(0.0, 0.3))
            uu = {kk: (np.asarray(v, float) if isinstance(v, list) else v) for kk, v in t["full_action_parameters"].items() if kk not in ("route", "stage", "src", "pert")}
            rec, tr, _ = M7.run_prim_full(env, u, geom, u.obj, bx, dict(uu), saved=None, log=True); m1 = u.measure(); R1 = wxyz_to_R(m1["q"]).as_matrix(); Rr = wxyz_to_R(cq).as_matrix()
            twice = None
            if a.twice:                                                                                 # determinism: same snapshot, same parameters, second run in the SAME env after a restore
                u.set_state_dict(M7.to_torch(snap, u.get_state_dict())); u.agent.controller.reset(); M7.run_prim_full(env, u, geom, u.obj, bx, dict(uu), saved=None, log=True); m2 = u.measure(); R2 = wxyz_to_R(m2["q"]).as_matrix()
                twice = dict(err_deg=float(np.degrees(np.arccos(np.clip((np.trace(R1 @ R2.T) - 1) / 2, -1, 1)))), err_cm=100 * float(np.linalg.norm(np.asarray(m1["p"], float)[:2] - np.asarray(m2["p"], float)[:2])))
            er = float(np.degrees(np.arccos(np.clip((np.trace(R1 @ Rr.T) - 1) / 2, -1, 1)))); ep = 100 * float(np.linalg.norm(np.asarray(m1["p"], float)[:2] - np.asarray(cp, float)[:2])); same = PC.face_of(R1) == PC.face_of(Rr)
            out.append(dict(cell=cell, task=task, root=r, d=d, tid=tid, family=t["primitive_family"], err_deg=er, err_cm=ep, same_face=bool(same), ticks_rec=int(n_rec), ticks_replay=int(len(tr["cube_p"])) if "cube_p" in tr else None,
                            face_change=bool(e.get("face_change")), agree=bool(same and er < 3 and ep < 1.5), replay_vs_replay=twice))
            print(json.dumps(out[-1]), flush=True)
        except Exception as ex:
            print("replay error", tid, repr(ex)[:200], flush=True)
        finally:
            env.close()
    S = dict(n=len(out), agree=sum(x["agree"] for x in out), same_face=sum(x["same_face"] for x in out), face_change_n=sum(x["face_change"] for x in out), face_change_agree=sum(x["agree"] for x in out if x["face_change"]),
             median_err_deg=float(np.median([x["err_deg"] for x in out])) if out else None, median_err_cm=float(np.median([x["err_cm"] for x in out])) if out else None, rule="same face, < 3 deg, < 1.5 cm vs the recorded last tick", wall_s=round(time.time() - t0), rows=out)
    p = Path(f"results/phase_6_1/replay/replay_{a.seed}.json"); p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(S, indent=1)); os.replace(tmp, p)
    print("REPLAY61", {k: v for k, v in S.items() if k != "rows"}, flush=True)


if __name__ == "__main__":
    main()
