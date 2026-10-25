"""P1: is the LP relaxation reliable? (a) screen the box atlas for the cube tumble (teacher 9610 phase 5 and the task-only spec) and the
cuboid_01 yaw (teacher synthetic and task-only); (b) false-rejection test against plans that succeeded in physics; (c) optional CPU
pre-verification rollouts of the top candidates (--verify). Writes results/wvm/p1_*.json, p1_candidates.png and p1_lp_check.html.
  python scripts/contact_redistribution/wvm_p1.py [--verify]
"""
import argparse, json, time
from pathlib import Path

import numpy as np

from bdex.contact_redistribution.contacts import ContactAtlas
from bdex.contact_redistribution.feasibility import false_rejection, screen_phase
from bdex.contact_redistribution.wvm import WVMSpec
from bdex.envs.cube_contact_transfer import load_config

OUT = Path("results/wvm"); cfg = load_config()
KNOWN = {
    "cube_tumble": [dict(name="wrench_informed plain K1c (GPU 0.38)", face=4, s=-0.59, h=0.90), dict(name="wrench_informed ledge K1c (GPU 0.47)", face=4, s=-0.29, h=0.90),
                    dict(name="wrench_informed K2 (GPU 0.59)", face=4, s=-0.22, h=0.95), dict(name="hand-made press (CPU success, 178 N, pre-v3)", face=4, s=0.0, h=0.95),
                    ],
    "cuboid01_yaw": [dict(name="goal-only c01 (0.88) push 1", face=0, s=-0.29, h=0.62), dict(name="goal-only c01 (0.88) push 2", face=2, s=-0.47, h=0.36),
                     dict(name="functional c01 (0.81) push 1", face=0, s=0.81, h=0.58), dict(name="goal2x c01 push 1", face=0, s=0.70, h=0.61)],
}


def run_case(label, spec_file, phase_idx, dims, mass, fixture, goal_type, Rw, pw, effector="jaw"):
    spec = WVMSpec.load(spec_file); ph = spec.rotating()[phase_idx]
    atlas = ContactAtlas.from_box(dims)
    t0 = time.time()
    cands = screen_phase(ph.W_required, ph.V, ph.M, atlas, Rw, pw, fixture, cfg, mass, effector=effector, goal_type=goal_type, top_n=8)
    dt = time.time() - t0
    feas = [c for c in cands if c.feasible]
    fr = false_rejection(KNOWN["cube_tumble" if goal_type == "flip" else "cuboid01_yaw"], atlas, cands)
    print(f"== {label}: {len(feas)} feasible of {len(atlas.contacts)} in {dt:.1f} s; false rejection {fr['rejected']}/{fr['n']}")
    for c in feas[:8]:
        print(f"   {c.kind:5s} face {c.face} s {c.s:+.2f} h {c.h:.2f}  F {c.F:5.1f} N  tau_student [{c.tau_student[0]:.4f},{c.tau_student[1]:.4f}]  delta {c.delta:+.2f} elev {c.elev:+.2f} margin {c.margin:.2f}")
    for r in fr["rows"]:
        print(f"   known {r['name']:48s} face {r['face']} s {r['s']:+.2f} h {r['h']:.2f} -> {'accepted' if r['accepted'] else 'REJECTED'}" + (f" (nearest F {r['nearest_F']:.1f} N)" if r['nearest_F'] else ""))
    res = dict(label=label, spec=str(spec_file), phase=phase_idx, n_feasible=len(feas), n_total=len(atlas.contacts), lp_seconds=dt,
               top=[c.to_dict() for c in feas[:8]], false_rejection=fr, tau_required=[ph.W_required["tau_min"], ph.W_required["tau_max"]])
    (OUT / f"p1_{label}.json").write_text(json.dumps(res, indent=1))
    return res, cands, atlas


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--verify", action="store_true"); a = ap.parse_args()
    I3 = np.eye(3)
    cube = dict(dims=[0.087, 0.087, 0.081], mass=0.30, pw=np.array([-0.12, 0.05, 0.0405]))
    c01 = dict(dims=[0.12, 0.10, 0.06], mass=0.25, pw=np.array([-0.12, 0.05, 0.03]))
    results = {}
    # the teacher spec for the student's cube: use 9610 phase 5 (lever press, tau_onset 0.0095 for the 5.2 cm cube) scaled? No: W_required is
    # recomputed for the student's object from V (axis, tip) + geometry in screen_phase via tau_g; tau_min/tau_max from the spec are the
    # teacher's object. Use the task-only spec for the student's cube and keep the teacher spec as the V/M source: build a hybrid here.
    task_flip = WVMSpec.load(OUT / "wvm_task_flip.json"); t9610 = WVMSpec.load(OUT / "wvm_dexcanvas_9610.json")
    hyb = task_flip.to_dict(); hyb["phases"][0]["V"] = t9610.phases[0]["V"]; hyb["phases"][0]["M"] = t9610.phases[0]["M"]
    hyb["phases"][0]["V"]["axis_world"] = [-1.0, 0.0, 0.0]; hyb["phases"][0]["V"]["tip_world"] = [0.0, 1.0, 0.0]   # the student's goal direction
    hyb["name"] = "teacher9610_V_M_on_student_cube"; (OUT / "wvm_hybrid_cube.json").write_text(json.dumps(hyb, indent=1))
    results["cube_task"], cands_t, atlas = run_case("cube_task", OUT / "wvm_task_flip.json", 0, cube["dims"], cube["mass"], "none", "flip", I3, cube["pw"])
    results["cube_teacher"], cands_te, _ = run_case("cube_teacher", OUT / "wvm_hybrid_cube.json", 0, cube["dims"], cube["mass"], "none", "flip", I3, cube["pw"])
    results["cube_ledge"], _, _ = run_case("cube_ledge", OUT / "wvm_task_flip.json", 0, cube["dims"], cube["mass"], "ledge", "flip", I3, cube["pw"])
    results["c01_yaw_task"], cands_y, atlas_y = run_case("c01_yaw_task", OUT / "wvm_task_yaw.json", 0, c01["dims"], c01["mass"], "wall", "yaw", I3, c01["pw"])
    results["c01_yaw_teacher"], _, _ = run_case("c01_yaw_teacher", OUT / "wvm_synthetic_cuboid_01.json", 0, c01["dims"], c01["mass"], "wall", "yaw", I3, c01["pw"])
    (OUT / "p1_summary.json").write_text(json.dumps({k: dict(n_feasible=v["n_feasible"], n_total=v["n_total"], lp_seconds=v["lp_seconds"], false_rejection=v["false_rejection"]["false_rejection_rate"], tau_required=v["tau_required"]) for k, v in results.items()}, indent=1))
    # figure: top view of the cube atlas, feasible candidates by F
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.6))
    for ax, (cands, dims, title) in zip(axs, [(cands_t, cube["dims"], "cube tumble toward +y (task spec)"), (cands_y, c01["dims"], "cuboid_01 yaw +90° with wall (task spec)")]):
        L, W, H = dims
        ax.add_patch(plt.Rectangle((-L / 2, -W / 2), L, W, fill=False, lw=1.5))
        for c in cands:
            p = np.asarray(c.p_obj)
            if c.n_obj[2] < -0.5:
                continue
            col = "#2a78d6" if c.kind == "press" else "#eb6834"
            if c.feasible:
                ax.scatter(p[0], p[1], s=20 + 400 / (1 + c.F), color=col, alpha=.8, ec="k", lw=.5)
            else:
                ax.scatter(p[0], p[1], s=10, color="#bbb", alpha=.6)
        ax.set_aspect("equal"); ax.set_title(title, fontsize=9); ax.set_xlabel("x_obj (m)"); ax.set_ylabel("y_obj (m)")
    axs[0].text(0, -0.065, "blue = top press, orange = side push (faces drawn at their edge); size ∝ 1 / minimal force; grey = infeasible", fontsize=7, ha="center")
    fig.tight_layout(); fig.savefig(OUT / "p1_candidates.png", dpi=110)
    # html fragment for the page
    def fam(v):
        return ", ".join("%s face %d s %+.1f h %.2f (%.1f N)" % (c["kind"], c["face"], c["s"], c["h"], c["F"]) for c in v["top"][:3])
    rows = "".join("<tr><td>%s</td><td>%d / %d</td><td>%.1f s</td><td>%d / %d</td><td>%s</td></tr>" % (k, v["n_feasible"], v["n_total"], v["lp_seconds"], v["false_rejection"]["rejected"], v["false_rejection"]["n"], fam(v)) for k, v in results.items())
    html = ('<p class="note">Box atlas: 6 faces × 5 × 9 points; one LP per candidate (active force inside the pad cone, table / pivot-edge / wall points unilateral with friction, '
            'force balance with gravity, moment about the pivot = τ_min). Known successful plans must be accepted (false-rejection test).</p>'
            '<div class="tbl"><table><thead><tr><th>case</th><th>feasible candidates</th><th>LP time (all candidates)</th><th>known plans rejected</th><th>cheapest families</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
            '<figure class="fig"><img src="media/p1_candidates.png"><figcaption>Feasible candidate contacts for the cube tumble and the cuboid yaw (top view of the object)</figcaption></figure>')
    (OUT / "p1_lp_check.html").write_text(html)
    if a.verify:
        pass   # pre-verification rollouts are run by wvm_p1_verify.py (CPU pool, guarded)


if __name__ == "__main__":
    main()
