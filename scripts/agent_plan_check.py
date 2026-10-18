"""Oracle-to-agent drop at the planner level (stage 1): turn the agent's StageSpec into a required B motion, run the
same planner and physics ranking, and look the chosen option up in the executed sweep (same scene seed, same start).

  python scripts/agent_plan_check.py results/agent/local_Qwen2.5-7B-Instruct.jsonl -> results/agent/plan_<name>.json

Mapping (generic, no task knowledge): relative_displacement -> straight SE(2) path along the axis (B frame rotated by
B's yaw if frame == object_B) for distance_m; a mostly vertical axis cannot be produced by planar contact motion and
counts as "unmappable". rotation_about_axis about z -> turn about B's centre by -sign(yaw) * |angle_deg| when the
angle is given (a relative turn), with the planner's usual 8 deg waypoints. tilt_about_edge -> unmappable here.
"""
import json, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.affordances.candidates import MotionReq  # noqa: E402
from bdex.assets.tools import grasp_set  # noqa: E402
from bdex.envs.tasks import TASKS, planner_for, stage_motion  # noqa: E402
from bdex.eval.policies import ranked  # noqa: E402
from bdex.geometry import quat_yaw  # noqa: E402

BENCH = {"slot_extract_align": "results/bench_v1", "recessed_dial_slide": "results/bench_v1",
         "edge_lift_seat": "results/bench_v1", "couch_phone": "results/bench_v2", "coin_lock": "results/bench_v2",
         "shelf_tablet": "results/bench_v2"}


def motion_from_agent(s, x, y, yaw):
    g = s["goal_type"]
    ax = np.asarray(s["axis"], float)
    if g in ("relative_displacement", "planar_pose") and s.get("distance_m"):
        if ax.shape != (3,) or np.linalg.norm(ax) == 0:
            return None, "no axis"
        ax = ax / np.linalg.norm(ax)
        if abs(ax[2]) > 0.7:
            return None, "vertical displacement"
        d = ax[:2] / np.linalg.norm(ax[:2])
        if s["frame"] == "object_B":
            c, sn = np.cos(yaw), np.sin(yaw)
            d = np.array([c * d[0] - sn * d[1], sn * d[0] + c * d[1]])
        L = float(s["distance_m"])
        if not 0 < L < 0.5:
            return None, "distance out of range"
        return MotionReq([(x, y, yaw), (x + d[0] * L / 2, y + d[1] * L / 2, yaw), (x + d[0] * L, y + d[1] * L, yaw)],
                         min_alignment=0.85, allow_press=True), None
    if g == "rotation_about_axis" and s.get("angle_deg"):
        if ax.shape != (3,) or abs(ax[2]) < 0.7 * max(np.linalg.norm(ax), 1e-9):
            return None, "rotation not about vertical"
        dy = -np.sign(yaw) * np.radians(abs(float(s["angle_deg"])))
        n = max(2, int(abs(dy) / np.radians(8)) + 1)
        return MotionReq([(x, y, yaw + dy * k / n) for k in range(n + 1)], pivot=(x, y), min_alignment=0.7, press=0.0), None
    return None, f"unmappable goal {g}"


def lookup(task, seed, cid):
    """Outcome of the same option in the sweep (the sub-patch suffix "@..." is ignored: sweeps run one placement)."""
    f = Path(BENCH[task]) / task / "rows.jsonl"
    if not f.exists():
        return None
    key = cid.split("@")[0]
    for l in f.read_text().splitlines():
        r = json.loads(l)
        if r["seed"] == seed and r["stage"] == 1 and r.get("cid", "").split("@")[0] == key:
            return bool(r["eval"].get("stage1"))
    return None


def top_option(spec, req):
    pl = planner_for(spec)
    modes = tuple(spec.params.get("grasp_modes", ("top", "pencil")))
    C = [c for c in pl.enumerate(spec.tools, grasp_set(3, modes), req) if c.feasible]
    if not C:
        return None, 0
    rows = [dict(features=c.features, _c=c) for c in C]
    return ranked("physics", spec.task, 1, rows, None)[0]["_c"], len(C)


def main():
    f = Path(sys.argv[1])
    out, agg = [], defaultdict(lambda: defaultdict(list))
    for l in f.read_text().splitlines():
        r = json.loads(l)
        task, seed = r["task"], r["seed"]
        spec = TASKS[task][0](seed)
        p, q = spec.target.pose
        x, y, yaw = p[0], p[1], quat_yaw(np.asarray(q))
        o_top, o_n = top_option(spec, stage_motion(spec, 1, (x, y, yaw)))
        row = dict(task=task, seed=seed, oracle_cid=o_top.cid if o_top else None, oracle_feasible=o_n,
                   oracle_success=lookup(task, seed, o_top.cid) if o_top else False)
        if r["output"] is None:
            row.update(agent_status="no valid JSON")
        else:
            req, why = motion_from_agent(r["output"]["stages"][0], x, y, yaw)
            if req is None:
                row.update(agent_status=why)
            else:
                a_top, a_n = top_option(spec, req)
                row.update(agent_status="planned", agent_feasible=a_n, agent_cid=a_top.cid if a_top else None,
                           same_option=bool(a_top and o_top and a_top.cid == o_top.cid),
                           agent_success=lookup(task, seed, a_top.cid) if a_top else False)
        print(json.dumps(row), flush=True)
        out.append(row)
        A = agg[task]
        A["oracle_success"].append(bool(row["oracle_success"]))
        A["agent_success"].append(bool(row.get("agent_success")))
        A["mappable"].append(row["agent_status"] == "planned")
        A["same_option"].append(bool(row.get("same_option")))
    summ = {t: {k: float(np.mean(v)) for k, v in A.items()} | {"n": len(A["mappable"])} for t, A in agg.items()}
    dest = f.parent / f"plan_{f.stem.replace('local_', '')}.json"
    dest.write_text(json.dumps(dict(summary=summ, rows=out), indent=1))
    for t, v in summ.items():
        print(t, v, flush=True)


if __name__ == "__main__":
    main()
