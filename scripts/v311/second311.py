"""Phase 3.11 step 1 of the user's repair plan (2026-11-17 23:16): the SECOND flip, tested from REAL post-first-flip states, with every
candidate executed reproducibly. PRIVILEGED simulator test, never a controller.

Base cases: verified single-tip routes of the coverage confirmation (results/phase_3_11/coverage/<set>/<pool>_s2/<cell>.json, covered = True):
a route that takes the object from its start face A to face B in a freshly built scene. For each base case:
  1. Real intermediate state: build a fresh scene, replay the route closed loop (no snapshot restore), lift the tool 8 cm and dwell 3 s, and
     measure the settled state s1 (face B expected at the route end: else 'first flip not reproduced'; a face change or motion after the lift and
     dwell: 'first flip unstable' -- the coverage criterion judged rest at one instant, with the tool possibly still propping the object). A no-action control (10 s idle after the dwell) shows
     whether a goal face is reached without any second primitive (null_reaches_C). Every candidate starts from that released state and is judged after the same lift and dwell. Every later evaluation rebuilds the scene and replays the route again;
     the s1 pose of every replay is logged so that determinism is checked, not assumed.
  2. Second-flip goals: faces C != A, B of the object's resting-face set whose outward normal is near-horizontal at s1 (|n_z| < 0.5), i.e.
     faces one tip away (at most --goals per case, in face-index order).
  3. Two candidate generators from s1, each with the same execution budget per goal (--n):
       base      the repertoire as frozen for the confirmation (pool 'new2': anchor pool + direction-diverse pivots, yaw pushes, yaw arcs,
                 transport to the edge, edge flip v5.1), group round-robin subsample as coverage311b;
       targeted  tpivot proposals for THAT goal: fall direction d = horizontal part of C's outward normal at s1 (pivot = the support edge
                 shared with C, prims38.pivot_geometry), contact points stratified over 3 height bands (45-60 / 60-75 / 75-90 % of the
                 object height) x 3 lateral thirds along the pivot axis (the largest-lever push point of each bin), tool roll psi in
                 {0, 90, 180, 270} deg (selects the tool's working face / end at preparation), approach either along -n + 0.3 v (as
                 prims38) or 0.3 rad steeper from above; target rotation 95 deg, preload 10 mm, speed 0.6. Geometry only, no names.
     Each candidate: fresh scene -> route replay -> candidate, judged on the measured settled state (face C, flat, at rest, not lost).
  4. Repeatability: the first successful complete path (route + candidate) of each generator and goal is re-executed 3 times from
     starts perturbed by N(0, 2 mm) in x / y and N(0, 1.5 deg) in yaw (fixed seeds); counted separately for the first and the second flip.
Output results/phase_3_11/second/<set>_<pool>_<cell>.json (atomic; existing files are skipped).
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/second311.py --set SMOKE311B --pool new2_s2 --cells s311_0_00_0 [--n 16 --goals 2]"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311b as CB                       # patches prims311: pool_v2, exec311.make_prim, run_prim_full (800-tick cap)
import coverage311 as C
from opportunistic_play.phase311 import prims311 as P, scene311 as S

MANS = {"SMOKE311B": "docs/cross_effector_wm_3_11/SMOKE311B_manifest.json", "SMOKE311": "docs/cross_effector_wm_3_11/SMOKE311_manifest.json"}


def build(sc):
    env, u, info = S.make(sc); m, g, obj, bx = S.bodies(sc, u); return env, u, g, obj, bx


def replay(env, u, g, obj, bx, route):
    segs = []
    for uu in route:
        r, _, st = P.run_prim(env, u, g, obj, bx, uu, saved=None, log=False); segs.append(dict(family=uu["family"], endpoint=r["endpoint"], reason=r["reason"], ticks=int(r["charged"])))
        if r["endpoint"] == "entry_fail" or st is None:
            return False, segs
    return True, segs


def idle(env, u, n):
    """n control ticks with the arm holding its pose and the jaw command unchanged (dwell before judging)."""
    import torch
    for _ in range(n):
        m = u.measure(); env.step(torch.as_tensor(np.array([0, 0, 0, 0, 0, 0, float(m.get("jaw_cmd", 1.0))], np.float32))[None])


def retract(env, u, n=25, dz=0.08):
    """Lift the tool dz straight up (closed-loop delta commands toward the lifted TCP pose, n ticks), so that a state is judged without the
    tool touching or propping the object."""
    import torch
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.envs.robot_controller import delta_action
    m = u.measure(); goal = np.asarray(m["tcp_p"], float) + np.array([0.0, 0.0, dz]); Rg = wxyz_to_R(m["tcp_q"])
    for _ in range(n):
        m = u.measure(); a = delta_action(np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"]), goal, Rg, float(m.get("jaw_cmd", 1.0)), 1.0); env.step(torch.as_tensor(a)[None])


def release(env, u):
    """Retract, then dwell: the state every judgement and every second-flip candidate starts from."""
    retract(env, u); idle(env, u, DWELL)


DWELL = 30          # ticks (3 s) of idle dwell after the route and after each candidate before a state is judged
NULL = 100          # ticks (10 s) of idle for the no-action control


def face_state(obj, m):
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.envs.robot_controller import CUBE_LOST
    Rc = wxyz_to_R(m["q"]); f, yb, tilt = obj.pose_bin(Rc); p = np.asarray(m["p"], float)
    lost = bool(abs(p[0]) > CUBE_LOST["xy"] or abs(p[1]) > CUBE_LOST["xy"] or p[2] < CUBE_LOST["z_lo"]); rest = bool(np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15)
    return dict(face=int(f), tilt=int(tilt), lost=lost, rest=rest, p=[round(float(x), 4) for x in p], q=[round(float(x), 5) for x in m["q"]])


def targeted(m, obj, face_c, n, rng):
    """tpivot proposals toward face C (see module doc)."""
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.phase38.prims38 import PRIMS38_SHA, pivot_geometry
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); Rb = Rc.inv(); nC = Rc.apply(np.asarray(obj.faces[face_c]["n"], float)); d = np.array([nC[0], nC[1], 0.0])
    if np.linalg.norm(d) < 1e-6:
        return [], "C not horizontal"
    d /= np.linalg.norm(d); q_w, u_w, th_c = pivot_geometry(obj, Rc, p, d, None)
    Pw = Rc.apply(obj.surface_p) + p; Nw = Rc.apply(obj.surface_n); z0 = float(Pw[:, 2].min()); H = max(float(Pw[:, 2].max()) - z0, 1e-3)
    V = np.cross(u_w, Pw - q_w); sp = np.linalg.norm(V, axis=1); Vh = V / np.maximum(sp[:, None], 1e-9); nv = (Nw * Vh).sum(1)
    push = (nv < -0.2) & (Nw[:, 2] > -0.5) & (sp > 0.25 * float(np.median(sp))); hf = (Pw[:, 2] - z0) / H
    com = p + Rc.apply(np.asarray(obj.hull.center_mass, float)); lat = (Pw - com) @ u_w; lw = max(float(np.ptp(lat[push])) if push.any() else 0.0, 1e-3); lo = float(lat[push].min()) if push.any() else 0.0
    pts = []
    for h0, h1 in ((0.45, 0.6), (0.6, 0.75), (0.75, 0.9)):
        for k in range(3):
            sel = np.where(push & (hf >= h0) & (hf < h1) & (lat >= lo + k * lw / 3 - 1e-9) & (lat <= lo + (k + 1) * lw / 3 + 1e-9))[0]
            if len(sel):
                pts.append(int(sel[np.argmax(sp[sel])]))
    if not pts:
        return [], "no push point"
    out = []; psis = (0.0, np.pi / 2, np.pi, -np.pi / 2); j = 0
    while len(out) < n and j < 4 * len(pts) * 2:
        i = pts[j % len(pts)]; psi = psis[(j // len(pts)) % 4]; steep = (j // (len(pts) * 4)) % 2 == 1; j += 1
        a_w = -Nw[i] + 0.3 * Vh[i]; a_w = a_w / np.linalg.norm(a_w)
        if steep:
            a_w = R.from_rotvec(0.3 * np.cross(a_w, [0, 0, 1.0]) / max(np.linalg.norm(np.cross(a_w, [0, 0, 1.0])), 1e-9)).apply(a_w)
        if a_w[2] > 0.2 or a_w[2] < -0.7:
            continue
        out.append(dict(family="tpivot", tag="second", s=obj.surface_p[i].copy(), a=Rb.apply(a_w), d=Rb.apply(d), psi=float(psi), delta=0.010, ms=0.6, Phi=float(np.radians(95.0)), L=0.0, th_crit=th_c, version=PRIMS38_SHA,
                        meta2=dict(h=round(float(hf[i]), 2), lat=round(float((lat[i] - lo) / lw), 2), steep=steep)))
    return out, "ok"


def perturbed(sc, k):
    rng = np.random.default_rng(1000 + k); s2 = json.loads(json.dumps(sc)); s2["origin_xy"] = [float(sc["origin_xy"][0] + rng.normal(0, 0.002)), float(sc["origin_xy"][1] + rng.normal(0, 0.002))]
    q = R.from_rotvec([0, 0, np.radians(rng.normal(0, 1.5))]) * R.from_quat(sc["q_start_xyzw"]); s2["q_start_xyzw"] = list(q.as_quat()); return s2


def run_case(rec_src, man, n, n_goals, out_f):
    t0 = time.time(); c = rec_src["cell"]; cid = rec_src["id"]; cells = {x["id"]: x for p_ in man["pairs"] for x in p_["cells"]}; cell = cells[cid]; sc = C.cell_scene(cell, man)
    # the route of the claim whose fresh-scene verification passed, rebuilt from the search rows (executed parameters, parent links)
    nid_ok = next(v["nid"] for v in rec_src["verify"] if v.get("ok")); rows = {w["nid"]: w for w in rec_src["rows"] if "nid" in w}; route = []; k = nid_ok
    while k in rows:
        route.insert(0, dict(rows[k]["u"], family=rows[k]["family"], tag=rows[k].get("tag"))); k = rows[k]["parent"]
    out = dict(id=cid, src_pool=rec_src["pool"], kind=c.get("kind"), region=c.get("region"), asset=cell["asset"], tool=cell["tool"], grasp=cell["grasp_id"], route=[dict(family=u_["family"], tag=u_.get("tag")) for u_ in route], started=time.strftime("%Y-%m-%d %H:%M:%S"), n=n)
    env, u, g, obj, bx = build(sc); okr, segs = replay(env, u, g, obj, bx, route); s1_now = face_state(obj, u.measure()); release(env, u); m1 = u.measure(); s1 = face_state(obj, m1); f_A = int(rec_src["start"]["face"])
    out.update(first=dict(ok=okr, segs=segs, s1_at_route_end=s1_now, s1=s1, face_A=f_A, face_B_expected=int(rec_src["start"]["goal_face"])))
    if not okr or s1_now["lost"] or s1_now["face"] != out["first"]["face_B_expected"] or s1_now["tilt"] != 0:
        out.update(status="first_flip_not_reproduced", wall_s=round(time.time() - t0, 1)); env.close(); C.atomic_json(out, out_f); return out
    if s1["lost"] or s1["face"] != s1_now["face"] or s1["tilt"] != 0 or not s1["rest"]:
        out.update(status="first_flip_unstable", wall_s=round(time.time() - t0, 1)); env.close(); C.atomic_json(out, out_f); return out
    Rc1 = R.from_quat(np.roll(np.asarray(m1["q"], float), -1)); f_B = s1["face"]
    goals = [k for k in range(len(obj.faces)) if k not in (f_A, f_B) and abs(float(Rc1.apply(np.asarray(obj.faces[k]["n"], float))[2])) < 0.5][:n_goals]
    rng = np.random.default_rng(int.from_bytes(cid.encode(), "little") % (2 ** 31))
    from opportunistic_play.contacts.extract import aggregate_pairs
    from opportunistic_play.phase310.plan310 import Planner310
    from opportunistic_play.bench210.eval210 import GoalSpec
    goal0 = GoalSpec(p=None, R=Rc1, tol_deg=30.0, tol_m=0.03)
    pl = Planner310(env, u, g, obj, bx, goal0, None, None, None, "ours38", dict(n_first=2, variants=0), rng); u.agent.controller.reset(); mm = u.measure(); agg = aggregate_pairs(mm)
    base_all, st = P.pool(pl, mm, agg, rng, kind="new2"); CB.NMAX = n; base = [uu for uu, _ in CB._subsample(base_all, rng)]; env.close()
    out["goals"] = []; s1_poses = [s1["p"]]
    env, u, g0, obj0, bx0 = build(sc); replay(env, u, g0, obj0, bx0, route); release(env, u); idle(env, u, NULL); s_null = face_state(obj0, u.measure()); env.close(); out["null_control"] = s_null
    for fc in goals:
        G = dict(face_C=int(fc), gens={}, null_reaches_C=bool(s_null["face"] == fc and s_null["tilt"] == 0 and not s_null["lost"]))
        tg, why = targeted(m1, obj, fc, n, rng)
        for gname, cands in (("base", base), ("targeted", tg)):
            res = []
            for uu in cands:
                env, u, g2, obj2, bx2 = build(sc); okr, _ = replay(env, u, g2, obj2, bx2, route); release(env, u); mr = u.measure(); s1r = face_state(obj2, mr); s1_poses.append(s1r["p"])
                r, _, stt = P.run_prim(env, u, g2, obj2, bx2, uu, saved=None, log=False); release(env, u); m2 = u.measure(); s2 = face_state(obj2, m2); env.close()
                res.append(dict(family=uu["family"], tag=uu.get("tag"), meta2=uu.get("meta2"), endpoint=r["endpoint"], reason=r["reason"], ticks=int(r["charged"]), theta_max=round(float(r.get("theta_max_deg") or 0.0), 1), face=s2["face"], tilt=s2["tilt"], lost=s2["lost"], rest=s2["rest"],
                                success=bool(s2["face"] == fc and s2["tilt"] == 0 and s2["rest"] and not s2["lost"]), u={k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in uu.items() if k != "meta2"}))
            reps = []
            for x in [x for x in res if x["success"]][:1]:
                for k in range(3):
                    sp_ = perturbed(sc, k); env, u, g3, obj3, bx3 = build(sp_); okr, _ = replay(env, u, g3, obj3, bx3, route); release(env, u); s1p = face_state(obj3, u.measure()); first_ok = bool(okr and s1p["face"] == f_B and s1p["tilt"] == 0 and not s1p["lost"])
                    sec_ok = False
                    if first_ok:
                        r, _, _ = P.run_prim(env, u, g3, obj3, bx3, x["u"], saved=None, log=False); release(env, u); s2p = face_state(obj3, u.measure()); sec_ok = bool(s2p["face"] == fc and s2p["tilt"] == 0 and s2p["rest"] and not s2p["lost"])
                    env.close(); reps.append(dict(cand=res.index(x), k=k, first_ok=first_ok, second_ok=sec_ok))
            G["gens"][gname] = dict(n=len(cands), why=(why if gname == "targeted" else "ok"), successes=sum(x["success"] for x in res), rows=res, repeat=reps)
        out["goals"].append(G); C.atomic_json(dict(out, status="partial", wall_s=round(time.time() - t0, 1)), out_f)
    P_ = np.asarray(s1_poses); out.update(status="done", s1_replay_max_dev_mm=round(float(1000 * np.max(np.linalg.norm(P_ - P_[0], axis=1))), 3), n_replays=len(s1_poses), wall_s=round(time.time() - t0, 1), finished=time.strftime("%Y-%m-%d %H:%M:%S"))
    C.atomic_json(out, out_f); return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="SMOKE311B"); ap.add_argument("--pool", default="new2_s2"); ap.add_argument("--cells", nargs="+", required=True); ap.add_argument("--n", type=int, default=16); ap.add_argument("--goals", type=int, default=2); a = ap.parse_args()
    S.install(); man = json.loads(Path(MANS[a.set]).read_text())
    for cid in a.cells:
        f = Path("results/phase_3_11/second") / f"{a.set}_{a.pool}_{cid}.json"
        if f.exists() and json.loads(f.read_text()).get("status") in ("done", "first_flip_not_reproduced", "first_flip_unstable"):
            continue
        src = json.loads((Path("results/phase_3_11/coverage") / a.set / a.pool / f"{cid}.json").read_text()); assert src.get("covered") and any(v.get("ok") for v in src.get("verify") or []), f"{cid}: no verified route"
        r = run_case(src, man, a.n, a.goals, f)
        print(f"[second311] {cid} {r['status']} goals={[ (G['face_C'], {k: (v['successes'], v['n'], sum(x['second_ok'] for x in v['repeat'])) for k, v in G['gens'].items()}) for G in r.get('goals', [])]} {r['wall_s']}s", flush=True)


if __name__ == "__main__":
    main()
