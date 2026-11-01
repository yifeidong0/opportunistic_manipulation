"""PlayPolicy-style qualitative evaluation video: simulator clip on the left; right panel with the goal cube and the current cube
(3D, face colours), start / current error, error-vs-time curve with the 30° threshold, and the SO(3) trajectory on a sphere
(path of the cube's body +z axis in the world, goal marked). Reads a trial from eval.json (q_hist, q_goal) and its mp4.
  python -m opportunistic_play.reporting.eval_video results/oplay/s1/eval_jaw_no_step_cem 21
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from opportunistic_play.common import FACE_AXES, FACE_RGB, wxyz_to_R
from opportunistic_play.objects import BoxObject


def _cube_poly(ax, Rm, obj, alpha=1.0, scale=1.0):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    cols = []
    for fi, f in enumerate(obj.faces):
        P = f["verts"]; order = _order(P, f["n"]); V = (Rm @ P[order].T).T * scale
        cols.append((V, obj.rgb[fi] if hasattr(obj, "rgb") else (0.6, 0.6, 0.6)))
    # painter's order: faces facing the camera last
    cam = np.array([1.0, -1.5, 1.0])
    cols.sort(key=lambda t: float(np.mean(t[0] @ cam)))
    for V, rgb in cols:
        pc = Poly3DCollection([V], facecolor=(*rgb, alpha), edgecolor=(0.05, 0.05, 0.05, alpha), linewidth=0.8); ax.add_collection3d(pc)


_HULL_RGB = [(0.85, 0.15, 0.15), (0.95, 0.55, 0.1), (0.15, 0.55, 0.2), (0.15, 0.35, 0.8), (0.95, 0.95, 0.95), (0.95, 0.85, 0.1)]


def object_for_eval(eval_dir: Path, e: dict | None = None):
    """The object an evaluation cell manipulated: the manifest's object_spec (recorded from 2026-10-31 15:40 on), else the Phase 2.7 directory
    layout <grp>/<policy>/<object>/<effector> when <object> is a YCB model id, else the default 57 mm cube."""
    from opportunistic_play.objects import ObjectModel, MeshObject
    e = e if e is not None else (json.loads((Path(eval_dir) / "eval.json").read_text()) if (Path(eval_dir) / "eval.json").exists() else {})
    spec = (e.get("manifest") or {}).get("object_spec")
    if spec:
        return ObjectModel.from_spec(spec)
    from opportunistic_play.envs.effectors import YCB_MODELS
    cand = Path(eval_dir).parent.name
    if (YCB_MODELS / cand / "collision.ply").exists():
        return MeshObject(cand)
    return BoxObject([0.057] * 3)


def _obj_poly(ax, Rm, obj, alpha=1.0):
    """Draw the object at orientation Rm and set axis limits to its size: the colored cube for boxes, otherwise the convex hull with each
    facet colored by the dominant body axis of its normal (so orientation changes are visible on any shape)."""
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    half = 0.6 * float(getattr(obj, "size", 0.057))
    if isinstance(obj, BoxObject) or not hasattr(obj, "hull"):
        _cube_poly(ax, Rm, obj, alpha=alpha)
    else:
        H = obj.hull; c = np.asarray(H.vertices).mean(0); tris = (np.asarray(H.triangles) - c) @ Rm.T; N = np.asarray(H.face_normals)
        k = np.abs(N).argmax(1); sgn = (N[np.arange(len(N)), k] > 0).astype(int); cols = [(*_HULL_RGB[2 * kk + ss], alpha) for kk, ss in zip(k, sgn)]
        ax.add_collection3d(Poly3DCollection(list(tris), facecolors=cols, edgecolor=(0.1, 0.1, 0.1, 0.25 * alpha), linewidth=0.2))
    ax.set_xlim(-half, half); ax.set_ylim(-half, half); ax.set_zlim(-half, half)


def _order(P, n):
    c = P.mean(0); u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
    return np.argsort(np.arctan2((P - c) @ v, (P - c) @ u))


def render(eval_dir: Path, trial: int, out: Path | None = None, fps: int = 5):
    import imageio, matplotlib
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    e = json.loads((eval_dir / "eval.json").read_text()); t = next(x for x in e["trials"] if x["trial"] == trial)
    if "q_hist" not in t or "video" not in t:
        raise SystemExit("trial has no q_hist / video (older eval) ")
    obj = object_for_eval(eval_dir, e)
    frames = imageio.mimread(t["video"], memtest=False); ve = int(t.get("video_every", 2)); q = np.array(t["q_hist"]); th = np.array(t["th_hist"])
    Rg = wxyz_to_R(t["q_goal"]).as_matrix(); n = len(frames); T = len(th) - 1
    out = out or eval_dir / "video" / f"trial{trial:02d}_{t.get('goal_class', t.get('goal'))}_panel.mp4"
    writer = imageio.get_writer(out, fps=fps, codec="libx264", quality=7); h = frames[0].shape[0]
    zs = np.array([wxyz_to_R(qq).as_matrix()[:, 2] for qq in q])          # body +z axis in world over time
    xs = np.array([wxyz_to_R(qq).as_matrix()[:, 0] for qq in q])          # body +x axis (shows yaw)
    for i, fr in enumerate(frames):
        k = min(T, (i + 1) * ve)
        fig = plt.figure(figsize=(4.2, h / 100), dpi=100); fig.patch.set_facecolor("#6b6f74")
        for pos, Rm, lab in ((0.05, Rg, "goal"), (0.52, wxyz_to_R(q[k]).as_matrix(), "current")):
            ax = fig.add_axes([pos, 0.68, 0.43, 0.28], projection="3d"); ax.set_axis_off(); ax.set_facecolor("#6b6f74")
            _obj_poly(ax, Rm, obj); ax.view_init(elev=28, azim=-55)
            ax.set_title(lab, color="white", fontsize=11, pad=0)
        fig.text(0.27, 0.655, f"{th[0]:.0f}° at start", color="white", ha="center", fontsize=9); fig.text(0.74, 0.655, f"{th[k]:.0f}° to goal", color="white", ha="center", fontsize=9)
        ax2 = fig.add_axes([0.16, 0.44, 0.78, 0.19]); ax2.set_facecolor("#6b6f74")
        ax2.plot(np.arange(k + 1) / 10, th[:k + 1], color="#2a2a8a", lw=1.5); ax2.plot([k / 10], [th[k]], "o", color="white", ms=5)
        ax2.axhline(30, color="#58b47e", ls="--", lw=1); ax2.set_xlim(0, T / 10); ax2.set_ylim(0, 185); ax2.set_ylabel("to goal (deg)", color="white", fontsize=8)
        ax2.tick_params(colors="white", labelsize=7); [sp.set_color("white") for sp in ax2.spines.values()]
        ax3 = fig.add_axes([0.02, -0.02, 0.96, 0.42], projection="3d"); ax3.set_axis_off(); ax3.set_facecolor("#6b6f74")
        u, v = np.mgrid[0:2 * np.pi:40j, 0:np.pi:20j]; ax3.plot_wireframe(np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), np.cos(v), color="white", alpha=0.15, lw=0.4)
        ax3.plot(zs[:k + 1, 0], zs[:k + 1, 1], zs[:k + 1, 2], color="#2a2a8a", lw=1.6); ax3.scatter(*zs[k], color="white", s=22); ax3.scatter(*Rg[:, 2], color="#e0473a", marker="*", s=70)
        ax3.plot(xs[:k + 1, 0], xs[:k + 1, 1], xs[:k + 1, 2], color="#e08a2a", lw=1.6); ax3.scatter(*xs[k], color="#e08a2a", s=22, edgecolor="white"); ax3.scatter(*Rg[:, 0], color="#e08a2a", marker="*", s=70, edgecolor="white")
        ax3.set_xlim(-0.75, 0.75); ax3.set_ylim(-0.75, 0.75); ax3.set_zlim(-0.75, 0.75); ax3.view_init(elev=25, azim=-60)
        fig.text(0.5, 0.025, "SO(3) trajectory: body +z (blue) and +x (orange) axes; stars = goal", color="white", fontsize=8, ha="center")
        fig.canvas.draw(); panel = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy(); plt.close(fig)
        if panel.shape[0] != h:
            import PIL.Image as Image
            panel = np.asarray(Image.fromarray(panel).resize((int(panel.shape[1] * h / panel.shape[0]), h)))
        writer.append_data(np.concatenate([np.asarray(fr)[..., :3], panel], 1))
    writer.close(); print(out); return out


if __name__ == "__main__":
    render(Path(sys.argv[1]), int(sys.argv[2]))
