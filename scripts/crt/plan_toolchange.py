"""Plan a toolbox student (student.TOOLBOXES: the bare jaw and mounted tools, one effector per action, tool changes while the
object rests between actions) for one contact-role task and evaluate it on held-out starts. A variant of scripts/crt/plan.py
(same arms, cost, noisy starts, robust selection and held-out seeds) with multi-effector allocation and rollouts
(bdex.crt.toolchange):

  1. transition search over resting states (a grasp is allowed if any effector of the toolbox can grasp)
  2. contact allocation (wrench LP + geometry) of every action for every effector; a sequence is a candidate if every
     action has a feasible contact for at least one effector (first k_seq of the ranking, at most --max-screen screened;
     --per-sig n: at most n kept sequences per signature, --sig up = action type, driving kind and the body axis closest to
     vertical after each action, so the mirror flips of a plate do not fill every slot; --dense-support n: n surface samples
     added to the screen's environment-contact points, without which a box overhanging a fixture edge has no support there)
  3. transition validation: the best --n-val contacts of every (action, effector) run alone in physics from the action's
     planned resting start (deduplicated over sequences sharing a prefix); effector assignment per sequence = the --keep best
     of all assignments by validation cost (toolchange.result_cost: end error, + 0.3 for a sustained unsafe force, + 1 if not
     validated) + --w-switch per tool change (--w-switch 100: no change in practice; --min-changes 1: at least one change)
  4. CEM over the program parameters on full multi-stage rollouts (tool change = object at rest, state hand-over to the next
     effector's env), robust selection (--robust best samples x 3 starts), held-out starts

  python scripts/crt/plan_toolchange.py --task tile_slot --toolbox spatula_hook_jaw --arm goal --seed 0 [--pop 12 --iters 4 --workers 2]
  python scripts/crt/plan_toolchange.py --task plate_flip --toolbox spatula_jaw --probe [--pick 4,5]   (stages 1-2 only, no physics)
  python scripts/crt/plan_toolchange.py --task bar_insert --toolbox spatula_jaw --list                 (the ranked sequences)
Outputs results/crt/runs/<task>/toolbox_<name>/<arm>_s<seed>/{search,validation,cem,best,heldout}.json, best_trace.npz
(best.json also has "stages": effector, actions and plan per stage; heldout.json the tool changes and durations).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import time
from pathlib import Path

import numpy as np

from bdex.crt import planner as PL
from bdex.crt import toolchange as TC
from bdex.crt.student import STUDENTS, score, student_fixtures
from bdex.crt.tasks import TASKS, start_pose
from bdex.gct.effectors import Effector
from bdex.gct.motion import R_to_wxyz, wxyz_to_R
from bdex.gct.objects import REPO, load_object

_spec = importlib.util.spec_from_file_location("crt_plan", Path(__file__).with_name("plan.py"))
CP = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(CP)          # plan.py helpers (teacher, follow action)
DEPTH = dict(box_tip=3, box_flip=3, box_turn_air=3, ball_stairs=2, tile_slot=4, plate_flip=3, bar_insert=3)


def short(k):
    return k.split(":", 1)[1] if k.startswith("tool:") else "bare jaw"


def signature_of(seq, how="up"):
    """Sequence signature for --per-sig: per action its type, driving kind and (up) the body axis closest to vertical after it
    (sign ignored: the two mirror flips of a plate are one class, standing a bar up and rolling it are two) or (angle) the
    turn angle in 10 deg and the slide target."""
    if how == "up":
        return tuple((a["type"], a.get("kind"), int(np.argmax(np.abs(a["R1"].inv().apply([0, 0, 1.0]))))) for a in seq)
    return tuple((a["type"], a.get("kind"), int(round(np.degrees(a.get("angle", 0.0)) / 10)), a.get("to", "")) for a in seq)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True); ap.add_argument("--toolbox", required=True)
    ap.add_argument("--arm", default="goal", choices=["goal", "roles", "subgoals", "traj", "all"]); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--pop", type=int, default=12); ap.add_argument("--iters", type=int, default=4); ap.add_argument("--elite", type=int, default=3)
    ap.add_argument("--workers", type=int, default=2); ap.add_argument("--heldout", type=int, default=12); ap.add_argument("--depth", type=int, default=0)
    ap.add_argument("--k-seq", type=int, default=3); ap.add_argument("--max-screen", type=int, default=12); ap.add_argument("--per-sig", type=int, default=0)
    ap.add_argument("--n-val", type=int, default=2, help="validated contacts per (action, effector)"); ap.add_argument("--keep", type=int, default=2, help="assignments per sequence")
    ap.add_argument("--w-switch", type=float, default=TC.W_SWITCH); ap.add_argument("--robust", type=int, default=5, help="robust-selection candidates (x 3 starts)")
    ap.add_argument("--max-envs", type=int, default=2, help="envs (robot models) kept per worker")
    ap.add_argument("--min-changes", type=int, default=0, help="ablation: keep only effector assignments with at least this many tool changes")
    ap.add_argument("--dense-support", type=int, default=0, help="surface samples added to the screen's environment-contact points")
    ap.add_argument("--sig", default="up", choices=["up", "angle"], help="--per-sig signature: vertical body axis after each action, or turn angle")
    ap.add_argument("--tag", default=""); ap.add_argument("--probe", action="store_true"); ap.add_argument("--list", action="store_true", help="ranked sequences only")
    ap.add_argument("--pick", default="", help="probe: comma-separated indices of the ranked list to screen")
    a = ap.parse_args(); t_start = time.time(); rng = np.random.default_rng(a.seed)
    a.depth = a.depth or DEPTH[a.task]
    name = "toolbox_" + a.toolbox; st = STUDENTS[name]; kinds = list(st["effectors"]); effs = [Effector(k) for k in kinds]
    obj = load_object(TASKS[a.task]["object"]); fx = student_fixtures(a.task, name, obj)
    out = REPO / "results" / "crt" / "runs" / a.task / name / f"{a.arm}_s{a.seed}{a.tag}"
    if not (a.probe or a.list):
        out.mkdir(parents=True, exist_ok=True)
    tj_f = CP.TEACH / a.task / "teacher.json"
    valid = tj_f.exists() and json.loads(tj_f.read_text())["eval"]["success"]
    teacher = CP.teacher_info(a.task) if valid else None
    if a.arm != "goal" and teacher is None:
        (out / "heldout.json").write_text(json.dumps(dict(summary=dict(success_rate=0.0, n=0, n_heldout=a.heldout, note="no valid teacher for this task"), rollouts=[], wall_clock_s=0.0)))
        print("HELDOUT", a.task, name, a.arm, "no valid teacher"); return
    use = {"goal": (), "roles": ("contact",), "subgoals": (), "traj": ("ref",), "all": ("contact", "ref")}[a.arm]
    p0, q0 = start_pose(a.task, obj); R0 = wxyz_to_R(q0)
    noisy = lambda noise, seed, info=None: start_pose(a.task, obj, noise=noise, seed=seed, fixtures=fx, info=info)
    # ---------------- 1. transition search over resting states
    t0 = time.time()
    seqs = PL.search(obj, p0, R0, fx, a.task, depth=a.depth, can_grasp=any(e.can_grasp for e in effs))
    ranked = PL.rank(seqs, a.arm, teacher); n_found = len(ranked)
    print("search: %d sequences reach the goal (%.1f s)" % (n_found, time.time() - t0), flush=True)
    if a.list:
        for i, s_ in enumerate(ranked[:60]):
            print("%3d  %s" % (i, PL.describe(s_)))
        return
    if a.pick:                                    # probe only: screen these entries of the ranked list
        ranked = [ranked[int(i)] for i in a.pick.split(",")]

    # ---------------- 2. allocation for every effector: a candidate needs a feasible contact per action from some effector
    # the screen's environment contacts come from obj.hull_pts (8 corners for a box): a box overhanging a fixture edge then
    # has no support along the edge and needs the robot to hold it up (the plate's overhang slide is LP-infeasible for every
    # effector). --dense-support n adds n dense surface samples to the screen's copy of the object (the search already uses them)
    obj_s = obj
    if a.dense_support:
        import copy
        obj_s = copy.copy(obj); D = PL.dense_pts(obj)
        obj_s.hull_pts = np.concatenate([obj.hull_pts, D[np.random.default_rng(0).choice(len(D), min(a.dense_support, len(D)), replace=False)]])

    import concurrent.futures as cf
    import multiprocessing as mp
    ex = cf.ProcessPoolExecutor(max_workers=max(1, min(a.workers, len(kinds))), mp_context=mp.get_context("spawn")) if len(kinds) > 1 else None

    def screen(seq):
        t_, pos, quat, segs = PL.program_path(seq, p0, R0)
        al = TC.allocate_all(obj_s, kinds, PL.make_ref(t_, pos, quat), segs, seq, fx, executor=ex)
        return al, all(any(len(al[k][j]) for k in kinds) for j in range(len(seq)))
    kept, screened, follow, sig_n, probe_log = [], 0, None, {}, []
    order = ([("follow", [CP.follow_action(teacher)])] if a.arm in ("traj", "all") else []) + [("search", s) for s in ranked[:a.max_screen]]
    for src, seq in order:
        if len([k for k in kept if k[2] == "search"]) >= a.k_seq and src == "search":
            break
        sg = signature_of(seq, a.sig)
        if src == "search" and a.per_sig and sig_n.get(sg, 0) >= a.per_sig:
            continue
        al, ok_ = screen(seq); screened += 1
        feas = {k: [len(al[k][j]) for j in range(len(seq))] for k in kinds}
        probe_log.append(dict(seq=PL.describe(seq), feasible=bool(ok_), n_contacts=feas,
                              best_lp={k: [round(min([c["lp"] for c in al[k][j]], default=np.inf), 3) for j in range(len(seq))] for k in kinds}))
        print("  screen %-90s %s  %s" % (PL.describe(seq)[:90], "OK " if ok_ else "-- ", "  ".join("%s %s" % (short(k), feas[k]) for k in kinds)), flush=True)
        if src == "follow":
            follow = dict(screened=True, feasible=bool(ok_), kept=bool(ok_))
        if ok_:
            kept.append((seq, al, src)); sig_n[sg] = sig_n.get(sg, 0) + 1
    if ex is not None:
        ex.shutdown()
    print("allocation: %d of %d screened sequences have feasible contacts" % (len(kept), screened), flush=True)
    log_search = dict(teacher=None if teacher is None else dict(types=teacher["types"], subgoals=teacher["subgoals"], phase_sigs=[list(map(list, s)) for s in teacher["phase_sigs"]]),
                      n_reaching_goal=n_found, n_screened=screened, candidates=[PL.describe(k[0]) for k in kept], fixtures=fx, effectors=kinds,
                      search_stats=dict(PL.LAST_SEARCH), screen=probe_log, options=dict(per_sig=a.per_sig, sig=a.sig, dense_support=a.dense_support,
                                                                                         k_seq=a.k_seq, n_val=a.n_val, keep=a.keep, w_switch=a.w_switch, min_changes=a.min_changes))
    if follow is not None:
        log_search["follow"] = follow
    if a.probe:
        print(json.dumps(probe_log, indent=1, default=float)); return
    if not kept:
        (out / "search.json").write_text(json.dumps(log_search, indent=1, default=float))
        (out / "heldout.json").write_text(json.dumps(dict(summary=dict(success_rate=0.0, n=0, n_heldout=a.heldout, note="no candidate with LP-feasible contacts"), rollouts=[], wall_clock_s=time.time() - t_start, n_rollouts=0)))
        print("HELDOUT", a.task, name, a.arm, "no feasible candidate"); return
    cfg = dict(object=TASKS[a.task]["object"], fixtures=fx, max_envs=a.max_envs)
    pool = TC.Pool(cfg, a.workers)
    # ---------------- 3. transition validation per (action, effector), deduplicated over shared prefixes
    # the screen's keyframes span the whole program, so a shared prefix can get other contacts in another sequence: the
    # contacts validated for a (prefix, effector) are the ones of its first sequence, and every sequence uses those
    jobs, meta, cands_of = [], [], {}
    for si, (seq, al, _) in enumerate(kept):
        pj, Rj = p0, R0
        for j, a_ in enumerate(seq):
            key = PL.describe(seq[:j + 1])
            Pp, Pq = a_["path"]; tt = np.arange(len(Pp)) / PL.NPTS; r1 = PL.make_ref(tt, Pp, Pq)
            for k in kinds:
                if (key, k) in cands_of:
                    continue
                cands_of[(key, k)] = al[k][j][:a.n_val]
                for ci, c in enumerate(cands_of[(key, k)]):
                    plan = PL.build_plan(PL.vec(PL.MU0, 1), [(0.0, float(tt[-1]))], [c], obj)
                    jobs.append(([(k, plan, [0])], {kk: r1[kk] for kk in ("t", "pos", "quat")}, (np.asarray(pj), R_to_wxyz(Rj)), 1000 + len(jobs)))
                    meta.append((key, k, ci, si, j, a_))
            pj, Rj = a_["p1"], a_["R1"]
    print("validation: %d rollouts" % len(jobs), flush=True)
    trs = pool.run(jobs) if jobs else []
    res, val_log = {}, []
    for (key, k, ci, si, j, a_), tr in zip(meta, trs):
        pe = tr["p"][-1].astype(float); Re = wxyz_to_R(tr["q"][-1].astype(float))
        dpos = float(np.linalg.norm(pe - a_["p1"])); dup = float(np.degrees(np.arccos(np.clip(Re.apply([0, 0, 1.0]) @ a_["R1"].apply([0, 0, 1.0]), -1, 1))))
        good = dpos < 0.04 and dup < 20 and tr["fail"] not in ("explosion", "fell")
        res.setdefault((key, k), []).append((bool(good), dpos, dup, tr["fail"] == "unsafe_force", ci))
        val_log.append(dict(seq=si, action=j, prefix=key, effector=k, contact=ci, type=a_["type"], end_pos_err_cm=100 * dpos, end_up_err_deg=dup, fail=tr["fail"],
                            validated=bool(good), fix_frac=float((np.linalg.norm(tr["W_sfix"][:, :3], axis=1) > 0.3).mean())))
        print("  val %-60s %-22s c%d  %5.1f cm %5.1f deg %-12s %s" % (key[-60:], k, ci, 100 * dpos, dup, tr["fail"], "OK" if good else "--"), flush=True)
    n_val = len(jobs)
    # effector assignment per sequence: validation cost per (action, effector) + switch penalty; the --keep best
    progs = []
    for si, (seq, al, src) in enumerate(kept):
        C = np.array([[TC.action_cost([r[:4] for r in res.get((PL.describe(seq[:j + 1]), k), [])]) for k in kinds] for j in range(len(seq))])
        t_, pos, quat, segs = PL.program_path(seq, p0, R0); ref = PL.make_ref(t_, pos, quat)
        for tot, asg in TC.assignments(C, a.keep, a.w_switch, a.min_changes):
            ks = [kinds[e] for e in asg]; contacts, vals = [], []
            for j, k in enumerate(ks):
                rr = res.get((PL.describe(seq[:j + 1]), k), [])
                ci = min(rr, key=TC.result_cost)[4]; contacts.append(cands_of[(PL.describe(seq[:j + 1]), k)][ci]); vals.append(any(r[0] for r in rr))
            progs.append(dict(seq=seq, si=si, kinds=ks, cost=tot, C=C.tolist(), segs=segs, ref=ref, contacts=contacts, validated=all(vals),
                              n_changes=sum(x != y for x, y in zip(ks[1:], ks[:-1])), desc=TC.describe(seq, ks, short)))
    progs.sort(key=lambda g: (g["cost"], g["si"]))
    live = progs[: a.k_seq * a.keep]
    for g in live:
        print("  candidate %.2f %s%s" % (g["cost"], g["desc"], "  (validated)" if g["validated"] else ""), flush=True)
    log_search["programs"] = [dict(desc=g["desc"], seq=g["si"], effectors=g["kinds"], cost=g["cost"], action_costs=g["C"], validated=g["validated"], n_changes=g["n_changes"]) for g in live]
    (out / "search.json").write_text(json.dumps(log_search, indent=1, default=float))
    (out / "validation.json").write_text(json.dumps(val_log, indent=1, default=float))
    if not live:
        (out / "heldout.json").write_text(json.dumps(dict(summary=dict(success_rate=0.0, n=0, n_heldout=a.heldout, note="no effector assignment (min_changes)"), rollouts=[],
                                                          wall_clock_s=time.time() - t_start, n_rollouts=n_val)))
        print("HELDOUT", a.task, name, a.arm, "no effector assignment"); pool.close(); return
    # ---------------- 4. CEM over the whole program (multi-stage rollouts)
    def job(x, b, start, seed):
        g = live[b]; plan = PL.build_plan(x, g["segs"], g["contacts"], obj)
        for sg_, c in zip(plan["segments"], g["contacts"]):
            sg_["eff"] = c["eff"]
        return (TC.split_stages(plan, g["kinds"]), {k: g["ref"][k] for k in ("t", "pos", "quat")}, start, seed)
    nb = len(live); first_success = cem_first = None
    pr = np.array([(3.0 if g["validated"] else 1.0) / (1 + i) for i, g in enumerate(live)]); pr /= pr.sum()
    mus = [PL.vec(PL.MU0, len(g["segs"])) for g in live]; sds = [PL.vec(PL.SD0, len(g["segs"])) for g in live]
    los = [PL.vec(PL.LO, len(g["segs"])) for g in live]; his = [PL.vec(PL.HI, len(g["segs"])) for g in live]
    all_s, log = [], []; best = (np.inf, None, None, None)
    for it in range(a.iters):
        bs = rng.choice(nb, size=a.pop, p=pr)
        X = [np.clip(mus[b] + sds[b] * rng.standard_normal(len(mus[b])), los[b], his[b]) for b in bs]
        if it == 0:
            for i in range(min(nb, a.pop)):
                bs[i] = i; X[i] = mus[i].copy()
        starts = [noisy(0.5, int(rng.integers(1 << 30))) for _ in range(a.pop)]
        trs = pool.run([job(X[i], bs[i], starts[i], int(rng.integers(1 << 30))) for i in range(a.pop)])
        res_ = [score(a.task, tr, obj, teacher, use) for tr in trs]
        Cc = np.array([r[0] for r in res_])
        for i, (c_, o_) in enumerate(res_):
            if o_["success"] and first_success is None:
                first_success = n_val + it * a.pop + i + 1; cem_first = it * a.pop + i + 1
            all_s.append((float(c_), X[i].copy(), int(bs[i])))
        el = np.argsort(Cc)[: a.elite]
        for b in range(nb):
            e = [i for i in el if bs[i] == b]
            if e:
                Xe = np.stack([X[i] for i in e]); mus[b] = 0.7 * Xe.mean(0) + 0.3 * mus[b]
                sds[b] = np.maximum(0.7 * Xe.std(0) + 0.3 * sds[b], 0.05 * (his[b] - los[b]))
        cnt = np.bincount(bs[el], minlength=nb) / len(el); pr = 0.6 * cnt + 0.4 * pr; pr = np.maximum(pr, 0.03); pr /= pr.sum()
        i = int(np.argmin(Cc))
        if Cc[i] < best[0]:
            best = (float(Cc[i]), X[i].copy(), int(bs[i]), res_[i][1])
        log.append(dict(iter=it, cost=Cc.tolist(), seq=bs.tolist(), success=[r[1]["success"] for r in res_], goal_success=[r[1]["goal_success"] for r in res_],
                        fail=[r[1]["fail"] for r in res_], n_changes=[tr["n_changes"] for tr in trs], role_sim=[r[1].get("role_sim") for r in res_], best=best[0]))
        print("iter %d best %.2f succ %d/%d fails %s  (best: %s, prog %d)" % (it, best[0], sum(r[1]["success"] for r in res_), a.pop, [r[1]["fail"] for r in res_],
              {k: (round(v, 2) if isinstance(v, float) else v) for k, v in best[3]["eval"].items()}, best[2]), flush=True)
    # robust selection: the --robust best samples on the same 3 noisy starts (common random numbers)
    all_s.sort(key=lambda r: r[0]); cand = all_s[: a.robust]
    rs_starts = [noisy(1.0, 5 * 10 ** 5 + k) for k in range(3)]
    trs = pool.run([job(x, b, rs_starts[k], 77 + k) for (_, x, b) in cand for k in range(3)])
    rc = np.array([score(a.task, tr, obj, teacher, use)[0] for tr in trs]).reshape(len(cand), 3).mean(1)
    j = int(np.argmin(rc)); x_b, b_b = cand[j][1], cand[j][2]; g_b = live[b_b]
    n_search = pool.n
    # ---------------- held-out starts (+-1 cm, +-5 deg) and the nominal trace
    hinfo = [{} for _ in range(a.heldout)]; hstarts = [noisy(1.0, 10 ** 6 + k, hinfo[k]) for k in range(a.heldout)]
    trs = pool.run([job(x_b, b_b, hstarts[k], 10 ** 6 + k) for k in range(a.heldout)] + [job(x_b, b_b, (p0, q0), 0)])
    pool.close()
    H = [score(a.task, tr, obj, teacher, use)[1] for tr in trs[:-1]]; nom = score(a.task, trs[-1], obj, teacher, use)[1]
    for h, tr, (sp, sq), inf in zip(H, trs[:-1], hstarts, hinfo):
        h.update(start_p=np.asarray(sp).tolist(), start_q=np.asarray(sq).tolist(), start_clearance_mm=inf["clearance_mm"], start_draws=inf["draws"],
                 changes=tr["changes"], n_changes=tr["n_changes"], duration_s=tr["duration_s"])
    mean = lambda k: float(np.mean([h.get(k, np.nan) for h in H])) if teacher else None
    tf = [h["tfix_frac"] for h in H if h.get("tfix_frac") is not None]
    ch = [c for h in H for c in h["changes"]]
    z = trs[-1]
    np.savez_compressed(out / "best_trace.npz", **{k: v for k, v in z.items() if isinstance(v, np.ndarray)}, fail=z["fail"], ref_t=g_b["ref"]["t"], ref_pos=g_b["ref"]["pos"],
                        ref_quat=g_b["ref"]["quat"], changes=json.dumps(z["changes"], default=float))
    summ = dict(success_rate=float(np.mean([h["success"] for h in H])), n=len(H), n_success=int(sum(h["success"] for h in H)),
                n_goal_success=int(sum(h["goal_success"] for h in H)), success_def="v2: goal at rest, no explosion / fall / unsafe_force; tool change: object at rest",
                fix_frac=float(np.mean([h["fix_frac"] for h in H])), tfix_frac=float(np.mean(tf)) if tf else None,
                role_sim=mean("role_sim"), ref_pos_cm=mean("ref_pos_cm"), ref_rot_deg=mean("ref_rot_deg"),
                ref_final_pos_cm=mean("ref_final_pos_cm"), ref_final_rot_deg=mean("ref_final_rot_deg"),
                rollouts_search=n_search, rollouts_to_first_success=first_success, cem_rollouts_to_first_success=cem_first, validation_rollouts=n_val,
                start_clearance_min_mm=min([i["clearance_mm"] for i in hinfo if i["clearance_mm"] is not None], default=None),
                effectors=g_b["kinds"], tool_changes_planned=g_b["n_changes"], tool_changes_mean=float(np.mean([h["n_changes"] for h in H])),
                not_at_rest=int(sum(h["fail"] == "not_at_rest" for h in H)), handover_drift_max_mm=max([c.get("drift_mm", 0.0) for c in ch], default=None),
                handover_speed_max=max([c["v"] for c in ch], default=None), duration_s=float(np.mean([h["duration_s"] for h in H])), t_change_s=TC.T_CHANGE)
    stages = [dict(effector=k, actions=acts, plan=p_) for k, p_, acts in job(x_b, b_b, (p0, q0), 0)[0]]
    best_plan = PL.build_plan(x_b, g_b["segs"], g_b["contacts"], obj)
    for sg_, c in zip(best_plan["segments"], g_b["contacts"]):
        sg_["eff"] = c["eff"]
    (out / "cem.json").write_text(json.dumps(dict(log=log, robust=dict(costs=rc.tolist(), chosen=j)), default=float))
    (out / "best.json").write_text(json.dumps(dict(plan=best_plan, stages=stages, sequence=g_b["desc"], seq_index=g_b["si"], validated=g_b["validated"], effectors=g_b["kinds"],
                                                   contacts=g_b["contacts"], nominal=nom, nominal_changes=z["changes"], fixtures=fx, student=dict(st, name=name), task=a.task, arm=a.arm,
                                                   t_change_s=TC.T_CHANGE), indent=1, default=float))
    (out / "heldout.json").write_text(json.dumps(dict(summary=summ, rollouts=H, wall_clock_s=time.time() - t_start), indent=1, default=float))
    print("HELDOUT", a.task, name, a.arm, json.dumps(summ, default=float), "sequence", g_b["desc"], "%.0f s" % (time.time() - t_start), flush=True)


if __name__ == "__main__":
    main()
