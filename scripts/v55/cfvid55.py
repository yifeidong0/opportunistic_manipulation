"""Phase 5.5 counterfactual demonstration (PLAN_55 §13): from ONE T0 decision state, six simulated candidate primitives side by side (3 x 2,
synchronized, 1.0x), spaced evenly over the teacher's simulated stage-cost ranking (best ... worst), so the same root shows divergent actions and
outcomes. Selection rule (fixed): the first T0 repose training decision, in root order, with >= 8 stored candidates including at least one
support-face change. Each branch is wrapped as a pseudo-record for scripts/v55/mpcvid55.py; the sidebar status shows the branch's own outcome
(rank, family, simulated stage cost, teacher's choice) instead of a task verdict.
  python scripts/v55/cfvid55.py --out results/phase_5_5/videos/cf"""
import argparse, glob, json, os
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--store", default="results/phase_5_5/data/branches/T0_repose_b1"); ap.add_argument("--trials", default="results/phase_5_5/data/t0/repose/T0"); ap.add_argument("--out", required=True); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); com_b = np.asarray(json.loads(Path(f"{a.trials}/manifest.json").read_text())["com_b"], float)
    groups = {}
    for f in sorted(glob.glob(f"{a.store}/rec_*.json")):
        si = int(Path(f).stem.split("_")[1])
        for r in json.loads(Path(f).read_text()):
            if r.get("traj") is not None and r.get("mpc"):
                groups.setdefault((int(r["mpc"]["root"]), int(r["mpc"]["decision"]), si), []).append(r)
    pick = None
    for key in sorted(groups):
        g = [r for r in groups[key] if r["mpc"].get("J_stage") is not None]
        if len(g) >= 8 and any(r.get("face_change") for r in g):
            pick = (key, g); break
    (root, dec, si), g = pick; g = sorted(g, key=lambda r: r["mpc"]["J_stage"]); idx = np.unique(np.round(np.linspace(0, len(g) - 1, 6)).astype(int)); sel = [g[i] for i in idx]
    Z = np.load(f"{a.store}/sc_{si:05d}.npz"); trial = json.loads(Path(f"{a.trials}/root_{root:03d}.json").read_text()); slots = []; ticks = []
    for rank, r in zip(idx, sel):
        j = int(r["traj"]); L = {k: Z[f"{j}/{k}"] for k in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tokens", "agg_J", "phase")}; n = len(L["phase"])
        L["family"] = np.array([r["family"]] * n); L["decision"] = np.full(n, dec); Rm = R.from_quat(L["cube_q"][0][[1, 2, 3, 0]]); com = L["cube_p"][0] + Rm.apply(com_b)
        J = float(r["mpc"]["J_stage"]); best = bool(r["branch"].get("sim_best")); lost = J >= 180.0
        name = f"cf_r{root}_d{dec}_c{j}"; np.savez_compressed(out / f"{name}_log.npz", **L)
        rec = dict(task="repose", tag="T0cf", root=root, arm="sim", goal=dict(r["mpc"]["goal"], yaw_deg=trial["goal"].get("yaw_deg"), dist_m=trial["goal"].get("dist_m")), pool="full", start=dict(p=L["cube_p"][0].tolist(), q=L["cube_q"][0].tolist(), com=com.tolist(), face=r["mpc"].get("face_now")), decisions=[], n_decisions=dec + 1, success=False, lost=lost, face_change=bool(r.get("face_change")),
                   log=f"{name}_log.npz", log_ticks=n, scene=trial["scene"], status="DONE", status_text=f"rank {rank + 1}/{len(g)} · cost {J:.0f}" + (" · TEACHER'S CHOICE" if best else "") + (" · face changed" if r.get("face_change") else ""), status_color=[90, 220, 120] if best else ([240, 110, 90] if lost else [220, 220, 220]))
        (out / f"{name}.json").write_text(json.dumps(rec)); slots.append(dict(rec=str(out / f"{name}.json"), style="slimforce", label=f"candidate {rank + 1} of {len(g)}: {r['family']} (simulated from the same state)")); ticks.append(n)
    spec = dict(cols=3, cap=600, slots=[slots], slot_ticks=[min(max(ticks), 601)], rule=f"T0 repose training root {root}, decision {dec}: {len(g)} simulated candidates; six spaced evenly over the simulated stage-cost ranking")
    (out / "spec_cf.json").write_text(json.dumps(spec, indent=1)); print(spec["rule"], [(int(i) + 1, s["family"], round(s["mpc"]["J_stage"]), bool(s.get("face_change"))) for i, s in zip(idx, sel)])


if __name__ == "__main__":
    main()
