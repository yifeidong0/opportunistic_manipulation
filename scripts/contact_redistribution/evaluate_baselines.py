"""Aggregate every planning run, ablation, tool selection and RL run into results/contact_redistribution/summary.json
(seed-level numbers kept; Wilson 95% intervals on success rates)."""

from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np

R = Path("results/contact_redistribution")


def wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [float(c - h), float(c + h)]


PIPELINES = {"plans": "v2 · GPU PhysX, tool executor fixed (2026-10-24)", "plans_gpu_workstation": "v1 · workstation GPU PhysX (2026-10-23)",
             "v3": "v3 · orientation goals, 6 world-aware faces + top-face pressing, success excludes unsafe impulses, compliant arm + force-limited push (2026-10-25)",
             "v3a": "v3a · first orientation-goal runs with the stiff arm and no force limit (2026-10-25, superseded by v3)"}


def planning_runs():
    out = {}
    for f in sorted(glob.glob(str(R / "plans" / "*" / "plans.json"))) + sorted(glob.glob(str(R / "plans_gpu_workstation" / "*" / "plans.json"))):
        d = json.loads(Path(f).read_text())
        pipe = Path(f).parents[1].name
        v3 = "required_functions_task" in d
        v3a = v3 and "executor" not in d.get("budget", {})
        key = Path(f).parent.name + ("" if pipe == "plans" else "@v1")
        methods = {}
        for m, r in d["methods"].items():
            h = r["heldout"]
            methods[m] = dict(best_graph=r["best_graph"], planning_success=r["planning_success"], heldout_success=h["success_rate"],
                              heldout_ci=wilson(round(h["success_rate"] * h["n"]), h["n"]), n=h["n"], strict=h["strict_yaw_rate"],
                              yaw_err_mean=h["yaw_err_deg_mean"], yaw_err_median=h["yaw_err_deg_median"], d_xy=h["d_xy_mean"], tilt=h["tilt_deg_mean"],
                              fail=h["fail_rate"], wall_used=h["wall_used_rate"], transitions=h["n_transitions_mean"], max_f_robot=h["max_f_robot_max"],
                              max_f_wall=h["max_f_wall_max"], violations=h["physics_violation_rate"], impulses=h["unsafe_impulse_rate"],
                              yaw_progress=h["yaw_progress_mean"], per_graph=[dict(graph=g["graph"], cost=g["cost"], planning_success=g["planning_success"],
                                                                                   heldout=g["heldout"]["success_rate"], wall_used=g["heldout"]["wall_used_rate"],
                                                                                   time_s=g["time_s"]) for g in r["per_graph"]],
                              P=r["P"], video=r.get("video"), time_s=sum(g["time_s"] for g in r["per_graph"]))
            # per-env yaw errors for distributions
            pf = Path(f).parent / f"{m}_{r['best_graph'].replace('+', '_')}.json"
            if pf.exists():
                sp = json.loads(pf.read_text())
                methods[m]["per_env_yaw"] = sp["measured"]["per_env"].get("yaw_err_deg")
                methods[m]["per_env_success"] = sp["measured"]["per_env"].get("success")
                methods[m]["cem_log"] = sp["predicted"]["cem_log"]
        for m in methods:
            cf = Path(f).parent / f"cpu_heldout_{m}.json"
            methods[m]["cpu_heldout"] = json.loads(cf.read_text()) if cf.exists() else None
            tf = Path(f).parent / "traces" / f"{m}_trace.json"
            methods[m]["trace"] = str(tf) if tf.exists() else None
            v = methods[m].get("video")
            if v and not Path(v["path"]).exists():        # run directory moved (archived pipeline): look next to plans.json
                alt = Path(f).parent / "videos" / f"{m}.mp4"
                methods[m]["video"] = dict(v, path=str(alt)) if alt.exists() else None
        out[key] = dict(cuboid=d["cuboid"], effector=d["effector"], wall=d["wall"], proposer=d["proposer"], budget=d["budget"], git=d["git"], pipeline=PIPELINES[("v3a" if v3a else "v3") if v3 else pipe],
                        pipeline_id="v1" if pipe != "plans" else (("v3a" if v3a else "v3") if v3 else "v2"), goal_yaw_deg=d.get("goal_yaw_deg", 90.0), goal=d.get("goal"), run_dir=str(Path(f).parent),
                        required_functions_task=d.get("required_functions_task"), graphs_task=[g["graph_id"] for g in d.get("graphs_task", [])],
                        teacher=d.get("teacher"), teacher_source=d.get("teacher_source", "synthetic"), teacher_crop=d.get("teacher_crop"),
                        required_functions=d["required_functions"], graphs=[g["graph_id"] for g in d["graphs"]], methods=methods)
    return out


def rl_runs():
    out = {}
    for f in sorted(glob.glob(str(R / "rl" / "*" / "metrics" / "metrics.jsonl"))):
        name = Path(f).parents[1].name
        rows = [json.loads(l) for l in open(f)]
        ev = [r for r in rows if r["kind"] == "eval"]
        tr = [r for r in rows if r["kind"] == "train"]
        cfg = json.loads((Path(f).parents[1] / "config" / "config.json").read_text())["args"]
        out[name] = dict(variant=cfg["variant"], seed=cfg["seed"], reward=cfg["reward"], init=cfg.get("init"), bank=cfg.get("bank"), bank_mode=cfg.get("bank_mode"),
                         evals=[dict(step=e["step"], success=e["success_rate"], strict=e["strict_yaw_rate"], yaw=e["yaw_err_deg_mean"], fail=e["fail_rate"],
                                     outcomes=e["outcomes"], ci=wilson(round(e["success_rate"] * 50), 50)) for e in ev],
                         train=[dict(step=t["step"], succ=t.get("ep_success"), succ_orig=t.get("ep_success_original_starts"), ret=t.get("ep_return"), sps=t.get("sps"))
                                for t in tr[::max(1, len(tr) // 60)]],
                         final=ev[-1]["success_rate"] if ev else None, sps=float(np.mean([t["sps"] for t in tr[-10:]])) if tr else None,
                         done=any(r["kind"] == "done" for r in rows))
    return out


def main():
    videos = {}
    for v in ("video_01", "video_02"):
        f = R / "teacher" / v / "diagnostics.json"
        if f.exists():
            videos[v] = json.loads(f.read_text())
            videos[v]["phases_txt"] = (R / "teacher" / v / "phases.txt").read_text()
    summ = dict(videos=videos, gate1=json.loads((R / "gate1" / "gate1.json").read_text()) if (R / "gate1" / "gate1.json").exists() else None,
                teacher=json.loads((R / "teacher" / "summary.json").read_text()) if (R / "teacher" / "summary.json").exists() else None,
                tools=json.loads((R / "tools" / "summary.json").read_text()) if (R / "tools" / "summary.json").exists() else None,
                plans=planning_runs(), rl=rl_runs())
    for d in glob.glob(str(R / "demos" / "*" / "summary.json")):
        summ.setdefault("demos", {})[Path(d).parent.name] = {k: v for k, v in json.loads(Path(d).read_text()).items() if k != "episodes"}
    for d in glob.glob(str(R / "rl" / "bc*" / "*.json")):
        summ.setdefault("bc", {})[Path(d).stem] = json.loads(Path(d).read_text())
    (R / "summary.json").write_text(json.dumps(summ, indent=1))
    for k, v in summ["plans"].items():
        print(k, {m: (round(r["heldout_success"], 2), round(r["yaw_err_mean"], 1), r["best_graph"]) for m, r in v["methods"].items()})
    for k, v in summ["rl"].items():
        print(k, v["variant"], v["final"], "done" if v["done"] else "running")


if __name__ == "__main__":
    main()
