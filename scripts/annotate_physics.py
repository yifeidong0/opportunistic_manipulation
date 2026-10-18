"""Attach physics-aware grounding features to executed sweep rows by re-running the (pure) planner from each row's
start state and matching candidate ids. No simulation.

  python scripts/annotate_physics.py results/bench_v1 results/bench_heldout results/crossover/*
Writes <dir>/<task>/rows_phys.jsonl (rows + features.phys_*).
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.assets.tools import grasp_set, heldout_inventory, sample_inventory  # noqa: E402
from bdex.envs.tasks import TASKS, planner_for, stage_motion  # noqa: E402
from bdex.geometry import T, quat_yaw  # noqa: E402


def main():
    args = sys.argv[1:]
    only = None
    if args and args[0].startswith("--task="):
        only = args[0].split("=", 1)[1]
        args = args[1:]
    for root in args:
        for f in sorted(Path(root).glob("*/rows.jsonl")):
            task = f.parent.name
            if only and task != only:
                continue
            rows = []
            for l in f.read_text().splitlines():
                try:
                    rows.append(json.loads(l))
                except json.JSONDecodeError:
                    pass
            groups = defaultdict(list)
            for r in rows:
                if r.get("cid") != "__screen__":
                    groups[(r["seed"], r["stage"], json.dumps(r.get("override", {}), sort_keys=True))].append(r)
            heldout = "heldout" in str(root)
            n_hit = 0
            out = []
            for (seed, stage, ovs), rs in groups.items():
                ov = json.loads(ovs)
                if "bench_proc_" in str(root):        # procedural inventories are regenerated from (seed, region)
                    region = str(root).rstrip("/").split("bench_proc_")[1]
                    spec = TASKS[task][0](seed, tools=sample_inventory(seed, 3, region), **ov)
                elif heldout:
                    spec = TASKS[task][0](seed, tools=heldout_inventory(), **ov)
                else:
                    spec = TASKS[task][0](seed, **ov)
                b = np.asarray(rs[0]["B_before"])
                BT = T(b[:3], b[3:])
                pl = planner_for(spec)
                req = stage_motion(spec, stage, (float(b[0]), float(b[1]), quat_yaw(b[3:])), B_T=BT)
                modes = tuple(spec.params.get("grasp_modes", ("top", "pencil")))
                C = pl.enumerate(spec.tools, grasp_set(3, modes), req)
                by = {c.cid: c for c in C if c.feasible}
                for r in rs:
                    c = by.get(r["cid"])
                    if c is not None:
                        r["features"].update({k: v for k, v in c.features.items() if k.startswith("phys_") or k in ("push_margin", "contact_width", "ins_margin", "tip_lever")})
                        n_hit += 1
                    out.append(r)
            (f.parent / "rows_phys.jsonl").write_text("\n".join(json.dumps(r, default=float) for r in out) + "\n")
            print(f"{f}: {n_hit}/{len(out)} rows annotated", flush=True)


if __name__ == "__main__":
    main()
