"""Two-stage student planner: discrete contact-graph proposals x sampling-based continuous refinement (CEM) with
physics-in-the-loop verification (batched ManiSkill rollouts are the forward model; nothing is counted as feasible
from the optimizer alone).

Methods (same primitives, same budget, same environment; they differ only in the cost and the proposal prior):
  functional       : teacher ContactPhases -> required functions -> graph/assignment proposals (enumerator or agent);
                     cost = goal terms + unrealized-function penalty; prior: push direction toward the passive source
                     assigned to `resist_translation` (derived from the wall normal, no scripted sequence).
  goal_only        : cost = goal terms; uniform prior; all graphs allowed and unpenalized.
  trajectory_only  : cost = goal terms + tracking of the teacher's object yaw profile and in-place translation.
  direct_contact   : jaw contact fixed at the teacher's torque-producing fingertip location (face, s, h); only
                     direction/distance optimized; cost = goal terms + contact-location deviation.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import torch

from bdex.contact_redistribution.schemas import ContactGraph, ContactSource

FACE_DIRS = np.array([[1, 0], [0, 1], [-1, 0], [0, -1]], float)   # outward normals in the object frame (planar)


# ----------------------------------------------------------------------------------------------- sources / graphs

def student_sources(cfg, wall_variant: str, effector: str = "jaw") -> list[ContactSource]:
    mu_w = 0.5 * (cfg["wall"]["static_friction"] + cfg["cuboids"][cfg["task"]["cuboid"]]["static_friction"])
    src = [ContactSource("table", "passive", [0, 0, 1], 0.5, float("inf"), ["support_weight", "resist_translation", "stabilize_orientation"])]
    if wall_variant in ("wall", "corner", "ledge"):
        src.append(ContactSource("wall", "passive", [0, -1, 0], mu_w, float("inf"), ["resist_translation", "maintain_pivot", "stabilize_orientation"]))
    if wall_variant == "corner":
        src.append(ContactSource("corner_wall", "passive", [-1, 0, 0], mu_w, float("inf"), ["resist_translation", "maintain_pivot", "stabilize_orientation"]))
    if effector == "jaw":
        src.append(ContactSource("jaw_pad", "active", None, 0.5 * (2.0 + 0.5), 60.0, ["drive_rotation", "resist_translation", "permit_slip_release"]))
    else:
        src.append(ContactSource(effector, "active", None, 0.55, 20.0, ["drive_rotation", "resist_translation", "permit_slip_release"]))
    return src


def required_functions(phases) -> dict:
    """Functions the rotation phase(s) of the teacher needed (teacher-independent names)."""
    req = {}
    for p in phases:
        if p.objective["type"] not in ("yaw", "rotation"):
            continue
        for f in p.functions:
            req.setdefault(f["function"], 0.0)
            req[f["function"]] = max(req[f["function"]], f["confidence"])
    req.setdefault("support_weight", 0.5)
    return req


def task_required_functions(goal_type: str) -> dict:
    """No-teacher baseline: the functions a planar push task needs, written down from the goal alone (task-informed)."""
    if goal_type == "flip":
        return dict(support_weight=0.5, drive_rotation=0.9, maintain_pivot=0.9)
    return dict(support_weight=0.5, drive_rotation=0.9, resist_translation=0.9)


def enumerate_graphs(sources: list[ContactSource], req: dict) -> list[ContactGraph]:
    """Every subset of passive sources + the active source, each with every function assigned to a capable source."""
    active = [s for s in sources if s.kind == "active"][0]
    passive = [s for s in sources if s.kind == "passive"]
    graphs = []
    import itertools
    for r in range(len(passive) + 1):
        for combo in itertools.combinations(passive, r):
            if not any(s.source_id == "table" for s in combo):
                continue
            ids = [active.source_id] + [s.source_id for s in combo]
            assign = {}
            ok = True
            for fn in req:
                cands = [s.source_id for s in [active] + list(combo) if fn in s.functions_possible]
                if not cands:
                    ok = False
                    break
                # prefer a passive source for resistive/support functions, the active one for driving
                pref = [c for c in cands if (c != active.source_id) == (fn != "drive_rotation")]
                assign[fn] = (pref or cands)[0]
            if ok:
                graphs.append(ContactGraph("+".join(ids), ids, assign, rationale="enumerated: every function has a capable source", proposer="enumerator"))
    return graphs


def agent_propose(sources, req, phases) -> list[ContactGraph]:
    """Rule-based 'agent' (no API): proposes functional mappings with explicit rationale. The physics planner decides."""
    graphs = enumerate_graphs(sources, req)
    out = []
    for g in graphs:
        if "resist_translation" in req and "wall" in g.sources:
            g = ContactGraph(g.graph_id, g.sources, dict(g.assignment, resist_translation="wall", maintain_pivot="wall"),
                             rationale="teacher fingertips resisted translation while another finger drove the rotation: a wall is a passive unilateral "
                                       "source for that function and also provides a pivot edge; the table replaces the palm as weight support", proposer="agent")
        elif "wall" not in g.sources:
            g = ContactGraph(g.graph_id, g.sources, g.assignment, rationale="table friction alone must resist translation: weaker, expect translation", proposer="agent")
        out.append(g)
    return out


# ----------------------------------------------------------------------------------------------- CEM planner

@dataclass
class PlannerConfig:
    method: str = "functional"
    K: int = 2
    pop: int = 64
    iters: int = 6
    elite: int = 8
    seed: int = 0
    steps: int = 200
    w_func: float = 1.0
    w_traj: float = 1.0
    w_contact: float = 3.0
    dist_max: float = 0.16                  # upper bound of the per-phase push distance (m); tools drift when it is large
    init_std: dict = field(default_factory=lambda: dict(s=0.5, h=0.2, delta=0.6, dist=0.05, psi=1.8, elev=0.35))


BOUNDS = dict(s=(-0.9, 0.9), h=(0.15, 0.9), delta=(-1.0, 1.0), dist=(0.0, 0.16), psi=(-np.pi, np.pi), elev=(-0.3, 1.0))
PARAMS = ("s", "h", "delta", "dist", "psi", "elev")   # continuous per-phase parameters; P columns: face, s, h, delta, dist, speed, psi, elev
PCOL = dict(s=1, h=2, delta=3, dist=4, psi=6, elev=7)
SD_MIN = [0.03, 0.03, 0.05, 0.01, 0.1, 0.05]


class CEMPlanner:
    def __init__(self, sim, cfg, finger_geom, pc: PlannerConfig, graph: ContactGraph, phases=None, teacher=None, effector_offset=None,
                 wall_normal=(0.0, -1.0)):
        """sim: a forward model (sim_pool.BatchedSim / PoolSim) or a batched env (wrapped into BatchedSim)."""
        from bdex.contact_redistribution.sim_pool import BatchedSim, PoolSim
        if not isinstance(sim, (BatchedSim, PoolSim)):
            sim = BatchedSim(sim, finger_geom, effector_offset, steps=pc.steps)
        self.sim, self.cfg, self.pc, self.graph = sim, cfg, pc, graph
        self.n = sim.n
        self.rng = np.random.default_rng(pc.seed)
        self.phases, self.teacher = phases, teacher
        self.wall_normal = np.asarray(wall_normal)     # inward normal of the wall (points from wall into free space)
        self.goal_yaw = float(sim.goal_yaw)
        self.tool_mode = bool(getattr(sim, "tool_mode", False))
        self.n_faces = 6 if getattr(sim, "goal_type", "yaw") == "flip" else 4     # +z/-z faces become pushable after a tumble
        self.log = []

    # -- proposal prior ------------------------------------------------------------------------------------------
    def init_distribution(self):
        K = self.pc.K
        face_p = np.full((K, self.n_faces), 1.0 / self.n_faces)
        if self.n_faces == 6:
            face_p[:, 5] = 0.05; face_p /= face_p.sum(1, keepdims=True)      # the bottom face is never pushable; the top face can be pressed
        mu = np.zeros((K, 6)); sd = np.zeros((K, 6))
        for k in range(K):
            mu[k] = [0.0, 0.5, 0.0, 0.08, 0.0, 0.0]
            sd[k] = [self.pc.init_std[key] for key in PARAMS]
            if not self.tool_mode:
                sd[k, 4] = 0.0                       # psi is a tool parameter; the jaw pushes with its leading finger face
            if self.n_faces == 4:
                sd[k, 5] = 0.0                       # elevation is only searched for orientation (flip) goals; yaw pushes stay horizontal
        m = self.pc.method
        if m == "direct_contact" and self.teacher is not None:
            face, s, h = self.teacher["drive_contact"]
            for k in range(K):
                face_p[k] = np.eye(4)[face]
                mu[k, 0], mu[k, 1] = s, h
                sd[k, 0], sd[k, 1] = 0.05, 0.05
        if m == "functional" and "wall" in self.graph.sources and "wall" in self.graph.assignment.values():
            # prior: the first push should bring the object against the passive resisting source. Which face to push and
            # in which direction is derived from the wall normal and the object's start yaw (geometry, not a script).
            yaw0 = float(self.sim.yaw0_nominal)
            Rw = np.array([[np.cos(yaw0), -np.sin(yaw0)], [np.sin(yaw0), np.cos(yaw0)]])
            toward_wall = -self.wall_normal
            scores = (Rw @ FACE_DIRS.T).T @ toward_wall      # faces whose outward normal points away from the wall
            pref = np.exp(-3 * scores); pref /= pref.sum()
            pref = np.concatenate([pref, [0.25, 0.02][:self.n_faces - 4]]); pref /= pref.sum()
            face_p[0] = 0.7 * pref + 0.3 / self.n_faces
        return face_p, mu, sd

    def sample(self, face_p, mu, sd, n):
        K = self.pc.K
        P = np.zeros((n, K, 8), np.float32)
        for k in range(K):
            P[:, k, 0] = self.rng.choice(self.n_faces, size=n, p=face_p[k] / face_p[k].sum())
            for j, key in enumerate(PARAMS):
                lo, hi = BOUNDS[key]
                if key == "dist":
                    hi = min(hi, self.pc.dist_max)
                P[:, k, PCOL[key]] = np.clip(self.rng.normal(mu[k, j], sd[k, j], n), lo, hi) if sd[k, j] > 0 else mu[k, j]
            P[:, k, 5] = 0.06
        return P

    # -- rollout + cost ------------------------------------------------------------------------------------------
    def rollout(self, P: np.ndarray, seeds=None, record=None):
        seeds = seeds if seeds is not None else [int(self.pc.seed * 1000 + i) for i in range(self.n)]
        return self.sim.rollout(P, seeds, record)

    def cost(self, m: dict) -> np.ndarray:
        c = m["yaw_err_deg"] / 90.0 + 3.0 * m["d_xy"] + 2.0 * m["tilt_deg"] / 45.0 + 5.0 * m["fail"] + 0.5 * (1 - m["success"])
        meth = self.pc.method
        if meth in ("functional", "task_informed"):
            # unrealized functions: resist_translation assigned to the wall must be observed as wall contact during the
            # phase that produced the largest rotation; drive_rotation requires robot contact in that phase
            k_rot = np.abs(m["dyaw"]).argmax(1)
            idx = np.arange(len(k_rot))
            unreal = 0.0
            a = self.graph.assignment
            if "wall" in a.values():                        # any function assigned to the wall needs measured wall contact
                unreal = unreal + (1 - m["wall"][idx, k_rot])
            elif "wall" not in self.graph.sources:
                unreal = unreal + m["wall"].max(1)          # graph without a wall: wall contact violates the graph
            unreal = unreal + (1 - m["contact"][idx, k_rot])
            c = c + self.pc.w_func * unreal
        elif meth == "trajectory_only" and self.teacher is not None:
            # track the teacher yaw profile (time-normalized to the student's rollout) and the in-place translation
            T = m["yaw_hist"].shape[1]
            prof = np.interp(np.linspace(0, 1, T), self.teacher["yaw_profile_s"], self.teacher["yaw_profile"])
            target_err = np.abs(self.goal_yaw) - prof                  # remaining yaw error the teacher had at that time
            c = c + self.pc.w_traj * np.abs(np.abs(m["yaw_hist"]) - target_err[None]).mean(1) / np.abs(self.goal_yaw)
        return c

    # -- optimize --------------------------------------------------------------------------------------------------
    def optimize(self):
        face_p, mu, sd = self.init_distribution()
        best = None
        t0 = time.time()
        for it in range(self.pc.iters):
            P = self.sample(face_p, mu, sd, self.n)
            if best is not None:
                P[0] = best["P"]                         # elitism: keep the incumbent in the population
            m, _ = self.rollout(P)
            c = self.cost(m)
            order = np.argsort(c)
            el = order[:self.pc.elite]
            if best is None or c[order[0]] < best["cost"]:
                best = dict(P=P[order[0]].copy(), cost=float(c[order[0]]), m={k: (v[order[0]].tolist() if v.ndim > 1 else float(v[order[0]])) for k, v in m.items() if k != "yaw_hist"})
            if self.pc.method != "direct_contact":
                for k in range(self.pc.K):
                    counts = np.bincount(P[el, k, 0].astype(int), minlength=self.n_faces) + 0.5
                    face_p[k] = 0.5 * face_p[k] + 0.5 * counts / counts.sum()
            cols = [PCOL[key] for key in PARAMS]
            for k in range(self.pc.K):
                mu[k] = 0.3 * mu[k] + 0.7 * P[el][:, k, cols].mean(0)
                sd[k] = np.where(sd[k] > 0, np.maximum(0.3 * sd[k] + 0.7 * P[el][:, k, cols].std(0), SD_MIN), 0.0)
            self.log.append(dict(iter=it, best_cost=float(c[order[0]]), mean_cost=float(c.mean()), success_rate=float(m["success"].mean()),
                                 yaw_err_best=float(m["yaw_err_deg"][order[0]]), elite_faces=P[el, :, 0].astype(int).tolist(), t=time.time() - t0))
            print(f"[{self.pc.method}/{self.graph.graph_id}] it {it} best {c[order[0]]:.3f} mean {c.mean():.3f} succ {m['success'].mean():.2f} yaw_best {m['yaw_err_deg'][order[0]]:.1f}", flush=True)
        best["time_s"] = time.time() - t0
        best["log"] = self.log
        return best


def teacher_summary(rec, phases) -> dict:
    """What the baselines are allowed to read from the teacher: yaw profile (trajectory-only) and the torque-producing
    fingertip location (direct contact)."""
    import numpy as np
    ts = np.asarray(rec.t)
    pose = np.asarray(rec.pose)
    from scipy.spatial.transform import Rotation as R
    rot = R.from_quat(pose[:, [4, 5, 6, 3]])
    prog = (rot * rot[0].inv()).magnitude()                 # rotation angle from the start pose (= |yaw| for an upright yaw turn)
    drive = None
    for p in phases:
        for f in p.functions:
            if f["function"] == "drive_rotation" and (drive is None or f["confidence"] > drive[1]):
                cs = [c for c in rec.contacts if c["contact_id"] == f["contact_id"] and c["active"]]
                p_obj = np.mean([c["p_obj"] for c in cs], 0)
                L, W, H = rec.object_dims
                n = np.mean([c["n_obj"] for c in cs], 0)
                face6 = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.0]])
                face = int(np.argmax(face6 @ n))
                s = (p_obj[1] / (W / 2)) if face in (0, 2, 4, 5) else (-p_obj[0] / (L / 2) if face == 1 else p_obj[0] / (L / 2))
                h = p_obj[2] / H + 0.5 if face < 4 else 0.5
                drive = ((face, float(np.clip(s, -0.9, 0.9)), float(np.clip(h, 0.15, 0.9))), f["confidence"])
    return dict(yaw_profile_s=(ts / ts[-1]).tolist(), yaw_profile=prog.tolist(), drive_contact=drive[0] if drive else (3, 0.0, 0.5))
