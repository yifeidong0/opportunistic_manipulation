"""Plan one student strategy for one contact-role benchmark task and evaluate it on held-out starts.

  python scripts/crt/plan.py --task box_tip --student push_stop --arm goal --seed 0 [--pop 16 --iters 5 --workers 4]

Arms (what the planner gets from the teacher; the goal is always given and always dominates the cost):
  goal      nothing
  roles     the teacher's sequence of contact-role phases (ranking prior + J_contact)
  subgoals  the teacher's resting key states (ranking prior only)
  traj      the teacher's object trajectory as a soft cost (J_ref, DTW on the moving parts) and as a candidate path to follow
            with a reserved slot: screened first, kept (as candidate 0) if its contacts are LP-feasible, the other k_seq - 1
            slots from the goal ranking; otherwise all k_seq from the ranking (search.json "follow": screened / feasible / kept)
  all       roles + subgoals + traj
Physics-teacher arms (hypothesis C, bdex.crt.teacher_physics): object-environment constraints, transition conditions, hand
wrench and force redistribution extracted from the teacher demonstration (the same code on the student rollouts):
  constraints  ranking by the planned pivot / support geometry (object frame) vs the teacher's + LP contact allocation biased
               toward the teacher's line of action and force direction (object frame)
  wrench       + CEM term 0.5 * 3 * (1 - sim_wrench): hand force direction and environment weight share over progress
  transitions  + CEM term 0.5 * 3 * (1 - sim_transitions): object state (tilt, COM margin) at the mode changes
  physics      constraints + wrench + transitions (the two CEM terms averaged: at most 1.5, as J_contact)
Every run logs the physics similarities of its held-out rollouts (heldout.json phys_*; existing arms unchanged otherwise).
Success = goal reached at rest without explosion / fall and without a sustained unsafe force (goal_success: force ignored).
Noisy starts (CEM, robust selection, held-out) are rejection-sampled to >= 1 mm clearance from every fixture the object
does not rest on. Robust-selection and held-out seeds are fixed, so every arm of a student gets the same starts there; CEM
seeds come from the run's rng, whose stream depends on the candidate set, so CEM starts are not paired across arms.
Outputs results/crt/runs/<task>/<student>/<arm>_s<seed>/{search,validation,cem,best,heldout}.json, best_trace.npz.

Pipeline ablations (--ablate; default none = the full pipeline; tag the run, e.g. --tag _abl_no_lp):
  no_search  no transition search: one action straight from the start to the goal pose (planner.direct: slerp + linear path,
             each pose resting on its support), its push (/ grasp) variant the only candidate(s)
  no_lp      robot contacts without the wrench LP (planner.allocate_geom: geometry-feasible contacts ranked by how well the
             push direction matches the action's motion direction, ties in random order)
  no_val     no transition validation: contact 0 of every action, sequence prior from the ranking only
  no_cem     no CEM: the parameter means of the candidates (prior order) and random draws N(mu, sd) of prior-drawn candidates,
             5 in all, go to the same robust selection (5 x 3) and held-out starts
Every run logs in heldout.json's summary the wall clock per stage (stage_s: setup, search, allocation, pool_start, validation,
cem, robust, heldout, total) and the rollouts per stage (stage_rollouts; heldout includes the nominal trace). The coarse
role-phase sequence of every validation and CEM rollout is saved (validation.json / cem.json "phases": contact-mode diversity).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from bdex.crt import planner as PL
from bdex.crt import teacher_physics as TP
from bdex.crt.modes import signature, stored_frames, track_contacts
from bdex.crt.student import STUDENTS, Pool, phase_signatures, role_signatures, score, student_fixtures
from bdex.crt.tasks import TASKS, base_task, start_pose
from bdex.gct.effectors import Effector
from bdex.gct.motion import R_to_wxyz, wxyz_to_R
from bdex.gct.objects import REPO, load_object

TEACH = REPO / "results" / "crt" / "teachers"
ABLATE = ("none", "no_search", "no_lp", "no_val", "no_cem")


def resting_subgoals(t, z, sigs, v_max=0.03, w_max=0.1, d_pos=0.02, d_rot=0.2):
    """Teacher resting key states [(p, q)]: the object at rest (|v| < v_max m/s and |w| < w_max rad/s) at the end of each
    phase without hand contact and at the end of the demo. A rest within d_pos (m) and d_rot (rad) of the previous one is the
    same rest and replaces it (the later state is the settled one); rests at the start pose are dropped."""
    from bdex.crt.modes import phases
    idx = [ph["i1"] for ph in phases(t, sigs) if not any(g == "manip" for g, _ in ph["sig"])] + [len(t) - 1]
    same = lambda p1, q1, p2, q2: np.linalg.norm(np.asarray(p1) - p2) <= d_pos and (wxyz_to_R(q1) * wxyz_to_R(q2).inv()).magnitude() <= d_rot
    sub = []
    for i in idx:
        if np.linalg.norm(z["v"][i]) >= v_max or np.linalg.norm(z["w"][i]) >= w_max:
            continue
        if sub and same(sub[-1][0], sub[-1][1], z["p"][i], z["q"][i]):
            sub.pop()
        sub.append((z["p"][i].tolist(), z["q"][i].tolist()))
    return [(p_, q_) for p_, q_ in sub if not same(p_, q_, z["p"][0], z["q"][0])]


def teacher_info(task, relabel=True):
    """Teacher phase signatures, abstract actions, resting subgoals and object path. relabel: the contacts are classified by
    the students' code path (modes.track_contacts: the same velocity estimator on the demonstration's object poses and the
    stored hand-link body velocities, which bdex.crt.teacher.hand_velocities computes when contacts.json has none);
    False: the roles stored in contacts.json as they are (v1)."""
    d = TEACH / task
    z = np.load(d / "demo.npz"); cts = json.loads((d / "contacts.json").read_text())
    if relabel:
        if any(c["group"] == "manip" and "vb" not in c for fr in cts for c in fr):    # not relabelled yet (scripts/crt/relabel_teachers.py)
            from bdex.crt.teacher import hand_velocities
            cts = hand_velocities(z, cts)
        cts = track_contacts(z["t"].astype(float), z["p"].astype(float), z["q"].astype(float), stored_frames(cts), load_object(TASKS[task]["object"]))
    return teacher_summary(z, cts)


def teacher_summary(z, cts):
    """teacher_info from demo.npz arrays z and classified contacts per frame (dicts with group, role)."""
    t = z["t"].astype(float); sigs = [signature(c) for c in cts]
    ps = phase_signatures(t, sigs)
    # abstract action per manipulation phase from the object's motion: rotation > 25 deg with an environment contact = pivot,
    # without one (in the air) = carry, translation > 2 cm = slide
    from bdex.crt.modes import phases as _phases
    types, eps = [], []
    for ph in _phases(t, sigs):                 # contact episodes: consecutive phases with the hand on the object
        if "manip" in dict(ph["sig"]):
            if eps and eps[-1][1] == ph["i0"] - 1:
                eps[-1][1] = ph["i1"]
            else:
                eps.append([ph["i0"], ph["i1"]])
    for i, j in eps:
        rot = float(np.degrees((wxyz_to_R(z["q"][j]) * wxyz_to_R(z["q"][i]).inv()).magnitude())); dp = float(np.linalg.norm(z["p"][j] - z["p"][i]))
        env = np.mean([any(c["group"] != "manip" for c in cts[k]) for k in range(i, j + 1)]) > 0.5
        if rot > 25:
            types.append("pivot" if env else "carry")
        elif dp > 0.02:
            types.append("slide" if env else "carry")
    merged = types                              # one abstract action per contact episode
    sub = resting_subgoals(t, z, sigs)
    from bdex.gct.reference import _trim, continuous_quat
    sl = _trim(t, z["p"], z["q"])
    T = dict(t=t[sl] - t[sl][0], pos=z["p"][sl].astype(float), quat=continuous_quat(z["q"][sl].astype(float)), modes=np.zeros((sl.stop - sl.start, 3), int), W=np.zeros((sl.stop - sl.start, 6)))
    return dict(phase_sigs=ps, types=merged, subgoals=sub, T=T)


def follow_action(teacher):
    """The teacher's object path (moving part) as one candidate action for the student (traj / all arms)."""
    T = teacher["T"]; tt = np.arange(0, T["t"][-1], 1.0 / PL.NPTS)
    from scipy.spatial.transform import Slerp
    pos = np.stack([np.interp(tt, T["t"], T["pos"][:, k]) for k in range(3)], 1)
    q = R_to_wxyz(Slerp(T["t"], wxyz_to_R(T["quat"]))(tt))
    return PL.Action(type="follow", path=(pos, q), p1=pos[-1], R1=wxyz_to_R(q[-1]), kind="push")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True); ap.add_argument("--student", required=True)
    ap.add_argument("--arm", default="goal", choices=["goal", "roles", "subgoals", "traj", "all"] + list(TP.ARMS)); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--pop", type=int, default=16); ap.add_argument("--iters", type=int, default=5); ap.add_argument("--elite", type=int, default=4)
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--heldout", type=int, default=12); ap.add_argument("--depth", type=int, default=0, help="search depth (0: per task, see DEPTH)")
    ap.add_argument("--k-seq", type=int, default=4); ap.add_argument("--tag", default="")
    ap.add_argument("--ablate", default="none", choices=ABLATE, help="pipeline ablation (none: the full pipeline; see the docstring)")
    ap.add_argument("--design", default="", help="design JSON (bdex.crt.design): effector + parametric fixtures; --student names the run")
    ap.add_argument("--screen-only", action="store_true", help="stop after transition validation and write screen.json (design screen)")
    ap.add_argument("--sphere-frame", action="store_true", help="oct29: plan and execute a sphere's contacts in a non-rolling frame (planner.SPHERE_FIXED_FRAME)")
    a = ap.parse_args(); t_start = time.time(); rng = np.random.default_rng(a.seed)
    PL.SPHERE_FIXED_FRAME = a.sphere_frame
    TS, NR, tic = {}, dict(validation=0, cem=0, robust=0, heldout=0), [t_start]

    def lap(stage):                                     # wall clock of the stage that ends now
        TS[stage] = TS.get(stage, 0.0) + time.time() - tic[0]; tic[0] = time.time()

    def stages():                                       # heldout.json summary keys: per-stage wall clock and rollouts
        return dict(ablate=a.ablate, stage_s=dict({k: round(v, 2) for k, v in TS.items()}, total=round(time.time() - t_start, 2)),
                    stage_rollouts=dict(NR, total=sum(NR.values())))

    def phases_of(tr, o=None):                          # coarse role-phase sequence of a rollout (score's, if it made one)
        if o is not None and "phases" in o:
            return o["phases"]
        return [list(map(list, s)) for s in phase_signatures(tr["t"].astype(float), role_signatures(tr, obj))]
    a.depth = a.depth or dict(box_tip=3, box_flip=3, box_turn_air=3, ball_stairs=2, tile_slot=4, plate_flip=3, bar_insert=3)[base_task(a.task)]
    obj = load_object(TASKS[a.task]["object"])
    if a.design:                                        # oct29 design: effector + parametric fixtures (bdex.crt.design)
        from bdex.crt import design as DS
        did, dsg = DS.load(a.design); st = DS.student_of(did, dsg); fx = DS.build_fixtures(a.task, dsg, obj)
    else:
        st = STUDENTS[a.student]; fx = student_fixtures(a.task, a.student, obj)
    eff = Effector(st["effector"])
    out = REPO / "results" / "crt" / "runs" / a.task / a.student / f"{a.arm}_s{a.seed}{a.tag}"; out.mkdir(parents=True, exist_ok=True)
    tj_f = TEACH / a.task / "teacher.json"
    valid = tj_f.exists() and json.loads(tj_f.read_text())["eval"]["success"]       # only a demonstration that reaches the goal
    teacher = teacher_info(a.task) if valid else None
    TP.attach(teacher, a.task, a.arm)                                               # physics description (hypothesis C)
    if a.arm != "goal" and teacher is None:
        (out / "heldout.json").write_text(json.dumps(dict(summary=dict(success_rate=0.0, n=0, n_heldout=a.heldout, note="no valid teacher for this task", **stages()), rollouts=[], wall_clock_s=0.0)))
        print("HELDOUT", a.task, a.student, a.arm, "no valid teacher"); return
    use = {"goal": (), "roles": ("contact",), "subgoals": (), "traj": ("ref",), "all": ("contact", "ref"), **{k: v["use"] for k, v in TP.ARMS.items()}}[a.arm]
    p0, q0 = start_pose(a.task, obj); R0 = wxyz_to_R(q0)
    noisy = lambda noise, seed, info=None: start_pose(a.task, obj, noise=noise, seed=seed, fixtures=fx, info=info)   # >= 1 mm clear
    # ---------------- 1. transition search over resting states
    lap("setup"); t0 = time.time()
    seqs = (PL.direct if a.ablate == "no_search" else PL.search)(obj, p0, R0, fx, a.task, depth=a.depth, can_grasp=eff.can_grasp)
    ranked = TP.rank(seqs, a.arm, teacher, obj, fx) if a.arm in TP.ARMS else PL.rank(seqs, a.arm, teacher); n_found = len(ranked)
    print("search: %d sequences reach the goal (%.1f s)" % (n_found, time.time() - t0), flush=True)
    lap("search")
    arng = np.random.default_rng(10 ** 4 + a.seed)     # no_lp tie-breaks: own stream, the run's rng stays as in the full pipeline

    def screen(seq):
        t_, pos, quat, segs = PL.program_path(seq, p0, R0)
        bias = TP.alloc_bias(teacher, a.arm, pos, quat, segs)                      # None outside the constraints / physics arms
        if a.ablate == "no_lp":
            cands, _ = PL.allocate_geom(obj, eff, PL.make_ref(t_, pos, quat), segs, seq, fx, rng=arng)
        else:
            cands, _ = PL.allocate(obj, eff, PL.make_ref(t_, pos, quat), segs, seq, fx, bias=bias)
        if bias is not None:
            bias_log.append(dict(seq=PL.describe(seq), actions=bias.log))
        return cands, all(len(c) for c in cands)
    # contact-role allocation as a filter: down the ranked list, keep the first k_seq sequences whose every action has an
    # LP- and geometry-feasible robot contact (at most 12 screened). traj / all: the teacher's path has a reserved slot
    # (screened first; if feasible it is candidate 0 and the list fills k_seq - 1 slots), so it is never ranked out
    kept, screened, follow, bias_log = [], 0, None, []
    if a.arm in ("traj", "all"):
        fseq = [follow_action(teacher)]; cands, ok_ = screen(fseq); screened += 1
        follow = dict(screened=True, feasible=bool(ok_), kept=bool(ok_))
        if ok_:
            kept.append((fseq, cands))
    for seq in ranked[:12]:
        if len(kept) >= a.k_seq:
            break
        cands, ok_ = screen(seq); screened += 1
        if ok_:
            kept.append((seq, cands))
    seqs = [k[0] for k in kept]; alloc_cache = [k[1] for k in kept]
    print("allocation: %d of %d screened sequences have feasible contacts: %s%s" % (len(seqs), screened, " | ".join(PL.describe(s) for s in seqs),
                                                                                 "" if follow is None else "  (follow %s)" % follow), flush=True)
    lap("allocation")
    cfg = dict(object=TASKS[a.task]["object"], fixtures=fx, effector=st["effector"])
    pool = Pool(cfg, a.workers); pool.warm(); lap("pool_start")
    first_success = cem_first = None
    log_search = dict(teacher=None if teacher is None else dict(types=teacher["types"], subgoals=teacher["subgoals"], phase_sigs=[list(map(list, s)) for s in teacher["phase_sigs"]]),
                      n_reaching_goal=n_found, n_screened=screened, candidates=[PL.describe(s) for s in seqs], fixtures=fx,
                      search_stats=dict(PL.LAST_SEARCH), ablate=a.ablate)           # nodes, states expanded, cut by max_nodes
    if follow is not None:
        log_search["follow"] = follow                   # n_reaching_goal counts search sequences only (v1: + follow)
    if a.arm in TP.ARMS:
        log_search.update(teacher_phys=TP.compact(teacher["phys"]), constraint_dist=TP.rank_log(seqs, teacher, obj, fx), alloc_bias=bias_log)
    # ---------------- 2.-3. contact-role allocation (LP) and transition validation (short rollouts)
    progs, val_log = [], []
    jobs, meta = [], []
    for si, seq in enumerate(seqs):
        t_, pos, quat, segs = PL.program_path(seq, p0, R0)
        ref = PL.make_ref(t_, pos, quat)
        cands = alloc_cache[si]
        progs.append(dict(seq=seq, ref=ref, segs=segs, cands=cands))
        pj, Rj = p0, R0
        for j, (a_, cs) in enumerate(zip(seq, cands)):
            Pp, Pq = a_["path"]; tt = np.arange(len(Pp)) / PL.NPTS
            r1 = PL.make_ref(tt, Pp, Pq)
            for ci, c in enumerate(cs):
                x0 = PL.vec(PL.MU0, 1)
                plan = PL.build_plan(x0, [(0.0, float(tt[-1]))], [c], obj)
                jobs.append((plan, {k: r1[k] for k in ("t", "pos", "quat")}, (np.asarray(pj), R_to_wxyz(Rj)), 1000 + len(jobs)))
                meta.append((si, j, ci, a_))
            pj, Rj = a_["p1"], a_["R1"]
    if a.ablate == "no_val":                            # no transition check: contact 0 of every action, ranking prior only
        jobs, meta = [], []
    trs = pool.run(jobs) if jobs else []
    ok = {}
    for (si, j, ci, a_), tr in zip(meta, trs):
        pe = tr["p"][-1].astype(float); Re = wxyz_to_R(tr["q"][-1].astype(float))
        dpos = float(np.linalg.norm(pe - a_["p1"])); dup = float(np.degrees(np.arccos(np.clip(Re.apply([0, 0, 1.0]) @ a_["R1"].apply([0, 0, 1.0]), -1, 1))))
        good = dpos < 0.04 and dup < 20 and tr["fail"] not in ("explosion", "fell")
        val_log.append(dict(seq=si, action=j, contact=ci, type=a_["type"], end_pos_err_cm=100 * dpos, end_up_err_deg=dup, fail=tr["fail"], validated=bool(good),
                            fix_frac=float((np.linalg.norm(tr["W_sfix" if "W_sfix" in tr else "W_fixture"][:, :3], axis=1) > 0.3).mean()),
                            phases=phases_of(tr)))
        if good and (si, j) not in ok:
            ok[(si, j)] = ci
    n_val = len(jobs); NR["validation"] = n_val
    for si, pg in enumerate(progs):
        pg["chosen"] = [ok.get((si, j), 0) for j in range(len(pg["seq"]))]
        pg["validated"] = all((si, j) in ok for j in range(len(pg["seq"]))) and all(len(c) for c in pg["cands"])
        pg["feasible"] = all(len(c) for c in pg["cands"])
    print("validation: %d rollouts; validated sequences %s" % (n_val, [pg["validated"] for pg in progs]), flush=True)
    log_search["student"] = st
    (out / "search.json").write_text(json.dumps(log_search, indent=1, default=float))
    (out / "validation.json").write_text(json.dumps(val_log, indent=1, default=float))
    lap("validation")
    if a.screen_only:                                   # design screen: physics-only score, no CEM
        frac = [np.mean([(si, j) in ok for j in range(len(pg["seq"]))]) if pg["feasible"] else 0.0 for si, pg in enumerate(progs)]
        best_i = int(np.argmax([2 * pg["validated"] + f_ - 0.05 * len(pg["seq"]) for pg, f_ in zip(progs, frac)])) if progs else None
        sc = -1.0 if not n_found else (-0.5 if not progs else float(2 * progs[best_i]["validated"] + frac[best_i] - 0.05 * len(progs[best_i]["seq"])))
        (out / "screen.json").write_text(json.dumps(dict(task=a.task, student=a.student, design=st.get("design"), score=sc, n_reaching_goal=n_found,
                                                         n_screened=screened, n_feasible=len(progs), validated=[pg["validated"] for pg in progs],
                                                         frac_validated=[float(f_) for f_ in frac], candidates=[PL.describe(pg["seq"]) for pg in progs],
                                                         rollouts=n_val, fixtures=fx, **stages()), indent=1, default=float))
        print("SCREEN", a.task, a.student, "score %.2f" % sc, flush=True); pool.close(); return
    live = [pg for pg in progs if pg["feasible"]]
    if not live:
        (out / "heldout.json").write_text(json.dumps(dict(summary=dict(success_rate=0.0, n=0, n_heldout=a.heldout, note="no candidate with LP-feasible contacts" + (" (direct path misses the goal)" if a.ablate == "no_search" and not n_found else ""), **stages()), rollouts=[], wall_clock_s=time.time() - t_start, n_rollouts=n_val)))
        print("HELDOUT", a.task, a.student, a.arm, "no feasible candidate"); pool.close(); return
    # prior over sequences: validated first, then rank order
    pr = np.array([(3.0 if pg["validated"] else 1.0) / (1 + i) for i, pg in enumerate(live)]); pr /= pr.sum()
    # ---------------- 4. CEM over the whole program
    nb = len(live)
    mus = [PL.vec(PL.MU0, len(pg["segs"])) for pg in live]; sds = [PL.vec(PL.SD0, len(pg["segs"])) for pg in live]
    los = [PL.vec(PL.LO, len(pg["segs"])) for pg in live]; his = [PL.vec(PL.HI, len(pg["segs"])) for pg in live]
    contacts = [[pg["cands"][j][pg["chosen"][j]] for j in range(len(pg["segs"]))] for pg in live]
    st0 = (p0, q0); all_s, log = [], []
    best = (np.inf, None, None, None)
    for it in range(0 if a.ablate == "no_cem" else a.iters):
        bs = rng.choice(nb, size=a.pop, p=pr)
        X = [np.clip(mus[b] + sds[b] * rng.standard_normal(len(mus[b])), los[b], his[b]) for b in bs]
        if it == 0:
            for i in range(min(nb, a.pop)):
                bs[i] = i; X[i] = mus[i].copy()
        plans = [PL.build_plan(X[i], live[bs[i]]["segs"], contacts[bs[i]], obj) for i in range(a.pop)]
        starts = [noisy(0.5, int(rng.integers(1 << 30))) for _ in range(a.pop)]
        trs = pool.run([(plans[i], {k: live[bs[i]]["ref"][k] for k in ("t", "pos", "quat")}, starts[i], int(rng.integers(1 << 30))) for i in range(a.pop)])
        res = [TP.score(a.task, tr, obj, teacher, use, fx) for tr in trs]
        C = np.array([r[0] for r in res])
        for i, (c_, o_) in enumerate(res):
            if o_["success"] and first_success is None:
                first_success = n_val + it * a.pop + i + 1; cem_first = it * a.pop + i + 1     # with / without validation
            all_s.append((float(c_), X[i].copy(), int(bs[i])))
        el = np.argsort(C)[: a.elite]
        for b in range(nb):
            e = [i for i in el if bs[i] == b]
            if e:
                Xe = np.stack([X[i] for i in e]); mus[b] = 0.7 * Xe.mean(0) + 0.3 * mus[b]
                sds[b] = np.maximum(0.7 * Xe.std(0) + 0.3 * sds[b], 0.05 * (his[b] - los[b]))
        cnt = np.bincount(bs[el], minlength=nb) / len(el); pr = 0.6 * cnt + 0.4 * pr; pr = np.maximum(pr, 0.03); pr /= pr.sum()
        i = int(np.argmin(C))
        if C[i] < best[0]:
            best = (float(C[i]), X[i].copy(), int(bs[i]), res[i][1])
        log.append(dict(iter=it, cost=C.tolist(), seq=bs.tolist(), success=[r[1]["success"] for r in res], goal_success=[r[1]["goal_success"] for r in res], fail=[r[1]["fail"] for r in res],
                        role_sim=[r[1].get("role_sim") for r in res], best=best[0], phases=[phases_of(tr, r[1]) for tr, r in zip(trs, res)], **TP.log_fields(res)))
        print("iter %d best %.2f succ %d/%d  (best: %s, seq %d)" % (it, best[0], sum(r[1]["success"] for r in res), a.pop,
              {k: (round(v, 2) if isinstance(v, float) else v) for k, v in best[3]["eval"].items()}, best[2]), flush=True)
    NR["cem"] = a.pop * len(log)
    if a.ablate == "no_cem":                            # no refinement: the means in prior order, then N(mu, sd) draws, 5 in all
        all_s = [(float(r_), mus[b].copy(), int(b)) for r_, b in enumerate(np.argsort(-pr, kind="stable")[:5])]
        while len(all_s) < 5:
            b = int(rng.choice(nb, p=pr)); all_s.append((float(len(all_s)), np.clip(mus[b] + sds[b] * rng.standard_normal(len(mus[b])), los[b], his[b]), b))
    lap("cem")
    # robust selection: the 5 best samples on the same 3 noisy starts (common random numbers)
    all_s.sort(key=lambda r: r[0]); cand = all_s[:5]
    rs_starts = [noisy(1.0, 5 * 10 ** 5 + k) for k in range(3)]
    jobs = []
    for ci, (_, x, b) in enumerate(cand):
        for k in range(3):
            jobs.append((PL.build_plan(x, live[b]["segs"], contacts[b], obj), {kk: live[b]["ref"][kk] for kk in ("t", "pos", "quat")}, rs_starts[k], 77 + k))
    trs = pool.run(jobs); NR["robust"] = len(jobs)
    rs = [TP.score(a.task, tr, obj, teacher, use, fx) for tr in trs]; rc = np.array([r[0] for r in rs]).reshape(len(cand), 3).mean(1)
    robust_first = next((i + 1 for i, r in enumerate(rs) if r[1]["success"]), None)
    rob_log = dict(success=[r[1]["success"] for r in rs], goal_success=[r[1]["goal_success"] for r in rs], phases=[phases_of(tr, r[1]) for tr, r in zip(trs, rs)])
    j = int(np.argmin(rc)); x_b, b_b = cand[j][1], cand[j][2]
    best_plan = PL.build_plan(x_b, live[b_b]["segs"], contacts[b_b], obj); ref_b = {k: live[b_b]["ref"][k] for k in ("t", "pos", "quat")}
    n_search = pool.n; lap("robust")
    # ---------------- held-out starts (+-1 cm, +-5 deg) and the nominal trace
    hinfo = [{} for _ in range(a.heldout)]; hstarts = [noisy(1.0, 10 ** 6 + k, hinfo[k]) for k in range(a.heldout)]
    trs = pool.run([(best_plan, ref_b, hstarts[k], 10 ** 6 + k) for k in range(a.heldout)] + [(best_plan, ref_b, (p0, q0), 0)])
    pool.close(); NR["heldout"] = a.heldout + 1
    H = [TP.score(a.task, tr, obj, teacher, use, fx)[1] for tr in trs[:-1]]; nom = TP.score(a.task, trs[-1], obj, teacher, use, fx)[1]
    phys = TP.annotate(H, trs, obj, teacher, fx); TP.annotate([nom], trs[-1:], obj, teacher, fx)     # physics similarities, every arm (logged)
    for h, (sp, sq), inf in zip(H, hstarts, hinfo):     # the start actually used (render_student replays it)
        h.update(start_p=np.asarray(sp).tolist(), start_q=np.asarray(sq).tolist(), start_clearance_mm=inf["clearance_mm"], start_draws=inf["draws"])
    mean = lambda k: float(np.mean([h.get(k, np.nan) for h in H])) if teacher else None
    tf = [h["tfix_frac"] for h in H if h.get("tfix_frac") is not None]
    np.savez_compressed(out / "best_trace.npz", **{k: v for k, v in trs[-1].items() if isinstance(v, np.ndarray)}, fail=trs[-1]["fail"], ref_t=ref_b["t"], ref_pos=ref_b["pos"], ref_quat=ref_b["quat"])
    summ = dict(success_rate=float(np.mean([h["success"] for h in H])), n=len(H), n_success=int(sum(h["success"] for h in H)),
                n_goal_success=int(sum(h["goal_success"] for h in H)), success_def="v2: goal at rest, no explosion / fall / unsafe_force",
                fix_frac=float(np.mean([h["fix_frac"] for h in H])), tfix_frac=float(np.mean(tf)) if tf else None,
                role_sim=mean("role_sim"), ref_pos_cm=mean("ref_pos_cm"), ref_rot_deg=mean("ref_rot_deg"),
                ref_final_pos_cm=mean("ref_final_pos_cm"), ref_final_rot_deg=mean("ref_final_rot_deg"),
                rollouts_search=n_search, rollouts_to_first_success=first_success, cem_rollouts_to_first_success=cem_first, validation_rollouts=n_val,
                start_clearance_min_mm=min([i["clearance_mm"] for i in hinfo if i["clearance_mm"] is not None], default=None),
                robust_rollouts_to_first_success=robust_first,      # _any: validation + CEM (+ robust if CEM had none; no_cem)
                rollouts_to_first_success_any=first_success if first_success is not None else (n_val + NR["cem"] + robust_first if robust_first else None), **phys)
    lap("heldout"); summ.update(stages())
    (out / "cem.json").write_text(json.dumps(dict(log=log, robust=dict(costs=rc.tolist(), chosen=j, **rob_log)), default=float))
    (out / "best.json").write_text(json.dumps(dict(plan=best_plan, sequence=PL.describe(live[b_b]["seq"]), seq_index=b_b, validated=live[b_b]["validated"],
                                                   contacts=contacts[b_b], nominal=nom, fixtures=fx, student=st, task=a.task, arm=a.arm), indent=1, default=float))
    (out / "heldout.json").write_text(json.dumps(dict(summary=summ, rollouts=H, wall_clock_s=time.time() - t_start), indent=1, default=float))
    print("HELDOUT", a.task, a.student, a.arm, json.dumps(summ, default=float), "sequence", PL.describe(live[b_b]["seq"]), "%.0f s" % (time.time() - t_start), flush=True)


if __name__ == "__main__":
    main()
