"""Task visuals for the report: each condition's reset state (frozen grasp) from the side camera and a close-up of the
grasp, plus a top-down layout map (matplotlib) with robot base, ball start range, riser, platform and target.

  python render_scene.py --out results/figures
"""
import argparse
import json
from pathlib import Path

import gymnasium as gym
import imageio
import numpy as np
import sapien
import torch

import bstep.env as E
from mani_skill.sensors.camera import CameraConfig
from mani_skill.utils import sapien_utils


def grasp_closeup(u, out):
    """Close-up camera on the gripper at reset."""
    tcp = u.agent.tcp.pose.p[0].cpu().numpy()
    cam = u.scene.add_camera("closeup", sapien_utils.look_at(eye=tcp + np.array([-0.05, 0.42, 0.18]), target=tcp + np.array([0.08, 0.05, -0.04])),
                             640, 480, 0.9, 0.01, 10)
    u.scene.update_render()
    cam.camera.take_picture()
    rgb = cam.camera.get_picture("Color")[0, ..., :3].cpu().numpy()
    imageio.imwrite(out, (np.clip(rgb, 0, 1) * 255).astype(np.uint8) if rgb.dtype != np.uint8 else rgb)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/figures")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for cond in ("skillet", "spatula", "plate", "bare_gripper"):
        env = gym.make("BasketballStep-v0", condition=cond, num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose",
                       reward_mode="dense", render_mode="rgb_array")
        env.reset(seed=E.TASK["eval"]["seeds_start"])
        u = env.unwrapped
        for _ in range(3):
            a_ = np.zeros(7, dtype=np.float32); a_[6] = 1.0
            env.step(a_)
        imageio.imwrite(out / f"start_{cond}.png", env.render()[0].cpu().numpy())
        try:
            grasp_closeup(u, out / f"grasp_{cond}.png")
        except Exception as e:  # close-up is optional
            print("closeup failed", cond, e)
        env.close()

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = E.TASK
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    st = t["step"]
    ax.add_patch(plt.Rectangle((st["x_edge"], -st["width"] / 2), st["depth"], st["width"], color="#7f93b3", alpha=0.7, label="platform (top z = 0.24 m)"))
    R = t["ball"]["radius"]
    x0 = st["x_edge"] - R - t["ball"]["start_gap"]
    ax.add_patch(plt.Circle((x0, 0), R, color="#f26b15", alpha=0.8, label="ball start (R = 0.12 m)"))
    n = t["ball"]["start_xy_noise"]
    ax.add_patch(plt.Rectangle((x0 - n, -n), 2 * n, 2 * n, fill=False, ls="--", color="k", lw=1, label="ball-center start range ±1.5 cm"))
    xt = st["x_edge"] + R + t["target"]["x_offset"]
    ax.add_patch(plt.Circle((xt, 0), R, fill=False, ls=":", color="#d1495b", lw=2, label="shaping target (ball on top)"))
    ax.axvline(st["x_edge"] + R + t["success"]["delta"], color="#2a9d8f", lw=1.5, label="success: x ≥ x_edge + R + 0.02")
    bp = t["robot"]["base_pos"]
    ax.add_patch(plt.Circle(bp[:2], 0.07, color="#555", label="xArm7 base (fixed)"))
    yaw = np.deg2rad(t["robot"]["base_yaw_deg"])
    ax.arrow(bp[0], bp[1], 0.12 * np.cos(yaw), 0.12 * np.sin(yaw), width=0.006, color="#555")
    ax.plot(*t["robot"]["start_tcp_pos"][:2], "k^", ms=8, label="start TCP (z = 0.40 m)")
    ax.axvline(st["x_edge"], color="#33415c", lw=3)
    ax.text(st["x_edge"] + 0.01, -0.38, "riser face x = 0\n(vertical, 0.24 m)", fontsize=8, color="#33415c")
    ax.set_xlim(-0.6, 0.65); ax.set_ylim(-0.6, 0.45); ax.set_aspect("equal")
    ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)"); ax.set_title("Top-down layout (world frame)")
    ax.legend(fontsize=7, loc="upper left", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(out / "layout_topdown.png", dpi=150)
    print("done")
