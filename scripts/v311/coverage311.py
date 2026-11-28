"""Phase 3.11 coverage oracles O2 / O3 (GATES_311 G1; CLAUDE_INSTRUCTIONS_311 §7). PRIVILEGED simulator search, never a deployable controller.

For one smoke cell and one pool kind ('old' = the anchor's route proposals; 'new' = old + v311 families), in an isolated scene (scene311):
  root = the settled start (invalid_start when the start collides, does not settle, or does not rest on the intended face);
  beam search: at each node the pool is generated from the MEASURED state (prims311.pool), every candidate is executed closed-loop from the
  node's saved state (snapshot branching), and the children are scored (lost -> dropped; then goal-face match, rotation error); the best B per
  depth with distinct resting faces first are expanded, depth <= D. Every execution's charged ticks count toward the search cost. A child
  'claims' the cell when it rests on the goal face, flat, at rest, not lost, with rotation error <= tol and route duration <= the cell's cap.
  O2 (single primitive) = depth-1 claims; O3 (sequence) = any depth.
  Verification: each claimed route (up to V, in order of discovery) is re-executed as a primitive-parameter sequence closed-loop from a freshly
  built scene WITHOUT any snapshot restore; the cell is covered only if a verification again meets the criterion. Search-claimed and verified
  results are both stored.
Output: results/phase_3_11/coverage/<pool>/<cell>.json (atomic; existing files are skipped -> resume = rerun).
  PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v311/coverage311.py --pool new --cells s311_0_00_1 ... [--manifest ...]"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.phase311 import scene311 as S

CAP_TICKS = dict(yaw_only=450, single_tip=900, multi_tip=1500)                       # §10 suggested caps (45 / 90 / 150 s at 0.1 s per tick)


def atomic_json(obj, p):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_name(p.name + ".tmp"); tmp.write_text(json.dumps(obj, default=lambda x: x.item() if hasattr(x, "item") else (x.tolist() if hasattr(x, "tolist") else str(x)))); os.replace(tmp, p)


def cell_scene(c, man):
    G = S.catalog()["grasps"][c["grasp_id"]]
    return dict(id=c["id"], tool=c["tool"], grasp=dict(id=c["grasp_id"], T_GT=G["T_GT"], width=G["width"], family=G["family"]), asset=c["asset"], phys=c.get("phys"), origin_xy=c["origin_xy"], q_start_xyzw=c["q_start_xyzw"], boxes=c.get("boxes"), entry_k=c["entry_k"], seed=0)


class Judge:
    def __init__(self, obj, goal, q_goal):
        self.obj, self.goal = obj, goal; self.com_b = np.asarray(obj.hull.center_mass, float); self.f_goal = obj.pose_bin(R.from_quat(q_goal))[0]

    def __call__(self, q_wxyz, p, v=None, w=None):
        from opportunistic_play.common import wxyz_to_R
        from opportunistic_play.envs.robot_controller import CUBE_LOST
        Rc = wxyz_to_R(q_wxyz); p = np.asarray(p, float); f, yb, tilt = self.obj.pose_bin(Rc); com = p + Rc.apply(self.com_b); eR, ep = self.goal.errors(com, Rc)
        lost = bool(abs(p[0]) > CUBE_LOST["xy"] or abs(p[1]) > CUBE_LOST["xy"] or p[2] < CUBE_LOST["z_lo"])
        rest = True if v is None else bool(np.linalg.norm(v) < 0.02 and np.linalg.norm(w) < 0.15)
        face_ok = bool(f == self.f_goal and tilt == 0)
        return dict(face=int(f), tilt=int(tilt), eR=round(float(eR), 2), lost=lost, rest=rest, face_ok=face_ok, ok=bool(face_ok and rest and not lost and eR <= self.goal.tol_deg))


def search(c, man, pool_kind, B, D, V, max_exec, out_f):
    S.install()
    from opportunistic_play.bench210.eval210 import GoalSpec
    from opportunistic_play.contacts.extract import aggregate_pairs
    from opportunistic_play.phase310.plan310 import Planner310
    from opportunistic_play.phase311 import prims311 as P
    t_wall = time.time(); sc = cell_scene(c, man); env, u, info = S.make(sc); rows = []; nodes = []; claims = []; charged = 0; n_exec = 0
    rec = dict(id=c["id"], pool=pool_kind, cell={k: v for k, v in c.items() if k not in ("q_start_xyzw", "q_goal_xyzw")}, B=B, D=D, V=V, max_exec=max_exec, cap_ticks=CAP_TICKS[c["kind"]], prims311=P.PRIMS311_SHA, scene=info, started=time.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        m, g, obj, bx = S.bodies(sc, u); goal = GoalSpec(p=None, R=R.from_quat(c["q_goal_xyzw"]), tol_deg=float(c["tol_deg"]), tol_m=float(c["tol_m"])); J = Judge(obj, goal, c["q_goal_xyzw"])
        f_start_int = obj.pose_bin(R.from_quat(c["q_start_xyzw"]))[0]; j0 = J(m["q"], m["p"], m["v"], m["w"])
        rec["start"] = dict(j0, intended_face=int(f_start_int), goal_face=int(J.f_goal))
        if info["init_touch"] or not info.get("settled") or j0["face"] != f_start_int or j0["tilt"] != 0:
            rec.update(status="invalid_start", why=("init_collision:" + ",".join(info["init_touch"])) if info["init_touch"] else ("not_settled" if not info.get("settled") else "start_face_mismatch"), wall_s=round(time.time() - t_wall, 1)); atomic_json(rec, out_f); return rec
        if j0["ok"]:
            rec.update(status="trivial", why="start already meets the goal criterion (GATES_311 A1)", wall_s=round(time.time() - t_wall, 1)); atomic_json(rec, out_f); return rec
        rng = np.random.default_rng(int(abs(hash(c["id"] + pool_kind)) % (2 ** 31)) if False else int.from_bytes((c["id"] + pool_kind).encode(), "little") % (2 ** 31))
        pl = Planner310(env, u, g, obj, bx, goal, None, None, None, "ours38", dict(n_first=2, variants=0), rng)
        root = dict(nid=0, parent=None, depth=0, route=[], dur=0, saved=u.get_state_dict(), j=j0); frontier = [root]; nid = 1; cap = CAP_TICKS[c["kind"]]
        for d in range(1, D + 1):
            children = []
            for nd in frontier:
                u.set_state_dict(nd["saved"]); u.agent.controller.reset(); mm = u.measure(); agg = aggregate_pairs(mm)
                cands, st = P.pool(pl, mm, agg, rng, kind=pool_kind); nodes.append(dict(nid=nd["nid"], depth=nd["depth"], n_cands=len(cands), stats=st, j=nd["j"]))
                for uu, _pr in cands:
                    if n_exec >= max_exec:
                        break
                    r, _, stt = P.run_prim(env, u, g, obj, bx, uu, nd["saved"], log=False); n_exec += 1; charged += int(r["charged"])
                    if r["endpoint"] == "entry_fail":
                        rows.append(dict(parent=nd["nid"], depth=d, family=uu["family"], tag=uu.get("tag"), endpoint="entry_fail", reason=r["reason"])); continue
                    gq = r["graph"]; jj = J(gq["q2"], gq["p2"], (r.get("end") or {}).get("v", [0, 0, 0]), (r.get("end") or {}).get("w", [0, 0, 0])); dur = nd["dur"] + int(r["charged"])
                    row = dict(parent=nd["nid"], nid=nid, depth=d, family=uu["family"], tag=uu.get("tag"), endpoint=r["endpoint"], reason=r["reason"], charged=int(r["charged"]), dur=dur, j=jj, tilt_settled=round(float(r["effect"]["tilt_settled"]), 1), F_max=round(float(r.get("F_max", 0.0)), 1), u=r["u"]); rows.append(row)
                    ch = dict(nid=nid, parent=nd["nid"], depth=d, route=nd["route"] + [r["u"] | dict(family=uu["family"], tag=uu.get("tag"))], dur=dur, saved=stt, j=jj); nid += 1
                    if jj["ok"] and dur <= cap:
                        claims.append(dict(nid=ch["nid"], depth=d, dur=dur, route=ch["route"], j=jj))
                    if stt is not None and not jj["lost"] and dur < cap:
                        children.append(ch)
                if claims and len(claims) >= V:
                    break
            if claims or n_exec >= max_exec or not children:
                break
            children.sort(key=lambda x: (not x["j"]["face_ok"], x["j"]["eR"])); fr = []; seen = set()
            for ch in children:
                if ch["j"]["face"] not in seen:
                    fr.append(ch); seen.add(ch["j"]["face"])
                if len(fr) >= B:
                    break
            for ch in children:
                if len(fr) >= B:
                    break
                if ch not in fr:
                    fr.append(ch)
            frontier = fr
        env.close(); env = None; ver = []
        for cl in claims[:V]:
            e2, u2, inf2 = S.make(sc); ok_all = True; segs = []
            try:
                m2, g2, obj2, bx2 = S.bodies(sc, u2)
                for uu in cl["route"]:
                    r2, _, st2 = P.run_prim(e2, u2, g2, obj2, bx2, uu, saved=None, log=False); segs.append(dict(family=uu["family"], tag=uu.get("tag"), endpoint=r2["endpoint"], reason=r2["reason"], charged=int(r2["charged"])))
                    if r2["endpoint"] == "entry_fail" or st2 is None:
                        ok_all = False; break
                mf = u2.measure(); jv = J(mf["q"], mf["p"], mf["v"], mf["w"]); ver.append(dict(nid=cl["nid"], ok=bool(ok_all and jv["ok"]), j=jv, segs=segs, dur=int(sum(s["charged"] for s in segs))))
            finally:
                e2.close()
            if ver[-1]["ok"]:
                break
        best = min([r_ for r_ in rows if "j" in r_], key=lambda r_: (not r_["j"]["face_ok"], r_["j"]["eR"]), default=None)
        rec.update(status="done", n_exec=n_exec, charged_search=charged, n_nodes=len(nodes), nodes=nodes, rows=rows, claims=[dict(nid=x["nid"], depth=x["depth"], dur=x["dur"], families=[s["family"] + ":" + str(s.get("tag")) for s in x["route"]], j=x["j"]) for x in claims], verify=ver,
                   claimed=bool(claims), claimed_d1=any(x["depth"] == 1 for x in claims), covered=any(v_["ok"] for v_ in ver), covered_route=(next((dict(families=[s["family"] + ":" + str(s.get("tag")) for s in cl["route"]], dur=cl["dur"]) for cl, v_ in zip(claims, ver) if v_["ok"]), None)),
                   face_reached=any(r_.get("j", {}).get("face_ok") and not r_["j"]["lost"] for r_ in rows), any_lost=any(r_.get("j", {}).get("lost") for r_ in rows), best=(dict(j=best["j"], family=best["family"], tag=best["tag"], depth=best["depth"]) if best else None), wall_s=round(time.time() - t_wall, 1), finished=time.strftime("%Y-%m-%d %H:%M:%S"))
        atomic_json(rec, out_f); return rec
    finally:
        if env is not None:
            env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pool", required=True, choices=("old", "new")); ap.add_argument("--cells", nargs="*", default=[]); ap.add_argument("--cells-file", default=None); ap.add_argument("--manifest", default="docs/cross_effector_wm_3_11/SMOKE311_manifest.json")
    ap.add_argument("--B", type=int, default=2); ap.add_argument("--D", type=int, default=3); ap.add_argument("--V", type=int, default=3); ap.add_argument("--max-exec", type=int, default=160); ap.add_argument("--out", default="results/phase_3_11/coverage"); a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text()); C = {c["id"]: c for p in man["pairs"] for c in p["cells"]}; ids = list(a.cells) + ([l.strip() for l in open(a.cells_file) if l.strip()] if a.cells_file else [])
    tag = Path(a.manifest).stem.replace("_manifest", "")
    for i in ids:
        f = Path(a.out) / tag / a.pool / f"{i}.json"
        if f.exists():
            continue
        r = search(C[i], man, a.pool, a.B, a.D, a.V, a.max_exec, f)
        print(f"[cov311 {a.pool}] {i} {C[i]['kind']} {C[i]['region']} status={r['status']} claimed={r.get('claimed')} covered={r.get('covered')} exec={r.get('n_exec')} search_ticks={r.get('charged_search')} route={r.get('covered_route')} {r.get('wall_s')}s", flush=True)


if __name__ == "__main__":
    main()
