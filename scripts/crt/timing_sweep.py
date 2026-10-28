"""Tune an opt-in teacher timing variant (bdex.crt.teacher.TIMINGS) per task: for each override of the profile, the
nominal demonstration with the stored teacher parameters (results/crt/teachers/<task>/teacher.json, as make_teacher
--reuse) is run and scored with the human-likeness metrics of scripts/crt/humanlike.py; optionally the 8 noisy starts of
make_teacher's robustness check. Nothing is saved as a teacher (make_teacher.py --reuse --timing <name> records one).

  python scripts/crt/timing_sweep.py box_tip --set '{}' --set '{"act": 0.4}' [--robust --workers 3] [--timing fast]
  -> one line per setting; results/crt/timing_sweep/<task>.jsonl
"""
import argparse
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from humanlike import metrics                                     # noqa: E402

from bdex.crt.tasks import TASKS, start_pose                      # noqa: E402
from bdex.gct.objects import REPO, load_object                    # noqa: E402

_G = {}


def _make(task, timing, over):
    from bdex.crt.hand import HandSim
    from bdex.crt.teacher import Runner
    T = TASKS[task]; sim = HandSim(T["object"], T["fixtures"], mu_hand=T.get("mu_hand", 1.2), **T.get("hand", {}))
    run = Runner(sim, task, timing=timing)
    if run.tm is not None:
        run.tm.update(over)
    return run


def _init(task, timing, over):
    _G.update(run=_make(task, timing, over), obj=load_object(TASKS[task]["object"]), task=task)


def _roll(job):
    x, seed, noise = job
    out = _G["run"].run(x, start=start_pose(_G["task"], _G["obj"], noise=noise, seed=seed))
    return bool(out["eval"]["success"]), float(out["fmax"]), float(out["t"])


def stored_params(task):
    from bdex.crt.teacher import param_names, program
    tj = json.loads((REPO / "results" / "crt" / "teachers" / task / "teacher.json").read_text())
    return np.array([tj["params"][k] for k in param_names(program(TASKS[task]["teacher"]))])


def flex_idx():
    from bdex.crt.hand import HandKin
    return [i for i, n in enumerate(HandKin().names) if any(s in n for s in ("flex", "pip", "dip", "_ip"))]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("task"); ap.add_argument("--timing", default="fast")
    ap.add_argument("--set", action="append", default=[], help="JSON dict merged into the profile (repeatable)")
    ap.add_argument("--robust", action="store_true"); ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--save", action="store_true", help="keep the nominal recording (t, phase, object and palm poses, fingers)")
    a = ap.parse_args(); task = a.task; x = stored_params(task); fi = flex_idx()
    sets = [json.loads(s) for s in (a.set or ["{}"])]
    out_f = REPO / "results" / "crt" / "timing_sweep" / f"{task}.jsonl"; out_f.parent.mkdir(parents=True, exist_ok=True)
    for over in sets:
        t0 = time.time(); run = _make(task, a.timing, over)
        o = run.run(x, record=True); rec = o["rec"]
        m = metrics(rec["t"], np.asarray(rec["palm_p"]), np.asarray(rec["qf"])[:, fi]) or {}
        row = dict(task=task, timing=a.timing, over=over, success=bool(o["eval"]["success"]), eval=o["eval"], dur=float(o["t"]),
                   fmax=float(o["fmax"]), drive_fmax=o.get("drive_fmax"), fail=o["fail"], **m)
        if a.robust:
            pool = mp.get_context("spawn").Pool(a.workers, initializer=_init, initargs=(task, a.timing, over))
            R = pool.map(_roll, [(x, 50000 + k, 1.0) for k in range(8)], chunksize=1); pool.terminate()
            row.update(robust=int(sum(r[0] for r in R)), robust_detail=[r[0] for r in R], robust_fmax=max(r[1] for r in R))
        row["sec"] = round(time.time() - t0, 1)
        if a.save:
            k = sum(1 for _ in open(out_f)) if out_f.exists() else 0
            np.savez_compressed(out_f.parent / f"{task}_{k:03d}.npz", **{q: np.asarray(rec[q]) for q in ("t", "phase", "p", "q", "palm_p", "palm_q", "qf")})
            row["rec"] = f"{task}_{k:03d}.npz"
        with open(out_f, "a") as f:
            f.write(json.dumps(row, default=float) + "\n")
        print("%-12s %-40s succ %d  rob %s  dur %5.1f  peak %.2f  med %.2f  ldlj %6.1f  frange %.2f  fpeak %4.1f  fmax %4.1f  drive %4.1f  (%.0f s)  %s" % (
            task, json.dumps(over)[:40], row["success"], row.get("robust", "-"), row["dur"], m.get("peak_speed", 0), m.get("median_speed", 0),
            m.get("ldlj", 0), m.get("finger_range", 0), m.get("finger_peak_speed", 0), row["fmax"], row["drive_fmax"] or 0, row["sec"],
            {k: round(v, 3) for k, v in o["eval"].items() if isinstance(v, float)}), flush=True)


if __name__ == "__main__":
    main()
