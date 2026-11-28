"""Phase 5.1 route replay (5.1.6): deterministic chains from one run's registry are replayed CONTINUOUSLY from their canonical-root snapshot —
every transition's recorded full action parameters executed in sequence by the same executor, with no reset or true-state teleport between
primitives — and the realised end state is compared with the recorded destination of the chain (same node at the 10 mm / 15° tolerance, or
position < 20 mm and rotation < 15° with the same support cell = 'completed'; otherwise failed with the failure mode: entry_fail, lost,
safety, diverged_pose, diverged_support). Chain selection (fixed before any replay outcome is read): among chains from a canonical root with
2–4 executed transitions, the first `--n` in sha256 order per category (planar: all transitions without face change and without fixture
contact; step_contact: fixture contact at some destination; face_change: a face change inside the chain; edge: overhang > 0 at some
destination), categories filled where available. -> <out>/replay.json
  P39_CTX=p51 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v51/replay51.py --run results/phase_5_1/runs/confirm/Ours51_s0 --n 3 --out results/phase_5_1/analysis/replay/Ours51_s0"""
import argparse, hashlib, json, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
import play51 as P
from play36gr import to_torch
from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs, label_modes
from opportunistic_play.envs.robot_controller import DT
from opportunistic_play.phase51 import desc51 as D
from opportunistic_play.phase51.registry51 import Registry

CATS = ("planar", "step_contact", "face_change", "edge")


def chains_of(S, T):
    by_dst = {t["destination_state_id"]: t for t in T if t["accepted_for_discovery"] and not t["object_lost"] and not t["safety_abort"]}; roots = {s["state_id"] for s in S if s["origin"] == "canonical_root"}; out = []
    for sid in by_dst:
        chain = []; cur = sid; ok = True
        while cur not in roots:
            t = by_dst.get(cur)
            if t is None:
                ok = False; break
            chain.append(t); cur = t["source_state_id"]
            if len(chain) > 6:
                ok = False; break
        if ok and 2 <= len(chain) <= 4:
            out.append((cur, list(reversed(chain))))
    return out


def category(chain, desc):
    ds = [desc[t["destination_state_id"]] for t in chain]
    if any(t.get("face_change") for t in chain):
        return "face_change"
    if any((d.get("overhang") or 0.0) > 0.0 for d in ds):
        return "edge"
    if any(d["fixture"] for d in ds):
        return "step_contact"
    return "planar"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--n", type=int, default=3); ap.add_argument("--out", required=True); a = ap.parse_args()
    r = Registry(a.run, Path(a.run).name); S = r.load("state"); T = r.load("transition"); desc = {s["phi_raw"] and s["state_id"]: s["phi_raw"] for s in S}; sdict = {s["state_id"]: s for s in S}
    ch = chains_of(S, T); sel = {c: [] for c in CATS}
    for root, chain in sorted(ch, key=lambda x: hashlib.sha256(("replay51|" + x[1][-1]["transition_id"]).encode()).hexdigest()):
        c = category(chain, desc)
        if len(sel[c]) < a.n:
            sel[c].append((root, chain))
    plan = [(c, root, chain) for c in CATS for root, chain in sel[c]]; out = Path(a.out); out.mkdir(parents=True, exist_ok=True); (out / "plan.json").write_text(json.dumps([dict(category=c, root=root, transitions=[t["transition_id"] for t in chain]) for c, root, chain in plan], indent=1))
    if not plan:
        (out / "replay.json").write_text(json.dumps(dict(run=a.run, attempted=0, note="no chain of 2-4 transitions from a canonical root"), indent=1)); print("no chains"); return
    sysd = P.P5.ASSETS["systems"]["B"]; grasp = P.P38.CAT["grasps"][P.P5.ASSETS["chosen_grasp"]]; split = json.loads(P.P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P.P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P.P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(sc["fixtures"])]
    env = P.P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"])); obj = u.obj; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]; geom = None; perm = D.canon_perm(obj.hull)[0]; res = []
    try:
        for c, root, chain in plan:
            rec = dict(category=c, root=root, n=len(chain), transitions=[t["transition_id"] for t in chain], steps=[], outcome=None, failure=None); st = r.load_snapshot(sdict[root]["full_snapshot_ref"]); u.set_state_dict(to_torch(st, u.get_state_dict())); u.agent.controller.reset(); env.step(torch.zeros(1, 7)); m = u.measure()
            if geom is None:
                geom = P.P311.PhysicalToolGeometry(ns.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3))
            d0 = sdict[root]["phi_raw"]; rec["root_restore_dp_mm"] = 1000 * float(np.linalg.norm(np.asarray(m["p"]) - np.asarray(sdict[root]["phi_raw"]["p"]) + wxyz_to_R(m["q"]).apply(np.asarray(obj.hull.center_mass, float)))); ticks = 0
            for t in chain:
                uu = dict(t["full_action_parameters"]); prec, tr, end = P.P311.run_primitive311(env, u, geom, obj, bx, uu, None); ticks += int(prec["charged"]); m = u.measure(); dst = sdict[t["destination_state_id"]]["phi_raw"]
                agg = aggregate_pairs(m); modes, _ = label_modes(agg, agg, m["w"], DT); dnow = D.phi(m, agg, modes, obj, bx, float(P.P311.EDGE_Y), perm); dp = 1000 * float(np.linalg.norm(np.asarray(dnow["p"]) - np.asarray(dst["p"]))); from scipy.spatial.transform import Rotation as R
                dq = float(np.degrees((R.from_rotvec(dnow["rotvec"]) * R.from_rotvec(dst["rotvec"]).inv()).magnitude())); rec["steps"].append(dict(transition=t["transition_id"], family=t["primitive_family"], endpoint=prec["endpoint"], reason=prec.get("reason"), ticks=int(prec["charged"]), dp_mm=round(dp, 1), dq_deg=round(dq, 1), support_ok=(dnow["support"] == dst["support"]), same_node=(D.cell_key(dnow, 1, with_velocity=True) == D.cell_key(dst, 1, with_velocity=True))))
                if prec["endpoint"] == "entry_fail":
                    rec["failure"] = "entry_fail"; break
                if prec["endpoint"] == "lost":
                    rec["failure"] = "lost"; break
                if prec["endpoint"] == "safety":
                    rec["failure"] = "safety"; break
            if rec["failure"] is None:
                last = rec["steps"][-1]; rec["outcome"] = "completed" if (last["same_node"] or (last["dp_mm"] < 20.0 and last["dq_deg"] < 15.0 and last["support_ok"])) else "failed"; rec["failure"] = None if rec["outcome"] == "completed" else ("diverged_support" if not last["support_ok"] else "diverged_pose")
            else:
                rec["outcome"] = "failed"
            rec["ticks"] = ticks; res.append(rec); print(c, root, rec["outcome"], rec["failure"], [(s["family"], s["endpoint"], s["dp_mm"], s["dq_deg"]) for s in rec["steps"]], flush=True)
    finally:
        env.close()
    summ = dict(run=a.run, attempted=len(res), completed=sum(r_["outcome"] == "completed" for r_ in res), failed_by_mode={}, by_category={})
    for r_ in res:
        if r_["outcome"] != "completed":
            summ["failed_by_mode"][r_["failure"]] = summ["failed_by_mode"].get(r_["failure"], 0) + 1
        summ["by_category"].setdefault(r_["category"], dict(attempted=0, completed=0)); summ["by_category"][r_["category"]]["attempted"] += 1; summ["by_category"][r_["category"]]["completed"] += int(r_["outcome"] == "completed")
    (out / "replay.json").write_text(json.dumps(dict(summary=summ, chains=res), indent=1)); print(json.dumps(summ))


if __name__ == "__main__":
    main()
