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
    src = [ContactSource("table", "passive", [0, 0, 1], 0.5, float("inf"), ["support_weight", "resist_translation", "resist_rotation", "stabilize_orientation", "maintain_pivot"])]   # the support edge is a pivot for tumbling; friction resists rotation
    if wall_variant in ("wall", "corner", "ledge"):
        src.append(ContactSource("wall", "passive", [0, -1, 0], mu_w, float("inf"), ["resist_translation", "resist_rotation", "maintain_pivot", "stabilize_orientation"]))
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
    starts: int = 1                         # starts (seeds) per candidate plan; the cost is the mean over them (1 = every plan scored on one start)
    wvm: dict | None = None                 # (W, V, M) spec dict (wvm.WVMSpec.to_dict()) for the wvm_* methods
    candidates: list | None = None          # LP-feasible student contacts (feasibility.Candidate dicts, best first) for the first phase
    w_v: float = 1.0
    w_m: float = 1.0
    w_w: float = 0.5
    top_n: int = 8
    v_axis: bool = False                    # V's axis constraint as a cost for orientation goals (rotation off the task axis is penalised)
    require_fixture: bool = False           # M: a passive fixture (wall/ledge/stop) must be in contact during the main rotating phase
    m_transitions: str = "raw"              # "raw": every contact flicker counts toward M's transition limit; "debounced": changes lasting >= 0.25 s
    phase_prior: str = "first"              # "first": the LP prior seeds phase 1 only; "repeat": every phase, mapped through the predicted rotations
    prior_mode: str = "top"                 # "top": the top_n LP candidates seed the search; "families": best two per (kind, face) family
    atlas: dict | None = None               # mesh contact atlas (p, n, t1, t2, spread, pushable mask); faces 6.. index its patches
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
        if pc.atlas is not None:
            self.n_faces = 6 + len(pc.atlas["p"])                                # box faces + mesh patches (patches carry the geometry for non-boxes)
        self.log = []

    # -- proposal prior ------------------------------------------------------------------------------------------
    def init_distribution(self):
        K = self.pc.K
        face_p = np.full((K, self.n_faces), 1.0 / self.n_faces)
        if self.n_faces == 6:
            face_p[:, 5] = 0.05; face_p /= face_p.sum(1, keepdims=True)      # the bottom face is never pushable; the top face can be pressed
        if self.pc.atlas is not None:
            push = np.asarray(self.pc.atlas.get("pushable", [1] * len(self.pc.atlas["p"])), float)
            face_p[:, :6] = 0.0; face_p[:, 6:] = push / max(push.sum(), 1e-9)   # mesh object: only its patches are contact candidates
            face_p += 1e-6; face_p /= face_p.sum(1, keepdims=True)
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
                face_p[k] = np.eye(self.n_faces)[min(int(face), self.n_faces - 1)]
                mu[k, 0], mu[k, 1] = s, h
                sd[k, 0], sd[k, 1] = 0.05, 0.05
        if m == "functional_wrench" and self.teacher is not None and self.teacher.get("drive_wrench"):
            # the teacher's measured drive wrench seeds the first push: its contact family (face, s, h) and force direction (delta, elev);
            # everything stays searchable (categorical mass 0.6 on the face, Gaussian spread on the continuous parameters)
            w = self.teacher["drive_wrench"]
            face, s_, h_, delta = self.map_wrench_to_student(w)
            face_p[0] = (1 - 0.6) / self.n_faces
            if face < self.n_faces:
                face_p[0, face] += 0.6
            face_p[0] /= face_p[0].sum()
            mu[0] = [s_, h_, delta, 0.06, 0.0, w["elev"]]
            sd[0] = [0.25, 0.08, 0.8, 0.04, sd[0][4], 0.35 if self.n_faces == 6 else 0.0]   # the horizontal direction is the least certain (fingers can pull)
        if m.startswith("wvm_") and self.pc.candidates and self.pc.wvm and self.pc.wvm.get("level") == "WVM":
            # W level: the LP-feasible candidate set seeds the first phase (categorical over the candidates' faces, Gaussian around their
            # parameters); the V and M levels carry no prior and enter the cost only
            if getattr(self.pc, "prior_mode", "top") in ("families", "mixture"):
                # family-balanced prior: the best two LP-feasible candidates of every (kind, face) family, so that presses and pushes
                # toward different fixtures all enter the first population and physics decides between strategies
                fam = {}
                for c in self.pc.candidates:
                    fam.setdefault((c["kind"], int(c["face"])), []).append(c)
                top = sorted([c for lst in fam.values() for c in sorted(lst, key=lambda c: (c["F"], -c["margin"]))[:2]], key=lambda c: c["F"])
            else:
                top = self.pc.candidates[:self.pc.top_n]
            top = [c for c in top if int(c["face"]) < self.n_faces] or [c for c in self.pc.candidates if int(c["face"]) < self.n_faces][:self.pc.top_n]
            if not top:
                top = self.pc.candidates[:self.pc.top_n]   # nothing addressable: fall back (faces are clamped below)
            faces = np.array([min(int(c["face"]), self.n_faces - 1) for c in top]); face_p[0] = 0.2 / self.n_faces
            for f in faces:
                face_p[0, int(f)] += 0.8 / len(faces)
            face_p[0] /= face_p[0].sum()
            arr = np.array([[c["s"], c["h"], c["delta"], c["elev"]] for c in top])
            # location from the LP (where a feasible lever exists); DIRECTION from V (push toward where the object should move): the LP's
            # force direction is a relaxation artefact (it maximises moment per unit normal force) and misled the physics in the first runs
            V = self.pc.wvm["phases"][0].get("V", {}); tip = np.asarray(V.get("tip_world", [1.0, 0, 0]), float)
            press = bool(np.mean([c["kind"] == "press" for c in top]) > 0.5)
            if press:
                delta_mu = float(np.arctan2(tip[1], tip[0])); elev_mu = 0.5
            elif getattr(self.pc, "prior_mode", "top") == "families" and any(c["kind"] == "press" for c in top):
                delta_mu = float(np.arctan2(tip[1], tip[0])); elev_mu = 0.25      # mixed families: between a press (0.5) and a flat push (0)
            else:
                delta_mu = 0.0; elev_mu = 0.0
            mu[0] = [float(arr[:, 0].mean()), float(arr[:, 1].mean()), delta_mu, 0.10, 0.0, elev_mu if self.n_faces >= 6 else 0.0]
            sd[0] = [max(0.15, float(arr[:, 0].std())), max(0.06, float(arr[:, 1].std())), 0.8, 0.04, sd[0][4], (0.35 if self.n_faces >= 6 else 0.0)]
            if getattr(self.pc, "prior_mode", "top") == "mixture" and self.n_faces >= 6:
                # mixture prior: every (kind, face) family keeps its own parameter Gaussian, so that a side push into a fixture is not
                # sampled with a press's height and direction. Press: direction toward V's tip, elevation 0.5 (mostly down). Push: along
                # the face's inward normal (delta 0, relative to the face), elevation 0.25 (slightly down, keeps the pad on the face).
                self.fam_mu, self.fam_sd = {}, {}
                for f in sorted(set(int(x) for x in faces)):
                    cf = [c for c in top if min(int(c["face"]), self.n_faces - 1) == f]
                    a_ = np.array([[c["s"], c["h"]] for c in cf]); is_press = cf[0]["kind"] == "press"
                    self.fam_mu[f] = np.array([a_[:, 0].mean(), a_[:, 1].mean(), float(np.arctan2(tip[1], tip[0])) if is_press else 0.0, 0.10, 0.0, 0.5 if is_press else 0.25])
                    self.fam_sd[f] = np.array([max(0.15, a_[:, 0].std()), max(0.08, a_[:, 1].std()), 0.4, 0.04, sd[0][4], 0.25])
            if getattr(self.pc, "phase_prior", "first") == "repeat" and self.pc.K > 1 and self.n_faces >= 6:
                # multi-phase student skill from a one-phase demonstration (mode chain): the goal rotation is split into K equal rotations
                # about the same axis; phase k re-uses the screened contact in WORLD terms, addressed through the body face that will face
                # the same world direction after the k preceding rotations (the executor addresses body faces; a press is built in world axes)
                ax = np.asarray(V.get("axis_world", [1.0, 0, 0]), float); ax = ax / (np.linalg.norm(ax) + 1e-9)
                th = float(V.get("angle_rad", np.pi / 2)) / self.pc.K
                Kx = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
                body_n = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.0]])
                w0 = face_p[0].copy()
                for k in range(1, self.pc.K):
                    Rk = np.eye(3) + np.sin(k * th) * Kx + (1 - np.cos(k * th)) * (Kx @ Kx)
                    fp = np.full(self.n_faces, 0.2 / self.n_faces)
                    for f0 in range(6):
                        if w0[f0] <= 0.2 / self.n_faces + 1e-9:
                            continue
                        n_world = body_n[f0]                                  # world direction of face f0 at the start (upright box)
                        fk = int(np.argmax((Rk @ body_n.T).T @ n_world))      # body face pointing that way after k rotations
                        fp[fk] += w0[f0] - 0.2 / self.n_faces
                    face_p[k] = fp / fp.sum(); mu[k] = mu[0].copy(); sd[k] = sd[0].copy()
        if m == "wrench_informed" and self.n_faces == 6:
            # physics-derived prior, no teacher: the wrench screen's cheapest feasible push family for this box and goal
            from bdex.contact_redistribution.wrench import wrench_prior
            axis = Rw3 = None
            yaw0 = float(self.sim.yaw0_nominal)
            Rw3 = np.array([[np.cos(yaw0), -np.sin(yaw0), 0], [np.sin(yaw0), np.cos(yaw0), 0], [0, 0, 1.0]])
            axis = Rw3 @ np.asarray(self.sim.goal_axis_signed, float)
            tip = np.cross(axis, [0, 0, 1.0]); tip /= max(np.linalg.norm(tip), 1e-9)
            wp = wrench_prior(np.asarray(self.sim.dims, float), float(getattr(self.sim, "mass", 0.3)), tip, ledge="wall" in self.graph.sources, yaw0=yaw0)
            self.wrench_prior_used = wp
            if wp is not None:
                face_p[0] = (1 - 0.6) / self.n_faces; face_p[0, wp["face"]] += 0.6; face_p[0] /= face_p[0].sum()
                mu[0] = [wp["s"], wp["h"], wp["delta"], 0.06, 0.0, wp["elev"]]
                sd[0] = [0.25, 0.08, 0.5, 0.04, sd[0][4], 0.25]
        if m in ("functional", "functional_wrench") and "wall" in self.graph.sources and "wall" in self.graph.assignment.values() and not (m == "functional_wrench" and self.teacher and self.teacher.get("drive_wrench")):
            # prior: the first push should bring the object against the passive resisting source. Which face to push and
            # in which direction is derived from the wall normal and the object's start yaw (geometry, not a script).
            yaw0 = float(self.sim.yaw0_nominal)
            Rw = np.array([[np.cos(yaw0), -np.sin(yaw0)], [np.sin(yaw0), np.cos(yaw0)]])
            toward_wall = -self.wall_normal
            scores = (Rw @ FACE_DIRS.T).T @ toward_wall      # faces whose outward normal points away from the wall
            pref = np.exp(-3 * scores); pref /= pref.sum()
            pref = np.concatenate([pref, [0.25, 0.02][:max(0, min(2, self.n_faces - 4))], np.zeros(max(0, self.n_faces - 6))]); pref /= pref.sum()
            face_p[0] = (0.7 * pref + 0.3 / self.n_faces) if self.pc.atlas is None else face_p[0]
        return face_p, mu, sd

    def map_wrench_to_student(self, w):
        """Teacher drive wrench (goal-relative: a along the tipping direction, b lateral, delta_rel) -> student first push (face, s, h, delta)
        for the student's own goal: tipping direction = signed goal axis x vertical (flip) or the wall direction (yaw: the contact sits on the
        face opposite to the tipping/push direction)."""
        yaw0 = float(self.sim.yaw0_nominal)
        Rw = np.array([[np.cos(yaw0), -np.sin(yaw0), 0], [np.sin(yaw0), np.cos(yaw0), 0], [0, 0, 1.0]])
        dims = np.asarray(self.sim.dims, float)
        if getattr(self.sim, "goal_type", "yaw") == "flip":
            axis = Rw @ np.asarray(self.sim.goal_axis_signed, float)
            tip = np.cross(axis, [0, 0, 1.0]); tip /= max(np.linalg.norm(tip), 1e-9)
        else:
            tip = np.array([-self.wall_normal[0], -self.wall_normal[1], 0.0])       # toward the wall
        lat = np.cross([0, 0, 1.0], tip)
        half = lambda d: float(np.sum(dims / 2 * np.abs(Rw.T @ d)))
        p = w["a"] * half(tip) * tip + w["b"] * half(lat) * lat                   # contact point relative to the centre, world axes
        delta_w = float(np.arctan2(tip[1], tip[0]) + w["delta_rel"])
        if w["top"] and self.n_faces == 6:
            # a finger pressing the outer region of the top face acts as a lever on the edge (its pad overhangs); the rigid pad must be
            # placed AT the edge (a -> 1) for the same effect, so an outer-region press is snapped to the edge along the tipping direction
            a = w["a"] if w["a"] < 0.4 else 1.0
            p = a * half(tip) * tip + w["b"] * half(lat) * lat
            s_ = float(np.clip(p[0] / max(half(np.array([1.0, 0, 0])), 1e-6), -0.9, 0.9))
            h_ = float(np.clip((p[1] / max(half(np.array([0, 1.0, 0])), 1e-6) + 1) / 2, 0.05, 0.95))
            return 4, s_, h_, delta_w
        # side push: the pushed face is the one whose outward normal points against the push direction
        u = np.array([np.cos(delta_w), np.sin(delta_w)])
        face = int(np.argmax(-(FACE_DIRS @ (Rw[:2, :2].T @ u))))
        t_dir = Rw @ np.array([*np.array([[0, 1], [-1, 0], [0, -1], [1, 0]])[face], 0.0])
        half_t = half(t_dir)
        s_ = float(np.clip((p @ t_dir) / max(half_t, 1e-6), -0.9, 0.9))
        n_face = Rw @ np.array([*FACE_DIRS[face], 0.0])
        delta_face = float(np.arctan2(-n_face[1], -n_face[0]))
        return face, s_, w["h_side"], float(np.arctan2(np.sin(delta_w - delta_face), np.cos(delta_w - delta_face)))

    def sample(self, face_p, mu, sd, n):
        K = self.pc.K
        P = np.zeros((n, K, 8), np.float32)
        for k in range(K):
            P[:, k, 0] = self.rng.choice(self.n_faces, size=n, p=face_p[k] / face_p[k].sum())
            for j, key in enumerate(PARAMS):
                lo, hi = BOUNDS[key]
                if key == "dist":
                    hi = min(hi, self.pc.dist_max)
                if key == "h" and self.n_faces == 6:
                    lo, hi = 0.05, 0.95                  # orientation goals: a top press must reach both edges (h is the position across the top face)
                P[:, k, PCOL[key]] = np.clip(self.rng.normal(mu[k, j], sd[k, j], n), lo, hi) if sd[k, j] > 0 else mu[k, j]
            P[:, k, 5] = 0.06
        if getattr(self, "fam_mu", None):
            for f, mf in self.fam_mu.items():           # phase 0: family-conditioned parameters (mixture prior)
                idx = np.where(P[:, 0, 0].astype(int) == f)[0]
                for j, key in enumerate(PARAMS):
                    lo, hi = BOUNDS[key]
                    if key == "dist":
                        hi = min(hi, self.pc.dist_max)
                    if key == "h":
                        lo, hi = 0.05, 0.95
                    sdj = self.fam_sd[f][j]
                    P[idx, 0, PCOL[key]] = np.clip(self.rng.normal(mf[j], sdj, len(idx)), lo, hi) if sdj > 0 else mf[j]
        return P

    # -- rollout + cost ------------------------------------------------------------------------------------------
    def rollout(self, P: np.ndarray, seeds=None, record=None):
        seeds = seeds if seeds is not None else [int(self.pc.seed * 1000 + i) for i in range(self.n)]
        return self.sim.rollout(P, seeds, record)

    def cost(self, m: dict) -> np.ndarray:
        c = m["yaw_err_deg"] / 90.0 + 3.0 * m["d_xy"] + 2.0 * m["tilt_deg"] / 45.0 + 5.0 * m["fail"] + 0.5 * (1 - m["success"])
        meth = self.pc.method
        if meth.startswith("wvm_") and self.pc.wvm:
            spec = self.pc.wvm; level = spec.get("level", "WVM"); ph = spec["phases"][0]
            k_rot = np.abs(m["dyaw"]).argmax(1); idx = np.arange(len(k_rot))
            V = ph.get("V", {}); M = ph.get("M", {}); W = ph.get("W_required", {})
            # V: the allowed-motion subspace -> drift beyond the bound (translation inequality) and the rotation requirement are
            # measured on the final state (the base cost already carries the orientation error and the tilt of the fixed DoFs)
            bound = float(V.get("translation_m", 0.0)) + 0.02 if V else 0.08
            if self.n_faces < 6:           # yaw goals: a pushed box drifts a few cm while it turns (goal-only's working plan: 3.7 cm); an in-hand
                bound = max(bound, 0.06)   # teacher's ~0 drift is not transferable, so V keeps the axis / fixed DoFs and the drift bound is the task's region
            c = c + self.pc.w_v * np.maximum(0.0, m["d_xy"] - bound) / max(bound, 1e-3)
            if getattr(self.pc, "v_axis", False) and self.n_faces >= 6 and "rotvec" in m and V.get("axis_world") is not None:
                # V's axis constraint for orientation goals: each phase may rotate the object only about the task axis; the rotation
                # component orthogonal to it (rad) is a violation of the allowed motion subspace
                ax = np.asarray(V["axis_world"], float); ax = ax / (np.linalg.norm(ax) + 1e-9)
                rv = np.asarray(m["rotvec"])                                   # (n, 3, 3)
                perp = rv - (rv @ ax)[..., None] * ax
                c = c + self.pc.w_v * np.linalg.norm(perp, axis=-1).sum(-1) / (np.pi / 2)
            if level in ("VM", "WVM") and M:
                need_drive = "drive_contact_during_drive" in M.get("invariants", [])
                if need_drive:
                    c = c + self.pc.w_m * (1 - m["contact"][idx, k_rot])
                allowed = float(M.get("allowed_transitions", 4))
                ntr = m["n_transitions_db"] if (getattr(self.pc, "m_transitions", "raw") == "debounced" and "n_transitions_db" in m) else m["n_transitions"]
                c = c + self.pc.w_m * np.maximum(0.0, ntr - allowed) / 4.0
                if "no_wall_contact" in M.get("invariants", []):
                    c = c + self.pc.w_m * m["wall"].max(1)
                if getattr(self.pc, "require_fixture", False):
                    # the student's support set includes a fixture: the pivot/support function is redistributed to it, so the
                    # rotating phase must show measured fixture contact (> 0.5 N)
                    c = c + self.pc.w_m * (1 - m["wall"][idx, k_rot])
            if level == "WVM" and W:
                fmax = 60.0
                c = c + self.pc.w_w * np.maximum(0.0, m["max_f_robot"] - fmax) / fmax
        if meth in ("functional", "task_informed", "functional_wrench", "wrench_informed"):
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
        S = max(1, int(self.pc.starts))
        self.per_rollout = []                                  # every rollout: (index, success, cost) -> exact rollouts-to-first-success
        for it in range(self.pc.iters):
            P = self.sample(face_p, mu, sd, self.n)
            if best is not None:
                P[0] = best["P"]                         # elitism: keep the incumbent in the population
            m, _ = self.rollout(P)
            c = self.cost(m)
            base = it * self.n
            self.per_rollout += [dict(i=base + j, success=float(m["success"][j]), cost=float(c[j])) for j in range(self.n)]
            if S > 1:
                # elite re-scoring: the best candidates of this iteration are rolled out again on S-1 further starts and ranked by the
                # mean cost (breadth of the search is kept: every sample still costs one rollout; the re-scoring adds one batch per iteration)
                ne = min(self.pc.elite * 2, self.n // max(1, S - 1))
                cand = np.argsort(c)[:ne]
                P_re = np.concatenate([np.repeat(P[cand], S - 1, 0), np.repeat(P[cand[:1]], self.n - ne * (S - 1), 0)], 0)
                seeds = [int(self.pc.seed * 1000 + 100 * (1 + i % (S - 1)) + i // (S - 1)) for i in range(self.n)]
                m_re, _ = self.rollout(P_re, seeds=seeds)
                c_re = self.cost(m_re)[:ne * (S - 1)].reshape(ne, S - 1)
                c[cand] = (c[cand] + c_re.sum(1)) / S
                for key in ("success", "yaw_err_deg", "d_xy", "fail"):
                    v = m_re[key][:ne * (S - 1)].reshape(ne, S - 1)
                    m[key] = m[key].copy(); m[key][cand] = (m[key][cand] + v.sum(1)) / S
            order = np.argsort(c)
            el = order[:self.pc.elite]
            if best is None or c[order[0]] < best["cost"]:
                best = dict(P=P[order[0]].copy(), cost=float(c[order[0]]), m={k: (v[order[0]].tolist() if v.ndim > 1 else float(v[order[0]])) for k, v in m.items() if k != "yaw_hist"})
            if self.pc.method != "direct_contact":
                for k in range(self.pc.K):
                    counts = np.bincount(P[el, k, 0].astype(int), minlength=self.n_faces) + 0.5
                    face_p[k] = 0.5 * face_p[k] + 0.5 * counts / counts.sum()
            cols = [PCOL[key] for key in PARAMS]
            if getattr(self, "fam_mu", None):
                for f in self.fam_mu:
                    ef = el[P[el, 0, 0].astype(int) == f]
                    if len(ef) >= 2:
                        self.fam_mu[f] = 0.3 * self.fam_mu[f] + 0.7 * P[ef][:, 0, cols].mean(0)
                        self.fam_sd[f] = np.where(self.fam_sd[f] > 0, np.maximum(0.3 * self.fam_sd[f] + 0.7 * P[ef][:, 0, cols].std(0), SD_MIN), 0.0)
            for k in range(self.pc.K):
                mu[k] = 0.3 * mu[k] + 0.7 * P[el][:, k, cols].mean(0)
                sd[k] = np.where(sd[k] > 0, np.maximum(0.3 * sd[k] + 0.7 * P[el][:, k, cols].std(0), SD_MIN), 0.0)
            self.log.append(dict(iter=it, best_cost=float(c[order[0]]), mean_cost=float(c.mean()), success_rate=float(m["success"].mean()), starts=S,
                                 yaw_err_best=float(m["yaw_err_deg"][order[0]]), elite_faces=P[el, :, 0].astype(int).tolist(), t=time.time() - t0, starts_mode="elite_rescoring"))
            print(f"[{self.pc.method}/{self.graph.graph_id}] it {it} best {c[order[0]]:.3f} mean {c.mean():.3f} succ {m['success'].mean():.2f} yaw_best {m['yaw_err_deg'][order[0]]:.1f}", flush=True)
        best["time_s"] = time.time() - t0
        best["log"] = self.log
        succ_idx = [r["i"] for r in self.per_rollout if r["success"] > 0.5]
        best["rollouts_to_first_success"] = (succ_idx[0] + 1) if succ_idx else None
        best["n_success_rollouts"] = len(succ_idx)
        best["per_rollout_success"] = [int(r["success"] > 0.5) for r in self.per_rollout]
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
    # drive wrench (functional_wrench prior): mean WORLD force direction of the strongest driving contact in its rotating phase, its
    # contact point projected onto the student's push families: a downward force (elevation < -30 deg) maps to a press on the top
    # face at the contact's horizontal position; otherwise a side push on the contact's face at its height.
    wrench = None
    for p in phases:
        if p.objective["type"] not in ("yaw", "rotation"):
            continue
        for f in p.functions:
            if f["function"] != "drive_rotation":
                continue
            cs = [c for c in rec.contacts if c["contact_id"] == f["contact_id"] and c["active"] and p.t_start <= c["t"] <= p.t_end]
            if len(cs) < 3:
                continue
            k = [int(round(c["t"] / rec.dt)) for c in cs]
            fw = np.array([rot[min(i, len(ts) - 1)].apply(c["f_obj"]) for i, c in zip(k, cs)]).mean(0)
            mag = float(np.linalg.norm(fw))
            if mag < 1e-6:
                continue
            p_obj = np.mean([c["p_obj"] for c in cs], 0)
            k0 = min(int(round(p.t_start / rec.dt)), len(ts) - 1)
            R0 = rot[k0].as_matrix(); center0 = pose[k0, :3]
            p_w = R0 @ p_obj                                    # contact point relative to the object centre, world axes, at the phase start
            elevation = float(np.arctan2(fw[2], np.linalg.norm(fw[:2])))
            # goal-relative description: tipping direction = rotation axis x vertical (horizontal unit vector); the contact is located by
            # its offset along the tipping direction (a: +1 = far edge) and laterally (b), the horizontal force by its angle to the tipping direction
            axis = np.asarray(p.objective.get("axis_world", [0, 0, 1.0]), float)
            tip = np.cross(axis, [0, 0, 1.0]); tip_n = np.linalg.norm(tip)
            tip = tip / tip_n if tip_n > 1e-6 else np.array([1.0, 0, 0]); lat = np.cross([0, 0, 1.0], tip)
            half = lambda d: float(np.sum(np.asarray(rec.object_dims) / 2 * np.abs(R0.T @ d)))
            a = float(np.clip((p_w @ tip) / max(half(tip), 1e-6), -1, 1)); b_ = float(np.clip((p_w @ lat) / max(half(lat), 1e-6), -1, 1))
            delta_rel = float(np.arctan2(fw @ lat, fw @ tip))
            top = elevation < -np.pi / 6
            elev = float(np.clip(np.pi / 2 + elevation, 0.0, 1.0)) if top else float(np.clip(elevation, -0.3, 1.0))
            h_side = float(np.clip((p_w[2] / max(half(np.array([0, 0, 1.0])), 1e-6) + 1) / 2, 0.15, 0.9))
            score = mag * f["confidence"] * float(p.objective.get("angle_rad", abs(p.objective.get("delta_rad", 0.0))))
            if wrench is None or score > wrench["score"]:
                wrench = dict(score=score, contact=f["contact_id"], force_world=fw.round(3).tolist(), magnitude_N=mag, elevation_deg=float(np.degrees(elevation)),
                              top=bool(top), a=a, b=b_, delta_rel=delta_rel, elev=elev, h_side=h_side, phase=p.phase_id,
                              note="a: offset along the tipping direction (+1 = far edge), b: lateral offset, delta_rel: horizontal force angle to the tipping direction")
    return dict(yaw_profile_s=(ts / ts[-1]).tolist(), yaw_profile=prog.tolist(), drive_contact=drive[0] if drive else (3, 0.0, 0.5), drive_wrench=wrench)
