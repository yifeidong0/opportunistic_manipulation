"""Phase 3.8 root library: geometry-generated, physically validated start states for play collection. Families (ids describe the geometric
construction, never an object name or a desired outcome):
  ordinary        a stable pose by its resting probability, uniform yaw, position in the start region; the arm at its ready configuration
  near            ordinary object pose, the arm placed by IK at the pre-contact pose of a random poke proposal (tool 2.5 cm from the object)
  face            a stable support face drawn UNIFORMLY over the object's stable poses (rare faces as often as common ones)
  near_step       the object translated so that its hull-fixture gap is g in [-5, 30] mm along the direction to the fixture (needs a fixture)
  seated          near_step with g <= 0 and the arm placed at the pre-contact pose of a high-edge (hpivot) proposal
  partial         the object rotated by theta in [5, 45] deg about the geometric pivot in a horizontal direction d (toward the fixture when
                  one is in reach, else random), lowest point rested on the table; 'partial_sup' additionally places the tool touching the
                  high contact of a tpivot proposal; without support the object falls back or forward -- a plausible fall is a valid root
  balanced        'partial' at the critical angle +-3 deg (centre of mass over the pivot)
Validation: three zero-action ticks (charged); reject NaN, penetration deeper than 5 mm (object or tool), |v| > 1 m/s, object outside the
table bounds; ordinary / near / face / near_step / seated roots must also settle (eval28.settle). Partial and balanced roots are accepted with
plausible motion and the snapshot is taken at the measured post-validation state (no hidden constraint). Provenance: every root is
'synthetically_initialized' except 'ordinary' (the benchmark start distribution); reached states are archived by the collector as
'reached_by_execution'. Restoring a snapshot adds no physical edge."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs
from opportunistic_play.envs.physical_tool import T_of, pose_of
from opportunistic_play.envs.scenes29 import load_cfg, start_pose
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, Prim38, pivot_geometry, propose, step_dir
from opportunistic_play.planning.eval28 import settle

ROOTS38_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
FAMILIES = ("ordinary", "near", "face", "near_step", "seated", "partial", "partial_sup", "balanced", "fix_edge", "fix_lean")
MIX_DIVERSE = dict(ordinary=0.18, near=0.12, face=0.14, near_step=0.14, seated=0.12, partial=0.12, partial_sup=0.10, balanced=0.08)
MIX_ORDINARY = dict(ordinary=1.0)
# user amendment 2026-11-13 11:00 (arm F): reset more often next to the fixture with a bottom edge ALIGNED with the fixture face, any support face up
# (fix_edge), or already leaning / partially rotated about that aligned edge toward the fixture (fix_lean); the other diverse families keep their relative weights
MIX_FIXTURE = dict(ordinary=0.10, near=0.06, face=0.08, near_step=0.08, seated=0.10, partial=0.06, partial_sup=0.06, balanced=0.04, fix_edge=0.24, fix_lean=0.18)


def _unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-9 else v


class RootGen38:
    def __init__(self, env, u, obj, entry, bx, grasp_T, rng, cfg=None):
        self.env, self.u, self.obj, self.entry, self.bx, self.rng = env, u, obj, entry, bx, rng; self.cfg = load_cfg(); self.T_GT = np.asarray(grasp_T, float); self.c = dict(dict(pen=0.005, v_max=1.0), **(cfg or {}))
        self.V = np.asarray(obj.hull.vertices, float); self.geom = None

    # ------------------------------------------------------------------ placements
    def _ordinary(self, uniform_face=False):
        P = self.entry["poses"]; ok = sorted(set(self.entry.get("valid_yaw") or []) | {x["i"] for x in self.entry.get("valid_pairs") or []}) or list(range(len(P)))
        if uniform_face:
            i = int(self.rng.choice(ok)); yaw = float(self.rng.uniform(-180, 180)); s = self.cfg["start"]; xy = [float(self.rng.uniform(*s["x"])), float(self.rng.uniform(*s["y"]))]; Rs = R.from_euler("z", yaw, degrees=True) * R.from_quat(P[i]["q_xyzw"])
        else:
            i, yaw, xy, Rs = start_pose(self.rng, self.entry, self.cfg)
        return i, np.array(xy, float), Rs

    def _toward_step(self, xy, Rs, g):
        """Translate the object horizontally so that its hull-fixture gap becomes g (negative = pressed into the fixture by |g|, the solver pushes it back out)."""
        if not self.bx:
            return None
        for _ in range(6):
            p = np.array([xy[0], xy[1], 0.03]); d, gap = step_dir(self.obj, Rs, p, self.bx)
            if d is None:
                return None
            xy = np.asarray(xy, float) + d[:2] * (gap - g)
            if abs(gap - g) < 0.002:
                break
        return xy

    def _edge_aligned(self, Rs, uniform_face=True):
        """Yaw so that a bottom edge of the hull (in the support face chosen by Rs) is parallel to the nearest fixture face: the support polygon's longest
        edge direction is turned onto the fixture face direction (random choice among the four parallel/antiparallel options)."""
        if not self.bx:
            return Rs
        b = self.bx[0]; yaw_f = float(b.get("yaw", 0.0)); f_dir = np.array([np.cos(yaw_f), np.sin(yaw_f), 0.0]) if b["half"][0] >= b["half"][1] else np.array([-np.sin(yaw_f), np.cos(yaw_f), 0.0])
        V = Rs.apply(self.V); z0 = V[:, 2].min(); S = V[V[:, 2] < z0 + 0.004][:, :2]
        if len(S) < 3:
            return Rs
        try:
            from scipy.spatial import ConvexHull
            H = ConvexHull(S); P = S[H.vertices]; E = np.roll(P, -1, 0) - P; k = int(np.argmax(np.linalg.norm(E, axis=1))); e = E[k] / max(np.linalg.norm(E[k]), 1e-9)
        except Exception:
            return Rs
        ang = float(np.arctan2(f_dir[1], f_dir[0]) - np.arctan2(e[1], e[0])) + float(self.rng.choice([0.0, np.pi])); return R.from_euler("z", ang) * Rs

    def _apply_object(self, xy, Rs):
        self.u.set_start(np.array([xy[0], xy[1], 0.03]), R_to_wxyz(Rs), 0.0); self.env.reset(seed=int(self.rng.integers(1 << 31)))

    def _place_arm(self, T_WG):
        """IK the arm to the TCP pose T_WG and re-mount the tool at T_GT (reset-time write; the rigid drive keeps the relative pose). False when IK fails."""
        q, ok = self.u.ik_arm(T_WG)
        if not ok:
            return False
        u = self.u; qf = torch.tensor([list(map(float, q)) + [0.0] * 6], dtype=torch.float32); u.agent.reset(qf); u.agent.robot.set_qvel(torch.zeros_like(qf)); u.agent.controller.reset()
        from mani_skill.utils.structs.pose import Pose
        tp = u.agent.tcp.pose; T_WG2 = T_of(tp.p[0].cpu().numpy(), tp.q[0].cpu().numpy()); T_WT = T_WG2 @ u.T_GT_decl; pq = pose_of(T_WT)
        u.tool.set_pose(Pose.create_from_pq(torch.tensor([list(pq.p)], dtype=torch.float32), torch.tensor([list(pq.q)], dtype=torch.float32))); u.tool.set_linear_velocity(torch.zeros(1, 3)); u.tool.set_angular_velocity(torch.zeros(1, 3))
        return True

    def _tool_at(self, m, fam, touch=False, d_w=None):
        """Place the arm at the pre-contact (or touching) pose of a proposal of family fam at the measured object state; returns the proposal or None."""
        g = self._geom(m)
        for uu in propose(fam, m, g, self.obj, self.bx, self.rng, n=6, d_w=d_w):
            pr = Prim38(uu, g, self.obj, self.bx); ok, why = pr.prepare(m)
            if not ok:
                continue
            p_t = pr.pre_p + ((0.025 - 0.001) * pr.a_w if touch else 0.0); T = np.eye(4); T[:3, :3] = pr.Rt.as_matrix(); T[:3, 3] = p_t
            if self._place_arm(T):
                return dict(uu, face=pr.u["face"], psi=pr.u["psi"])
        return None

    def _geom(self, m):
        if self.geom is None:
            from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
            self.geom = PhysicalToolGeometry(self.tool_id, self.u.tool_info, m["T_GT"], working=(0.0, 0.3))
        return self.geom

    # ------------------------------------------------------------------ validation
    def _validate(self, need_settle):
        u = self.u; n = 0; pen = 0.0; vmax = 0.0
        for _ in range(3):
            self.env.step(torch.zeros(1, 7)); n += 1; m = u.measure()
            if not np.all(np.isfinite(m["p"])) or not np.all(np.isfinite(m["q"])):
                return False, "nan", n, dict(pen=pen, vmax=vmax)
            pen = max(pen, max([-c["sep"] for c in m["contacts"] if c["sep"] < 0] + [0.0]), max([-c["sep"] for c in u.tool_contacts() if c["sep"] < 0] + [0.0])); vmax = max(vmax, float(np.linalg.norm(m["v"])))
        if pen > self.c["pen"]:
            return False, "penetration", n, dict(pen=pen, vmax=vmax)
        if vmax > self.c["v_max"]:
            return False, "explosive", n, dict(pen=pen, vmax=vmax)
        if abs(m["p"][0]) > 0.4 or abs(m["p"][1]) > 0.4 or m["p"][2] < -0.01:
            return False, "off_table", n, dict(pen=pen, vmax=vmax)
        if need_settle:
            ok, k = settle(self.env, u); n += k
            if not ok:
                return False, "unsettled", n, dict(pen=pen, vmax=vmax)
        return True, "ok", n, dict(pen=pen, vmax=vmax)

    # ------------------------------------------------------------------ public
    def sample(self, family, tool_id):
        """Build one root of the family in the live env. Returns (record, snapshot or None). Ticks spent are in record['val_ticks'] (charged)."""
        self.tool_id = tool_id; rng = self.rng; rec = dict(family=family, provenance="ordinary" if family == "ordinary" else "synthetically_initialized", roots_version=ROOTS38_SHA, prims_version=PRIMS38_SHA, accepted=False, why=None, val_ticks=0, tool_placed=False, u=None)
        if family in ("near_step", "seated", "fix_edge", "fix_lean") and not self.bx:
            rec["why"] = "no_fixture"; return rec, None
        i, xy, Rs = self._ordinary(uniform_face=(family in ("face", "fix_edge", "fix_lean"))); rec["pose_i"] = int(i)
        if family in ("fix_edge", "fix_lean"):
            Rs = self._edge_aligned(Rs); g = float(rng.uniform(-0.003, 0.006)); xy2 = self._toward_step(xy, Rs, g)
            if xy2 is None:
                rec["why"] = "no_step_direction"; return rec, None
            xy = xy2; rec["gap_req"] = g; rec["edge_aligned"] = True
        if family in ("near_step", "seated"):
            g = float(rng.uniform(-0.005, 0.030)) if family == "near_step" else float(rng.uniform(-0.004, 0.0)); xy2 = self._toward_step(xy, Rs, g)
            if xy2 is None:
                rec["why"] = "no_step_direction"; return rec, None
            xy = xy2; rec["gap_req"] = g
        theta = 0.0
        if family in ("partial", "partial_sup", "balanced", "fix_lean"):
            p = np.array([xy[0], xy[1], 0.03]); d, gap = step_dir(self.obj, Rs, p, self.bx)
            if family != "fix_lean" and (d is None or gap > 0.12 or rng.random() < 0.3):
                t = rng.uniform(-np.pi, np.pi); d = np.array([np.cos(t), np.sin(t), 0.0])
            q_w, u_w, th_c = pivot_geometry(self.obj, Rs, p, d, self.bx if family == "fix_lean" else None)
            theta = float(np.clip(th_c + np.radians(rng.uniform(-3, 3)), 0.05, 1.3)) if family == "balanced" else float(np.radians(rng.uniform(5, 45))) if family != "fix_lean" else float(np.radians(rng.uniform(8, 35)))
            Rs = R.from_rotvec(u_w * theta) * Rs; rec.update(theta_deg=float(np.degrees(theta)), th_crit_deg=float(np.degrees(th_c)), d=d.round(3).tolist())
        self._apply_object(xy, Rs); m0 = self.u.measure()
        if family in ("near", "seated", "partial_sup"):
            fam = "poke" if family == "near" else "hpivot" if family == "seated" else "tpivot"; d_w = np.asarray(rec.get("d"), float) if rec.get("d") else None
            uu = self._tool_at(m0, fam, touch=(family == "partial_sup"), d_w=d_w)
            if uu is None:
                rec["why"] = "no_tool_pose"; return rec, None
            rec["tool_placed"] = True; rec["u"] = {k: (np.asarray(v, float).round(5).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in uu.items()}
        ok, why, n, val = self._validate(need_settle=family in ("ordinary", "near", "face", "near_step", "seated", "fix_edge")); rec.update(accepted=bool(ok), why=why, val_ticks=int(n), val=val)
        if not ok:
            return rec, None
        m = self.u.measure(); agg = aggregate_pairs(m); rec.update(p=np.asarray(m["p"], float).round(5).tolist(), q=np.asarray(m["q"], float).round(5).tolist(), v=float(np.linalg.norm(m["v"])), w=float(np.linalg.norm(m["w"])), tcp_p=np.asarray(m["tcp_p"], float).round(4).tolist(), contacts=[bool(x) for x in agg["active"]], gap=float(step_dir(self.obj, wxyz_to_R(m["q"]), m["p"], self.bx)[1]) if self.bx else None, settled=bool(np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15))
        return rec, self.u.get_state_dict()
