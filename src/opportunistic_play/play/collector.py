"""Autonomous GOAL-FREE play loop: propose K candidate action sequences -> score (object-pose novelty, contact-bin novelty,
contact-conditioned dynamics novelty, ensemble disagreement, optional decaying teacher prior, safety) -> execute the first E ticks in
the simulator -> observe real contacts and cube motion -> update archive -> periodically refit the ensemble -> repeat. The primary
drive is to cover as many cube poses (orientation bins, resting states, resting-state transitions = flips) as possible; there is no
goal and no task reward. A chosen candidate is kept as an intention until its completion rule fires (contact for approaches, motion
finished for presses / drags / sweeps) or a timeout. Writes one NPZ per episode plus a dataset index with the manifest."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import RESULTS, config_hash, dump_json, manifest, wxyz_to_R, R_to_wxyz
from opportunistic_play.contacts.archive import WINDOW, ContactArchive
from opportunistic_play.contacts.extract import MODE_IDX, PAIR_IDX, aggregate_pairs, contact_tokens, label_modes
from opportunistic_play.contacts.teacher_prior import TeacherPrior, teacher_weight
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import DT, SafetyMonitor, force_reflex, robot_force
from opportunistic_play.play.candidate_generator import CandidateGenerator
from opportunistic_play.play.curriculum import FAMILY_PROBS, RANDOM_WALK_PROBS, WEIGHTS, phase_for

def rest_quats(obj) -> dict:
    """Named resting orientations (one per stable face of the object, that face down), wxyz."""
    return {k: R_to_wxyz(r) for k, r in obj.rest_rotations().items()}


SCORE_TERMS = ("s_c", "s_p", "s_x", "s_d", "s_u", "s_T", "s_s", "w_T", "s_tr")
INTENT_TIMEOUT = dict(approach=60, press_drag=60, env_push=50, step_climb=55, sweep=50, tangential=16, radial=12, twist=12, screw=60)
STALL_TICKS = 6


def random_flat_start(rng, obj, xy_center=(-0.10, 0.0), xy_range=0.05):
    rq = rest_quats(obj); name = str(rng.choice(list(rq)))
    q0 = wxyz_to_R(rq[name]); yaw = float(rng.uniform(-np.pi, np.pi))
    q = R_to_wxyz(R.from_euler("z", yaw) * q0)
    p = np.array([xy_center[0] + rng.uniform(-xy_range, xy_range), xy_center[1] + rng.uniform(-xy_range, xy_range), 0.03])
    return p, q, dict(face_up=name, yaw=yaw)


def clear_of_box(obj, p, q, center, half, margin=0.006):
    """Move a table start along -y until the footprint clears a box fixture (a start inside a fixture is a depenetration kick, not play)."""
    from opportunistic_play.common import wxyz_to_R as _w
    Rq = _w(q); V = np.asarray(obj.hull.vertices, float); W = Rq.apply(V) + np.array([p[0], p[1], 0.0]); c = np.asarray(center, float); h = np.asarray(half, float)
    if W[:, 0].max() < c[0] - h[0] - margin or W[:, 0].min() > c[0] + h[0] + margin or W[:, 1].min() > c[1] + h[1] + margin or W[:, 1].max() < c[1] - h[1] - margin:
        return p
    p = np.array(p, float); p[1] -= float(W[:, 1].max() - (c[1] - h[1] - margin)); return p


class EpisodeLog:
    KEYS = ("cube_p", "cube_q", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "gap", "qpos", "tokens", "modes", "conf", "agg_J", "pose_bin")

    def __init__(self, obj=None):
        self.obj = obj
        self.d = {k: [] for k in self.KEYS}; self.actions = []; self.family = []; self.phase = []; self.scores = []
        self.contacts = []    # raw per-contact records (step, pair, x, n, J, v_other)

    def add_state(self, m, agg, modes, conf, step_idx):
        self.d["cube_p"].append(m["p"]); self.d["cube_q"].append(m["q"]); self.d["cube_v"].append(m["v"]); self.d["cube_w"].append(m["w"])
        self.d["tcp_p"].append(m["tcp_p"]); self.d["tcp_q"].append(m["tcp_q"]); self.d["tcp_v"].append(m["tcp_v"]); self.d["tcp_w"].append(m["tcp_w"])
        self.d["gap"].append(m["gap"]); self.d["qpos"].append(m["qpos"]); self.d["tokens"].append(contact_tokens(agg, modes))
        self.d["modes"].append(modes); self.d["conf"].append(conf); self.d["agg_J"].append(agg["J"]); self.d["pose_bin"].append(self.obj.pose_bin(wxyz_to_R(m["q"])))
        for c in m["contacts"]:
            self.contacts.append([step_idx, PAIR_IDX[c["pair"]], *c["x"], *c["n"], c["J"], *c["v_other"]])

    def add_action(self, a, family, phase, score):
        self.actions.append(np.asarray(a, np.float32)); self.family.append(family); self.phase.append(phase); self.scores.append(score)

    def arrays(self):
        out = {k: np.asarray(v) for k, v in self.d.items()}
        out["action"] = np.asarray(self.actions, np.float32).reshape(-1, 7)
        out["contacts"] = np.asarray(self.contacts, np.float32).reshape(-1, 12)
        out["family"] = np.asarray(self.family); out["phase"] = np.asarray(self.phase)
        out["scores"] = np.asarray(self.scores, np.float32).reshape(len(self.actions), -1) if self.scores else np.zeros((0, len(SCORE_TERMS)), np.float32)
        return out


class PlayCollector:
    def __init__(self, cfg: dict, effector: str, fixture: str, teacher: str, seed: int, out_dir: Path, budget: int,
                 policy: str = "contact_play", init_archive: ContactArchive | None = None, init_wm=None, render_every: int = 0, video_episodes: int = 4,
                 wm_refit_every: int = 2500, wm_refit_steps: int = 300, verbose: bool = True, init_library=None):
        self.cfg, self.effector, self.fixture, self.teacher_mode, self.seed = cfg, effector, fixture, teacher, int(seed)
        self.out = Path(out_dir); self.out.mkdir(parents=True, exist_ok=True)
        self.budget = int(budget); self.policy = policy
        self.rng = np.random.default_rng(seed)
        step = fixture == "step"
        self.env = make_env(effector, step=step, render=render_every > 0, step_spec=cfg.get("step_spec"), object_spec=cfg.get("object"), fixtures=cfg.get("fixture_boxes") if step else None)
        self.u = self.env.unwrapped
        self.g = EffectorGeometry(effector)
        self.obj = self.u.obj; self.edge = self.obj.size
        self.archive = init_archive if init_archive is not None else ContactArchive(self.obj)
        self.archive.effector = effector                      # cross-effector bookkeeping; transfer term active when other effectors are in the archive
        self.w_transfer = float(cfg.get("w_transfer", 1.0)); self.archive.transfer_mode = str(cfg.get("transfer_mode", "v1"))
        self.generic = str(cfg.get("generator", "families")) == "generic"
        self.reflex = bool(cfg.get("force_reflex", False))
        ex = dict(cfg.get("executor", {}) or {}); ex_mode = str(ex.pop("mode", "off")); self.executor = None
        if ex_mode != "off":
            from opportunistic_play.planning.contact_executor import ContactPhaseExecutor
            self.executor = ContactPhaseExecutor(self.obj, mode=ex_mode, cfg=ex)
        self.lib = None
        if self.generic:                                              # Phase 2.2: one generic contact-screw primitive + effect-indexed library
            from opportunistic_play.play.effect_library import EffectLibrary
            from opportunistic_play.play.generic_primitives import GenericContactGenerator
            lc = dict(cfg.get("effect_library", {}))
            self.lib = init_library if init_library is not None else EffectLibrary(self.obj, k_nn=int(lc.get("k_nn", 8)))
            self.lib.obj = self.obj
            self.w_effect = float(lc.get("w_effect", 2.0))
            self.gen = GenericContactGenerator(self.g, self.obj, horizon=int(cfg.get("play_horizon", 6)), step=None, rng=self.rng, lib=self.lib,
                                               cfg={k: lc[k] for k in ("p_elite", "p_transfer", "perturb", "p_fixture", "ms_choices", "L_rel", "direct_nav", "p_arc", "p_rise", "nav_turn") if k in lc})
        else:
            self.gen = CandidateGenerator(self.g, self.obj, horizon=int(cfg.get("play_horizon", 6)), step=None, rng=self.rng)
        self.K = int(cfg.get("play_candidates", 48)); self.E = int(cfg.get("play_execute", 2))
        self.episode_len = int(cfg.get("play_episode_ticks", 200))
        self.wm = init_wm; self.wm_refit_every, self.wm_refit_steps = wm_refit_every, wm_refit_steps
        self.render_every = render_every; self.video_episodes = max(1, int(video_episodes))
        self.safety = SafetyMonitor()
        self.teacher = None
        if teacher == "contact_prior":
            from opportunistic_play.contacts.teacher_prior import import_dexcanvas
            self.teacher = TeacherPrior(import_dexcanvas(cube_edge=self.edge))         # the demos are of a cube: scaled to this object's size
            self.teacher_patch = np.array([self.teacher.density(*self.obj.patch_center_normal(i)) for i in range(self.obj.n_patches)])
            self.w_T0 = float(cfg.get("teacher_w0", 0.3))
        self.norm = dict(u=[])
        self.verbose = verbose
        self.episodes = []; self.tick = 0
        self.stats = dict(free_space_ticks=0, contact_ticks=0, resets=[], wm_refits=0, flips=0, step_flips=0, flips_by_family={}, intents=dict(started=0, completed=0, timeout=0, stalled=0, infeasible=0))
        self.intent_log = []
        self.recent = None

    # ------------------------------------------------------------------ scoring
    def _expected_pose(self, c, Rc, p_c):
        """Object orientation expected after the candidate, from its declared outcome (geometry only, no simulator)."""
        e = c["expected"]
        if e["kind"] == "flip" and "edge" in e:
            return self.obj.roll_rotation(Rc, dict(dir=np.asarray(e["edge"]["dir"]), new_down=e["edge"]["new_down"]))
        if e["kind"] == "yaw":
            return R.from_euler("z", e.get("sign", float(self.rng.choice([-1, 1]))) * np.radians(e.get("deg", 30.0))) * Rc
        if e["kind"] == "effect":
            rv = np.asarray(e["rotvec_b"], float); ang = float(np.linalg.norm(rv))
            return R.from_rotvec(Rc.apply(rv / ang) * ang) * Rc if ang > 1e-6 else Rc
        return Rc

    def _score(self, cands, m, agg, phase, tick):
        w = WEIGHTS[phase]
        n = len(cands); S = {k: np.zeros(n) for k in SCORE_TERMS}
        in_contact = bool(agg["active"][PAIR_IDX["robot"]])
        cur_patch = self.obj.patch_index(agg["x_c"][PAIR_IDX["robot"]]) if in_contact else (self.recent[2] if (self.recent is not None and tick - self.recent[0] <= 6) else None)
        Rc = wxyz_to_R(m["q"]); down, _, _ = self.obj.pose_bin(Rc)
        env_now = bool(agg["active"][PAIR_IDX["step"]])
        for i, c in enumerate(cands):
            if c["target_patch"] is not None and not c["meta"].get("navigation", False):
                S["s_c"][i] = self.archive.novelty_patch(c["target_patch"])
            elif c["family"] in ("tangential", "radial", "twist") and cur_patch is not None:
                S["s_c"][i] = 0.5 * self.archive.novelty_patch(cur_patch)
            if self.teacher is not None and c["target_patch"] is not None:
                S["s_T"][i] = self.teacher_patch[c["target_patch"]]
            # object-pose novelty from the declared expected outcome (geometry prior; replaced by the model prediction below when available)
            e = c["expected"]
            if e["kind"] == "flip" and "down_to" in e:
                S["s_p"][i] = self.archive.novelty_flip(down, e["down_to"]) + self.archive.novelty_pose(self._expected_pose(c, Rc, m["p"])) + (self.archive.novelty_env("step") if e.get("env") else 0.0)
                S["s_tr"][i] = self.archive.novelty_transfer_flip(down, e["down_to"]) + self.archive.novelty_transfer_pose(self._expected_pose(c, Rc, m["p"])) + (self.archive.novelty_transfer_env("step") if e.get("env") else 0.0)
            elif e["kind"] == "yaw":
                S["s_tr"][i] = self.archive.novelty_transfer_pose(self._expected_pose(c, Rc, m["p"]))
            elif e["kind"] == "flip":                              # replayed snippet of a flipping motion: outcome edge unknown
                S["s_p"][i] = 0.5
            elif e["kind"] == "yaw":
                S["s_p"][i] = self.archive.novelty_pose(self._expected_pose(c, Rc, m["p"]))
            elif e["kind"] == "env_contact":                       # make the object touch the fixture: new contact pair, tilted / raised poses
                S["s_p"][i] = self.archive.novelty_env("step"); S["s_tr"][i] = self.archive.novelty_transfer_env("step")
            elif e["kind"] == "effect":                            # generic primitive with a kNN-predicted effect (library): pose novelty of the predicted pose + effect-bin novelty
                R_exp = self._expected_pose(c, Rc, m["p"]); d_end = self.obj.pose_bin(R_exp)[0]
                S["s_p"][i] = e["p_move"] * (self.archive.novelty_pose(R_exp) + (self.archive.novelty_flip(down, d_end) if d_end != down else 0.0)) + e["p_env"] * self.archive.novelty_env("step") + self.w_effect * e["novelty"]
            elif e["kind"] == "none" and c["family"] == "screw":   # no library knowledge yet: unexplored parameters are worth a try
                S["s_p"][i] = 0.5
            # joint configuration novelty: expected object pose x targeted patch x effector approach direction x env contact
            if c["target_patch"] is not None and c.get("wps"):
                R_exp = self._expected_pose(c, Rc, m["p"]); appr = c["wps"][-1][1].apply([0, 0, 1.0])
                S["s_x"][i] = self.archive.novelty_config(R_exp, c["target_patch"], appr, env_now or e["kind"] == "env_contact")
        if self.wm is not None and (w["w_d"] > 0 or w["w_u"] > 0 or w["w_p"] > 0):
            from opportunistic_play.models.features import state_from_measure
            ei = self.wm.effector_ids.index(self.effector) if (hasattr(self.wm, 'effector_ids') and self.effector in self.wm.effector_ids) else 0
            st = state_from_measure(m, agg, self.last_modes, self.g, self.u.step_geometry(), ei)
            acts = np.stack([c["actions"] for c in cands])
            ro = self.wm.rollout(st, acts)
            for i in range(n):
                R_end = R.from_matrix(ro["cube_R"][i, -1]); dr = (Rc.inv() * R_end).as_rotvec()
                moving = ro["contact_prob"][i].max() > 0.5 or np.linalg.norm(dr) > np.radians(5)
                S["s_d"][i] = self.archive.novelty_rot(dr) if moving else 0.0
                if moving:                                       # predicted pose novelty (model) blended with the geometric prior
                    pb = self.archive.novelty_pose(R_end); d_end = self.obj.pose_bin(R_end)[0]
                    S["s_p"][i] = max(S["s_p"][i], pb + self.archive.novelty_flip(down, d_end))
                S["s_u"][i] = float(np.clip(ro["disagreement"][i].mean(), 0, 0.5))
                zmax = ro["cube_p"][i, :, 2].max(); disp = np.linalg.norm(ro["cube_p"][i, -1, :2] - m["p"][:2])
                S["s_s"][i] = float(zmax > 0.12) + float(disp > 0.15)
            self.norm["u"].append(float(np.median(S["s_u"])))
            q = np.quantile(self.norm["u"][-200:], 0.9) if len(self.norm["u"]) > 5 else 0.1
            S["s_u"] = np.clip(S["s_u"] / max(q, 1e-3), 0, 2.0)
        w_T = teacher_weight(tick, self.budget, self.w_T0) if self.teacher is not None else 0.0
        S["w_T"][:] = w_T
        nav = float(self.cfg.get("w_nav", 0.0)) * np.array([float(c.get("meta", {}).get("dist", 0.0) or 0.0) for c in cands])   # Phase 2.8: travel is not experience
        total = (-nav + w["w_c"] * S["s_c"] + w["w_p"] * S["s_p"] + w.get("w_x", 0.8) * S["s_x"] + w["w_d"] * S["s_d"] + w["w_u"] * S["s_u"] + w_T * S["s_T"] - w["w_s"] * S["s_s"]
                 + self.w_transfer * S["s_tr"])
        return total, np.stack([S[k] for k in SCORE_TERMS], 1)

    def _select(self, cands, total):
        if self.rng.random() < float(self.cfg.get("play_uniform_frac", 0.2)):
            return int(self.rng.integers(len(cands)))
        z = (total - total.max()) / 0.3
        p = np.exp(z); p /= p.sum()
        return int(self.rng.choice(len(cands), p=p))

    # ------------------------------------------------------------------ main loop
    def run(self):
        t_start = time.time()
        ep_idx = 0
        while self.tick < self.budget:
            self._episode(ep_idx); ep_idx += 1
        self._save_index(time.time() - t_start)
        return self.out

    def _intent_progress(self, intent, m, in_contact=False):
        """Advance the waypoint index past every waypoint the TCP has reached (12 mm / 0.15 rad); a press waypoint (meta touch_k)
        counts as reached as soon as the effector touches the cube."""
        wps = intent["wps"]; tcp_R = wxyz_to_R(m["tcp_q"]); tk = intent["meta"].get("touch_k")
        while intent["k"] < len(wps) - 1 and ((np.linalg.norm(wps[intent["k"]][0] - m["tcp_p"]) < (0.006 if intent["k"] == tk else 0.012) and (wps[intent["k"]][1] * tcp_R.inv()).magnitude() < 0.15)
                                              or (intent.get("touch_n", 0) >= 3 and tk is not None and intent["k"] == tk)):
            intent["k"] += 1

    def _intent_done(self, intent, m, in_contact):
        if intent["until"] == "contact":
            return in_contact
        return intent["k"] == len(intent["wps"]) - 1 and np.linalg.norm(m["tcp_p"] - intent["wps"][-1][0]) < 0.012

    def _episode(self, ep_idx):
        mix = self.cfg.get("reset_mix"); step_dx = 0.0
        if mix and self.u.has_step:                                   # Phase 2.3 gate 1: fixture-aware start distribution (reset only)
            from opportunistic_play.play.starts import sample_start
            p0, q0, start_meta, (step_dx, step_dy) = sample_start(self.rng, self.obj, self.u.step_geometry(), mix, self.cfg.get("fixture_jitter"))
        else:
            p0, q0, start_meta = random_flat_start(self.rng, self.obj); start_meta["kind"] = "table"
            step_dy = float(self.rng.uniform(-1, 1) * self.u.step_spec.get("jitter_y", 0.01)) if self.u.has_step else 0.0
        if self.cfg.get("settle_ticks", 0) and self.u.has_step and start_meta.get("kind") == "table":
            sg_ = self.u.step_geometry(); p0 = clear_of_box(self.obj, p0, q0, np.asarray(sg_["center"]) + np.array([step_dx, step_dy, 0.0]), sg_["half"])
        self.u.set_start(p0, q0, step_dy, step_dx); self.env.reset(seed=int(self.rng.integers(1 << 31)))
        if self.cfg.get("settle_ticks", 0):                           # Phase 2.8: the object rests before the episode is logged (physical starts only)
            for _k in range(int(self.cfg["settle_ticks"])):
                _m = self.u.measure()
                if np.linalg.norm(_m["v"]) < 0.01 and np.linalg.norm(_m["w"]) < 0.05 and _k > 0:
                    break
                self.env.step(torch.zeros(1, 7))
        self.stats.setdefault("start_kinds", {}); self.stats["start_kinds"][start_meta.get("kind", "table")] = self.stats["start_kinds"].get(start_meta.get("kind", "table"), 0) + 1
        self.gen.step = self.u.step_geometry()
        self.safety.reset(); log = EpisodeLog(self.obj); self.recent = None
        if self.executor is not None:
            self.executor.reset()
        _ = None; self.gen.recent_normal = None; self.archive.reset_pose_tracking()
        m = self.u.measure(); agg = aggregate_pairs(m); modes, conf = label_modes(None, agg, m["w"], DT)
        self.last_modes = modes; prev_agg = agg
        log.add_state(m, agg, modes, conf, 0); self.archive.update_pose(wxyz_to_R(m["q"]))
        hist = [(wxyz_to_R(m["q"]), m["p"].copy())]
        reason = None; t = 0; frames = []; intent = None; ep_flips = 0
        while t < self.episode_len and self.tick < self.budget:
            phase = phase_for(self.tick, self.budget, self.archive.summary() if self.tick % 50 == 0 else None) if self.policy == "contact_play" else "random_walk"
            probs = FAMILY_PROBS[phase] if self.policy == "contact_play" else RANDOM_WALK_PROBS
            # persistent intention: continue the chosen motion from the current pose until its completion rule or a timeout
            if intent is not None and self.policy == "contact_play":
                self._intent_progress(intent, m, bool(agg["active"][PAIR_IDX["robot"]]))
                cc = self.gen.from_waypoints(m, intent["wps"][intent["k"]:], intent["jaw"], intent["family"], intent["expected"], intent["until"], intent["target_patch"], intent["meta"])
                intent["ticks"] += self.E
                intent["trail"].append(m["tcp_p"].copy()); nb = STALL_TICKS // self.E
                stalled = len(intent["trail"]) > nb and np.linalg.norm(intent["trail"][-1] - intent["trail"][-1 - nb]) < 0.003 and intent["k"] == len(intent["wps"]) - 1
                if intent["k"] < len(intent["wps"]) - 1 and not bool(agg["active"][PAIR_IDX["robot"]]):
                    wp = intent["wps"][intent["k"]]; res = float(np.linalg.norm(wp[0] - m["tcp_p"]) + 0.1 * (wp[1] * wxyz_to_R(m["tcp_q"]).inv()).magnitude())
                    if intent.get("k_prev") != intent["k"]:
                        intent["k_prev"] = intent["k"]; intent["res_hist"] = []
                    intent["res_hist"].append(res)
                    if len(intent["res_hist"]) > nb + 1 and intent["res_hist"][-1 - nb] - intent["res_hist"][-1] < 0.002:
                        stalled = True                                   # stuck before an unreached waypoint (unreachable pose), not merely slow
                if cc is None or intent["ticks"] > int(self.cfg.get("intent_timeout", INTENT_TIMEOUT.get(intent["family"], 40))) or stalled:
                    kind = "infeasible" if cc is None else ("stalled" if stalled else "timeout")
                    self.stats["intents"][kind] += 1; self.intent_log.append((intent["family"], kind, intent["ticks"], intent["flips"])); self._note_attempt(intent, kind); intent = None
                else:
                    cands = [cc]
            if intent is None:
                if self.generic:
                    self.gen.env_contact_normal = agg["n_w"][PAIR_IDX["step"]].copy() if bool(agg["active"][PAIR_IDX["step"]]) else None
                cands = self.gen.propose(m, agg, self.archive, self.K, probs)
                if not cands:
                    cands = [c for c in [self.gen.random(m)] if c is not None] or [dict(actions=np.zeros((self.gen.H, 7), np.float32), family="idle", target_patch=None, meta={}, wps=None, until="done", expected=dict(kind="none"), jaw=1.0)]
            if self.policy == "contact_play":
                total, terms = self._score(cands, m, agg, phase, self.tick)
                k = self._select(cands, total) if intent is None else 0
            else:
                k = int(self.rng.integers(len(cands))); terms = np.zeros((len(cands), len(SCORE_TERMS)), np.float32)
            c = cands[k]; made_contact = False; moved = 0.0
            if intent is None and c["wps"] is not None and c["family"] not in ("retract", "snippet", "random", "idle"):
                intent = dict(wps=c["wps"], until=c["until"], jaw=c["jaw"], family=c["family"], expected=c["expected"], target_patch=c["target_patch"], meta=c["meta"], ticks=0, k=0, trail=[], flips=0,
                              R0=wxyz_to_R(m["q"]), p0=m["p"].copy(), env=False, force=0.0, contact=0,
                              graph0=dict(robot=bool(agg["active"][PAIR_IDX["robot"]]), env=bool(agg["active"][PAIR_IDX["step"]]), down=int(self.obj.pose_bin(wxyz_to_R(m["q"]))[0]),
                                          **self._fixture_relation(m)))
                self.stats["intents"]["started"] += 1
            for e in range(min(self.E, len(c["actions"]))):
                a = c["actions"][e]
                if self.g.fixed_aperture is not None:
                    a = a.copy(); a[6] = 0.0
                if self.executor is not None:
                    a = self.executor.filter(a, m, agg)
                if self.reflex:
                    a = force_reflex(a, m)
                self.env.step(torch.as_tensor(a)[None])
                m = self.u.measure(); agg = aggregate_pairs(m)
                modes, conf = label_modes(prev_agg, agg, m["w"], DT)
                log.add_action(a, c["family"], phase, terms[k]); log.add_state(m, agg, modes, conf, t + 1)
                bonus, events = self.archive.update_contacts(agg, modes, self.last_modes)
                pbonus, pinfo = self.archive.update_pose(wxyz_to_R(m["q"]))
                if pinfo["flip"]:
                    ep_flips += 1; self.stats["flips"] += 1; self.stats["step_flips"] += int(bool(agg["active"][PAIR_IDX["step"]]) or bool(prev_agg["active"][PAIR_IDX["step"]])); self.stats["flips_by_family"][c["family"]] = self.stats["flips_by_family"].get(c["family"], 0) + 1
                    if intent is not None:
                        intent["flips"] += 1
                in_c = bool(agg["active"][PAIR_IDX["robot"]])
                if intent is not None:
                    intent["env"] |= bool(agg["active"][PAIR_IDX["step"]]); intent["contact"] += int(in_c); intent["force"] = max(intent["force"], robot_force(m))
                if in_c:
                    self.recent = (self.tick, agg["n_w"][PAIR_IDX["robot"]].copy(), self.obj.patch_index(agg["x_c"][PAIR_IDX["robot"]]))
                    self.archive.update_config(wxyz_to_R(m["q"]), self.recent[2], wxyz_to_R(m["tcp_q"]).apply([0, 0, 1.0]), bool(agg["active"][PAIR_IDX["step"]]))
                self.gen.recent_normal = self.recent[1] if (self.recent is not None and self.tick - self.recent[0] <= 6) else None
                self.stats["contact_ticks" if in_c else "free_space_ticks"] += 1
                made_contact |= in_c
                hist.append((wxyz_to_R(m["q"]), m["p"].copy()))
                if len(hist) > WINDOW:
                    R0, pp0 = hist[-WINDOW - 1]; R1, pp1 = hist[-1]
                    moved += self.archive.update_dynamics(R0, pp0, R1, pp1, in_c)
                moved += pbonus
                self.last_modes = modes; prev_agg = agg; t += 1; self.tick += 1
                if self.render_every and ep_idx % self.video_episodes == 0 and self.tick % self.render_every == 0:
                    frames.append(self._frame())
                reason = self.safety.check(m)
                if reason:
                    break
                if intent is not None:
                    intent["touch_n"] = intent.get("touch_n", 0) + 1 if in_c else 0      # consecutive contact ticks (press -> drag trigger)
                    self._intent_progress(intent, m, in_c)
                    if self._intent_done(intent, m, in_c):
                        self.stats["intents"]["completed"] += 1; self.intent_log.append((intent["family"], "completed", intent["ticks"], intent["flips"])); self._note_attempt(intent, "completed"); intent = None
            if made_contact and c["family"] not in ("snippet", "idle"):
                snip = dict(expected=c["expected"]["kind"])
                self.archive.add_snippet(c["actions"], c["family"], float(moved), self.rng)
                self.archive.snippets[-1].update(snip)
            if self.tick % 100 == 0:
                self.archive.log_occupancy(self.tick)
            if self.wm_refit_every and self.tick % self.wm_refit_every == 0 and self.policy == "contact_play":
                self._refit_wm()
            if reason:
                break
        self.stats["resets"].append(reason or "episode_end")
        if self.lib is not None:                                     # effect coverage over play time (experience-reuse comparisons)
            ls = self.lib.summary(); own = self.lib.bins_by_eff.get(self.effector, {})
            self.stats.setdefault("lib_history", []).append(dict(tick=self.tick, n_records=sum(1 for r in self.lib.records if r["eff"] == self.effector), n_bins_own=len(own),
                                                                 n_rot45_own=sum(1 for r in self.lib.records if r["eff"] == self.effector and r["effect"]["ang"] > 0.7854),
                                                                 n_flips_own=sum(1 for r in self.lib.records if r["eff"] == self.effector and r["effect"]["flip"]), flips=self.stats["flips"]))
        arrs = log.arrays()
        path = self.out / f"ep_{ep_idx:04d}.npz"; np.savez_compressed(path, **arrs)
        meta = dict(episode_id=f"{self.out.name}/ep_{ep_idx:04d}", seed=self.seed, substage=int(self.cfg.get("substage", 1)), effector_id=self.effector,
                    fixture=self.fixture, teacher_mode=self.teacher_mode, controller_frequency_hz=10, initial_state_id=f"{start_meta['face_up']}@{start_meta['yaw']:.3f}",
                    start_p=p0.tolist(), start_q=np.asarray(q0).tolist(), step_dy=step_dy, step_dx=step_dx, start_kind=start_meta.get("kind", "table"), reset_reason=reason, n_ticks=int(len(arrs["action"])), file=path.name,
                    tick_end=self.tick, flips=ep_flips, step_geometry=({k: v.tolist() for k, v in self.u.step_geometry().items()} if self.u.has_step else None))
        self.episodes.append(meta)
        if frames:                                   # write now and free the frames (holding them for the whole run exhausted 3 GB)
            import imageio
            vd = self.out / "video"; vd.mkdir(exist_ok=True)
            imageio.mimwrite(vd / f"play_ep{ep_idx:04d}.mp4", frames, fps=max(1, int(round(10 / self.render_every))), codec="libx264", quality=7)
            frames.clear()
        if self.verbose:
            s = self.archive.summary()
            print(f"[play {self.effector}/{self.fixture}/{self.teacher_mode}] ep {ep_idx} ticks {self.tick}/{self.budget} reset={reason} flips={ep_flips} (total {self.stats['flips']}) "
                  f"pose_bins={s['n_pose_bins']} so3={s['so3_coverage_flat']:.2f} rest={s['n_rest_states']}/24 faces_down={s['faces_down_visited']} cov={s['n_cov_bins']} "
                  f"contact_frac={self.stats['contact_ticks']/max(1,self.tick):.2f}" + (f" lib={self.lib.summary()['n_records']}rec/{self.lib.summary()['n_bins']}bins/{self.lib.summary()['n_rot45']}rot45" if self.lib is not None else ""), flush=True)

    def _fixture_relation(self, m) -> dict:
        """Object -> nearest fixture relation (body-frame direction, surface distance, tilt class) from the fixture box geometry only."""
        sg = self.u.step_geometry() if self.u.has_step else None
        Rc = wxyz_to_R(m["q"]); tilt = int(self.obj.pose_bin(Rc)[2])
        if sg is None:
            return dict(fix_dir_b=None, fix_dist=None, tilt0=tilt)
        c, h = np.asarray(sg["center"], float), np.asarray(sg["half"], float); p = np.asarray(m["p"], float)
        if hasattr(self.obj, "box_gap") and self.cfg.get("settle_ticks", 0):        # Phase 2.8: true hull-to-box gap, direction from the centre of mass
            d, v = self.obj.box_gap(Rc, p, c, h)
            return dict(fix_dir_b=Rc.inv().apply(v).tolist(), fix_dist=round(d, 4), tilt0=tilt)
        q = np.clip(p, c - h, c + h); v = q - p; d = float(np.linalg.norm(v)) - 0.5 * self.obj.size
        return dict(fix_dir_b=(Rc.inv().apply(v / max(np.linalg.norm(v), 1e-9))).tolist(), fix_dist=round(max(d, 0.0), 4), tilt0=tilt)

    def _note_attempt(self, intent, status="completed"):
        e = intent.get("expected") or {}
        if e.get("kind") == "flip" and "down_to" in e:
            self.archive.note_attempt((int(e["down_from"]), int(e["down_to"])), intent["flips"] > 0)
        if self.lib is not None and intent["family"] == "screw" and "R0" in intent:
            from opportunistic_play.play.effect_library import measure_effect
            m = self.u.measure()
            eff = measure_effect(intent["R0"], intent["p0"], wxyz_to_R(m["q"]), m["p"], intent["env"], intent["flips"] > 0, intent["force"], intent["ticks"], status, intent["contact"])
            g_b = intent["R0"].inv().apply([0, 0, -1.0])
            agg_now = aggregate_pairs(m); g0 = intent.get("graph0", {})
            graph = dict(robot0=g0.get("robot"), env0=g0.get("env"), down0=g0.get("down"), robot1=bool(agg_now["active"][PAIR_IDX["robot"]]), env1=bool(agg_now["active"][PAIR_IDX["step"]]),
                         down1=int(self.obj.pose_bin(wxyz_to_R(m["q"]))[0]), env_any=bool(intent["env"]), fix_dir_b=g0.get("fix_dir_b"), fix_dist=g0.get("fix_dist"), tilt0=g0.get("tilt0"))
            if self.cfg.get("settle_ticks", 0):                                   # Phase 2.8: full start / end poses, for primitive-level outcome models and portable records
                nn = int(intent["meta"].get("n_nav", 0)); wp = intent["wps"][min(nn, len(intent["wps"]) - 1)]; sg = self.u.step_geometry() if self.u.has_step else None
                graph.update(q0=R_to_wxyz(intent["R0"]).tolist(), p0=np.asarray(intent["p0"], float).tolist(), q1=np.asarray(m["q"], float).tolist(), p1=np.asarray(m["p"], float).tolist(), pre_p=np.asarray(wp[0], float).tolist(), pre_q=R_to_wxyz(wp[1]).tolist(),
                             fix_c=(np.asarray(sg["center"], float).tolist() if sg is not None else None), fix_h=(np.asarray(sg["half"], float).tolist() if sg is not None else None), tcp1=np.asarray(m["tcp_p"], float).tolist())
            b = self.lib.add(intent["meta"]["theta"], self.effector, g_b, self.gen.shape, eff, graph=graph, tick=int(self.tick))
            ev = int(self.cfg.get("effect_library", {}).get("model_refit_every", 0))
            if ev and len(self.lib) >= 40 and len(self.lib) - self.lib.model_n >= ev:
                self.lib.fit_model(steps=int(self.cfg.get("effect_library", {}).get("model_steps", 500)), seed=self.seed)
            self.stats.setdefault("effects", {}); src = intent["meta"].get("source", "random")
            self.stats["effects"].setdefault(src, [0, 0, 0]); self.stats["effects"][src][0] += 1; self.stats["effects"][src][1] += int(b[1] > 0 or b[2] > 0); self.stats["effects"][src][2] += int(eff["flip"])

    def _frame(self):
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im)
        return np.asarray(im)[..., :3].copy()

    def _refit_wm(self):
        """Fit (or update) the small ensemble on the data so far: it provides the uncertainty / dynamics terms, never a goal."""
        try:
            from opportunistic_play.models.trainer import quick_fit
            self._save_index(0.0, final=False)
            self.wm = quick_fit(self.out, self.g, steps=self.wm_refit_steps, init=self.wm, seed=self.seed)
            self.stats["wm_refits"] += 1
            if self.verbose:
                print(f"  [wm refit #{self.stats['wm_refits']} at tick {self.tick}]", flush=True)
        except Exception as ex:   # the play must go on without the uncertainty term
            print("  [wm refit failed]", repr(ex)[:200], flush=True)

    def _save_index(self, wall, final=True):
        idx = dict(manifest=manifest(self.cfg, effector=self.effector, fixture=self.fixture, teacher_mode=self.teacher_mode, seed=self.seed,
                                     policy=self.policy, budget_ticks=self.budget, control_hz=10, sim_hz=500, pos_step_m=0.03, rot_step_rad=0.15,
                                     cube=dict(edge=self.u.cube_edge, mass=self.u.cube_mass, mu=self.u.cube_mu, table_mu=self.u.table_mu),
                                     object_spec=self.u.object_spec, object=self.obj.summary(), fixtures=self.u.fixture_specs,
                                     effector_geometry=self.g.summary(), step_spec=self.u.step_spec if self.u.has_step else None, score_terms=list(SCORE_TERMS)),
                   episodes=self.episodes, archive_summary=self.archive.summary(), stats=dict(self.stats, ticks=self.tick, wall_s=wall), intent_log=self.intent_log,
                   teacher_demos=(self.teacher.demos if self.teacher else None), final=final)
        if self.lib is not None:
            idx["effect_library"] = self.lib.summary()
        dump_json(idx, self.out / "index.json")
        dump_json(self.archive.to_dict(), self.out / "archive.json")
        if self.lib is not None:
            dump_json(self.lib.to_dict(), self.out / "effect_library.json")
