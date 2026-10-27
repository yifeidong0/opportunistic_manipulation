"""Re-evaluate a stored plan (best.json) with modified execution options on held-out starts.
  python scripts/gct/replay_plan.py results/gct/runs/bowl_tilt/push_wall/VM_s0_v8 --set comply=1 --n 4
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def main():
    sys.path.insert(0, str(Path(__file__).parent))
    import plan as P
    from bdex.gct import reference as rf
    from bdex.gct.objects import load_object
    from bdex.gct.students import STUDENTS, Pool, project_inplace, project_table, project_to_walls, start_xy_for
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--set", action="append", default=[]); ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--workers", type=int, default=3); ap.add_argument("--dump", default="")
    ap.add_argument("--fresh", action="store_true", help="every rollout in a new simulator instance")
    a = ap.parse_args()
    run = Path(a.run); b = json.loads((run / "best.json").read_text()); sj = json.loads((run / "screen.json").read_text())
    teacher, student = run.parts[-3], run.parts[-2]
    ref0, meta = rf.load(teacher); obj = load_object(meta["object"]); st = STUDENTS[student]
    th = np.deg2rad(b["theta_deg"]); ref = rf.retarget(ref0, th, start_xy_for(ref0, th))
    if b.get("inplace"):
        ref = project_inplace(ref, obj)
    elif b.get("project_table"):
        ref = project_table(ref, obj)
    fx = b["fixtures"]
    if b.get("project") and fx:
        ref = project_to_walls(ref, obj, fx)
    T_ref = rf.retarget(ref0, th, start_xy_for(ref0, th))
    T = dict(t=T_ref["t"], pos=T_ref["pos"], quat=T_ref["quat"], modes=ref0["modes"], W=T_ref["W"])
    variants = [("stored" + (" (fresh simulators)" if a.fresh else ""), dict(b["plan"]))]
    mod = dict(b["plan"])
    for kv in a.set:
        k, v = kv.split("="); mod[k] = type(mod.get(k, 1.0))(float(v)) if not isinstance(mod.get(k), bool) else bool(int(v))
    if a.set:
        variants.append(("modified " + " ".join(a.set), mod))
    pool = Pool(dict(object=meta["object"], fixtures=fx, effector=st["effector"], ref={k: ref[k] for k in ("t", "pos", "quat")}), a.workers, fresh=a.fresh)
    for name, pl in variants:
        eff_st = st["effector"]
        trs = pool.run([(pl, 0, 0.0)] + [(pl, 10 ** 6 + k, 1.0) for k in range(a.n)])
        S = [P.score(tr, obj, T, "VM", ref)[1] for tr in trs]
        if a.dump:
            np.savez_compressed(f"{a.dump}_{name.split()[0]}.npz", **{k: v for k, v in trs[0].items() if isinstance(v, np.ndarray)})
        strict = [s["success"] and s["max_pos_cm"] <= 5 and s["max_rot_deg"] <= 30 for s in S]
        print(name, "| nominal + %d held-out: strict %d, loose %d, max_rot %s, fix %s, fails %s" % (
            a.n, sum(strict), sum(s["success"] for s in S), [round(s["max_rot_deg"]) for s in S], [round(s["fix_frac"], 2) for s in S],
            [s["fail"] or "-" for s in S]), flush=True)
    pool.close()


if __name__ == "__main__":
    main()
