"""Import one DexCanvas trajectory: TeacherRecord (object-centric, forces known), general phases, contact timeline
figure, overlay video (top + side view with mesh outline, hand skeleton, contact points and force arrows).

  python scripts/dexcanvas/import_traj.py --shard 75 --row 88 [--out results/dexcanvas/<traj>] [--no-video]
"""
import argparse, json
from pathlib import Path

import numpy as np

from bdex.contact_redistribution.dexcanvas_import import dexcanvas_record, infer_phases_general, load_row, summarize_general

ROOT = Path("/home/yif/datasets/dexcanvas")
SKEL = [(0, 1), (1, 2), (2, 3), (3, 17), (0, 4), (4, 5), (5, 6), (6, 18), (0, 7), (7, 8), (8, 9), (9, 19), (0, 10), (10, 11), (11, 12), (12, 20),
        (0, 13), (13, 14), (14, 15), (15, 16)]
COL = dict(thumb="#eb6834", index="#2a78d6", middle="#1baf7a", ring="#eda100", pinky="#6250d6", palm="#e87ba4", table="#8b8f96")


def timeline_png(rec, phases, extras, path):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.spatial.transform import Rotation as R
    ts = np.asarray(rec.t); ids = [i for i in rec.contact_ids()]
    pose = np.asarray(rec.pose); rot = R.from_quat(pose[:, [4, 5, 6, 3]])
    ang = np.degrees((rot * rot[0].inv()).magnitude())
    fig, ax = plt.subplots(3, 1, figsize=(9, 5.5), sharex=True, gridspec_kw=dict(height_ratios=[len(ids), 2, 2]))
    for j, i in enumerate(ids):
        on = np.array([c["active"] for c in rec.contacts if c["contact_id"] == i]); md = [c["mode"] for c in rec.contacts if c["contact_id"] == i]
        fn = np.array([np.linalg.norm(c["f_obj"]) for c in rec.contacts if c["contact_id"] == i])
        y = len(ids) - 1 - j
        for k in range(len(ts) - 1):
            if on[k]:
                ax[0].add_patch(plt.Rectangle((ts[k], y + 0.15), ts[k + 1] - ts[k], 0.7, color=COL.get(i, "#888"), alpha=0.35 if md[k] == "slide" else 0.9, lw=0))
        ax[0].text(ts[0] - 0.02, y + 0.5, i, ha="right", va="center", fontsize=9)
        ax[1].plot(ts, fn, color=COL.get(i, "#888"), lw=1, label=i)
    ax[0].set_ylim(0, len(ids)); ax[0].set_yticks([]); ax[0].set_title(f"{extras['trajectory_id']} · {extras['category']} · label {extras['label']} — contacts (light = sliding)", fontsize=10)
    for p in phases:
        for a in ax:
            a.axvline(p.t_start, color="k", lw=0.5, ls=":")
        ax[0].text(p.t_start, len(ids) - 0.05, f"{p.phase_id}", fontsize=7, va="top")
    ax[1].set_ylabel("|f| (N)"); ax[1].legend(fontsize=7, ncol=6, loc="upper right")
    ax[2].plot(ts, ang, "k", lw=1.2, label="rotation from start (deg)"); ax[2].plot(ts, pose[:, 2] * 100, "g", lw=1, label="z (cm)")
    ax[2].legend(fontsize=7); ax[2].set_xlabel("t (s)"); ax[2].set_xlim(ts[0], ts[-1])
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


def overlay_mp4(rec, extras, path, fps_out=25, stride=None):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import imageio.v2 as imageio
    from scipy.spatial.transform import Rotation as R
    ts = np.asarray(rec.t); pose = np.asarray(rec.pose); rot = R.from_quat(pose[:, [4, 5, 6, 3]])
    J = extras["joints"]; mesh = extras["mesh"]; raw = extras["raw"]
    stride = stride or max(1, int(round((1 / rec.dt) / fps_out)))
    V = mesh.vertices[np.random.RandomState(0).choice(len(mesh.vertices), min(600, len(mesh.vertices)), replace=False)] if len(mesh.vertices) > 8 else mesh.vertices
    hull = mesh.convex_hull
    allp = np.concatenate([J.reshape(-1, 3), pose[:, :3]]); lo, hi = allp.min(0) - 0.05, allp.max(0) + 0.05
    frames = []
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.6))
    for t in range(0, len(ts), stride):
        for a in ax: a.cla()
        Rw = rot[t]; hv = Rw.apply(hull.vertices) + pose[t, :3]
        for a, (ix, iy, nm) in zip(ax, [(0, 1, "top view (x, y)"), (0, 2, "side view (x, z)")]):
            from scipy.spatial import ConvexHull
            h2 = ConvexHull(hv[:, [ix, iy]]); poly = hv[h2.vertices][:, [ix, iy]]
            a.fill(poly[:, 0], poly[:, 1], color="#d9a04a", alpha=0.55, lw=1, ec="k")
            for i, j in SKEL:
                a.plot([J[t, i, ix], J[t, j, ix]], [J[t, i, iy], J[t, j, iy]], color="#777", lw=1.2)
            a.scatter(J[t, :, ix], J[t, :, iy], s=6, color="#555")
            for f, d in raw[t].items():
                pw = Rw.apply(d["p"]) + pose[t, :3]; fw = Rw.apply(d["f"])
                a.scatter(pw[ix], pw[iy], s=60, color=COL.get(f, "#888"), ec="k", zorder=5)
                sc = 0.004
                a.arrow(pw[ix], pw[iy], fw[ix] * sc, fw[iy] * sc, color=COL.get(f, "#888"), width=0.0015, zorder=6)
            if iy == 2:
                a.axhline(0, color="k", lw=1)
            a.set_xlim(lo[ix], hi[ix]); a.set_ylim(lo[iy], hi[iy]); a.set_aspect("equal"); a.set_title(nm, fontsize=9)
        ang = np.degrees((rot[t] * rot[0].inv()).magnitude())
        fig.suptitle(f"{extras['trajectory_id']} {extras['category']}  t = {ts[t]:.2f} s  rotation {ang:.0f}°  z {pose[t, 2] * 100:.1f} cm  (arrows: force ON the object, 4 mm/N)", fontsize=9)
        fig.canvas.draw()
        frames.append(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy())
    plt.close(fig)
    imageio.mimwrite(path, frames, fps=fps_out, codec="libx264", quality=7, macro_block_size=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, required=True); ap.add_argument("--row", type=int, required=True)
    ap.add_argument("--out", default=None); ap.add_argument("--no-video", action="store_true"); ap.add_argument("--mass", type=float, default=None)
    a = ap.parse_args()
    row = load_row(ROOT / "data" / f"train-{a.shard:05d}.parquet", a.row)
    rec, extras = dexcanvas_record(row, ROOT, mass=a.mass)
    out = Path(a.out or f"results/dexcanvas/{row['trajectory_id']}"); out.mkdir(parents=True, exist_ok=True)
    rec.save(out / "teacher_record.json")
    phases = infer_phases_general(rec)
    (out / "phases.json").write_text(json.dumps([p.to_dict() for p in phases], indent=1))
    txt = summarize_general(phases); (out / "phases.txt").write_text(txt); print(txt)
    timeline_png(rec, phases, extras, out / "timeline.png")
    summ = dict(trajectory_id=extras["trajectory_id"], category=extras["category"], label=extras["label"], shard=a.shard, row=a.row, fps=extras["fps"],
                frames=len(rec.t), duration_s=rec.t[-1], dims_m=rec.object_dims, mass_kg=rec.mass, n_phases=len(phases),
                n_rotation_phases=sum(1 for p in phases if p.objective["type"] in ("yaw", "rotation")),
                total_rot_deg=float(np.degrees(sum(p.objective["angle_rad"] for p in phases))),
                events=[e for p in phases for e in p.objective["events"]], contacts=rec.contact_ids())
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    if not a.no_video:
        overlay_mp4(rec, extras, out / "overlay.mp4")
    print("wrote", out)


if __name__ == "__main__":
    main()
