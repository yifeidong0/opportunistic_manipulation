"""Grasp gate (sec. 5 gate 2): bounded candidate search per tool, dynamic retention test, freeze one grasp.

For every candidate (grasp point on the handle / rim, tool tilt about the approach axis, insertion depth):
  1. place robot (shared start configuration, jaws open) and tool; reject if the open gripper already penetrates the tool
     with a non-finger link;
  2. close the jaws for 0.8 s while the tool is held in place kinematically (reset-time placement only), then release
     and settle for 1 s under gravity, held only by jaw contact;
  3. retention test with the EE controller at full commanded speed: lift/lower 10 cm, +-y 10 cm, +-x 6 cm,
     roll/pitch +-19 deg, then a load test: an external downward force of one ball weight (0.6 kg * g) applied for 2 s
     at the functional-region center and 2 s at its outer edge / leading edge (test only, never used in RL);
  4. pass if the tool never leaves the jaws, slip <= 1 cm and <= 5 deg relative to the settled grasp.
The passing candidate with the smallest slip is frozen into grasp_preflight.json (`selected`), together with the settled
robot qpos and tool pose used at every reset. All candidates are logged.

  PYTHONPATH=src python experiments/basketball_step/preflight_grasp.py [--tools skillet spatula plate]
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import gymnasium as gym
import numpy as np
import sapien
import torch
import trimesh
from transforms3d.euler import euler2mat
from transforms3d.quaternions import mat2quat, quat2mat

import bstep.env as E
from preflight_reach import tcp_start_pose

EXP = E.EXP


def tool_vertices(tid):
    return np.concatenate([trimesh.load(f, force="mesh").vertices for f in sorted(glob.glob(str(E.TOOLS / tid / "collision_*.obj")))])


def center_along(V, p, axis, rad=0.006):
    """Midpoint of the tool material along `axis` through point p (tool frame), so the jaws close symmetrically."""
    d = V - p
    along = d @ axis
    perp = np.linalg.norm(d - np.outer(along, axis), axis=1)
    s = along[perp < rad]
    if len(s) < 3:
        return None, 0.0
    return p + axis * (s.min() + s.max()) / 2, float(s.max() - s.min())


def candidates(cond, meta, V, round2=False):
    """Yield (name, R_tool_world, grasp point in tool frame, depth). Round 2 (skillet only, pre-registered after
    round 1 failed): deeper insertion 3-4 cm near the pan-handle junction with the handle-levelling tilt."""
    p0, R0 = tcp_start_pose()
    out = []
    if cond == "skillet" and round2:
        slope = np.arctan2(0.087 - 0.05, 0.254 - 0.11)
        for y in (-0.17, -0.18, -0.19):
            xs = [h["x"] for h in meta["handle_sections"] if abs(h["y"] - y) < 1e-6]
            x = xs[0] if xs else float(np.interp(y, [-0.20, -0.18, -0.165, -0.15], [h["x"] for h in sorted(meta["handle_sections"], key=lambda h: h["y"])]))
            for d in (0.03, 0.04):
                out.append((f"r2_handle_y{y:+.3f}_tilt-14_d{d:.2f}", euler2mat(-slope, 0, 0, "sxyz"), np.array([x, y, 0.07]), d))
    elif cond == "skillet":   # handle toward -y world, pan opening +z; jaws across the handle thickness
        slope = np.arctan2(0.087 - 0.05, 0.254 - 0.11)
        for y in (-0.15, -0.165, -0.18, -0.20):
            for tilt in (0.0, -slope):
                Rw = euler2mat(tilt, 0, 0, "sxyz")
                xs = [h["x"] for h in meta["handle_sections"] if abs(h["y"] - y) < 1e-6]
                pg = np.array([xs[0] if xs else 0.0, y, 0.07])
                for d in (0.01, 0.02):
                    out.append((f"handle_y{y:+.3f}_tilt{np.rad2deg(tilt):+.0f}_d{d:.2f}", Rw, pg, d))
    elif cond == "spatula":  # blade toward +y world, blade face up; jaws across the handle thickness near the neck
        for x in (-0.02, -0.04, -0.06, -0.09):
            for tilt in (0.0, np.deg2rad(16)):
                Rw = euler2mat(tilt, 0, 0, "sxyz") @ euler2mat(0, 0, np.pi / 2, "sxyz")
                for d in (0.01, 0.02):
                    out.append((f"neck_x{x:+.3f}_tilt{np.rad2deg(tilt):+.0f}_d{d:.2f}", Rw, np.array([x, 0.0, 0.0]), d))
    elif cond == "plate":    # rim sector pinch: radial (plate ahead along approach) or tangential (plate to +y side)
        for mode in ("radial", "tangential"):
            for r in (0.112, 0.122):
                Rw = np.eye(3)
                pg = np.array([-r, 0.0, 0.0]) if mode == "radial" else np.array([0.0, -r, 0.0])
                for d in (0.01, 0.02):
                    out.append((f"rim_{mode}_r{r:.3f}_d{d:.2f}", Rw, pg, d))
    res = []
    for name, Rw, pg, d in out:
        closing_tool = Rw.T @ R0[:, 1]
        pc, thick = center_along(V, pg, closing_tool)
        if pc is None:
            res.append((name, None, None, d, 0.0))
            continue
        res.append((name, Rw, pc, d, thick))
    return res


class Hold:
    """Per-substep hook: kinematic hold of the tool (closing phase) or an external test force (load phase)."""

    def __init__(self, u):
        self.u, self.mode, self.pose, self.force, self.point_local = u, None, None, None, None
        u._before_simulation_step = self

    def __call__(self):
        t = self.u.tool
        if self.mode == "hold":
            t.set_pose(self.pose)
            t.set_linear_velocity(torch.zeros(1, 3))
            t.set_angular_velocity(torch.zeros(1, 3))
        elif self.mode == "load":
            T = t.pose.to_transformation_matrix()[0].numpy()
            pt = T[:3, :3] @ self.point_local + T[:3, 3]
            t._bodies[0].add_force_at_point(np.asarray(self.force, dtype=np.float32), pt.astype(np.float32))


def rel_pose(u):
    T = (u.agent.tcp.pose.inv() * u.tool.pose)
    return T.p[0].numpy().copy(), T.q[0].numpy().copy()


def slip(a, b):
    dp = float(np.linalg.norm(a[0] - b[0]))
    dq = float(2 * np.arccos(min(1.0, abs(np.dot(a[1], b[1])))))
    return dp, dq


def run_candidate(env, cond, name, Rw, pg, d, pre):
    u = env.unwrapped
    p0, R0 = tcp_start_pose()
    grasp_pt_w = p0 - d * R0[:, 2]
    p_tool = grasp_pt_w - Rw @ pg
    T_w_tcp = np.eye(4); T_w_tcp[:3, :3], T_w_tcp[:3, 3] = R0, p0
    T_w_tool = np.eye(4); T_w_tool[:3, :3], T_w_tool[:3, 3] = Rw, p_tool
    T_tcp_tool = np.linalg.inv(T_w_tcp) @ T_w_tool
    q_open = np.asarray(pre["start_qpos"], dtype=np.float32)
    u.grasp = dict(qpos=q_open.tolist(), tool_pose=np.concatenate([p_tool, mat2quat(Rw)]).tolist(),
                   T_tcp_tool=np.concatenate([T_tcp_tool[:3, 3], mat2quat(T_tcp_tool[:3, :3])]).tolist())
    u._after_reconfigure({})
    env.reset(seed=0)
    hold = Hold(u)
    hold.mode, hold.pose = "hold", sapien.Pose(p=p_tool, q=mat2quat(Rw))
    a = np.zeros(7, dtype=np.float32)
    a[6] = -1.0
    env.step(a)
    lm = u.agent.robot.links_map
    bad = []
    for c in u.scene.get_contacts():
        names = {c.bodies[0].entity.name, c.bodies[1].entity.name}
        if "tool" in names:
            other = (names - {"tool"}).pop() if len(names) > 1 else "tool"
            if other not in ("left_finger", "right_finger") and c.points and min(pt.separation for pt in c.points) < -0.002:
                bad.append(other)
    if bad:
        return dict(name=name, status="rejected", reason=f"open-gripper penetration with {sorted(set(bad))}")
    a[6] = 1.0
    for _ in range(16):
        env.step(a)
    hold.mode = None
    for _ in range(20):
        env.step(a)
    fl = float(torch.linalg.norm(u._force(u.tool, lm["left_finger"])))
    fr = float(torch.linalg.norm(u._force(u.tool, lm["right_finger"])))
    ref = rel_pose(u)
    # the env's drop tracker latched while the open jaws travelled to the tool; restart it from the settled grasp
    u.dropped[:] = False
    u.no_contact[:] = 0
    u.T_tcp_tool = E.Pose.create_from_pq(torch.tensor(ref[0])[None], torch.tensor(ref[1])[None])
    settled_qpos = u.agent.robot.get_qpos()[0].numpy().tolist()
    settled_tool = u.tool.pose.raw_pose[0].numpy().tolist()
    if fl < 0.5 or fr < 0.5:
        return dict(name=name, status="rejected", reason=f"no two-finger contact after closing (L {fl:.1f} N, R {fr:.1f} N)")
    worst = [0.0, 0.0]
    phases = []

    def track(tag):
        s = slip(rel_pose(u), ref)
        worst[0], worst[1] = max(worst[0], s[0]), max(worst[1], s[1])
        return s

    moves = [("lift", 2, 1.0, 5), ("lower", 2, -1.0, 5), ("+y", 1, 1.0, 5), ("-y", 1, -1.0, 5), ("+x", 0, 1.0, 3),
             ("-x", 0, -1.0, 3), ("roll+", 3, 1.0, 4), ("roll-", 3, -1.0, 8), ("roll0", 3, 1.0, 4),
             ("pitch+", 4, 1.0, 4), ("pitch-", 4, -1.0, 8), ("pitch0", 4, 1.0, 4)]
    for tag, dim, val, n in moves:
        for _ in range(n):
            b = np.zeros(7, dtype=np.float32); b[6] = 1.0; b[dim] = val
            env.step(b)
            s = track(tag)
        phases.append((tag, round(s[0] * 100, 2), round(np.rad2deg(s[1]), 1)))
    b = np.zeros(7, dtype=np.float32); b[6] = 1.0
    for _ in range(10):
        env.step(b)
    fr_meta = u.tool_meta["functional_region"]
    c = np.asarray(fr_meta["center"])
    if fr_meta["kind"] == "disc":
        away = c - pg
        away[2] = 0.0
        edge = c + away / (np.linalg.norm(away) + 1e-9) * fr_meta["radius"]
    else:
        edge = np.asarray(fr_meta["leading_edge"])
    W = E.TASK["ball"]["mass"] * 9.81
    for tag, pt in (("load_center", c), ("load_edge", edge)):
        hold.mode, hold.force, hold.point_local = "load", [0.0, 0.0, -W], pt
        for _ in range(40):
            env.step(b)
            s = track(tag)
        phases.append((tag, round(s[0] * 100, 2), round(np.rad2deg(s[1]), 1)))
    hold.mode = None
    lost = bool(u.dropped[0]) or worst[0] > 0.05
    ok = (not lost) and worst[0] <= 0.01 and worst[1] <= np.deg2rad(5)
    return dict(name=name, status="pass" if ok else "fail", slip_max_cm=round(worst[0] * 100, 2),
                slip_max_deg=round(float(np.rad2deg(worst[1])), 2), finger_force_N=[round(fl, 1), round(fr, 1)],
                phases=phases, settled_qpos=settled_qpos, settled_tool_pose=settled_tool,
                T_tcp_tool=np.concatenate(ref).tolist(), grasp_point_tool=np.round(pg, 4).tolist(), depth=d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", nargs="+", default=["skillet", "spatula", "plate"])
    ap.add_argument("--round2", action="store_true", help="append pre-registered round-2 candidates (skillet)")
    ap.add_argument("--out", default=str(EXP / "grasp_preflight.json"))
    a = ap.parse_args()
    pre = json.loads(Path(a.out).read_text()) if Path(a.out).exists() else E.load_preflight()
    pre.setdefault("candidates", {})
    pre.setdefault("selected", {})
    for cond in a.tools:
        tid = E.CONDITIONS[cond]
        meta = json.loads((E.TOOLS / tid / "meta.json").read_text())
        V = tool_vertices(tid)
        env = gym.make("BasketballStep-v0", condition=cond, num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose",
                       ball_away=True, grasp=dict(qpos=pre["start_qpos"], tool_pose=[0, -1.2, 0.3, 1, 0, 0, 0], T_tcp_tool=[0, 0, 0, 1, 0, 0, 0]))
        env.reset(seed=0)
        rows = list(pre["candidates"].get(cond, [])) if a.round2 else []
        for name, Rw, pg, d, thick in candidates(cond, meta, V, a.round2):
            if Rw is None:
                rows.append(dict(name=name, status="rejected", reason="no material at grasp point"))
            elif thick > 0.08:
                rows.append(dict(name=name, status="rejected", reason=f"material {thick*1000:.0f} mm > 85 mm jaw"))
            else:
                r = run_candidate(env, cond, name, Rw, pg, d, pre)
                r["material_thickness_mm"] = round(thick * 1000, 1)
                rows.append(r)
            r = rows[-1]
            print(cond, r["name"], r["status"], r.get("reason", ""), r.get("slip_max_cm", ""), r.get("slip_max_deg", ""), r.get("finger_force_N", ""), flush=True)
        env.close()
        pre["candidates"][cond] = rows
        ok = [r for r in rows if r["status"] == "pass"]
        if ok:
            best = min(ok, key=lambda r: (r["slip_max_cm"] + r["slip_max_deg"] / 5))
            pre["selected"][cond] = dict(name=best["name"], qpos=best["settled_qpos"], tool_pose=best["settled_tool_pose"],
                                         T_tcp_tool=best["T_tcp_tool"], feasible=True)
        else:
            near = [r for r in rows if r["status"] == "fail"]
            best = min(near, key=lambda r: r["slip_max_cm"]) if near else None
            pre["selected"][cond] = dict(name=best["name"] if best else None, feasible=False,
                                         note="grasp infeasible: no candidate passed the retention test",
                                         **({} if best is None else dict(qpos=best["settled_qpos"], tool_pose=best["settled_tool_pose"],
                                                                        T_tcp_tool=best["T_tcp_tool"])))
        print(cond, "SELECTED", pre["selected"][cond]["name"], "feasible", pre["selected"][cond]["feasible"], flush=True)
        Path(a.out).write_text(json.dumps(pre, indent=1))


if __name__ == "__main__":
    main()
