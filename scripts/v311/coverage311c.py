"""Phase 3.11 coverage search v3: REPRODUCIBLE BY CONSTRUCTION (user plan 2026-11-17 23:16, step 1 -> 'oracle coverage'). PRIVILEGED search,
never a controller. Coverage search v2 branched from restored simulator snapshots; its multi-tip claims did not reproduce in fresh scenes
(0 of 13). Here every node is evaluated by building a fresh scene and replaying the node's route closed loop; nothing is restored.
Per cell (SMOKE manifests):
  start: fresh scene, settled start on the intended face (else invalid_start).
  depth 1: candidates = the frozen repertoire (pool new2, group round-robin subsample of --n-base) + targeted tipping proposals toward every
           face whose outward normal is near-horizontal at the start (second311.targeted, --n-t per face). Each candidate: fresh scene ->
           candidate -> lift the tool 8 cm + 3 s dwell -> judge (support face, rotation error to the goal, at rest, not lost).
  depth 2: frontier = up to --B distinct stable resting faces reached at depth 1 other than the start face (faces whose next tip can reach
           the goal face first, then lowest rotation error); from each frontier node's REAL state (fresh scene + route replay + lift + dwell)
           candidates = pool new2 subsample + targeted toward the goal face; each evaluated from a fresh scene with the route replayed.
  depth 3 (yaw): for nodes on the goal face whose rotation error still exceeds the tolerance, yaw candidates of the frozen repertoire
           (yaw pushes, yaw arcs) from the node's real state, evaluated the same way.
  covered = a route whose evaluation meets the full goal (goal support face, flat, at rest after the lift and dwell, not lost, rotation
  error <= tol) -- already a fresh-scene execution; face_reached = goal face reached at any depth. Repeatability: the first covering route
  is re-executed from 3 starts perturbed by 2 mm / 1.5 deg.
Output results/phase_3_11/coverage/<set>/c3/<cell>.json (atomic; existing files skipped).
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/coverage311c.py --set SMOKE311B --cells s311_0_00_1 ..."""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311b as CB
import coverage311 as C
import second311 as SF
from opportunistic_play.phase311 import prims311 as P, scene311 as S


def judge(J, obj, m):
    j = J(m["q"], m["p"], m["v"], m["w"]); return j


def evaluate(sc, route, J, cap):
    """Fresh scene -> replay route (each step followed by lift + dwell, as in the search) -> judge. Returns (judgement, measured state face info, ticks)."""
    env, u, g, obj, bx = SF.build(sc); ticks = 0; ok = True
    for uu in route:
        r, _, st = P.run_prim(env, u, g, obj, bx, uu, saved=None, log=False); ticks += int(r["charged"]); SF.release(env, u); ticks += 55
        if r["endpoint"] == "entry_fail":
            ok = False; break
    m = u.measure(); j = J(m["q"], m["p"], m["v"], m["w"]); env.close(); j = dict(j, ticks=ticks, ok_exec=ok, within_cap=ticks <= cap); return j


def node_state(sc, route):
    """Real state of a route's end (fresh scene, replay, lift + dwell): returns env objects for candidate generation (caller closes env)."""
    env, u, g, obj, bx = SF.build(sc)
    for uu in route:
        P.run_prim(env, u, g, obj, bx, uu, saved=None, log=False); SF.release(env, u)
    return env, u, g, obj, bx


def cands_at(env, u, g, obj, bx, goal, n_base, faces_t, n_t, rng):
    from opportunistic_play.contacts.extract import aggregate_pairs
    from opportunistic_play.phase310.plan310 import Planner310
    pl = Planner310(env, u, g, obj, bx, goal, None, None, None, "ours38", dict(n_first=2, variants=0), rng); u.agent.controller.reset(); mm = u.measure(); agg = aggregate_pairs(mm)
    base_all, _ = P.pool(pl, mm, agg, rng, kind="new2"); CB.NMAX = n_base; base = [dict(uu, gen="base") for uu, _ in CB._subsample(base_all, rng)]; tg = []
    for fc in faces_t:
        t_, _ = SF.targeted(mm, obj, fc, n_t, rng); tg += [dict(uu, gen="targeted", target_face=int(fc)) for uu in t_]
    yaw = [dict(uu, gen="yaw") for uu, _ in base_all if uu["family"] == "yawarc" or uu.get("tag") == "yaw"]
    return base, tg, yaw, mm


def horizontal_faces(obj, m, exclude):
    from opportunistic_play.common import wxyz_to_R
    Rc = wxyz_to_R(m["q"]); return [k for k in range(len(obj.faces)) if k not in exclude and abs(float(Rc.apply(np.asarray(obj.faces[k]["n"], float))[2])) < 0.5]


def search(cell, man, a, out_f):
    from opportunistic_play.bench210.eval210 import GoalSpec
    t0 = time.time(); sc = C.cell_scene(cell, man); cap = C.CAP_TICKS[cell["kind"]]; rng = np.random.default_rng(int.from_bytes((cell["id"] + "c3").encode(), "little") % (2 ** 31)); rows = []
    rec = dict(id=cell["id"], kind=cell["kind"], region=cell["region"], asset=cell["asset"], tool=cell["tool"], grasp=cell["grasp_id"], cap_ticks=cap, args=vars(a), started=time.strftime("%Y-%m-%d %H:%M:%S"))
    env, u, g, obj, bx = SF.build(sc); m0 = u.measure(); goal = GoalSpec(p=None, R=R.from_quat(cell["q_goal_xyzw"]), tol_deg=float(cell["tol_deg"]), tol_m=float(cell["tol_m"])); J = C.Judge(obj, goal, cell["q_goal_xyzw"])
    f_int = obj.pose_bin(R.from_quat(cell["q_start_xyzw"]))[0]; j0 = J(m0["q"], m0["p"], m0["v"], m0["w"]); fC = int(J.f_goal); rec["start"] = dict(j0, intended_face=int(f_int), goal_face=fC)
    if j0["face"] != f_int or j0["tilt"] != 0 or j0["ok"]:
        rec.update(status="invalid_start" if not j0["ok"] else "trivial", wall_s=round(time.time() - t0, 1)); env.close(); C.atomic_json(rec, out_f); return rec
    hf = horizontal_faces(obj, m0, (j0["face"],)); base, tg, yaw, _ = cands_at(env, u, g, obj, bx, goal, a.n_base, hf, a.n_t, rng); env.close()
    covered = None; nodes = {}
    for uu in base + tg:
        j = evaluate(sc, [uu], J, cap); rows.append(dict(depth=1, gen=uu["gen"], family=uu["family"], tag=uu.get("tag"), target_face=uu.get("target_face"), j=j))
        if j["ok"] and j["within_cap"] and covered is None:
            covered = [uu]
        if j["rest"] and not j["lost"] and j["tilt"] == 0 and j["face"] != j0["face"]:
            nodes.setdefault(j["face"], []).append((j["eR"], [uu]))
    C.atomic_json(dict(rec, status="partial", rows=rows, wall_s=round(time.time() - t0, 1)), out_f)
    if covered is None and nodes:
        front = sorted(nodes.items(), key=lambda kv: (kv[0] != fC, min(e for e, _ in kv[1])))[:a.B]
        for face, lst in front:
            route = sorted(lst, key=lambda x: x[0])[0][1]
            env, u, g, obj, bx = node_state(sc, route); mm = u.measure()
            if face == fC:
                base2, tg2, yaw2, _ = cands_at(env, u, g, obj, bx, goal, a.n_base, [], 0, rng); cand2 = yaw2[:a.n_base]; depth = 2
            else:
                base2, tg2, yaw2, _ = cands_at(env, u, g, obj, bx, goal, a.n_base, [fC] if fC in horizontal_faces(obj, mm, (face,)) else [], a.n_t * 3, rng); cand2 = base2 + tg2; depth = 2
            env.close()
            for uu in cand2:
                j = evaluate(sc, route + [uu], J, cap); rows.append(dict(depth=depth, parent_face=int(face), gen=uu["gen"], family=uu["family"], tag=uu.get("tag"), target_face=uu.get("target_face"), j=j))
                if j["ok"] and j["within_cap"] and covered is None:
                    covered = route + [uu]
                if covered is None and j["face"] == fC and j["tilt"] == 0 and j["rest"] and not j["lost"] and a.yaw and not j["ok"]:
                    env, u, g, obj, bx = node_state(sc, route + [uu]); _, _, yaw3, _ = cands_at(env, u, g, obj, bx, goal, a.n_base, [], 0, rng); env.close()
                    for yy in yaw3[:a.n_yaw]:
                        j3 = evaluate(sc, route + [uu, yy], J, cap); rows.append(dict(depth=3, parent_face=int(fC), gen="yaw", family=yy["family"], tag=yy.get("tag"), j=j3))
                        if j3["ok"] and j3["within_cap"]:
                            covered = route + [uu, yy]; break
                if covered is not None:
                    break
            C.atomic_json(dict(rec, status="partial", rows=rows, wall_s=round(time.time() - t0, 1)), out_f)
            if covered is not None:
                break
    rep = []
    if covered is not None:
        for k in range(3):
            rep.append(dict(k=k, j=evaluate(SF.perturbed(sc, k), covered, J, cap)))
    face_reached = any(r_["j"]["face"] == fC and r_["j"]["tilt"] == 0 and r_["j"]["rest"] and not r_["j"]["lost"] for r_ in rows)
    rec.update(status="done", rows=rows, n_eval=len(rows), covered=covered is not None, face_reached=bool(face_reached), covered_route=[dict(family=x["family"], tag=x.get("tag"), gen=x.get("gen")) for x in covered] if covered else None,
               covered_u=[{k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in x.items() if k != "meta2"} for x in covered] if covered else None, repeat=rep, repeat_ok=sum(bool(x["j"]["ok"]) for x in rep), wall_s=round(time.time() - t0, 1), finished=time.strftime("%Y-%m-%d %H:%M:%S"))
    C.atomic_json(rec, out_f); return rec


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="SMOKE311B"); ap.add_argument("--cells", nargs="+", required=True); ap.add_argument("--n-base", type=int, default=12); ap.add_argument("--n-t", type=int, default=4); ap.add_argument("--B", type=int, default=2)
    ap.add_argument("--yaw", type=int, default=1); ap.add_argument("--n-yaw", type=int, default=6); a = ap.parse_args()
    S.install(); man = json.loads(Path(SF.MANS[a.set]).read_text()); cells = {x["id"]: x for p_ in man["pairs"] for x in p_["cells"]}
    for cid in a.cells:
        f = Path("results/phase_3_11/coverage") / a.set / "c3" / f"{cid}.json"
        if f.exists() and json.loads(f.read_text()).get("status") in ("done", "invalid_start", "trivial"):
            continue
        r = search(cells[cid], man, a, f); print(f"[cov311c] {cid} {cells[cid]['kind']} {r['status']} covered={r.get('covered')} face_reached={r.get('face_reached')} route={r.get('covered_route')} repeat={r.get('repeat_ok')}/3 evals={r.get('n_eval')} {r.get('wall_s')}s", flush=True)


if __name__ == "__main__":
    main()
