"""Robustness of the MANO teachers under the students' perturbations (oct29, hypothesis H1: does handing the hand's contact
roles to fixtures and tools cost robustness?).

  python scripts/crt/teacher_perturb.py box_tip [--workers 4] [--starts 12]

The teacher's program with its stored parameters (results/crt/teachers/<task>/teacher.json, never rewritten) is re-simulated
(bdex.crt.hand.HandSim, mu_obj / mass_scale) on the students' held-out starts (seeds 10^6 + k, noise 1.0; noise_x2: 2.0) under
the perturbations of scripts/crt/perturb.py: none, friction x0.6 / x1.4 (object material f (mu + 0.5) - 0.5, PhysX averages it
with the table's and the hand's), mass x0.7 / x1.3, start noise x2. Like the students, the program is not re-optimised.
Success: the task's evaluate() on the final object state (goal at rest); the hand's maximum force is logged (the students'
80 N rule is not applied: the hand's drives are force-limited). Writes results/crt/teacher_perturb/<task>.json.
"""
import argparse
import json
import multiprocessing as mp
import time

import numpy as np

from bdex.crt.tasks import TASKS, start_pose
from bdex.gct.objects import REPO, load_object

PERT = {"none": ({}, 1.0), "friction_x0.6": (dict(mu=0.6), 1.0), "friction_x1.4": (dict(mu=1.4), 1.0), "mass_x0.7": (dict(mass_scale=0.7), 1.0),
        "mass_x1.3": (dict(mass_scale=1.3), 1.0), "noise_x2": ({}, 2.0)}
_G = {}


def _init(task, kw):
    from bdex.crt.hand import HandSim
    from bdex.crt.teacher import Runner
    T = TASKS[task]; obj = load_object(T["object"])
    mu = kw.get("mu"); mu_obj = None if mu is None else max(0.01, mu * (obj.mu + 0.5) - 0.5)
    sim = HandSim(T["object"], T["fixtures"], mu_hand=T.get("mu_hand", 1.2), mu_obj=mu_obj, mass_scale=kw.get("mass_scale", 1.0), **T.get("hand", {}))
    _G.update(run=Runner(sim, task), obj=obj, task=task)


def _roll(job):
    x, seed, noise = job
    st = start_pose(_G["task"], _G["obj"], noise=noise, seed=seed)
    out = _G["run"].run(x, start=st)
    return bool(out["eval"]["success"]), float(out["fmax"]), out.get("fail", "")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("task"); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--starts", type=int, default=12)
    a = ap.parse_args(); t0 = time.time()
    tj = json.loads((REPO / "results" / "crt" / "teachers" / a.task / "teacher.json").read_text())
    x = np.array(list(tj["params"].values()), float)
    res = dict(task=a.task, program=tj["program"], starts=a.starts, perturbations={})
    for n, (kw, nz) in PERT.items():
        pool = mp.get_context("spawn").Pool(a.workers, initializer=_init, initargs=(a.task, kw))
        R = pool.map(_roll, [(x, 10 ** 6 + k, nz) for k in range(a.starts)], chunksize=1); pool.terminate()
        res["perturbations"][n] = dict(k=int(sum(r[0] for r in R)), n=len(R), fmax_N=[r[1] for r in R], success=[r[0] for r in R], fail=[r[2] for r in R])
        print(a.task, n, "%d/%d" % (res["perturbations"][n]["k"], len(R)), "%.0f s" % (time.time() - t0), flush=True)
    pert = [P for n, P in res["perturbations"].items() if n != "none"]
    res["robustness"] = float(np.mean([P["k"] / P["n"] for P in pert])); res["wall_clock_s"] = time.time() - t0
    out = REPO / "results" / "crt" / "teacher_perturb"; out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.task}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
