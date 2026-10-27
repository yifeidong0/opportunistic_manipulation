"""Plan one student strategy for one teacher (geometry-general contact transfer), evaluate it on held-out starts.

  python scripts/gct/plan.py --teacher cube_tumble --student push_table --arm VM --seed 0 [--pop 32 --iters 8 --workers 6]

Arms (information given to the planner): goal = start and final pose only (reference = straight interpolation, cost on the
final pose); V = teacher object trajectory (tracking cost); VM = + teacher contact-mode signature (screen prior and cost);
VMW = + teacher manipulator wrench (screen LP term and cost). Every arm is scored afterwards against the teacher trajectory.
Outputs: results/gct/runs/<teacher>/<student>/<arm>_s<seed>/{screen.json, screen.npz, cem.json, best.json, heldout.json, best_trace.npz}
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from bdex.gct import reference as rf
from bdex.gct.effectors import Effector
from bdex.gct.motion import R_to_wxyz, mode_labels, similarity, tracking_success, wxyz_to_R
from bdex.gct.objects import REPO, load_object
from bdex.gct.planner import INF, Screen
from bdex.gct.students import STUDENTS, Pool, fixture_fit, place_fixtures, project_inplace, project_table, project_to_walls, start_xy_for

NS = 12                                   # max contact segments per plan
MAXCOST = False                           # --max-cost: add the largest DTW error to the tracking cost
STRICTCOST = False                        # --strict-cost: penalise the strict-success thresholds (largest error 5 cm / 30 deg) heavily
COMPLY = False                            # --comply: force-limited pushes (controller COMPLY_F)
SLIDE = False                             # --slide: slide-under approach for contacts on the object's underside (controller)
UNSAFE_W = 1                              # --unsafe-window: steps the force is averaged over before the unsafe-force check
SEG_P = ["du", "dv", "a1", "a2", "depth", "dpsi", "beta"]
LO = dict(s=1.5, lead=0.0, k_fb=0.0, du=-1.5, dv=-1.5, a1=-0.7, a2=-0.7, depth=0.0, dpsi=-0.8, beta=0.0)
HI = dict(s=5.0, lead=0.3, k_fb=1.5, du=1.5, dv=1.5, a1=0.7, a2=0.7, depth=0.02, dpsi=0.8, beta=1.0)
MU0 = dict(s=3.0, lead=0.1, k_fb=0.5, du=0.0, dv=0.0, a1=0.0, a2=0.0, depth=0.006, dpsi=0.0, beta=0.5)
SD0 = dict(s=1.0, lead=0.08, k_fb=0.4, du=0.5, dv=0.5, a1=0.3, a2=0.3, depth=0.004, dpsi=0.3, beta=0.3)
NAMES = ["s", "lead", "k_fb"] + [f"{p}@{j}" for j in range(NS) for p in SEG_P]


def _key(n):
    return n.split("@")[0]


def goal_reference(ref0):
    """Start and final pose only: straight-line position, slerp orientation, same duration."""
    from scipy.spatial.transform import Slerp
    r = dict(ref0); t = ref0["t"]; u = (t - t[0]) / (t[-1] - t[0])
    r["pos"] = ref0["pos"][0] + u[:, None] * (ref0["pos"][-1] - ref0["pos"][0])
    Rs = wxyz_to_R(ref0["quat"][[0, -1]])
    r["quat"] = R_to_wxyz(Slerp([0, 1], Rs)(u))
    r["manip"] = np.ones(len(t), bool)
    r["W"] = np.zeros_like(ref0["W"])
    return r


def student_series(tr, obj):
    man = np.linalg.norm(tr["W_robot"][:, :3], axis=1) + np.linalg.norm(tr["W_fixture"][:, :3], axis=1) > 0.3
    sup = np.linalg.norm(tr["W_table"][:, :3], axis=1) > 0.2
    q = tr["q"].astype(float).copy()
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    t = tr["t"].astype(float); p = tr["p"].astype(float)
    return dict(t=t, pos=p, quat=q, modes=mode_labels(t, p, q, obj.hull_pts, man, sup), W=(tr["W_robot"] + tr["W_fixture"]).astype(float))


def build_plan(x, seq, obj, force_ctl=False, recover=False, budget="short"):
    v = dict(zip(NAMES, x))
    segs = []
    for j, sg in enumerate(seq["segments"][:NS]):
        o = dict(kind=sg["kind"], t0=sg["t0"], t1=sg["t1"])
        if sg["kind"] == "push":
            p = np.asarray(sg["p_obj"]); n = np.asarray(sg["n_obj"])
            t1 = np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0, 0]); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
            sc = max(sg.get("spread", 0.005), 0.004)
            q, nq = obj.project(p + sc * (v[f"du@{j}"] * t1 + v[f"dv@{j}"] * t2))
            q, nq = q[0], nq[0]
            t1 = np.cross(nq, [0, 0, 1.0]) if abs(nq[2]) < 0.9 else np.cross(nq, [1.0, 0, 0]); t1 /= np.linalg.norm(t1); t2 = np.cross(nq, t1)
            d = -nq + v[f"a1@{j}"] * t1 + v[f"a2@{j}"] * t2; d /= np.linalg.norm(d)
            o.update(p_obj=q.tolist(), n_obj=nq.tolist(), d_obj=d.tolist(), face=int(sg["face"]), depth=float(v[f"depth@{j}"]),
                     f_target=float(2.0 + 1150.0 * v[f"depth@{j}"]),
                     psi=float(sg["psi"] + v[f"dpsi@{j}"]), beta=float(v[f"beta@{j}"]))
        elif sg["kind"] == "grasp":
            ax = np.asarray(sg["axis_obj"]); a = ax / np.linalg.norm(ax)
            e1 = np.cross(a, [0, 0, 1.0]) if abs(a[2]) < 0.9 else np.cross(a, [1.0, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
            o.update(p_obj=(np.asarray(sg["p_obj"]) + 0.006 * (v[f"du@{j}"] * e1 + v[f"dv@{j}"] * e2)).tolist(), axis_obj=ax.tolist(),
                     psi=float(sg["psi"] + v[f"dpsi@{j}"]))
        segs.append(o)
    return dict(s=float(v["s"]), lead=float(v["lead"]), k_fb=float(v["k_fb"]), segments=segs, force_ctl=bool(force_ctl), recover=bool(recover), budget=budget,
                unsafe_window=UNSAFE_W, slide=SLIDE, comply=COMPLY)


def score(tr, obj, T, arm, ref_exec):
    if len(tr["t"]) < 10:                        # an episode that ended at once (e.g. explosion at reset): hold its last state
        tr = {k: (np.concatenate([v, np.repeat(v[-1:], 10 - len(v), 0)]) if isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == len(tr["t"]) else v)
              for k, v in tr.items()}
        tr["t"] = np.arange(10) * 0.05
    S = student_series(tr, obj)
    sim = similarity(T, S)
    fail = tr["fail"]
    pen = 5.0 if fail in ("explosion", "fell") else (3.0 if fail == "unsafe_force" else 0.0)
    if arm == "goal":
        # goal arm: only the final pose of its own (start/goal) reference counts
        pf = S["pos"][-1]; qf = S["quat"][-1]
        dp = np.linalg.norm(pf - ref_exec["pos"][-1]); dr = (wxyz_to_R(qf) * wxyz_to_R(ref_exec["quat"][-1]).inv()).magnitude()
        c = 100 * dp / 3 + np.degrees(dr) / 15 + pen
    else:
        c = sim["pos_err_cm"] / 3 + sim["rot_err_deg"] / 20 + sim["final_pos_cm"] / 3 + sim["final_rot_deg"] / 15 + pen
        if MAXCOST:                                  # follow the whole motion: the largest error along the path counts too
            c += max(0.0, sim["max_pos_cm"] - 2.0) / 3 + max(0.0, sim["max_rot_deg"] - 15.0) / 15
        if STRICTCOST:                               # DTW can squeeze a skipped tilt / lift into a few frames: the mean error stays small, so
            c += 3 * max(0.0, sim["max_rot_deg"] - 30.0) / 10 + 3 * max(0.0, sim["max_pos_cm"] - 5.0) / 2   # charge the strict limits
        if arm in ("VM", "VMW"):
            c += 3 * (1 - sim["M_score"])
        if arm == "VMW":
            c += 3 * (1 - sim["W_score"])
    sim["fix_frac"] = float((np.linalg.norm(tr["W_fixture"][:, :3], axis=1) > 0.05).mean())   # measured fixture contact (report / demo filter)
    sim.pop("series", None)
    sim["success"] = bool(tracking_success(sim, failed=fail in ("explosion", "fell", "unsafe_force")))
    sim["fail"] = fail
    return float(c), sim


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teacher", required=True); ap.add_argument("--student", required=True)
    ap.add_argument("--arm", default="VM", choices=["goal", "V", "VM", "VMW"]); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--pop", type=int, default=32); ap.add_argument("--iters", type=int, default=8); ap.add_argument("--elite", type=int, default=6)
    ap.add_argument("--workers", type=int, default=6); ap.add_argument("--heldout", type=int, default=12)
    ap.add_argument("--thetas", default="0,90,180,270"); ap.add_argument("--tag", default="")
    ap.add_argument("--fixture-fit", action="store_true", help="walls at the extreme of the reference's swept volume; yaw candidates = the 4 of 24 whose walls support most of the motion")
    ap.add_argument("--no-grasp", action="store_true", help="non-prehensile: the jaw may not grasp")
    ap.add_argument("--max-cost", action="store_true", help="add the largest error along the aligned path to the cost (follow brief excursions)")
    ap.add_argument("--min-seg", type=float, default=0.0, help="merge contact segments shorter than this (teacher time, s)")
    ap.add_argument("--inplace", action="store_true", help="keep the teacher's orientation profile, pivot about the lowest point, lowered onto the table")
    ap.add_argument("--project-table", action="store_true", help="lower the lifted part of the reference onto the table (non-prehensile students)")
    ap.add_argument("--project", action="store_true", help="shift the off-table part of the reference onto the walls (students.project_to_walls)")
    ap.add_argument("--long-budget", action="store_true", help="3x episode budget (see students.episode_steps)")
    ap.add_argument("--recover", action="store_true", help="contact recovery: restart a segment whose object is lost (see controller)")
    ap.add_argument("--force-ctl", action="store_true", help="push segments regulate a target force (2 + 1150 x depth N) instead of a fixed depth")
    ap.add_argument("--tall-walls", action="store_true", help="walls touch the start footprint and are higher than the reference path (without --fixture-fit)")
    ap.add_argument("--comply", action="store_true", help="force-limited pushes: lag compensation and depth fade out between 20 and 40 N")
    ap.add_argument("--slide", action="store_true", help="underside contacts on a resting object are approached edge-first along the table (scoop)")
    ap.add_argument("--strict-cost", action="store_true", help="add hinge penalties at the strict-success limits (largest error 5 cm / 30 deg)")
    ap.add_argument("--unsafe-window", type=int, default=1, help="average the contact force over this many steps before the unsafe-force check (1 = per step)")
    ap.add_argument("--probe-hybrid", action="store_true", help="also probe screened-sequence heads followed by a probe contact (with --probe-contacts)")
    ap.add_argument("--probe-contacts", type=int, default=0, help="physics probe: one nominal single-push rollout per atlas patch; the K best join the CEM sequences")
    a = ap.parse_args()
    global MAXCOST, UNSAFE_W, STRICTCOST, SLIDE, COMPLY
    MAXCOST = a.max_cost; UNSAFE_W = a.unsafe_window; STRICTCOST = a.strict_cost; SLIDE = a.slide; COMPLY = a.comply
    t_start = time.time()
    st = STUDENTS[a.student]
    ref0, meta = rf.load(a.teacher); obj = load_object(meta["object"])
    eff = Effector("jaw_push" if (a.no_grasp and st["effector"] == "jaw") else st["effector"])
    out = REPO / "results" / "gct" / "runs" / a.teacher / a.student / f"{a.arm}_s{a.seed}{a.tag}"
    out.mkdir(parents=True, exist_ok=True)
    src = goal_reference(ref0) if a.arm == "goal" else ref0
    atlas = obj.atlas(seed=0)
    # ---------------- screen over retargeting yaws (modules 2-3)
    best, scr_log = None, []
    thetas = [np.deg2rad(float(x)) for x in a.thetas.split(",")]
    if a.fixture_fit and st["fixtures"]:
        grid = np.deg2rad(np.arange(0, 360, 15.0))
        _r = lambda g: (project_inplace if a.inplace else project_table)(rf.retarget(src, g, start_xy_for(src, g)), obj) if (a.project_table or a.inplace) else rf.retarget(src, g, start_xy_for(src, g))
        fits = [fixture_fit(st["fixtures"], obj, _r(g)) for g in grid]
        thetas = [grid[i] for i in np.argsort(fits)[::-1][:4]]
        print("fixture fit: best yaws %s, support coverage %s" % (np.round(np.degrees(thetas)), np.round(sorted(fits)[::-1][:4], 2)), flush=True)
    for th in thetas:
        ref = rf.retarget(src, th, start_xy_for(src, th))
        if a.inplace:
            ref = project_inplace(ref, obj)
        elif a.project_table:
            ref = project_table(ref, obj)
        fx = place_fixtures(st["fixtures"], obj, ref, fit=a.fixture_fit, tall=a.tall_walls)
        if a.project and fx:
            ref = project_to_walls(ref, obj, fx)
        t0 = time.time()
        scr = Screen(obj, eff, ref, fx, s=3.0, atlas=atlas, use_M=a.arm in ("VM", "VMW"), use_W=a.arm == "VMW").run()
        seqs = scr.sequences(B=6, min_seg=a.min_seg)
        c = seqs[0]["cost"] if seqs else INF
        scr_log.append(dict(theta_deg=float(np.degrees(th)), cost=c, ref_penetrates_fixture=int((~scr.ref_ok).sum()), lp_time_s=time.time() - t0,
                            n_push_feasible=[int(((scr.push_cost[k].min(1) < 1e5) & (scr.push_lp[k] < 0.5)).sum()) for k in range(len(scr.kt))],
                            n_grasp_feasible=[int((scr.grasp_cost[k] < 1e5).sum()) for k in range(len(scr.kt))]))
        print("theta %.0f cost %.2f (%.0f s) seqs %d" % (np.degrees(th), c, time.time() - t0, len(seqs)), flush=True)
        if seqs and (best is None or c < best[0]):
            best = (c, th, ref, fx, scr, seqs)
    if best is None:
        # no contact sequence (e.g. the goal-only reference of a motion that ends where it starts asks for no motion at all):
        # the student stays idle; evaluate that on the held-out starts like any other plan
        th = np.deg2rad(float(a.thetas.split(",")[0])); ref = rf.retarget(src, th, start_xy_for(src, th))
        fx = place_fixtures(st["fixtures"], obj, ref, fit=a.fixture_fit, tall=a.tall_walls)
        scr = Screen(obj, eff, ref, fx, s=3.0, atlas=atlas)
        seqs = [dict(cost=INF, variant="idle", key=(("none", ()),), segments=[dict(kind="none", t0=0.0, t1=float(ref["t"][-1]))])]
        best = (INF, th, ref, fx, scr, seqs)
        print("no contact sequence: idle plan", flush=True)
    _, th, ref, fx, scr, seqs = best
    T_ref = rf.retarget(ref0, th, start_xy_for(src, th))      # teacher in the student's world (scoring is always against it)
    T = dict(t=T_ref["t"], pos=T_ref["pos"], quat=T_ref["quat"], modes=ref0["modes"], W=T_ref["W"])
    sj = dict(teacher=a.teacher, student=a.student, arm=a.arm, theta_deg=float(np.degrees(th)), thetas=scr_log, fixtures=fx,
              keyframes=scr.kt.tolist(), effector_faces=[f["name"] for f in eff.faces], n_atlas=len(atlas["p"]), n_grasp_pairs=len(scr.pairs),
              sequences=[dict(cost=s_["cost"], variant=s_["variant"], segments=[{k: v for k, v in g.items() if k != "state"} for g in s_["segments"]]) for s_ in seqs])
    (out / "screen.json").write_text(json.dumps(sj, indent=1, default=float))
    if not hasattr(scr, "push_cost"):
        scr.push_cost = np.zeros((len(scr.kt), 0, 0)); scr.push_lp = np.zeros((len(scr.kt), 0)); scr.grasp_cost = np.zeros((len(scr.kt), 0))
        scr.none_cost = np.zeros(len(scr.kt)); scr.static_cost = np.zeros(len(scr.kt))
    np.savez(out / "screen.npz", push_cost=scr.push_cost, push_lp=scr.push_lp, grasp_cost=scr.grasp_cost, none_cost=scr.none_cost,
             static_cost=scr.static_cost, kt=scr.kt, atlas_p=atlas["p"], atlas_n=atlas["n"])
    # ---------------- CEM in physics (module 4)
    cfg = dict(object=meta["object"], fixtures=fx, effector=st["effector"], ref={k: ref[k] for k in ("t", "pos", "quat")})
    pool = Pool(cfg, a.workers)
    rng = np.random.default_rng(a.seed)
    budget = "long" if a.long_budget else "short"
    if a.probe_contacts and seqs[0]["variant"] != "idle":
        # physics probe (module 3b): one nominal rollout per atlas patch, a single push held over the whole motion (d = -n, default
        # parameters). The K best patches join the screened sequences: this catches contacts the LP / geometry screen rejects wrongly.
        A = atlas; Tend = float(ref["t"][-1]); cand = []
        p0, R0 = scr._state(0)[:2]
        for i in range(len(A["p"])):
            f_ok = next((j for j in range(len(eff.faces)) if scr.push_cost[0, i, j] < INF), None)
            if f_ok is None:                       # no face passes the start-pose screen: the face whose TCP approach is most downward
                x_, n_ = R0.apply(A["p"][i]) + p0, R0.apply(A["n"][i])
                f_ok = int(np.argmin([eff.tcp_from_contact(f_, x_, -n_, 0.0)[1].apply([0, 0, 1.0])[2] for f_ in eff.faces]))
            cand.append(dict(cost=seqs[0]["cost"], variant="probe", segments=[dict(
                kind="push", t0=0.0, t1=Tend, k0=0, k1=len(scr.kt) - 1, i=i, face=int(f_ok), p_obj=A["p"][i].tolist(), n_obj=A["n"][i].tolist(),
                psi=float(scr.push_psi[0, i, f_ok]), spread=float(A["spread"][i]))]))
        x0 = np.array([MU0[_key(n)] for n in NAMES]); t0_ = time.time()
        trs = pool.run([(build_plan(x0, q, obj, a.force_ctl, a.recover, budget), 0, 0.0) for q in cand])
        res = [score(tr, obj, T, a.arm, ref) for tr in trs]
        pc = np.array([c_ for c_, _ in res]); top = [int(i) for i in np.argsort(pc)[:a.probe_contacts]]
        rej = (scr.push_cost.min(2) >= INF).mean(0)                    # fraction of keyframes the screen rejects each patch
        (out / "probe.json").write_text(json.dumps(dict(top=top, wall_clock_s=time.time() - t0_, rows=[dict(
            i=i, cost=float(pc[i]), fail=res[i][1]["fail"], success=res[i][1]["success"], max_rot_deg=res[i][1]["max_rot_deg"],
            fix_frac=res[i][1]["fix_frac"], screen_reject_frac=float(rej[i])) for i in range(len(cand))]), indent=1))
        print("probe: best patches %s cost %s screen-rejected keyframe fraction %s (%.0f s)" % (
            top, np.round(pc[top], 2), np.round(rej[top], 2), time.time() - t0_), flush=True)
        seqs_screen = seqs; seqs = seqs + [cand[i] for i in top]
        if a.probe_hybrid:
            # hybrids: the first segments of the two best screened sequences (e.g. a drag) followed, from one of their segment
            # boundaries on, by a probe contact held to the end (e.g. the tilt); nominal rollouts, the 2 best join the CEM sequences
            hyb = []
            for sq in seqs_screen[:2]:
                sg = sq["segments"]
                for j in range(1, len(sg)):
                    for i in top:
                        head = [dict(g) for g in sg[:j]]; head[-1]["t1"] = sg[j]["t0"]
                        hyb.append(dict(cost=seqs_screen[0]["cost"], variant="probe_hybrid",
                                        segments=head + [dict(cand[i]["segments"][0], t0=sg[j]["t0"], k0=sg[j]["k0"])]))
            if hyb:
                trs = pool.run([(build_plan(x0, q, obj, a.force_ctl, a.recover, budget), 0, 0.0) for q in hyb])
                hc = np.array([score(tr, obj, T, a.arm, ref)[0] for tr in trs]); hb = [int(i) for i in np.argsort(hc)[:2]]
                print("probe hybrids: %d tried, best cost %s (single-contact best %.2f)" % (len(hyb), np.round(hc[hb], 2), pc[top[0]]), flush=True)
                seqs = seqs + [hyb[i] for i in hb]
    nb = len(seqs)
    probs = np.exp(-(np.array([s_["cost"] for s_ in seqs]) - seqs[0]["cost"]) / 2.0); probs /= probs.sum()
    mu = np.tile([MU0[_key(n)] for n in NAMES], (nb, 1)); sd = np.tile([SD0[_key(n)] for n in NAMES], (nb, 1))
    lo = np.array([LO[_key(n)] for n in NAMES]); hi = np.array([HI[_key(n)] for n in NAMES])
    log, best_c, best_x, best_b, best_sim = [], np.inf, None, None, None
    pool_all = []                                                    # every evaluated sample (cost, x, sequence)
    for it in range(a.iters):
        bs = rng.choice(nb, size=a.pop, p=probs)
        X = np.clip(mu[bs] + sd[bs] * rng.standard_normal((a.pop, len(NAMES))), lo, hi)
        if it == 0:
            k0 = min(nb, a.pop); X[:k0] = mu[:k0]; bs[:k0] = np.arange(k0)
        plans = [build_plan(X[i], seqs[bs[i]], obj, a.force_ctl, a.recover, "long" if a.long_budget else "short") for i in range(a.pop)]
        seeds = rng.integers(0, 10 ** 6, a.pop)
        trs = pool.run([(p, int(sd_), 0.5) for p, sd_ in zip(plans, seeds)])
        C, sims = zip(*[score(tr, obj, T, a.arm, ref) for tr in trs])
        C = np.array(C); el = np.argsort(C)[:a.elite]
        for b in range(nb):
            e = [i for i in el if bs[i] == b]
            if e:
                mu[b] = 0.7 * X[e].mean(0) + 0.3 * mu[b]
                sd[b] = np.maximum(0.7 * X[e].std(0) + 0.3 * sd[b], 0.05 * (hi - lo))
        cnt = np.bincount(bs[el], minlength=nb) / len(el); probs = 0.6 * cnt + 0.4 * probs; probs = np.maximum(probs, 0.02); probs /= probs.sum()
        pool_all += [(float(C[j]), X[j].copy(), int(bs[j])) for j in range(a.pop)]
        i = int(np.argmin(C))
        if C[i] < best_c:
            best_c, best_x, best_b, best_sim = float(C[i]), X[i].copy(), int(bs[i]), sims[i]
        log.append(dict(iter=it, cost=C.tolist(), seq=bs.tolist(), best=best_c, mean_elite=float(C[el].mean()), probs=probs.tolist(),
                        success=[bool(s_["success"]) for s_ in sims], V=[s_["V_score"] for s_ in sims], M=[s_["M_score"] for s_ in sims],
                        W=[s_["W_score"] for s_ in sims], fail=[s_["fail"] for s_ in sims]))
        print("iter %d best %.2f elite %.2f succ %d/%d  best: pos %.1f cm rot %.0f deg final %.1f cm %.0f deg M %.2f W %.2f seq %d" % (
            it, best_c, C[el].mean(), sum(s_["success"] for s_ in sims), a.pop, best_sim["pos_err_cm"], best_sim["rot_err_deg"],
            best_sim["final_pos_cm"], best_sim["final_rot_deg"], best_sim["M_score"], best_sim["W_score"], best_b), flush=True)
    # robust selection: the 6 best samples re-evaluated on 4 noisy starts each (noise as in the held-out test); keep the best mean
    pool_all.sort(key=lambda r: r[0]); cand = pool_all[:6]
    jobs = [(build_plan(x, seqs[b], obj, a.force_ctl, a.recover, "long" if a.long_budget else "short"), 5 * 10 ** 5 + 31 * ci + k, 1.0) for ci, (_, x, b) in enumerate(cand) for k in range(4)]
    trs = pool.run(jobs)
    rc = np.array([score(tr, obj, T, a.arm, ref)[0] for tr in trs]).reshape(len(cand), 4).mean(1)
    j = int(np.argmin(rc)); best_c, best_x, best_b = float(rc[j]), cand[j][1], cand[j][2]
    robust = dict(single_costs=[c_ for c_, _, _ in cand], mean_costs=rc.tolist(), chosen=j)
    print("robust selection: single %s -> mean %s, chose %d" % (np.round([c_ for c_, _, _ in cand], 2), np.round(rc, 2), j), flush=True)
    (out / "cem.json").write_text(json.dumps(dict(log=log, names=NAMES, robust=robust), default=float))
    best_plan = build_plan(best_x, seqs[best_b], obj, a.force_ctl, a.recover, "long" if a.long_budget else "short")
    # ---------------- held-out starts (noise 1.0: +-1 cm, +-5 deg) and the nominal trace for the video
    trs = pool.run([(best_plan, 10 ** 6 + k, 1.0) for k in range(a.heldout)] + [(best_plan, 0, 0.0)])
    pool.close()
    H = [score(tr, obj, T, a.arm, ref)[1] for tr in trs[:-1]]
    nom_c, nom = score(trs[-1], obj, T, a.arm, ref)
    np.savez_compressed(out / "best_trace.npz", **{k: v for k, v in trs[-1].items() if isinstance(v, np.ndarray)}, fail=trs[-1]["fail"])
    summ = {k: float(np.mean([h[k] for h in H])) for k in ("V_score", "M_score", "W_score", "pos_err_cm", "rot_err_deg", "final_pos_cm", "final_rot_deg", "M_support", "M_manip", "M_rot", "W_cosF", "W_cosTau", "fix_frac")}
    summ["success_rate"] = float(np.mean([h["success"] for h in H])); summ["n"] = len(H)
    kinds = [g["kind"] for g in best_plan["segments"]]
    (out / "best.json").write_text(json.dumps(dict(plan=best_plan, seq_index=best_b, seq_variant=seqs[best_b]["variant"], train_cost=best_c, robust_selection=robust, project=bool(a.project and fx), project_table=bool(a.project_table), inplace=bool(a.inplace), no_grasp=bool(a.no_grasp),
                                                   train_sim=best_sim, nominal=nom, nominal_cost=nom_c, kinds=kinds, theta_deg=float(np.degrees(th)),
                                                   fixtures=fx, student=st, teacher_meta=meta), indent=1, default=float))
    (out / "heldout.json").write_text(json.dumps(dict(summary=summ, rollouts=H, wall_clock_s=time.time() - t_start), indent=1, default=float))
    print("HELDOUT", a.teacher, a.student, a.arm, json.dumps({k: round(v, 3) for k, v in summ.items()}), "segments", kinds, "%.0f s" % (time.time() - t_start), flush=True)


if __name__ == "__main__":
    main()
