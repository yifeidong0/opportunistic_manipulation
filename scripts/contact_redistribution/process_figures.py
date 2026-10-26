"""Process figures for one planned run and arm: (1) the student's candidate-contact atlas with the LP verdict and the chosen contact,
(2) the CEM optimisation (cost, success per iteration, first-success curve). Recomputes the LP screen from the stored spec (0.3 s).
  python scripts/contact_redistribution/process_figures.py <run_dir> <arm> --out results/wvm/fig/<name>
"""
import argparse, json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.contact_redistribution.contacts import ContactAtlas
from bdex.contact_redistribution.feasibility import screen_phase
from bdex.envs.cube_contact_transfer import load_config

C_OK, C_NO, C_TOP, C_PLAN, C_FIX = "#2a78d6", "#c9c6bd", "#eb6834", "#1baf7a", "#8b8f96"


def box_edges(dims):
    L, W, H = dims; c = np.array([[sx * L / 2, sy * W / 2, sz * H / 2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    e = [(0, 1), (0, 2), (1, 3), (2, 3), (4, 5), (4, 6), (5, 7), (6, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    return c, e


def atlas_figure(run, arm, out):
    d = json.loads((run / "plans.json").read_text()); r = d["methods"][arm]
    if d.get("config"):
        import os; os.environ["BDEX_CONFIG"] = str(Path(d["config"]).resolve())      # scene variant of the run
    cfg = load_config()
    cub = cfg["cuboids"][d["cuboid"]]; dims = [cub[k] for k in "LWH"]; mass = cub["mass"]
    specs = d.get("wvm_specs") or {}
    spec = specs.get(arm) or specs.get("wvm_task_WVM") or next((v for k, v in specs.items() if v and v.get("phases")), None)
    if spec is None:
        from bdex.contact_redistribution.wvm import wvm_from_task
        if d.get("goal"):
            _, ax_, ang_ = d["goal"].split(":"); axs_ = np.array([float(ax_ == c) for c in "xyz"]) * np.sign(float(ang_)); spec = wvm_from_task("flip", axs_, abs(np.deg2rad(float(ang_))), dims, mass, d["wall"]).to_dict()
        else:
            spec = wvm_from_task("yaw", np.array([0, 0, 1.0]), np.deg2rad(float(d.get("goal_yaw_deg", 90))), dims, mass, d["wall"]).to_dict()
    ph = spec["phases"][0]
    goal_type = "flip" if d.get("goal") else "yaw"
    atlas_f = run / "atlas.json"
    if atlas_f.exists():                                   # mesh atlas (non-box object): patches with normals
        from bdex.contact_redistribution.contacts import Contact
        a = json.loads(atlas_f.read_text()); atlas = ContactAtlas([Contact.from_dict(c) for c in a["contacts"]], dims=a["dims"])
    else:
        atlas = ContactAtlas.from_box(dims)
    Rw0 = np.eye(3); pw0 = np.array([cfg["task"]["start_xy"][0], cfg["task"]["start_xy"][1], dims[2] / 2])
    cands = screen_phase(ph["W_required"], ph["V"], ph.get("M", {}), atlas, Rw0, pw0, d["wall"], cfg, mass, effector=d["effector"], goal_type=goal_type, top_n=8, rising_push=bool(d.get("lp_rising_push", False)))
    lim = max(dims) * 0.9
    feas = [c for c in cands if c.feasible]; top = sorted(feas, key=lambda c: (c.F, -c.margin))[:8]
    pts = {c.cid: c for c in cands}
    fig = plt.figure(figsize=(7.2, 6)); ax = fig.add_subplot(111, projection="3d")
    if atlas_f.exists():
        for c in atlas.contacts:                            # patch normals of the mesh atlas
            p_ = np.asarray(c.p_obj); n_ = np.asarray(c.n_obj); ax.plot(*zip(p_, p_ + 0.012 * n_), color="#bbb", lw=0.8)
        if cub.get("shape") == "cylinder":                  # wireframe: axis along x, radius r
            r_ = float(cub["radius"]); th = np.linspace(0, 2 * np.pi, 48)
            for x_ in (-dims[0] / 2, dims[0] / 2):
                ax.plot(np.full_like(th, x_), r_ * np.cos(th), r_ * np.sin(th), color="#1d1c19", lw=1.0)
            for t_ in np.linspace(0, 2 * np.pi, 8, endpoint=False):
                ax.plot([-dims[0] / 2, dims[0] / 2], [r_ * np.cos(t_)] * 2, [r_ * np.sin(t_)] * 2, color="#1d1c19", lw=0.6)
    else:
        corners, edges = box_edges(dims)
        for a, b in edges:
            ax.plot(*zip(corners[a], corners[b]), color="#1d1c19", lw=1.2)
    # atlas points
    for c in atlas.contacts:
        cc = pts.get(c.cid); p = np.asarray(c.p_obj)
        if cc is None or not cc.feasible:
            ax.scatter(*p, s=9, color=C_NO, depthshade=False)
    for cc in feas:
        ax.scatter(*cc.p_obj, s=14 + 60 * min(1.0, 2.0 / max(cc.F, 0.1)), color=C_OK, alpha=0.85, depthshade=False)
    for cc in top:
        ax.scatter(*cc.p_obj, s=120, marker="*", color=C_TOP, edgecolor="k", lw=0.4, depthshade=False, zorder=5)
    # chosen contact of the final plan
    P0 = r["P"][0]; face = int(P0[0])
    if face >= 6 and atlas_f.exists():
        c6 = atlas.contacts[face - 6]; ax.scatter(*c6.p_obj, s=220, marker="o", facecolor="none", edgecolor=C_PLAN, lw=2.5, depthshade=False, zorder=6)
    if face < 6:
        cp = ContactAtlas.planner_to_box(dims, face, P0[1], P0[2]); ax.scatter(*cp.p_obj, s=220, marker="o", facecolor="none", edgecolor=C_PLAN, lw=2.5, depthshade=False, zorder=6)
        n = np.asarray(cp.n_obj); ax.quiver(*(np.asarray(cp.p_obj) + 0.02 * n), *(-0.018 * n), color=C_PLAN, lw=2.5, arrow_length_ratio=0.35)
    # pivot edge and rotation axis
    tip = np.asarray(ph["V"]["tip_world"]); axis = np.asarray(ph["V"]["axis_world"])
    if goal_type == "flip":
        from bdex.contact_redistribution.wvm import _box_bottom_edge_pivot
        e, pair = _box_bottom_edge_pivot(dims, Rw0, np.zeros(3), tip); ax.plot(*zip(pair[0], pair[1]), color="#555", lw=5, label="pivot edge")
    # fixture
    if d["wall"] in ("wall", "ledge", "corner"):
        w = cfg["wall"]; y = w["y_wall"] - pw0[1]; h = w["ledge_height"] if d["wall"] == "ledge" else min(w["height"], 2 * lim)
        xs = np.array([-lim, lim]); zs = np.array([-dims[2] / 2, -dims[2] / 2 + h]); X, Z = np.meshgrid(xs, zs); ax.plot_surface(X, np.full_like(X, y), Z, color=C_FIX, alpha=0.5)
        fname = "5 mm stop" if (d["wall"] == "ledge" and float(w["ledge_height"]) < 0.01) else d["wall"]
        ax.text(0, y, -dims[2] / 2 + h + 0.005, fname, color="#555", fontsize=8)
    if d["wall"] == "corner":
        x = cfg["wall"]["corner_x"] - pw0[0]; ys = np.array([-0.12, 0.12]); Y, Z = np.meshgrid(ys, np.array([-dims[2] / 2, -dims[2] / 2 + cfg["wall"]["height"]])); ax.plot_surface(np.full_like(Y, x), Y, Z, color=C_FIX, alpha=0.35)
    ylim_hi = lim
    if d["wall"] in ("wall", "ledge", "corner"):
        ylim_hi = max(lim, cfg["wall"]["y_wall"] - pw0[1] + 0.03)
    ax.set_box_aspect((1, (lim + ylim_hi) / (2 * lim), 0.8))
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, ylim_hi); ax.set_zlim(-dims[2] / 2 - 0.01, lim)
    ax.view_init(elev=28, azim=-55); ax.set_axis_off()
    W = ph["W_required"]
    ax.set_title("%s · %s · %s\n%d / %d candidates LP-feasible (blue, size ∝ 1/F); ★ top-8 prior; ○ chosen contact" % (
        d["cuboid"], d["effector"], d["wall"], len(feas), len(cands)), fontsize=10)
    fig.text(0.02, 0.02, "W_required: τ_pivot ≥ %.3f N m   V: axis %s, %d°   M: %s" % (W.get("tau_min", 0), np.round(axis, 1).tolist(), int(np.degrees(ph["V"]["angle_rad"])), ph.get("M", {}).get("required_support", [])), fontsize=8, color="#5a5852")
    fig.tight_layout(); fig.savefig(out / "atlas.png", dpi=130); plt.close(fig)
    return dict(n_feasible=len(feas), n=len(cands), top=[(c.kind, c.face, c.s, c.h, c.F) for c in top], chosen=P0)


def cem_figure(run, arm, out):
    d = json.loads((run / "plans.json").read_text()); r = d["methods"][arm]
    p = json.loads((run / f"{arm}_{r['best_graph'].replace('+', '_')}.json").read_text())["predicted"]
    log = p["cem_log"]; prs = p.get("per_rollout_success", [])
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.2))
    it = [l["iter"] + 1 for l in log]
    axs[0].plot(it, [l["best_cost"] for l in log], "-o", color=C_OK, label="best"); axs[0].plot(it, [l["mean_cost"] for l in log], "-o", color=C_NO, label="population mean")
    axs[0].set_xlabel("CEM iteration"); axs[0].set_ylabel("cost"); axs[0].legend(fontsize=8); axs[0].grid(alpha=.3); axs[0].set_title("optimisation", fontsize=10)
    axs[1].bar(it, [l["success_rate"] for l in log], color=C_TOP); axs[1].set_xlabel("CEM iteration"); axs[1].set_ylabel("success in population"); axs[1].set_ylim(0, 1); axs[1].grid(alpha=.3); axs[1].set_title("successes per iteration", fontsize=10)
    if prs:
        cum = np.cumsum(prs); axs[2].step(np.arange(1, len(prs) + 1), cum, where="post", color=C_PLAN); first = next((i + 1 for i, s in enumerate(prs) if s), None)
        if first:
            axs[2].axvline(first, color=C_TOP, ls="--"); axs[2].text(first + 2, 0.5, "first success\nrollout %d" % first, fontsize=8, color=C_TOP)
    axs[2].set_xlabel("rollout"); axs[2].set_ylabel("cumulative successes"); axs[2].grid(alpha=.3); axs[2].set_title("search effort", fontsize=10)
    fig.suptitle("%s · %s" % (run.name, arm), fontsize=10); fig.tight_layout(); fig.savefig(out / "cem.png", dpi=130); plt.close(fig)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("arm"); ap.add_argument("--out", required=True)
    a = ap.parse_args(); run = Path(a.run); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    info = atlas_figure(run, a.arm, out); cem_figure(run, a.arm, out)
    (out / "info.json").write_text(json.dumps(info, indent=1, default=float)); print("wrote", out, info["n_feasible"], "/", info["n"])


if __name__ == "__main__":
    main()
