"""Autonomous GOAL-FREE play loop: propose K candidate action sequences -> score (coverage novelty, contact-conditioned dynamics
novelty, ensemble disagreement, optional decaying teacher prior, safety) -> execute the first E ticks in the simulator ->
observe real contacts and cube motion -> update archive -> periodically refit the ensemble -> repeat. No goal, no reward from a task.
Writes one NPZ per episode plus a dataset index with the manifest."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import RESULTS, config_hash, dump_json, manifest, wxyz_to_R, R_to_wxyz
from opportunistic_play.contacts.archive import WINDOW, ContactArchive
from opportunistic_play.contacts.extract import MODE_IDX, PAIR_IDX, aggregate_pairs, contact_tokens, label_modes, patch_index
from opportunistic_play.contacts.teacher_prior import TeacherPrior, teacher_weight
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import DT, SafetyMonitor, robot_force
from opportunistic_play.play.candidate_generator import CandidateGenerator
from opportunistic_play.play.curriculum import FAMILY_PROBS, RANDOM_WALK_PROBS, WEIGHTS, phase_for

FLAT_QUATS = {  # the 24 "flat" orientations are not all used: a declared subset of face-up classes for play starts
    "white_up": [1, 0, 0, 0], "red_up": R_to_wxyz(R.from_euler("y", -90, degrees=True)).tolist(),
    "blue_up": R_to_wxyz(R.from_euler("x", 90, degrees=True)).tolist(), "yellow_up": R_to_wxyz(R.from_euler("x", 180, degrees=True)).tolist(),
    "orange_up": R_to_wxyz(R.from_euler("y", 90, degrees=True)).tolist(), "green_up": R_to_wxyz(R.from_euler("x", -90, degrees=True)).tolist(),
}


def random_flat_start(rng, xy_center=(-0.10, 0.0), xy_range=0.05):
    name = str(rng.choice(list(FLAT_QUATS)))
    q0 = wxyz_to_R(FLAT_QUATS[name]); yaw = float(rng.uniform(-np.pi, np.pi))
    q = R_to_wxyz(R.from_euler("z", yaw) * q0)
    p = np.array([xy_center[0] + rng.uniform(-xy_range, xy_range), xy_center[1] + rng.uniform(-xy_range, xy_range), 0.03])
    return p, q, dict(face_up=name, yaw=yaw)


class EpisodeLog:
    KEYS = ("cube_p", "cube_q", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "gap", "qpos", "tokens", "modes", "conf", "agg_J")

    def __init__(self):
        self.d = {k: [] for k in self.KEYS}; self.actions = []; self.family = []; self.phase = []; self.scores = []
        self.contacts = []    # raw per-contact records (step, pair, x, n, J, v_other)

    def add_state(self, m, agg, modes, conf, step_idx):
        self.d["cube_p"].append(m["p"]); self.d["cube_q"].append(m["q"]); self.d["cube_v"].append(m["v"]); self.d["cube_w"].append(m["w"])
        self.d["tcp_p"].append(m["tcp_p"]); self.d["tcp_q"].append(m["tcp_q"]); self.d["tcp_v"].append(m["tcp_v"]); self.d["tcp_w"].append(m["tcp_w"])
        self.d["gap"].append(m["gap"]); self.d["qpos"].append(m["qpos"]); self.d["tokens"].append(contact_tokens(agg, modes))
        self.d["modes"].append(modes); self.d["conf"].append(conf); self.d["agg_J"].append(agg["J"])
        for c in m["contacts"]:
            self.contacts.append([step_idx, PAIR_IDX[c["pair"]], *c["x"], *c["n"], c["J"], *c["v_other"]])

    def add_action(self, a, family, phase, score):
        self.actions.append(np.asarray(a, np.float32)); self.family.append(family); self.phase.append(phase); self.scores.append(score)

    def arrays(self):
        out = {k: np.asarray(v) for k, v in self.d.items()}
        out["action"] = np.asarray(self.actions, np.float32).reshape(-1, 7)
        out["contacts"] = np.asarray(self.contacts, np.float32).reshape(-1, 12)
        out["family"] = np.asarray(self.family); out["phase"] = np.asarray(self.phase)
        out["scores"] = np.asarray(self.scores, np.float32).reshape(len(self.actions), -1) if self.scores else np.zeros((0, 6), np.float32)
        return out


class PlayCollector:
    def __init__(self, cfg: dict, effector: str, fixture: str, teacher: str, seed: int, out_dir: Path, budget: int,
                 policy: str = "contact_play", init_archive: ContactArchive | None = None, init_wm=None, render_every: int = 0, video_episodes: int = 4,
                 wm_refit_every: int = 2500, wm_refit_steps: int = 300, verbose: bool = True):
        self.cfg, self.effector, self.fixture, self.teacher_mode, self.seed = cfg, effector, fixture, teacher, int(seed)
        self.out = Path(out_dir); self.out.mkdir(parents=True, exist_ok=True)
        self.budget = int(budget); self.policy = policy
        self.rng = np.random.default_rng(seed)
        step = fixture == "step"
        self.env = make_env(effector, step=step, render=render_every > 0, step_spec=cfg.get("step_spec"))
        self.u = self.env.unwrapped
        self.g = EffectorGeometry(effector)
        self.edge = self.u.cube_edge
        self.archive = init_archive if init_archive is not None else ContactArchive(self.edge)
        self.gen = CandidateGenerator(self.g, self.edge, horizon=int(cfg.get("play_horizon", 6)), step=None, rng=self.rng)
        self.K = int(cfg.get("play_candidates", 48)); self.E = int(cfg.get("play_execute", 2))
        self.episode_len = int(cfg.get("play_episode_ticks", 200))
        self.wm = init_wm; self.wm_refit_every, self.wm_refit_steps = wm_refit_every, wm_refit_steps
        self.render_every = render_every; self.video_episodes = max(1, int(video_episodes))   # render only every k-th episode (memory)
        self.safety = SafetyMonitor()
        self.teacher = None
        if teacher == "contact_prior":
            from opportunistic_play.contacts.teacher_prior import import_dexcanvas
            self.teacher = TeacherPrior(import_dexcanvas(cube_edge=self.edge))
            self.teacher_patch = self.teacher.patch_density(self.edge)
            self.w_T0 = float(cfg.get("teacher_w0", 0.3))
        self.norm = dict(u=[], d=[])          # running normalizers (robust quantiles) for the uncertainty / dynamics terms
        self.verbose = verbose
        self.episodes = []; self.frames = []; self.tick = 0; self.stats = dict(free_space_ticks=0, contact_ticks=0, resets=[], wm_refits=0)

    # ------------------------------------------------------------------ scoring
    def _score(self, cands, m, agg, phase, tick):
        w = WEIGHTS[phase]
        n = len(cands); s_c = np.zeros(n); s_d = np.zeros(n); s_u = np.zeros(n); s_T = np.zeros(n); s_s = np.zeros(n)
        in_contact = bool(agg["active"][PAIR_IDX["robot"]])
        cur_patch = patch_index(agg["x_c"][PAIR_IDX["robot"]], self.edge) if in_contact else (self.recent[2] if (self.recent is not None and tick - self.recent[0] <= 6) else None)
        for i, c in enumerate(cands):
            if c["target_patch"] is not None and not c["meta"].get("navigation", False):
                s_c[i] = self.archive.novelty_patch(c["target_patch"])
            elif c["family"] in ("tangential", "radial", "twist") and cur_patch is not None:
                s_c[i] = 0.5 * self.archive.novelty_patch(cur_patch)
            if self.teacher is not None and c["target_patch"] is not None:
                s_T[i] = self.teacher_patch[c["target_patch"]]
        if self.wm is not None and (w["w_d"] > 0 or w["w_u"] > 0):
            from opportunistic_play.models.features import state_from_measure
            st = state_from_measure(m, agg, self.last_modes, self.g, self.u.step_geometry())
            acts = np.stack([c["actions"] for c in cands])
            ro = self.wm.rollout(st, acts)
            Rc = wxyz_to_R(m["q"])
            for i in range(n):
                dr = (Rc.inv() * R.from_matrix(ro["cube_R"][i, -1])).as_rotvec()
                s_d[i] = self.archive.novelty_rot(dr) if ro["contact_prob"][i].max() > 0.5 else 0.0
                s_u[i] = float(np.clip(ro["disagreement"][i].mean(), 0, 0.5))
                zmax = ro["cube_p"][i, :, 2].max(); disp = np.linalg.norm(ro["cube_p"][i, -1, :2] - m["p"][:2])
                s_s[i] = float(zmax > 0.12) + float(disp > 0.15)
            self.norm["u"].append(float(np.median(s_u)))
            q = np.quantile(self.norm["u"][-200:], 0.9) if len(self.norm["u"]) > 5 else 0.1
            s_u = np.clip(s_u / max(q, 1e-3), 0, 2.0)
        w_T = teacher_weight(tick, self.budget, self.w_T0) if self.teacher is not None else 0.0
        total = w["w_c"] * s_c + w["w_d"] * s_d + w["w_u"] * s_u + w_T * s_T - w["w_s"] * s_s
        return total, np.stack([s_c, s_d, s_u, s_T, s_s, np.full(n, w_T)], 1)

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

    def _episode(self, ep_idx):
        p0, q0, start_meta = random_flat_start(self.rng)
        step_dy = float(self.rng.uniform(-1, 1) * self.u.step_spec.get("jitter_y", 0.01)) if self.u.has_step else 0.0
        self.u.set_start(p0, q0, step_dy); self.env.reset(seed=int(self.rng.integers(1 << 31)))
        self.gen.step = self.u.step_geometry()
        self.safety.reset(); log = EpisodeLog(); self.recent = None; self.gen.recent_normal = None
        m = self.u.measure(); agg = aggregate_pairs(m); modes, conf = label_modes(None, agg, m["w"], DT)
        self.last_modes = modes; prev_agg = agg
        log.add_state(m, agg, modes, conf, 0)
        hist = [(wxyz_to_R(m["q"]), m["p"].copy())]
        reason = None; t = 0; frames = []; intent = None
        while t < self.episode_len and self.tick < self.budget:
            phase = phase_for(self.tick, self.budget, self.archive.summary() if self.tick % 50 == 0 else None) if self.policy == "contact_play" else "random_walk"
            probs = FAMILY_PROBS[phase] if self.policy == "contact_play" else RANDOM_WALK_PROBS
            cands = self.gen.propose(m, agg, self.archive, self.K, probs)
            if not cands:
                cands = [self.gen.random(m)]; cands = [c for c in cands if c is not None] or [dict(actions=np.zeros((self.gen.H, 7), np.float32), family="idle", target_patch=None, meta={})]
            # persistent intention: once an approach / sweep is chosen, steer to it until robot contact, arrival or timeout
            if intent is not None and self.policy == "contact_play":
                cc = self.gen.continue_intent(m, intent); intent["ticks"] += self.E
                if cc is None or intent["ticks"] > 60:
                    intent = None
                else:
                    cands = [cc]
            if self.policy == "contact_play":
                total, terms = self._score(cands, m, agg, phase, self.tick)
                k = self._select(cands, total) if intent is None else 0
            else:
                k = int(self.rng.integers(len(cands))); terms = np.zeros((len(cands), 6), np.float32)
            c = cands[k]; made_contact = False; moved = 0.0
            if intent is None and c["family"] in ("approach", "sweep"):
                intent = dict(family=c["family"], ticks=0, patch=c.get("target_patch"), **{k_: v_ for k_, v_ in c["meta"].items() if k_ in ("face_idx", "psi", "ang", "z")})
            for e in range(min(self.E, len(c["actions"]))):
                a = c["actions"][e]
                if self.g.fixed_aperture is not None:
                    a = a.copy(); a[6] = 0.0
                self.env.step(torch.as_tensor(a)[None])
                m = self.u.measure(); agg = aggregate_pairs(m)
                modes, conf = label_modes(prev_agg, agg, m["w"], DT)
                log.add_action(a, c["family"], phase, terms[k]); log.add_state(m, agg, modes, conf, t + 1)
                bonus, events = self.archive.update_contacts(agg, modes, self.last_modes)
                in_c = bool(agg["active"][PAIR_IDX["robot"]])
                if in_c:
                    self.recent = (self.tick, agg["n_w"][PAIR_IDX["robot"]].copy(), patch_index(agg["x_c"][PAIR_IDX["robot"]], self.edge))
                self.gen.recent_normal = self.recent[1] if (self.recent is not None and self.tick - self.recent[0] <= 6) else None
                self.stats["contact_ticks" if in_c else "free_space_ticks"] += 1
                made_contact |= in_c
                if in_c:
                    intent = None
                hist.append((wxyz_to_R(m["q"]), m["p"].copy()))
                if len(hist) > WINDOW:
                    R0, pp0 = hist[-WINDOW - 1]; R1, pp1 = hist[-1]
                    moved += self.archive.update_dynamics(R0, pp0, R1, pp1, in_c)
                self.last_modes = modes; prev_agg = agg; t += 1; self.tick += 1
                if self.render_every and ep_idx % self.video_episodes == 0 and self.tick % self.render_every == 0:
                    frames.append(self._frame())
                reason = self.safety.check(m)
                if reason:
                    break
            if made_contact and c["family"] not in ("snippet", "idle"):
                self.archive.add_snippet(c["actions"], c["family"], float(moved), self.rng)
            if self.tick % 100 == 0:
                self.archive.log_occupancy(self.tick)
            if self.wm_refit_every and self.tick % self.wm_refit_every == 0 and self.policy == "contact_play":
                self._refit_wm()
            if reason:
                break
        self.stats["resets"].append(reason or "episode_end")
        arrs = log.arrays()
        path = self.out / f"ep_{ep_idx:04d}.npz"; np.savez_compressed(path, **arrs)
        meta = dict(episode_id=f"{self.out.name}/ep_{ep_idx:04d}", seed=self.seed, substage=int(self.cfg.get("substage", 1)), effector_id=self.effector,
                    fixture=self.fixture, teacher_mode=self.teacher_mode, controller_frequency_hz=10, initial_state_id=f"{start_meta['face_up']}@{start_meta['yaw']:.3f}",
                    start_p=p0.tolist(), start_q=np.asarray(q0).tolist(), step_dy=step_dy, reset_reason=reason, n_ticks=int(len(arrs["action"])), file=path.name,
                    tick_end=self.tick, step_geometry=({k: v.tolist() for k, v in self.u.step_geometry().items()} if self.u.has_step else None))
        self.episodes.append(meta)
        if frames:                                   # write now and free the frames (holding them for the whole run exhausted 3 GB)
            import imageio
            vd = self.out / "video"; vd.mkdir(exist_ok=True)
            imageio.mimwrite(vd / f"play_ep{ep_idx:04d}.mp4", frames, fps=max(1, int(round(10 / self.render_every))), codec="libx264", quality=7)
            frames.clear()
        if self.verbose:
            s = self.archive.summary()
            print(f"[play {self.effector}/{self.fixture}/{self.teacher_mode}] ep {ep_idx} ticks {self.tick}/{self.budget} reset={reason} "
                  f"cov={s['n_cov_bins']} trans={s['n_trans_bins']} dyn={s['n_dyn_rot_bins']} patches={s['patches_touched_robot']} "
                  f"contact_frac={self.stats['contact_ticks']/max(1,self.tick):.2f}", flush=True)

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
                                     policy=self.policy, budget_ticks=self.budget, control_hz=10, sim_hz=500, pos_step_m=0.02, rot_step_rad=0.08,
                                     cube=dict(edge=self.u.cube_edge, mass=self.u.cube_mass, mu=self.u.cube_mu, table_mu=self.u.table_mu),
                                     effector_geometry=self.g.summary(), step_spec=self.u.step_spec if self.u.has_step else None),
                   episodes=self.episodes, archive_summary=self.archive.summary(), stats=dict(self.stats, ticks=self.tick, wall_s=wall),
                   teacher_demos=(self.teacher.demos if self.teacher else None), final=final)
        dump_json(idx, self.out / "index.json")
        dump_json(self.archive.to_dict(), self.out / "archive.json")
