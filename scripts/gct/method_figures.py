"""Figures for the method section of the GCT page (one per module), from the objects/effectors and one planned run.
  python scripts/gct/method_figures.py --run results/gct/runs/cube_tumble/push_table/VM_s0 [--out results/gct/fig]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.gct import reference as rf
from bdex.gct.effectors import Effector
from bdex.gct.motion import wxyz_to_R
from bdex.gct.objects import REPO, load_object
from bdex.gct.planner import fixture_faces

OBJS = [("cube2", "cube (DexCanvas cube2)"), ("cylinder1", "cylinder (DexCanvas cylinder1)"), ("bowl", "bowl (DexCanvas bowl, 48 convex parts)"), ("ball", "ball (6.5 cm sphere)")]


def _eq(ax, P):
    c = 0.5 * (P.min(0) + P.max(0)); r = 0.55 * float(np.max(P.max(0) - P.min(0)))
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)


def fig_atlas(out):
    fig = plt.figure(figsize=(16, 4.2))
    for k, (name, title) in enumerate(OBJS):
        o = load_object(name); a = o.atlas(); m = o.surface()
        ax = fig.add_subplot(1, 4, k + 1, projection="3d")
        V = m.vertices; F = m.faces[:: max(1, len(m.faces) // 1500)]
        ax.plot_trisurf(V[:, 0], V[:, 1], V[:, 2], triangles=F, color=(0.85, 0.75, 0.65, 0.25), linewidth=0)
        P, N = a["p"], a["n"]; L = 0.012 if name != "cylinder1" else 0.018
        ax.scatter(*P.T, s=10, c="tab:blue")
        ax.quiver(*P.T, *(N * L).T, color="tab:blue", linewidth=0.6, arrow_length_ratio=0.25)
        ax.set_title("%s\n%d patches c_i = (p_i, n_i, T_i)" % (title, len(P)), fontsize=10); _eq(ax, V); ax.set_axis_off()
    fig.suptitle("Module 1  contact atlas A(O): k-means surface patches of the mesh (point, outward normal, tangent frame) — no faces, no box parameters", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(out / "m1_atlas.png", dpi=110); plt.close(fig)


def fig_effectors(out):
    fig = plt.figure(figsize=(16, 4.2))
    for k, (kind, title) in enumerate([("jaw", "closed jaw (+ open-jaw grasp)"), ("tool:spatula_wide", "mounted spatula"), ("tool:hook_thin_long", "mounted hook"), ("tool:rod_thin", "mounted rod")]):
        e = Effector(kind); ax = fig.add_subplot(1, 4, k + 1, projection="3d")
        B = e.body; ax.scatter(*B.T, s=2, c="0.6")
        for f in e.faces:
            ax.quiver(*f["p"], *(0.02 * f["n"]), color="tab:orange", linewidth=1.5, arrow_length_ratio=0.3)
            ax.scatter(*f["p"], s=20, c="tab:orange")
        ax.scatter(0, 0, 0, s=40, c="k", marker="x")
        ax.set_title("%s\n%d working faces e = (e_p, e_n); x = TCP" % (title, len(e.faces)), fontsize=10); _eq(ax, B); ax.set_axis_off()
        ax.view_init(elev=20, azim=-60)
    fig.suptitle("Effector atlas of the student (TCP frame, z = approach): grey = body points used for the collision screen", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(out / "m1_effectors.png", dpi=110); plt.close(fig)


def env_contact_modes(obj, p, Rm, v, w, faces, tol=0.004):
    X = Rm.apply(obj.hull_pts) + p; out = []
    for fc in faces:
        d = (X - fc["p"]) @ fc["n"]; sel = (d <= max(d.min(), 0) + tol) & (d < 0.01)
        if fc["box"] is not None:
            c, Rz, h = fc["box"]; Lc = (X - c) @ Rz; other = [a for a in range(3) if a != fc["ax"]]
            sel &= (np.abs(Lc[:, other]) <= h[other] + 0.003).all(1) & (d > -0.01)
        for x in X[sel]:
            vp = v + np.cross(w, x - p); vn = vp @ fc["n"]; vt = np.linalg.norm(vp - vn * fc["n"])
            out.append((x, "separating" if vn > 0.02 else ("sliding" if vt > 0.01 else "sticking")))
    return out


def fig_feasibility(run, out):
    sj = json.loads((run / "screen.json").read_text()); z = np.load(run / "screen.npz")
    ref0, meta = rf.load(sj["teacher"]); obj = load_object(meta["object"])
    from bdex.gct.students import start_xy_for
    th = np.deg2rad(sj["theta_deg"]); ref = rf.retarget(ref0, th, start_xy_for(ref0, th))
    kt = z["kt"]; ki = np.searchsorted(ref["t"], kt).clip(0, len(ref["t"]) - 1)
    speed = np.linalg.norm(ref["w"][ki], axis=1) + np.linalg.norm(ref["v"][ki], axis=1) / 0.05
    picks = [0, int(np.argmax(speed)), len(kt) - 1]
    faces = fixture_faces(sj["fixtures"])
    fig = plt.figure(figsize=(16, 5))
    m = obj.surface(); F = m.faces[:: max(1, len(m.faces) // 1500)]
    for c, k in enumerate(picks):
        i = ki[k]; p = ref["pos"][i]; Rm = wxyz_to_R(ref["quat"][i]); s = 3.0
        ax = fig.add_subplot(1, 3, c + 1, projection="3d")
        V = Rm.apply(m.vertices) + p
        ax.plot_trisurf(V[:, 0], V[:, 1], V[:, 2], triangles=F, color=(0.85, 0.75, 0.65, 0.18), linewidth=0)
        P = Rm.apply(z["atlas_p"]) + p; res = np.minimum(z["push_lp"][k], 3.0)
        feas = z["push_cost"][k].min(1) < 1e5
        sc = ax.scatter(*P[feas].T, c=res[feas], cmap="RdYlGn_r", vmin=0, vmax=2, s=26, edgecolors="k", linewidths=0.3)
        ax.scatter(*P[~feas].T, c="0.75", s=8, marker="x")
        for x, mode in env_contact_modes(obj, p, Rm, ref["v"][i] / s, ref["w"][i] / s, faces):
            ax.scatter(*x, c={"sticking": "tab:blue", "sliding": "tab:purple", "separating": "w"}[mode], s=40, marker="s", edgecolors="k")
        for fx in sj["fixtures"]:
            cc, h = np.asarray(fx["center"]), np.asarray(fx["half"])
            xs = [cc[0] - h[0], cc[0] + h[0]]; ys = [cc[1] - h[1], cc[1] + h[1]]
            ax.plot([xs[0], xs[1], xs[1], xs[0], xs[0]], [ys[0], ys[0], ys[1], ys[1], ys[0]], [cc[2] + h[2]] * 5, color="0.4")
        n_ok = int((feas & (z["push_lp"][k] < 0.5)).sum())
        ax.set_title("keyframe t = %.2f s (teacher time)\nfeasible push contacts %d / %d" % (kt[k], n_ok, len(P)), fontsize=10)
        _eq(ax, V); ax.view_init(elev=22, azim=-70); ax.set_axis_off()
    cb = fig.colorbar(sc, ax=fig.axes, shrink=0.6, location="right"); cb.set_label("LP residual (x object weight); 0 = feasible")
    fig.suptitle("Module 2  state-dependent feasibility (%s, %s): environment contacts recomputed at every keyframe (squares: blue stick, purple slide, white separating);\n"
                 "atlas points coloured by the wrench LP; grey x = unreachable or effector body would collide" % (sj["teacher"], sj["student"]), fontsize=10.5)
    fig.savefig(out / f"m2_feasibility_{sj['teacher']}.png", dpi=110, bbox_inches="tight"); plt.close(fig)


def fig_modeseq(run, out):
    sj = json.loads((run / "screen.json").read_text()); z = np.load(run / "screen.npz")
    kt = z["kt"]; P = z["push_cost"].min(2)
    order = np.argsort(np.argmin(np.where(P < 1, np.arange(len(kt))[:, None], 999), axis=0))
    C = np.concatenate([z["none_cost"][:, None], P[:, order], z["grasp_cost"]], 1).T
    fig, ax = plt.subplots(1, 2, figsize=(16, 4.6), gridspec_kw=dict(width_ratios=[1.6, 1]))
    edges = np.concatenate([[kt[0]], 0.5 * (kt[1:] + kt[:-1]), [kt[-1]]])
    im = ax[0].pcolormesh(edges, np.arange(C.shape[0] + 1), np.minimum(C, 3), cmap="RdYlGn_r", vmin=0, vmax=3, shading="flat"); ax[0].invert_yaxis()
    ax[0].set_ylabel("contact state: none | push patches (sorted) | grasp pairs"); ax[0].set_xlabel("teacher time (keyframes)")
    ax[0].axhline(1, color="k", lw=0.8); ax[0].axhline(1 + P.shape[1], color="k", lw=0.8)
    inv = np.argsort(order)
    cols = plt.get_cmap("tab10")
    for q, s in enumerate(sj["sequences"][:5]):
        for g in s["segments"]:
            row = 0.5 if g["kind"] == "none" else (1 + inv[g["i"]] + 0.5 if g["kind"] == "push" else 1 + P.shape[1] + g.get("g", 0) + 0.5)
            ax[0].plot([g["t0"], g["t1"]], [row, row], color=cols(q), lw=3.5 - 0.5 * q, solid_capstyle="butt")
    fig.colorbar(im, ax=ax[0], label="node cost (LP residual + geometry)")
    ax[0].set_title("Module 3  cost of every contact state over the reference; lines = top contact sequences (Viterbi + diversity)", fontsize=10)
    ax[1].axis("off")
    lines = ["Top contact-mode sequences  M1 -> M2 -> ... (teacher time)"]
    for q, s in enumerate(sj["sequences"][:6]):
        segs = " -> ".join("%s[%.1f-%.1f]%s" % (g["kind"], g["t0"], g["t1"], (" p%d f%d" % (g["i"], g["face"])) if g["kind"] == "push" else "") for g in s["segments"])
        lines.append("%d (cost %.1f, %s): %s" % (q, s["cost"], s["variant"], segs))
    ax[1].text(0, 1, "\n\n".join(lines), va="top", fontsize=8.5, wrap=True)
    fig.tight_layout(); fig.savefig(out / f"m3_modeseq_{sj['teacher']}.png", dpi=110); plt.close(fig)


def fig_cem(run, out):
    sj = json.loads((run / "screen.json").read_text()); cj = json.loads((run / "cem.json").read_text())
    log = cj["log"]
    fig, ax = plt.subplots(1, 2, figsize=(12, 3.8))
    for it in log:
        ax[0].scatter(np.full(len(it["cost"]), it["iter"]), np.minimum(it["cost"], 20), s=10, c=["tab:green" if s_ else "tab:grey" for s_ in it["success"]])
    ax[0].plot([it["iter"] for it in log], [it["best"] for it in log], "k-", lw=2, label="best so far")
    ax[0].set_xlabel("CEM iteration (one PhysX rollout per dot; green = tracks the teacher within tolerance)"); ax[0].set_ylabel("cost"); ax[0].legend()
    Pm = np.array([it["probs"] for it in log])
    ax[1].stackplot(np.arange(len(log)), Pm.T, labels=["sequence %d" % i for i in range(Pm.shape[1])])
    ax[1].set_xlabel("CEM iteration"); ax[1].set_ylabel("sampling probability"); ax[1].legend(fontsize=7, loc="upper left")
    fig.suptitle("Module 4  cross-entropy search over continuous contact parameters (surface offset u,v; push direction tilt; depth; wrist roll; time scale) for %s / %s" % (sj["teacher"], sj["student"]), fontsize=10)
    fig.tight_layout(); fig.savefig(out / f"m4_cem_{sj['teacher']}_{sj['student']}.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--run", nargs="*", default=[]); ap.add_argument("--out", default=str(REPO / "results/gct/fig"))
    ap.add_argument("--static", action="store_true")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.static:
        fig_atlas(out); fig_effectors(out)
    for r in a.run:
        r = Path(r); fig_feasibility(r, out); fig_modeseq(r, out); fig_cem(r, out)
    print("figures in", out)
