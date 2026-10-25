"""P2 summary: collect the equal-budget ablation runs (tag _p2c*), compute rollouts-to-first-success, held-out success (GPU/CPU), wall-clock,
per-arm means over seeds with Wilson/bootstrap intervals, draw the first-success curves and write results/wvm/p2_ablation.{json,html,png}.
  python scripts/contact_redistribution/wvm_p2_summary.py
"""
import glob, json
from pathlib import Path

import numpy as np

R = Path("results/wvm"); PL = Path("results/contact_redistribution/plans")
ARMS = ["goal_only", "wvm_task_V", "wvm_task_VM", "wvm_task_WVM", "wvm_teacher_V", "wvm_teacher_VM", "wvm_teacher_WVM", "wvm_shuffled_WVM"]
COL = dict(goal_only="#8b8f96", wvm_task_V="#9fc5f0", wvm_task_VM="#5a9be0", wvm_task_WVM="#1f5fb0", wvm_teacher_V="#f3b79a", wvm_teacher_VM="#ee8a5c", wvm_teacher_WVM="#c9461a", wvm_shuffled_WVM="#6250d6")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def main():
    runs = {}
    for f in sorted(glob.glob(str(PL / "*_p2c*" / "plans.json")) + glob.glob(str(PL / "*_p2d*" / "plans.json")) + glob.glob(str(PL / "*_p2i*" / "plans.json"))):
        d = json.loads(Path(f).read_text()); task = Path(f).parent.name.replace("_p2d_", "_p2c_")      # P2d = extra seeds of the corrected P2c protocol
        for m, r in d["methods"].items():
            pf = Path(f).parent / f"{m}_{r['best_graph'].replace('+', '_')}.json"
            sp = json.loads(pf.read_text())
            pred = sp["predicted"]; cpu = Path(f).parent / f"cpu_heldout_{m}.json"
            runs.setdefault(task, {})[m] = dict(heldout=r["heldout"]["success_rate"], n=r["heldout"]["n"], rtfs=pred.get("rollouts_to_first_success"),
                                               n_succ=pred.get("n_success_rollouts"), curve=pred.get("per_rollout_success"), time_s=sum(g["time_s"] for g in r["per_graph"]),
                                               cpu=json.loads(cpu.read_text())["success_rate"] if cpu.exists() else None, budget=d["budget"]["pop"] * d["budget"]["iters"])
    # group by task family (strip the seed suffix _s<k>)
    fam = {}
    for task, ms in runs.items():
        base = task.rsplit("_s", 1)[0]
        fam.setdefault(base, []).append(ms)
    summary = {}
    for base, lst in fam.items():
        summary[base] = {}
        for arm in ARMS:
            vals = [ms[arm] for ms in lst if arm in ms]
            if not vals:
                continue
            rt = [v["rtfs"] for v in vals]; found = [x for x in rt if x is not None]
            hs = [v["heldout"] for v in vals]; cs = [v["cpu"] for v in vals if v["cpu"] is not None]
            summary[base][arm] = dict(seeds=len(vals), found=len(found), rtfs_median=float(np.median(found)) if found else None, rtfs_all=rt,
                                      heldout_mean=float(np.mean(hs)), heldout_ci=wilson(int(round(np.mean(hs) * vals[0]["n"])), vals[0]["n"]), cpu_mean=float(np.mean(cs)) if cs else None,
                                      time_s=float(np.mean([v["time_s"] for v in vals])), budget=vals[0]["budget"],
                                      curve=np.mean([np.cumsum(v["curve"]) > 0 for v in vals if v["curve"]], 0).tolist() if any(v["curve"] for v in vals) else None)
    (R / "p2_ablation.json").write_text(json.dumps(summary, indent=1))
    # html
    parts = ['<p class="note">Families: <code>_p2c</code> = clean pass (CPU PhysX planning and held-out; the yaw family holds the corrected-drift-bound seeds, P2d seeds merge into it), <code>_p2ctight</code> = the one yaw seed that ran with the 2 cm drift bound (kept as the record of that finding), <code>_p2cg</code> = GPU replicate. Budget: tumble and bar 32 × 6, yaw 64 × 6, 180° 64 × 6.</p><p class="note">Equal budget per arm (pop × iterations rollouts, same seeds); rollouts-to-first-success is read from the per-rollout success log '
             '(exact, not per iteration). Held-out: 32 starts on the planning back-end; CPU column = re-check on 32 CPU PhysX starts where run. '
             'Arms: goal-only; task-derived constraints at levels V / V+M / W+V+M; teacher-derived constraints at the same levels; shuffled (mirrored) teacher at W+V+M.</p>']
    for base, arms in summary.items():
        def row(arm, a):
            rt = "%.0f" % a["rtfs_median"] if a["rtfs_median"] else "–"
            cpu = "–" if a["cpu_mean"] is None else "%.2f" % a["cpu_mean"]
            return ("<tr><td>%s</td><td>%d</td><td>%d/%d</td><td>%s</td><td>%s</td><td><b>%.2f</b> [%.2f, %.2f]</td><td>%s</td><td>%.1f</td></tr>"
                    % (arm, a["seeds"], a["found"], a["seeds"], rt, esc(a["rtfs_all"]), a["heldout_mean"], a["heldout_ci"][0], a["heldout_ci"][1], cpu, a["time_s"] / 60))
        rows = "".join(row(arm, a) for arm, a in arms.items())
        parts.append(f"<h3>{esc(base)}</h3><div class='tbl'><table><thead><tr><th>arm</th><th>seeds</th><th>seeds with a success during planning</th><th>rollouts to first success (median)</th><th>per seed</th><th>held-out success (mean, Wilson 95%)</th><th>CPU re-check</th><th>planner min</th></tr></thead><tbody>{rows}</tbody></table></div>")
    (R / "p2_ablation.html").write_text("".join(parts))
    # curves
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, max(1, len(summary)), figsize=(6 * max(1, len(summary)), 4), squeeze=False)
    for ax, (base, arms) in zip(axs[0], summary.items()):
        for arm, a in arms.items():
            if a["curve"]:
                ax.plot(np.arange(1, len(a["curve"]) + 1), a["curve"], color=COL.get(arm, "k"), lw=2 if "WVM" in arm or arm == "goal_only" else 1.2, label=arm)
        ax.set_xlabel("rollouts"); ax.set_ylabel("fraction of seeds with a success so far"); ax.set_title(base, fontsize=9); ax.set_ylim(0, 1.05); ax.grid(alpha=.3); ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(R / "p2_ablation.png", dpi=110)
    print(json.dumps({b: {m: (a["found"], a["rtfs_median"], round(a["heldout_mean"], 2), a["cpu_mean"]) for m, a in arms.items()} for b, arms in summary.items()}, indent=1))


def esc(x):
    import html
    return html.escape(str(x))


if __name__ == "__main__":
    main()
