"""P0: is the WVM extraction physically right? Runs extract_wvm on the synthetic cuboid teacher (known forces, yaw) and the DexCanvas
tumbles (9610, 9611), prints the checks, and draws W_demo (three segments) vs W_required per phase -> results/wvm/p0_wvm_check.png/.json.
  python scripts/contact_redistribution/wvm_check.py
"""
import json
from pathlib import Path

import numpy as np

from bdex.contact_redistribution.dexcanvas_import import infer_phases_general
from bdex.contact_redistribution.phase_inference import infer_phases
from bdex.contact_redistribution.schemas import TeacherRecord
from bdex.contact_redistribution.wvm import extract_wvm, summarize_wvm, wvm_from_task

OUT = Path("results/wvm"); OUT.mkdir(parents=True, exist_ok=True)
T = Path("results/contact_redistribution/teacher")
cases = [("synthetic_cuboid_01", "yaw"), ("synthetic_cuboid_01_180", "yaw"), ("dexcanvas_9611", "general"), ("dexcanvas_9610", "general")]
report = {}
for name, kind in cases:
    rec = TeacherRecord.load(T / name / "teacher_record.json")
    phases = infer_phases(rec) if kind == "yaw" else infer_phases_general(rec)
    spec = extract_wvm(rec, phases)
    spec.save(OUT / f"wvm_{name}.json")
    print("=" * 100); print(summarize_wvm(spec))
    checks = []
    for ph in spec.rotating():
        V, W, D = ph.V, ph.W_required, ph.W_demo
        drive = next((s for s in (D or {}).get("segments", []) if s["name"] == "drive"), None)
        onset = next((s for s in (D or {}).get("segments", []) if s["name"] == "onset"), None)
        c = dict(phase=ph.phase_id, angle_deg=float(np.degrees(V["angle_rad"])), axis=V["axis_world"], tip=V["tip_world"],
                 tau_req=[W["tau_min"], W["tau_max"]], tau_demo_drive_q=drive["tau_pivot_q"] if drive else None,
                 tau_drive_required_q=W["tau_drive_q"],
                 demo_drive_sign_ok=(drive is not None and (drive["tau_pivot_q"][1] > 0 or W["tau_drive_q"][1] < 0)), demo_covers_required=(drive is not None and drive["tau_pivot_q"][2] >= W["tau_min"]),
                 onset_force_dir=onset["f_dir_world"] if onset else None, onset_down=(onset is not None and onset["f_dir_world"][2] < -0.5),
                 drive_force_dir=drive["f_dir_world"] if drive else None, fixed_dofs=V["fixed_dofs"], residual=V["residual"], M=ph.M.get("required_support"))
        checks.append(c)
    report[name] = checks
    for c in checks:
        print(f"  check phase {c['phase']}: angle {c['angle_deg']:.0f} deg | tau_onset {c['tau_req'][0]:.4f} drive required q10/50/90 {np.round(c['tau_drive_required_q'], 4).tolist()} | demo drive tau q25/50/90 {np.round(c['tau_demo_drive_q'], 4).tolist() if c['tau_demo_drive_q'] else None} "
              f"sign_ok={c['demo_drive_sign_ok']} covers_required={c['demo_covers_required']} | onset force dir {c['onset_force_dir']} down={c['onset_down']} | fixed {c['fixed_dofs']} res {c['residual']:.3f}")
# task-only specs for comparison
for gt, ax, ang, dims, m in [("yaw", [0, 0, 1], np.pi / 2, [0.12, 0.10, 0.06], 0.25), ("flip", [-1, 0, 0], np.pi / 2, [0.087, 0.087, 0.081], 0.30)]:
    s = wvm_from_task(gt, ax, ang, dims, m, "none"); s.save(OUT / f"wvm_task_{gt}.json"); print("=" * 100); print(summarize_wvm(s))
    report[f"task_{gt}"] = [dict(tau_req=[p["W_required"]["tau_min"], p["W_required"]["tau_max"]], fixed=p["V"]["fixed_dofs"]) for p in s.phases]
(OUT / "p0_wvm_check.json").write_text(json.dumps(report, indent=1))
# figure: per teacher phase, W_demo segment moments vs W_required interval
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
rows = [(n, c) for n, cs in report.items() if not n.startswith("task") for c in cs if c["tau_demo_drive_q"]]
fig, ax = plt.subplots(figsize=(9, 0.6 * len(rows) + 1.5))
for k, (n, c) in enumerate(rows):
    y = len(rows) - 1 - k
    ax.plot(c["tau_req"], [y, y], color="#2a78d6", lw=6, alpha=.5, label="W_required [tau_min, tau_max]" if k == 0 else None)
    q = c["tau_demo_drive_q"]; ax.plot([q[0], q[2]], [y + 0.18, y + 0.18], color="#eb6834", lw=3, label="W_demo drive, q25-q90" if k == 0 else None); ax.plot(q[1], y + 0.18, "o", color="#eb6834")
    ax.text(-0.002, y, f"{n} ph{c['phase']} {c['angle_deg']:.0f}°", ha="right", va="center", fontsize=8)
ax.axvline(0, color="k", lw=.8); ax.set_yticks([]); ax.set_xlabel("moment about the pivot along the rotation axis (N m)"); ax.legend(fontsize=8, loc="lower right")
ax.set_title("P0: demonstrated pivot moment (drive segment) vs the task-required interval", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "p0_wvm_check.png", dpi=110); print("wrote", OUT)
