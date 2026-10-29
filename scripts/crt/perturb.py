"""Robustness of a finished run's best plan: re-run it (best.json plan, reference from best_trace.npz) under perturbations.

  python scripts/crt/perturb.py RUN_DIR [RUN_DIR ...] [--workers 2] [--starts 8] [--only friction_x0.6,mass_x1.3] [--tag _smoke]

Perturbations (each on --starts starts):
  none            control: the same plan and starts, nothing changed (vs heldout_ref: simulator non-determinism)
  friction_x0.6 / friction_x1.4   object-table (and object-fixture) friction x0.6 / x1.4: PhysX averages the two materials'
                                  coefficients (measured: a box sliding on the ground decelerates at the mean of the two
                                  dynamic coefficients), so the object's material (GCTEnv mu; static mu, dynamic 0.9 mu) is set
                                  to f (mu_obj + 0.5) - 0.5 (0.1 / 0.9 for mu_obj = 0.5); against the effector's material the
                                  pair changes by a different factor
  mass_x0.7 / mass_x1.3           object mass and inertia (GCTEnv mass_scale)
  noise_x2        start noise 2.0 (+-2 cm, +-10 deg) instead of 1.0
  contact_+5mm / contact_-5mm     every push segment's contact point p_obj shifted 5 mm in its face plane along the in-face
                                  direction closest to the object's +z (on a side face: up / down at the start pose; on a
                                  +-z face: +x), projected back onto the surface; approach normal and push direction unchanged
Only the simulated object changes: the plan, the controller and its object model stay nominal. Starts: the held-out seeds
10^6 + k (k < starts, noise 1.0; noise_x2: 2.0), rejection-sampled >= 1 mm clear of every fixture as in plan.py, so every
rollout is paired with held-out rollout k of the run (heldout_ref) and with the control.
Success: student.score (v2: goal at rest, no explosion / fall / sustained unsafe force); goal_success ignores the force flag.
Writes <run>/perturb<tag>.json: per perturbation k / n, k_goal, failure counts and per-start outcomes; robustness = mean
success rate over the perturbations (control excluded), robustness_goal the same for goal_success.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np

from bdex.crt.student import Pool, score, tag_fixtures
from bdex.crt.tasks import TASKS, start_pose
from bdex.gct.objects import load_object

MU_TABLE = 0.5            # GCTEnv ground and fixture material
# name: (env_kw: mu = object-table pair friction factor, mass_scale; start noise; push contact offset m)
PERTURB = {"none": ({}, 1.0, 0.0), "friction_x0.6": (dict(mu=0.6), 1.0, 0.0), "friction_x1.4": (dict(mu=1.4), 1.0, 0.0),
           "mass_x0.7": (dict(mass_scale=0.7), 1.0, 0.0), "mass_x1.3": (dict(mass_scale=1.3), 1.0, 0.0), "noise_x2": ({}, 2.0, 0.0),
           "contact_+5mm": ({}, 1.0, 0.005), "contact_-5mm": ({}, 1.0, -0.005),
           # oct29 control-precision conditions (hypothesis H4; run with --only ... --tag _ctl): bdex.gct.controller plan["degrade"]
           "obs_5mm": ({}, 1.0, 0.0), "obs_10mm": ({}, 1.0, 0.0), "bias_1cm": ({}, 1.0, 0.0), "blind": ({}, 1.0, 0.0),
           "act_noise": ({}, 1.0, 0.0), "noise_x3": ({}, 3.0, 0.0),
           "obs_1mm": ({}, 1.0, 0.0), "obs_2mm": ({}, 1.0, 0.0), "act_10": ({}, 1.0, 0.0)}
# what the tracker sees / sends (the simulated object is nominal): seen-pose noise per control step, a constant 1 cm offset of
# the seen position (toward +x), no object feedback at all (the tracker sees its reference), action noise (fraction of the
# per-step limit: 0.3 = 6 mm / 0.024 rad)
DEGRADE = {"obs_5mm": dict(sigma_p=0.005, sigma_deg=3.0), "obs_10mm": dict(sigma_p=0.01, sigma_deg=6.0), "bias_1cm": dict(bias_p=[0.01, 0.0, 0.0]),
           "blind": dict(blind=True), "act_noise": dict(sigma_a=0.3),
           "obs_1mm": dict(sigma_p=0.001, sigma_deg=0.5), "obs_2mm": dict(sigma_p=0.002, sigma_deg=1.0), "act_10": dict(sigma_a=0.1)}
CTL = ["none", "obs_5mm", "obs_10mm", "bias_1cm", "blind", "act_noise", "noise_x3"]
CTL2 = ["obs_1mm", "obs_2mm", "act_10"]       # dose-response follow-up (--only ctl2 --tag _ctl2)


def offset_plan(plan, obj, d):
    """Copy of plan with every push contact shifted by d (m) in its face plane (see the docstring); the shift per segment."""
    out = json.loads(json.dumps(plan)); info = []
    for sg in out["segments"]:
        if sg["kind"] != "push":
            continue
        n = np.asarray(sg["n_obj"], float); n /= np.linalg.norm(n)
        for ax in ([0, 0, 1.0], [1.0, 0, 0]):
            u = np.asarray(ax) - (np.asarray(ax) @ n) * n
            if np.linalg.norm(u) > 0.3:
                break
        u /= np.linalg.norm(u); p = np.asarray(sg["p_obj"], float)
        q, _ = obj.project(p + d * u); q = q[0]
        sg["p_obj"] = q.tolist(); info.append(dict(dir_obj=np.round(u, 3).tolist(), shift_mm=round(1000 * float(np.linalg.norm(q - p)), 2)))
    return out, info


def perturb_run(run, workers, n_starts, only=None, tag=""):
    run = Path(run); t_start = time.time()
    if not (run / "best.json").exists():
        res = dict(run=str(run), note="no plan (no best.json)", robustness=None, perturbations={})
        (run / f"perturb{tag}.json").write_text(json.dumps(res, indent=1)); print("PERTURB", run, "no plan", flush=True); return res
    bj = json.loads((run / "best.json").read_text()); z = np.load(run / "best_trace.npz")
    task = bj["task"]; obj = load_object(TASKS[task]["object"]); fx = tag_fixtures(bj["fixtures"])
    ref = dict(t=z["ref_t"].astype(float), pos=z["ref_pos"].astype(float), quat=z["ref_quat"].astype(float))
    H = json.loads((run / "heldout.json").read_text()).get("rollouts", []) if (run / "heldout.json").exists() else []
    names = [n for n in PERTURB if (n in only if only else n not in CTL[1:] + CTL2)]     # default: the phase-3 set (CTL only on request)
    starts, sinfo = {}, {}
    for nz in sorted({PERTURB[n][1] for n in names}):
        sinfo[nz] = [{} for _ in range(n_starts)]
        starts[nz] = [start_pose(task, obj, noise=nz, seed=10 ** 6 + k, fixtures=fx, info=sinfo[nz][k]) for k in range(n_starts)]
    s1 = starts.get(1.0)                               # the held-out starts again (checked against heldout.json)
    paired = [bool(s1 is not None and k < len(H) and "start_p" in H[k] and np.allclose(H[k]["start_p"], s1[k][0], atol=1e-9)) for k in range(n_starts)]
    res = dict(run=str(run), task=task, student=run.parts[-2], arm=bj.get("arm"), sequence=bj.get("sequence"), n_starts=n_starts,
               seeds=[10 ** 6 + k for k in range(n_starts)], perturbations={},
               heldout_ref=dict(k=int(sum(bool(h["success"]) for h in H[:n_starts])), k_goal=int(sum(bool(h.get("goal_success", h["success"])) for h in H[:n_starts])),
                                n=min(n_starts, len(H)), paired_starts=int(sum(paired))))
    by_env = {}
    for n in names:                                    # one pool per simulated-object variant
        by_env.setdefault(tuple(sorted(PERTURB[n][0].items())), []).append(n)
    for env_key, group in by_env.items():
        kw = {k: (max(0.01, v * (obj.mu + MU_TABLE) - MU_TABLE) if k == "mu" else v) for k, v in env_key}
        cfg = dict(object=TASKS[task]["object"], fixtures=fx, effector=bj["student"]["effector"], **({"env_kw": kw} if kw else {}))
        jobs, meta = [], []
        for n in group:
            _, nz, d = PERTURB[n]
            plan, oinfo = offset_plan(bj["plan"], obj, d) if d else (bj["plan"], None)
            res["perturbations"][n] = dict(env_kw=kw, noise=nz, contact_offset_mm=1000 * d, offset=oinfo, rollouts=[])
            for k in range(n_starts):
                pk = dict(plan, degrade=dict(DEGRADE[n], seed=10 ** 6 + k)) if n in DEGRADE else plan
                jobs.append((pk, ref, starts[nz][k], 10 ** 6 + k)); meta.append((n, k))
        t0 = time.time(); pool = Pool(cfg, workers)
        trs = pool.run(jobs); pool.close()
        for (n, k), tr in zip(meta, trs):
            o = score(task, tr, obj)[1]
            res["perturbations"][n]["rollouts"].append(dict(k=k, success=bool(o["success"]), goal_success=bool(o["goal_success"]), fail=o["fail"],
                                                            up_err_deg=o["eval"].get("up_err_deg"), center_dist=o["eval"].get("center_dist"),
                                                            start_clearance_mm=sinfo[PERTURB[n][1]][k]["clearance_mm"]))
        print("  %s: %d rollouts %.0f s" % (", ".join(group), len(jobs), time.time() - t0), flush=True)
    for n, P in res["perturbations"].items():
        R = P["rollouts"]; P.update(k=sum(r["success"] for r in R), k_goal=sum(r["goal_success"] for r in R), n=len(R),
                                    fails=dict(Counter(r["fail"] for r in R if r["fail"])))
    pert = [P for n, P in res["perturbations"].items() if n != "none"]
    res["robustness"] = float(np.mean([P["k"] / P["n"] for P in pert])) if pert else None
    res["robustness_goal"] = float(np.mean([P["k_goal"] / P["n"] for P in pert])) if pert else None
    res["wall_clock_s"] = time.time() - t_start
    (run / f"perturb{tag}.json").write_text(json.dumps(res, indent=1, default=float))
    print("PERTURB", run, " ".join("%s %d/%d" % (n, P["k"], P["n"]) for n, P in res["perturbations"].items()),
          "robustness %s" % (None if res["robustness"] is None else round(res["robustness"], 3)), "%.0f s" % res["wall_clock_s"], flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+"); ap.add_argument("--workers", type=int, default=2); ap.add_argument("--starts", type=int, default=8)
    ap.add_argument("--only", default="", help="comma-separated perturbation names (default: all; 'ctl': the oct29 control-precision set)"); ap.add_argument("--tag", default="")
    a = ap.parse_args()
    only = set(CTL) if a.only == "ctl" else (set(CTL2) if a.only == "ctl2" else (set(a.only.split(",")) if a.only else None))
    if only and only - set(PERTURB):
        ap.error("unknown perturbation(s) %s; choose from %s" % (sorted(only - set(PERTURB)), list(PERTURB)))
    for r in a.runs:
        perturb_run(r, a.workers, a.starts, only, a.tag)


if __name__ == "__main__":
    main()
