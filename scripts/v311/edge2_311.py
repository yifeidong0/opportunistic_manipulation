"""Phase 3.11 step 1 follow-up (ITERATION_311 S1e): targeted TABLE-EDGE flips for the second flip of objects that lie flat after their first
flip. S1 showed that from a flat-lying state no horizontal push can tip the object onto a side (every far-side point moves vertically
about the pivot): a lift is required. The edge flip v5.1 (phase311/edge311) first turns the object until its body direction side_b points inward (+y, away
from the edge), transports it to an overhang and lifts the overhanging side from below, so that the object turns about its inner bottom
edge and the face side_b points to comes down: side_b = n_C (body frame) for goal face C. (A first version used -n_C, a sign error found
at 01:03 when the only completed lift landed on the opposite face; its records were deleted.) Variants per goal: overhang fraction 0.35 x lift contact position y_frac {0.35, 0.55, 0.75} (target rotation
100 deg) from three starting states: 'direct' = the S1 state; 'transport' = after up to 3 transport-to-edge slides generated at the real
states (stop within 3 cm of the edge); 'align_transport' = after yaw-aligning side_b inward in the table interior (up to 2 yaw arcs) and
then the same transport (the flip's own alignment near the edge failed in the second test: align_no_pose / nav_timeout). (The first test, on s311_0_20_1 at 00:52 with the
full grid and no transport, ended 9 / 9 in 'no_overhang': the flip's own transport left the centre of mass 15-32 cm from the edge.) Same protocol as second311: real intermediate state = fresh scene + route replay + 8 cm lift +
3 s dwell; every candidate from a fresh scene with the route replayed; judged after the same lift and dwell; the first success repeated from
3 perturbed starts. Base cases and goals = the S1 records (results/phase_3_11/second/<set>_<pool>_<cell>.json, status done).
Output results/phase_3_11/second/edge_<set>_<pool>_<cell>.json.
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/edge2_311.py --cases SMOKE311B_new2_s2_s311_0_20_1 ..."""
import argparse, glob, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311b as CB
import coverage311 as C
import second311 as SF
from opportunistic_play.phase311 import prims311 as P, scene311 as S


def edge_cands(obj, face_c, rng):
    from opportunistic_play.phase311.edge311 import EFLIP5_VERSION
    nC = np.asarray(obj.faces[face_c]["n"], float); side_b = (nC / np.linalg.norm(nC)).tolist(); out = []
    for of in (0.25, 0.35, 0.45):
        for yf in (0.35, 0.55, 0.75):
            out.append(dict(family="eflip5", tag="edge2", side_b=side_b, Phi=float(np.radians(100.0)), overhang_frac=of, y_frac=yf, version=EFLIP5_VERSION, seed=int(rng.integers(1 << 30))))
    return out


def align_interior(sc, route, side_b, rng, max_arcs=2, tol_deg=20.0):
    """Yaw-align side_b inward (+y) BEFORE transporting, in the table interior where turning is unconstrained (edge flip v5.1 refuses arcs
    toward the edge within 8 cm of it, which blocked every alignment near the edge in the first test). Up to max_arcs contact-closed yaw
    arcs (yaw311b proposals with the required sign and angle), each generated and checked (entry + IK walk) at the REAL state reached so far.
    Returns the extended route and the residual yaw (deg) after each arc."""
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.phase311.edge311 import yaw_to_inward
    from opportunistic_play.phase311.yaw311b import YawArc311b, propose_yawarc
    from opportunistic_play.phase38.exec38 import kin_walk
    r_ = list(route); res = []
    for _ in range(max_arcs + 1):
        env, u, g, obj, bx = SF.build(sc); SF.replay(env, u, g, obj, bx, r_); SF.release(env, u); m = u.measure(); dpsi = yaw_to_inward(wxyz_to_R(m["q"]), side_b); res.append(round(float(np.degrees(abs(dpsi))), 1))
        if abs(np.degrees(dpsi)) <= tol_deg or len(res) > max_arcs:
            env.close(); break
        pick = None
        for uu in propose_yawarc(m, g, obj, bx, rng, signs=(float(np.sign(dpsi)),), per_sign=6, phis_deg=(float(np.clip(np.degrees(abs(dpsi)), 20.0, 120.0)),)):
            pr = YawArc311b(uu, g, obj, bx); ok, why = pr.prepare(m)
            if ok and kin_walk(u, pr.wps, m):
                pick = uu; break
        env.close()
        if pick is None:
            break
        r_.append(dict(pick, family="yawarc", tag="align2"))
    return r_, res


def transport(sc, route, rng, max_push=3, stop_gap=0.03):
    """Up to max_push transport-to-edge slides (prims311b.to_edge), each generated at the REAL state reached so far (fresh scene + replay + lift +
    dwell) and taken deterministically (the first proposal: x at the centre of mass, the closer target); stops when the footprint is within
    stop_gap of the edge or no proposal is feasible. Returns the extended route and the edge gap after each push."""
    from opportunistic_play.phase311.prims311b import gap_to_edge, to_edge
    r_ = list(route); gaps = []
    for _ in range(max_push):
        env, u, g, obj, bx = SF.build(sc); SF.replay(env, u, g, obj, bx, r_); SF.release(env, u); m = u.measure(); gap, _ = gap_to_edge(m, obj); gaps.append(round(float(gap), 3))
        if gap < stop_gap:
            env.close(); break
        props, _ = to_edge(m, g, obj, bx, u, rng); env.close()
        if not props:
            break
        r_.append(dict(props[0][0], family="slide", tag="to_edge"))
    env, u, g, obj, bx = SF.build(sc); SF.replay(env, u, g, obj, bx, r_); SF.release(env, u); m = u.measure(); gap, _ = gap_to_edge(m, obj); s_t = SF.face_state(obj, m); env.close(); gaps.append(round(float(gap), 3))
    return r_, gaps, s_t


def run(case_f, out_f):
    t0 = time.time(); src = json.loads(Path(case_f).read_text()); parts = Path(case_f).stem.split("_"); set_, pool_dir = parts[0], parts[1] + "_" + parts[2]; man = json.loads(Path(SF.MANS[set_]).read_text())
    cells = {x["id"]: x for p_ in man["pairs"] for x in p_["cells"]}; cell = cells[src["id"]]; sc = C.cell_scene(cell, man)
    cov = json.loads((Path("results/phase_3_11/coverage") / set_ / pool_dir / f"{src['id']}.json").read_text()); nid_ok = next(v["nid"] for v in cov["verify"] if v.get("ok")); rows = {w["nid"]: w for w in cov["rows"] if "nid" in w}; route = []; k = nid_ok
    while k in rows:
        route.insert(0, dict(rows[k]["u"], family=rows[k]["family"], tag=rows[k].get("tag"))); k = rows[k]["parent"]
    out = dict(id=src["id"], src=str(case_f), asset=src["asset"], tool=src["tool"], s1=src["first"]["s1"], goals=[], started=time.strftime("%Y-%m-%d %H:%M:%S")); rng = np.random.default_rng(int.from_bytes((src["id"] + "edge2").encode(), "little") % (2 ** 31))
    rt, gaps, s_t = transport(sc, route, rng); out["transport"] = dict(n_push=len(rt) - len(route), gaps=gaps, state=s_t)
    for G in src["goals"]:
        fc = int(G["face_C"]); env, u, g, obj, bx = SF.build(sc); cands = [uu for uu in edge_cands(obj, fc, rng) if uu["overhang_frac"] == 0.35]; env.close(); res = []
        ra, yaw_res = align_interior(sc, route, cands[0]["side_b"], rng); rat, gaps_a, s_at = transport(sc, ra, rng); G_al = dict(align_arcs=len(ra) - len(route), residual_yaw_deg=yaw_res, transport_gaps=gaps_a, state=s_at)
        ok_t = len(rt) > len(route) and s_t["face"] == src["first"]["s1"]["face"] and not s_t["lost"]; ok_at = len(rat) > len(route) and s_at["face"] == src["first"]["s1"]["face"] and not s_at["lost"]
        variants = [("direct", route, uu) for uu in cands] + ([("transport", rt, uu) for uu in cands] if ok_t else []) + ([("align_transport", rat, uu) for uu in cands] if ok_at else [])
        pre_of = {"direct": route, "transport": rt, "align_transport": rat}
        for var, pre, uu in variants:
            env, u, g2, obj2, bx2 = SF.build(sc); SF.replay(env, u, g2, obj2, bx2, pre); SF.release(env, u)
            r, _, _ = P.run_prim(env, u, g2, obj2, bx2, uu, saved=None, log=False); SF.release(env, u); s2 = SF.face_state(obj2, u.measure()); env.close()
            res.append(dict(variant=var, pre_len=len(pre), overhang_frac=uu["overhang_frac"], y_frac=uu["y_frac"], endpoint=r["endpoint"], reason=r["reason"], ticks=int(r["charged"]), theta_max=round(float(r.get("theta_max_deg") or 0.0), 1), events=r.get("events", [])[-4:], face=s2["face"], tilt=s2["tilt"], lost=s2["lost"], rest=s2["rest"],
                            success=bool(s2["face"] == fc and s2["tilt"] == 0 and s2["rest"] and not s2["lost"]), u=uu))
        reps = []
        for x in [x for x in res if x["success"]][:1]:
            for k in range(3):
                pre = pre_of[x["variant"]]; sp_ = SF.perturbed(sc, k); env, u, g3, obj3, bx3 = SF.build(sp_); okr, _ = SF.replay(env, u, g3, obj3, bx3, pre); SF.release(env, u); s1p = SF.face_state(obj3, u.measure())
                first_ok = bool(okr and s1p["face"] == src["first"]["s1"]["face"] and s1p["tilt"] == 0 and not s1p["lost"]); sec = False
                if first_ok:
                    P.run_prim(env, u, g3, obj3, bx3, x["u"], saved=None, log=False); SF.release(env, u); s2p = SF.face_state(obj3, u.measure()); sec = bool(s2p["face"] == fc and s2p["tilt"] == 0 and s2p["rest"] and not s2p["lost"])
                env.close(); reps.append(dict(k=k, first_ok=first_ok, second_ok=sec))
        out["goals"].append(dict(face_C=fc, align=G_al, n=len(res), successes=sum(x["success"] for x in res), lost=sum(x["lost"] for x in res), rows=res, repeat=reps)); C.atomic_json(dict(out, status="partial", wall_s=round(time.time() - t0, 1)), out_f)
    out.update(status="done", wall_s=round(time.time() - t0, 1), finished=time.strftime("%Y-%m-%d %H:%M:%S")); C.atomic_json(out, out_f); return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cases", nargs="+", required=True); a = ap.parse_args(); S.install()
    for cs in a.cases:
        f_in = Path("results/phase_3_11/second") / f"{cs}.json"; f_out = Path("results/phase_3_11/second") / f"edge_{cs}.json"
        if f_out.exists() and json.loads(f_out.read_text()).get("status") == "done":
            continue
        if not f_in.exists() or json.loads(f_in.read_text()).get("status") != "done":
            print(f"[edge2] {cs} skipped (no finished S1 record)", flush=True); continue
        r = run(f_in, f_out); print(f"[edge2] {cs} {[(G['face_C'], G['successes'], G['n'], G['lost'], sum(x['second_ok'] for x in G['repeat'])) for G in r['goals']]} {r['wall_s']}s", flush=True)


if __name__ == "__main__":
    main()
