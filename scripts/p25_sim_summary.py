"""Sim-MPC baseline vs hybrid vs library-only on the same tools -> docs/cross_effector_wm_2_5/AUTO_SIM_SUMMARY.md (run by scripts/p25_finish_sim.sh)."""
import json, glob
rows = ["# Auto summary: simulator-dynamics MPC baseline (same tools, same proposals and cost terms)\n", "| split | selector | success | flip90 | mean planner time per control step (CPU) |", "|---|---|---|---|---|"]
for grp in ("eval_test", "eval_train"):
    effs = {f.split("/")[4] for f in glob.glob(f"results/oplay25/{grp}/sim_a300/*/eval.json")}
    for pol, lab in (("hyb_w40_a300", "hybrid (ours)"), ("lib_l40_a300", "library-only"), ("sim_a300", "sim-MPC")):
        K = N = 0; F = [0, 0]; pm = []
        for f in glob.glob(f"results/oplay25/{grp}/{pol}/*/eval.json"):
            if f.split("/")[4] not in effs:
                continue
            d = json.load(open(f)); pm.append((d["summary"].get("overall") or d["summary"]).get("mean_plan_ms") or 0.0)
            for t in d["trials"]:
                s = bool(t["success30"]); K += s; N += 1
                if t["goal_class"] == "flip90":
                    F[0] += s; F[1] += 1
        rows.append(f"| {grp.replace('eval_', '')} ({len(effs)} tools) | {lab} | {K}/{N} ({100 * K / max(1, N):.0f} %) | {F[0]}/{F[1]} | {sum(pm) / max(1, len(pm)):.0f} ms |")
open("docs/cross_effector_wm_2_5/AUTO_SIM_SUMMARY.md", "w").write("\n".join(rows) + "\n"); print("\n".join(rows))
