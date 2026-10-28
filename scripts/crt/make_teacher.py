"""Oracle teacher for one task: CEM over the program parameters (robust over noisy starts), then the nominal demonstration
is recorded, abstracted into contact-role phases and saved; optionally the video is rendered.

  python scripts/crt/make_teacher.py box_tip [--iters 4 --pop 12 --workers 4] [--video]
  python scripts/crt/make_teacher.py box_tip --reuse --timing fast --video     (human-speed variant -> results/crt/teachers_fast)

Outputs results/crt/teachers/<task>/: demo.npz (object, hand root pose, finger joints per 25 Hz step), contacts.json
(per-step contacts with body velocity, state and role from bdex.crt.teacher.relabel, the students' estimator), teacher.json
(phases, subgoals, success, CEM log), reference.npz + meta.json (the bdex.gct reference format), teacher.mp4.
"""
import argparse
import json
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np

from bdex.crt.modes import phases, sig_str, signature, to_json
from bdex.crt.tasks import TASKS, start_pose
from bdex.gct.objects import REPO, load_object

OUT = REPO / "results" / "crt" / "teachers"
_G = {}


def out_dir(timing="default"):
    """Teachers of the default timing in results/crt/teachers; an opt-in timing variant (bdex.crt.teacher.TIMINGS, e.g.
    --timing fast) in results/crt/teachers_<timing>, so the v2 teachers are never overwritten."""
    return OUT if timing in (None, "", "default") else OUT.parent / f"teachers_{timing}"


def _init(task, timing="default"):
    from bdex.crt.hand import HandSim
    from bdex.crt.teacher import Runner
    T = TASKS[task]; sim = HandSim(T["object"], T["fixtures"], mu_hand=T.get("mu_hand", 1.2), **T.get("hand", {})); _G.update(run=Runner(sim, task, timing=timing), obj=load_object(T["object"]), task=task)


def _roll(job):
    x, seed, noise = job
    st = start_pose(_G["task"], _G["obj"], noise=noise, seed=seed)
    out = _G["run"].run(x, start=st)
    ev = out["eval"]
    c = out["goal_err"] + 3.0 * (not ev["success"]) + 0.05 * max(0.0, out["fmax"] - 30.0) + (5.0 if out["fail"] else 0.0)
    return float(c), bool(ev["success"]), out["fmax"]


def optimise(task, iters, pop, workers, n_starts=3, seed=0, timing="default"):
    from bdex.crt.teacher import bounds, defaults, program
    prog = program(TASKS[task]["teacher"]); x0 = defaults(prog); lo, hi = bounds(prog)
    rng = np.random.default_rng(seed); mu = x0.copy(); sd = 0.25 * (hi - lo)
    pool = mp.get_context("spawn").Pool(workers, initializer=_init, initargs=(task, timing))
    log, best, cands = [], (np.inf, x0, 0.0), []
    for it in range(iters):
        X = np.clip(mu + sd * rng.standard_normal((pop, len(mu))), lo, hi)
        if it == 0:
            X[0] = x0
        jobs = [(X[i], 1000 * it + 7 * i + k, 1.0 if k else 0.0) for i in range(pop) for k in range(n_starts)]
        R = pool.map(_roll, jobs, chunksize=1)
        C = np.array([r[0] for r in R]).reshape(pop, n_starts).mean(1); S = np.array([r[1] for r in R]).reshape(pop, n_starts).mean(1)
        el = np.argsort(C)[:max(2, pop // 4)]
        mu = 0.7 * X[el].mean(0) + 0.3 * mu; sd = np.maximum(0.7 * X[el].std(0) + 0.3 * sd, 0.04 * (hi - lo))
        i = int(np.argmin(C))
        if C[i] < best[0]:
            best = (float(C[i]), X[i].copy(), float(S[i]))
        log.append(dict(iter=it, cost=C.tolist(), success=S.tolist(), best=best[0]))
        cands = sorted(zip(C.tolist(), [x.copy() for x in X]), key=lambda r: r[0])[:3] + (cands if it else [])
        print("teacher CEM %s iter %d best %.2f (success %.2f) mean success %.2f" % (task, it, best[0], best[2], S.mean()), flush=True)
    # the demonstration is the nominal start: among the best candidates (and the defaults) keep the lowest-cost one whose
    # nominal rollout reaches the goal; then its robustness on 8 noisy starts
    cands = sorted(cands, key=lambda r: r[0])[:8] + [(np.inf, x0)]
    nom = pool.map(_roll, [(x, 0, 0.0) for _, x in cands], chunksize=1)
    ok = [x for (_, x), r in zip(cands, nom) if r[1]]
    chosen = ok[0] if ok else best[1]
    R = pool.map(_roll, [(chosen, 50000 + k, 1.0) for k in range(8)], chunksize=1)
    pool.terminate()
    return chosen, log, float(np.mean([r[1] for r in R]))


def robustness(task, x, workers, timing="default", detail=None):
    """Share of the 8 noisy starts (the same seeds as optimise) on which parameters x reach the goal. detail (list): gets
    (seed, success, max hand force) per start."""
    pool = mp.get_context("spawn").Pool(workers, initializer=_init, initargs=(task, timing))
    R = pool.map(_roll, [(x, 50000 + k, 1.0) for k in range(8)], chunksize=1); pool.terminate()
    if detail is not None:
        detail.extend((50000 + k, bool(r[1]), float(r[2])) for k, r in enumerate(R))
    return float(np.mean([r[1] for r in R]))


def save(task, x, log, robust, timing="default", extra=None):
    from bdex.crt.hand import HandSim
    from bdex.crt.teacher import Runner, param_names, program, relabel
    from bdex.gct.motion import mode_labels, wrench_about
    from bdex.gct.reference import continuous_quat
    T = TASKS[task]; obj = load_object(T["object"])
    sim = HandSim(T["object"], T["fixtures"], mu_hand=T.get("mu_hand", 1.2), **T.get("hand", {})); run = Runner(sim, task, timing=timing)
    out = run.run(x, record=True); rec = out["rec"]
    # roles as for the students: the shared velocity estimator on the recorded object and hand-link pose tracks
    cl = relabel({k: np.asarray(rec[k]) for k in ("t", "p", "q", "palm_p", "palm_q", "qf")}, rec["contacts"], obj)
    rec["contacts"] = [[to_json(c) for c in fr] for fr in cl]; rec["sig"] = [signature(c) for c in cl]
    d = out_dir(timing) / task; d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / "demo.npz", **{k: np.asarray(rec[k]) for k in ("t", "p", "q", "v", "w", "palm_p", "palm_q", "qf", "phase")})
    (d / "contacts.json").write_text(json.dumps(rec["contacts"]))
    ph = phases(rec["t"], rec["sig"], poses=(rec["p"], rec["q"]))
    for p in ph:
        p["sig"] = [list(s) for s in p["sig"]]; p["label"] = sig_str([tuple(s) for s in p["sig"]])
    prog = program(T["teacher"])
    tj = dict(task=task, desc=T["desc"], program=T["teacher"], params=dict(zip(param_names(prog), [float(v) for v in x])),
              eval=out["eval"], goal_err=out["goal_err"], fmax_N=out["fmax"], duration_s=out["t"], robust_success_8=robust,
              phases=ph, cem=log, hand="DexCanvas MANO hand_shape_01 (free root, force-limited drives)",
              postures={p_["posture"]: True for p_ in prog if "posture" in p_})
    if run.tm is not None:                       # timing variant: the profile used and the palm drive force check
        tj.update(timing=run.timing, timing_profile={k: v for k, v in run.tm.items() if k != "per_program"},
                  drive_fmax_N=out.get("drive_fmax"), drive_tmax_Nm=out.get("drive_tmax"), **(extra or {}))
    (d / "teacher.json").write_text(json.dumps(tj, indent=1, default=float))
    # bdex.gct reference format (object trajectory, manipulator wrench, contact modes) for the shared tools
    t = np.asarray(rec["t"]); pos = np.asarray(rec["p"]); quat = continuous_quat(np.asarray(rec["q"]))
    W = np.zeros((len(t), 6)); manip = np.zeros(len(t), bool); co = []
    from bdex.gct.motion import wxyz_to_R
    for i, cts in enumerate(rec["contacts"]):
        hc = [c for c in cts if c["group"] == "manip"]
        com = wxyz_to_R(quat[i]).apply(obj.com) + pos[i]
        if hc:
            W[i] = wrench_about([c["x"] for c in hc], [c["f"] for c in hc], com); manip[i] = True
        co.append(wxyz_to_R(quat[i]).inv().apply(np.asarray([c["x"] for c in hc]).reshape(-1, 3) - pos[i]) if hc else np.zeros((0, 3)))
    modes = mode_labels(t, pos, quat, obj.hull_pts, manip)
    k = max([len(c) for c in co] + [1]); pad = np.full((len(co), k, 3), np.nan)
    for i, c in enumerate(co):
        pad[i, :len(c)] = c
    np.savez(d / "reference.npz", t=t, pos=pos, quat=quat, W=W, manip=manip, modes=modes, contact_obj=pad)
    (d / "meta.json").write_text(json.dumps(dict(name=task, source="oracle_mano", object=T["object"], task=T["desc"], duration_s=float(t[-1]),
                                                 wrench="simulated MANO hand contact forces", support="simulated table / fixture contacts"), indent=1))
    print("saved", d, out["eval"], "phases:", " | ".join(p["label"] for p in ph))
    return rec


def video(task, slow=1.0, timing="default"):
    """Teacher clip: the replayed demonstration, one force arrow per touching body (finger link, palm, table, each fixture)
    coloured by its contact role, and under it the role timeline over the object's motion (cursor, mode changes ticked)."""
    import imageio.v2 as imageio
    from PIL import Image, ImageDraw
    from bdex.crt import overlay as OV
    from bdex.crt.modes import sig_str as ss, signature
    from bdex.crt.render import DemoRenderer, font
    from bdex.crt.teacher import relabel
    from bdex.gct.objects import load_object
    T = TASKS[task]; d = out_dir(timing) / task
    z = np.load(d / "demo.npz"); cts = relabel(z, json.loads((d / "contacts.json").read_text()), load_object(T["object"]))
    rec = {k: z[k] for k in z.files}; rec["contacts"] = cts
    dr = DemoRenderer(T["object"], T["fixtures"], size=(960, 640))
    c = np.asarray(rec["p"][0]); cam = T.get("cam", ([-0.20, -0.30, 0.24], [0.06, 0, 0.03]))
    dr.set_camera(c + np.asarray(cam[0]), c + np.asarray(cam[1]))
    sigs = [signature(cc) for cc in cts]; pr = OV.progress(rec["p"], rec["q"]); L = OV.lanes(sigs, pr); marks = OV.changes(rec["t"], sigs, pr)
    w = imageio.get_writer(str(d / "teacher.mp4"), fps=int(25 * slow), codec="libx264", quality=7, macro_block_size=1)
    for i in range(len(rec["t"])):
        im = dr.frame(rec, i, roles=False, role_colors=True)
        g = ImageDraw.Draw(im)
        g.rectangle([0, 0, im.width, 58], fill=(255, 255, 255))
        g.text((10, 6), "TEACHER  %s%s   t = %.2f s   simulated MANO hand (physics), DexCanvas finger postures" % (
            task, "" if timing in (None, "", "default") else " (%s timing)" % timing, rec["t"][i]), fill=(30, 30, 30), font=font(17, True))
        g.text((10, 32), "contact roles: " + ss(sigs[i]), fill=(60, 60, 60), font=font(16))
        out = Image.new("RGB", (im.width, im.height + 92), (250, 250, 248)); out.paste(im, (0, 0)); g = ImageDraw.Draw(out)
        OV.draw_timeline(g, 96, im.height + 24, im.width - 120, L, marks, pr[i], "contact roles over the object's motion (ticks: mode changes)")
        g.text((10, out.height - 18), "arrows: force on the object, one per body; colour = role: blue drive, orange pivot, green support, violet guide",
               fill=(70, 70, 70), font=font(13))
        w.append_data(np.asarray(out))
    w.close(); print("wrote", d / "teacher.mp4")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("task"); ap.add_argument("--iters", type=int, default=4); ap.add_argument("--pop", type=int, default=12)
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--video", action="store_true"); ap.add_argument("--no-opt", action="store_true")
    ap.add_argument("--reuse", action="store_true", help="re-record with the parameters stored in teacher.json (no CEM)")
    ap.add_argument("--timing", default=None, help="opt-in timing variant (bdex.crt.teacher.TIMINGS, e.g. fast; default: the "
                    "CRT_TEACHER_TIMING environment variable, unset = the v1 / v2 timing); writes results/crt/teachers_<timing>/<task>. "
                    "With --reuse the parameters come from results/crt/teachers/<task>/teacher.json and robustness is re-measured")
    a = ap.parse_args(); t0 = time.time()
    import os
    timing = a.timing if a.timing is not None else (os.environ.get("CRT_TEACHER_TIMING", "") or "default")
    variant = timing not in ("", "default")
    from bdex.crt.teacher import defaults, program
    extra = {}
    if a.reuse:
        tj = json.loads((OUT / a.task / "teacher.json").read_text()); from bdex.crt.teacher import param_names
        x = np.array([tj["params"][k] for k in param_names(program(TASKS[a.task]["teacher"]))]); log, rob = tj["cem"], tj["robust_success_8"]
        if variant:                                     # stored parameters, new timing: robustness measured again
            det = []; rob = robustness(a.task, x, a.workers, timing, det)
            extra = dict(params_from=str(OUT / a.task / "teacher.json"), robust_detail=det, robust_success_8_default_timing=tj["robust_success_8"])
    elif a.no_opt:
        x, log = defaults(program(TASKS[a.task]["teacher"])), []
        rob = robustness(a.task, x, a.workers, timing)  # hand-tuned program: no CEM, robustness still measured
    else:
        x, log, rob = optimise(a.task, a.iters, a.pop, a.workers, timing=timing)
    print("robust success on 8 noisy starts: %.2f" % rob)
    save(a.task, x, log, rob, timing, extra)
    if a.video:
        video(a.task, timing=timing)
    print("done %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
