"""Phase 5.2 route replay (CLAUDE_INSTRUCTIONS_52 §8.3 / decision bar 'at least two routes replayable'): chains from one run's registry are
replayed CONTINUOUSLY from their root snapshot (canonical root or constructed pre-pivot reset) — every transition's recorded full action
parameters executed in sequence by the same executor, no reset or true-state teleport between primitives — and the realised end state is
compared with the recorded destination (same node at 10 mm / 15°, or position < 20 mm, rotation < 15° and the same support face = 'completed';
for route chains the realised stable support face must also differ from the root's, i.e. the face change itself is reproduced). Chain selection
(fixed before any replay outcome is read): chains of 1–4 executed transitions from a root with a snapshot, categorised by the route annotation of
the last transition — table_pivot / fixture_pivot / edge_pivot when the chain ends in a stable face change produced by that route, planar when
no face change — the first `--n` in sha256 order per category. -> <out>/replay.json
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v52/replay52.py --run results/phase_5_2/runs/confirm/Ours52_s0 --n 4 --out results/phase_5_2/analysis/replay/Ours52_s0"""
import argparse, hashlib, json, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
import play52 as P52
P = P52.P51
from play36gr import to_torch
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs, label_modes
from opportunistic_play.envs.robot_controller import DT
from opportunistic_play.phase51 import desc51 as D
from opportunistic_play.phase51.registry51 import Registry

CATS = ("table_pivot", "fixture_pivot", "edge_pivot", "planar"); ROOT_ORIGINS = ("canonical_root", "constructed_reset")


def chains_of(S, T, A):
    by_dst = {t["destination_state_id"]: t for t in T if t["accepted_for_discovery"] and not t["object_lost"] and not t["safety_abort"]}; sd = {s["state_id"]: s for s in S}; out = []
    for sid in by_dst:
        chain = []; cur = sid; ok = False
        for _ in range(6):
            t = by_dst.get(cur)
            if t is None:
                break
            chain.append(t); cur = t["source_state_id"]
            if sd.get(cur, {}).get("origin") in ROOT_ORIGINS and sd[cur].get("full_snapshot_ref"):
                ok = True; break
        if ok and 1 <= len(chain) <= 4:
            out.append((cur, list(reversed(chain))))
    return out


REQUIRE_CONTACT = False                                                                            # --require-contact: pivot categories need tool contact in the final transition (post-hoc audit, RESULTS §D.1)


def category(chain, sd, A):
    last = chain[-1]; an = A.get(last["transition_id"], {}); dst = sd[last["destination_state_id"]]["phi_raw"]
    if last.get("face_change") and an.get("stable_after_release") and dst.get("stable") and an.get("route") in ("table", "fixture", "edge") and (an.get("contact_established") or not REQUIRE_CONTACT):
        return an["route"] + "_pivot"
    if not any(t.get("face_change") for t in chain):
        return "planar"
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--n", type=int, default=4); ap.add_argument("--out", required=True); ap.add_argument("--require-contact", action="store_true"); a = ap.parse_args()
    global REQUIRE_CONTACT; REQUIRE_CONTACT = bool(a.require_contact)
    r = Registry(a.run, Path(a.run).name); r.n["annotation"] = r.count("annotation"); S = r.load("state"); T = r.load("transition"); A = {x["transition_id"]: x for x in r.load("annotation")}; sd = {s["state_id"]: s for s in S}
    ch = chains_of(S, T, A); sel = {c: [] for c in CATS}; seen = set()
    for root, chain in sorted(ch, key=lambda x: hashlib.sha256(("replay52|" + x[1][-1]["transition_id"]).encode()).hexdigest()):
        c = category(chain, sd, A); key = (root, chain[-1]["transition_id"])
        if c and len(sel[c]) < a.n and key not in seen:
            sel[c].append((root, chain)); seen.add(key)
    plan = [(c, root, chain) for c in CATS for root, chain in sel[c]]; out = Path(a.out); out.mkdir(parents=True, exist_ok=True); (out / "plan.json").write_text(json.dumps([dict(category=c, root=root, root_origin=sd[root]["origin"], transitions=[t["transition_id"] for t in chain], routes=[(A.get(t["transition_id"], {}).get("route"), A.get(t["transition_id"], {}).get("stage")) for t in chain]) for c, root, chain in plan], indent=1))
    if not plan:
        (out / "replay.json").write_text(json.dumps(dict(run=a.run, attempted=0, note="no chain of 1-4 transitions from a snapshot root"), indent=1)); print("no chains"); return
    sysd = P.P5.ASSETS["systems"]["B"]; grasp = P.P38.CAT["grasps"][P.P5.ASSETS["chosen_grasp"]]; split = json.loads(P.P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P.P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P.P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(sc["fixtures"])]
    env = P.P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"])); obj = u.obj; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]; geom = None; perm = D.canon_perm(obj.hull)[0]; res = []
    try:
        for c, root, chain in plan:
            rec = dict(category=c, root=root, root_origin=sd[root]["origin"], n=len(chain), transitions=[t["transition_id"] for t in chain], routes=[(A.get(t["transition_id"], {}).get("route"), A.get(t["transition_id"], {}).get("stage")) for t in chain], steps=[], outcome=None, failure=None); st = r.load_snapshot(sd[root]["full_snapshot_ref"]); u.set_state_dict(to_torch(st, u.get_state_dict())); u.agent.controller.reset(); env.step(torch.zeros(1, 7)); m = u.measure()
            if geom is None:
                geom = P.P311.PhysicalToolGeometry(ns.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3))
            d0 = sd[root]["phi_raw"]; rec["root_restore_dp_mm"] = 1000 * float(np.linalg.norm(np.asarray(m["p"]) - np.asarray(d0["p"]) + wxyz_to_R(m["q"]).apply(np.asarray(obj.hull.center_mass, float)))); rec["root_support"] = d0.get("support_red"); ticks = 0
            for t in chain:
                uu = dict(t["full_action_parameters"]); prec, tr, end = P.P311.run_primitive311(env, u, geom, obj, bx, uu, None); ticks += int(prec["charged"]); m = u.measure(); dst = sd[t["destination_state_id"]]["phi_raw"]
                agg = aggregate_pairs(m); modes, _ = label_modes(agg, agg, m["w"], DT); dnow = D.phi(m, agg, modes, obj, bx, float(P.P311.EDGE_Y), perm); dp = 1000 * float(np.linalg.norm(np.asarray(dnow["p"]) - np.asarray(dst["p"])))
                dq = float(np.degrees((R.from_rotvec(dnow["rotvec"]) * R.from_rotvec(dst["rotvec"]).inv()).magnitude())); rec["steps"].append(dict(transition=t["transition_id"], family=t["primitive_family"], route=A.get(t["transition_id"], {}).get("route"), stage=A.get(t["transition_id"], {}).get("stage"), endpoint=prec["endpoint"], reason=prec.get("reason"), ticks=int(prec["charged"]), dp_mm=round(dp, 1), dq_deg=round(dq, 1), support_now=dnow.get("support_red"), support_rec=dst.get("support_red"), support_ok=(dnow["support"] == dst["support"]), stable_now=bool(dnow.get("stable")), same_node=(D.cell_key(dnow, 1, with_velocity=True) == D.cell_key(dst, 1, with_velocity=True))))
                if prec["endpoint"] in ("entry_fail", "lost", "safety"):
                    rec["failure"] = prec["endpoint"]; break
            if rec["failure"] is None:
                last = rec["steps"][-1]; pose_ok = last["same_node"] or (last["dp_mm"] < 20.0 and last["dq_deg"] < 15.0 and last["support_ok"]); face_ok = (last["support_now"] != rec["root_support"] and last["stable_now"]) if c.endswith("_pivot") else True
                rec["outcome"] = "completed" if (pose_ok and face_ok) else "failed"; rec["failure"] = None if rec["outcome"] == "completed" else ("diverged_support" if not last["support_ok"] else ("no_face_change" if not face_ok else "diverged_pose"))
            else:
                rec["outcome"] = "failed"
            rec["ticks"] = ticks; res.append(rec); print(c, root[-6:], rec["outcome"], rec["failure"], [(s["family"], s["endpoint"], s["dp_mm"], s["dq_deg"], s["support_now"]) for s in rec["steps"]], flush=True)
    finally:
        env.close()
    summ = dict(run=a.run, attempted=len(res), completed=sum(r_["outcome"] == "completed" for r_ in res), failed_by_mode={}, by_category={})
    for r_ in res:
        if r_["outcome"] != "completed":
            summ["failed_by_mode"][r_["failure"]] = summ["failed_by_mode"].get(r_["failure"], 0) + 1
        summ["by_category"].setdefault(r_["category"], dict(attempted=0, completed=0)); summ["by_category"][r_["category"]]["attempted"] += 1; summ["by_category"][r_["category"]]["completed"] += int(r_["outcome"] == "completed")
    summ["routes_replayable"] = sum(1 for k, v in summ["by_category"].items() if k.endswith("_pivot") and v["completed"] > 0); (out / "replay.json").write_text(json.dumps(dict(summary=summ, chains=res), indent=1)); print(json.dumps(summ))


if __name__ == "__main__":
    main()
