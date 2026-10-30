"""Object-centric contact archive: hashed (patch, pair, mode) coverage bins, mode-transition bins, contact-conditioned cube
dynamics bins, action snippets that produced contact, and bounded novelty bonuses. Counts EVENTS (bin changes), not frames.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.contacts.extract import MODES, MODE_IDX, PAIRS, N_YAW_BINS

ROT_EDGES = np.radians([3.0, 10.0, 30.0, 60.0])        # magnitude bins of the cube rotation over a window
TRANS_EDGES = np.array([0.01, 0.03, 0.08])
WINDOW = 5                                               # ticks (0.5 s) for dynamics bins
APPROACH_DIRS = np.array([[0, 0, -1], [0, 0, 1], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0.7, 0, -0.7], [-0.7, 0, -0.7], [0, 0.7, -0.7], [0, -0.7, -0.7]], float)


def approach_bin(d_w) -> int:
    """Bin of the effector approach axis (world): one of 10 canonical directions."""
    d = np.asarray(d_w, float); return int(np.argmax(APPROACH_DIRS @ d))
HIGH_CONF_MODES = ("impact", "sticking", "sliding", "pivoting", "rolling", "release")


def _axis_bin(vec: np.ndarray) -> int:
    ax = int(np.argmax(np.abs(vec))); return 2 * ax + (0 if vec[ax] > 0 else 1)


class ContactArchive:
    def __init__(self, obj, max_snippets: int = 400):
        from opportunistic_play.objects import BoxObject, ObjectModel
        self.obj = obj if isinstance(obj, ObjectModel) else BoxObject([float(obj)] * 3)      # a number = cube edge (older call sites)
        self.edge = self.obj.size
        self.cov = Counter()           # (patch, pair, mode)
        self.trans = Counter()         # (pair, prev_mode, mode)
        self.dyn_rot = Counter()       # (axis6, mag_bin) for windows with robot contact
        self.dyn_trans = Counter()     # (axis6, mag_bin)
        self.patch_pair = Counter()    # (patch, pair) regardless of mode
        self.snippets = []             # dicts(actions, family, score)
        self.max_snippets = max_snippets
        self.history = []              # (tick, n_cov, n_trans, n_dyn, n_pose_bins, n_flips)
        self.last_key = {}
        # object POSE coverage: discrete orientation bins (down face x 15-deg yaw x tilt) and resting-state transitions
        self.pose_bins = Counter()     # (down, yaw_bin, tilt)
        self.rest_states = Counter()   # (down, front) resting states (24)
        self.flips = Counter()         # (down_prev, down_now) events
        self.n_flip_events = 0
        self.last_pose = None; self.last_down = None
        self.configs = Counter()       # joint (object pose, patch, approach direction, env contact) configurations
        # cross-effector bookkeeping (Phase 2): which effector produced which object-centric bin; the current effector id
        self.effector = None; self.cov_by_eff = {}; self.flips_by_eff = {}; self.pose_by_eff = {}
        # Phase 2.1: per-effector attempt bookkeeping (feasibility-aware transfer): (down_from, down_to) -> [attempts, successes]
        self.attempts_by_eff = {}; self.transfer_mode = "v1"      # "v1" (Phase 2) | "v2" (feasibility- and fixture-aware)

    # ------------------------------------------------------------------ updates
    def update_contacts(self, agg: dict, modes: np.ndarray, prev_modes: np.ndarray | None) -> tuple[float, list]:
        """Register the contact state of one tick; returns (coverage bonus, list of new event keys)."""
        bonus = 0.0; events = []
        for pi, pair in enumerate(PAIRS):
            mode = MODES[int(modes[pi])]
            if mode == "none":
                continue
            if mode == "release":
                patch = self.last_key.get(pair, (None,))[0]
            else:
                patch = self.obj.patch_index(agg["x_c"][pi]) if np.isfinite(agg["x_c"][pi]).all() else None
            if patch is None:
                continue
            key = (patch, pair, mode)
            if self.last_key.get(pair) != key:             # a new event, not a sustained frame
                n = self.cov[key]; self.cov[key] += 1; self.patch_pair[(patch, pair)] += 1
                bonus += 1.0 / np.sqrt(1.0 + n); events.append(key)
                self.last_key[pair] = key
                if self.effector is not None:
                    self.cov_by_eff.setdefault(self.effector, Counter())[key] += 1
            if prev_modes is not None and int(prev_modes[pi]) != int(modes[pi]):
                self.trans[(pair, MODES[int(prev_modes[pi])], mode)] += 1
        return float(min(bonus, 2.0)), events

    def update_dynamics(self, R0: R, p0: np.ndarray, R1: R, p1: np.ndarray, robot_contact: bool) -> float:
        """Register the cube response over one window (cube frame of the window start). Rewarded only under robot contact."""
        if not robot_contact:
            return 0.0
        dr = (R0.inv() * R1).as_rotvec(); dp = R0.inv().apply(p1 - p0)
        bonus = 0.0
        mag = np.linalg.norm(dr)
        if mag > ROT_EDGES[0]:
            key = (_axis_bin(dr), int(np.searchsorted(ROT_EDGES, mag)))
            n = self.dyn_rot[key]; self.dyn_rot[key] += 1; bonus += 1.0 / np.sqrt(1.0 + n)
        tm = np.linalg.norm(dp)
        if tm > TRANS_EDGES[0]:
            key = (_axis_bin(dp), int(np.searchsorted(TRANS_EDGES, tm)))
            n = self.dyn_trans[key]; self.dyn_trans[key] += 1; bonus += 0.5 / np.sqrt(1.0 + n)
        return float(min(bonus, 1.5))

    def update_pose(self, Rc) -> tuple[float, dict]:
        """Register the cube orientation of one tick. Bonus for a new (down, yaw, tilt) bin, a new resting state and a new down-face
        transition (flip). Returns (bonus, info)."""
        b = self.obj.pose_bin(Rc); bonus = 0.0; info = dict(flip=False, new_bin=False)
        if b != self.last_pose:
            n = self.pose_bins[b]; self.pose_bins[b] += 1
            if n == 0:
                info["new_bin"] = True
            bonus += (1.5 if b[2] else 1.0) / np.sqrt(1.0 + n)                      # tilted / on-edge bins are rarer and worth more
            if b[2] == 0:
                rs = (b[0], self.obj.front_face(Rc)); m = self.rest_states[rs]; self.rest_states[rs] += 1; bonus += 1.0 / np.sqrt(1.0 + m)
            if self.last_down is not None and b[0] != self.last_down and b[2] == 0:
                k = self.flips[(self.last_down, b[0])]; self.flips[(self.last_down, b[0])] += 1; self.n_flip_events += 1
                bonus += 3.0 / np.sqrt(1.0 + k); info["flip"] = True
                if self.effector is not None:
                    self.flips_by_eff.setdefault(self.effector, Counter())[(self.last_down, b[0])] += 1
            if self.effector is not None:
                self.pose_by_eff.setdefault(self.effector, Counter())[b] += 1
            if b[2] == 0:
                self.last_down = b[0]
            self.last_pose = b
        return float(min(bonus, 5.0)), info

    def novelty_pose(self, Rc) -> float:
        b = self.obj.pose_bin(Rc); return float((1.5 if b[2] else 1.0) / np.sqrt(1.0 + self.pose_bins[b]))

    # ---- joint configuration coverage: object pose bin x contacted object patch x effector approach-direction bin x env-contact flag
    def update_config(self, Rc, robot_patch, approach_dir_w, env_contact: bool) -> float:
        if robot_patch is None:
            return 0.0
        key = (self.obj.pose_bin(Rc)[:2], int(robot_patch), approach_bin(approach_dir_w), bool(env_contact))
        if key == getattr(self, "_last_cfg", None):
            return 0.0
        self._last_cfg = key; n = self.configs[key]; self.configs[key] += 1
        return float(1.0 / np.sqrt(1.0 + n))

    def novelty_config(self, Rc, robot_patch, approach_dir_w, env_contact: bool) -> float:
        if robot_patch is None:
            return 0.0
        key = (self.obj.pose_bin(Rc)[:2], int(robot_patch), approach_bin(approach_dir_w), bool(env_contact))
        return float(1.0 / np.sqrt(1.0 + self.configs[key]))

    # ---- transferable coverage (Phase 2): object-centric outcomes other effectors produced that THIS effector has not yet reproduced
    def novelty_transfer_flip(self, down_from: int, down_to: int) -> float:
        if self.effector is None or down_from == down_to:
            return 0.0
        key = (down_from, down_to); known = self.flips.get(key, 0) - self.flips_by_eff.get(self.effector, Counter()).get(key, 0)
        mine = self.flips_by_eff.get(self.effector, Counter()).get(key, 0)
        base = float(1.0 / np.sqrt(1.0 + mine)) if known > 0 else 0.0
        if self.transfer_mode == "v2" and base > 0:
            att, succ = self.attempts_by_eff.get(self.effector, {}).get(key, [0, 0])
            base *= 1.0 / (1.0 + max(0, att - succ) / 3.0)        # outcomes this tool keeps failing to reproduce lose their bonus
        return base

    def note_attempt(self, key: tuple, success: bool):
        """An intention whose expected outcome was the flip `key` ended (completed / timed out / stalled) with or without the flip."""
        if self.effector is None:
            return
        d = self.attempts_by_eff.setdefault(self.effector, {}); a = d.setdefault(key, [0, 0]); a[0] += 1; a[1] += int(success)

    def novelty_transfer_env(self, pair: str = "step") -> float:
        """v2 only: other effectors made the object touch the fixture while this one has not (fixture-aware transfer)."""
        if self.transfer_mode != "v2" or self.effector is None:
            return 0.0
        mine = sum(v for (p, pr, m), v in self.cov_by_eff.get(self.effector, Counter()).items() if pr == pair)
        others = sum(sum(v for (p, pr, m), v in c.items() if pr == pair) for e, c in self.cov_by_eff.items() if e != self.effector)
        return float(1.0 / np.sqrt(1.0 + mine)) if others > 0 else 0.0

    def novelty_transfer_pose(self, Rc) -> float:
        if self.effector is None:
            return 0.0
        b = self.obj.pose_bin(Rc); known = self.pose_bins.get(b, 0) - self.pose_by_eff.get(self.effector, Counter()).get(b, 0)
        mine = self.pose_by_eff.get(self.effector, Counter()).get(b, 0)
        return float(1.0 / np.sqrt(1.0 + mine)) if known > 0 else 0.0

    def novelty_env(self, pair: str = "step") -> float:
        """Novelty of making the cube touch an environment fixture (counts the cube-fixture contact events so far)."""
        n = sum(v for (p, pr), v in self.patch_pair.items() if pr == pair)
        return float(2.0 / np.sqrt(1.0 + n))

    def novelty_flip(self, down_from: int, down_to: int) -> float:
        return float(2.0 / np.sqrt(1.0 + self.flips[(down_from, down_to)])) if down_from != down_to else 0.0

    def reset_pose_tracking(self):
        self.last_pose = None; self.last_down = None

    def add_snippet(self, actions: np.ndarray, family: str, score: float, rng: np.random.Generator):
        self.snippets.append(dict(actions=np.asarray(actions, np.float32), family=family, score=float(score)))
        if len(self.snippets) > self.max_snippets:
            self.snippets.pop(int(rng.integers(len(self.snippets))))

    def log_occupancy(self, tick: int):
        self.history.append((int(tick), len(self.cov), len(self.trans), len(self.dyn_rot) + len(self.dyn_trans), len(self.pose_bins), self.n_flip_events))

    # ------------------------------------------------------------------ queries
    def novelty_patch(self, patch: int, pair: str = "robot") -> float:
        return float(1.0 / np.sqrt(1.0 + self.patch_pair[(patch, pair)]))

    def novelty_rot(self, dr_cube: np.ndarray) -> float:
        mag = float(np.linalg.norm(dr_cube))
        if mag < ROT_EDGES[0]:
            return 0.0
        return float(1.0 / np.sqrt(1.0 + self.dyn_rot[(_axis_bin(dr_cube), int(np.searchsorted(ROT_EDGES, mag)))]))

    def rare_patch_weights(self, n_patches: int | None = None, pair: str = "robot") -> np.ndarray:
        n_patches = n_patches or self.obj.n_patches
        w = np.array([1.0 / np.sqrt(1.0 + self.patch_pair[(i, pair)]) for i in range(n_patches)])
        return w / w.sum()

    def summary(self) -> dict:
        hc = sum(1 for (p, pr, m) in self.cov if m in HIGH_CONF_MODES)
        return dict(n_cov_bins=len(self.cov), n_cov_bins_high_conf=hc, n_trans_bins=len(self.trans), n_dyn_rot_bins=len(self.dyn_rot),
                    n_dyn_trans_bins=len(self.dyn_trans), n_snippets=len(self.snippets),
                    patches_touched_robot=len({p for (p, pr) in self.patch_pair if pr == "robot"}),
                    n_pose_bins=len(self.pose_bins), so3_coverage_flat=len([b for b in self.pose_bins if b[2] == 0]) / (self.obj.n_faces * N_YAW_BINS),
                    n_tilted_bins=len([b for b in self.pose_bins if b[2] > 0]), n_rest_states=len(self.rest_states), faces_down_visited=len({b[0] for b in self.pose_bins}),
                    n_flip_events=self.n_flip_events, n_flip_transitions=len(self.flips), n_configs=len(self.configs),
                    effectors_in_archive=sorted(self.cov_by_eff), effector=self.effector,
                    mode_counts={m: sum(c for (p, pr, mm), c in self.cov.items() if mm == m) for m in MODES},
                    pair_counts={pr: sum(c for (p, pq), c in self.patch_pair.items() if pq == pr) for pr in PAIRS})

    def to_dict(self) -> dict:
        return dict(edge=self.edge, cov={"|".join(map(str, k)): v for k, v in self.cov.items()},
                    trans={"|".join(map(str, k)): v for k, v in self.trans.items()},
                    dyn_rot={"|".join(map(str, k)): v for k, v in self.dyn_rot.items()},
                    dyn_trans={"|".join(map(str, k)): v for k, v in self.dyn_trans.items()},
                    patch_pair={"|".join(map(str, k)): v for k, v in self.patch_pair.items()},
                    snippets=[dict(actions=s["actions"].tolist(), family=s["family"], score=s["score"]) for s in self.snippets],
                    history=self.history, pose_bins={"|".join(map(str, k)): v for k, v in self.pose_bins.items()},
                    rest_states={"|".join(map(str, k)): v for k, v in self.rest_states.items()}, flips={"|".join(map(str, k)): v for k, v in self.flips.items()},
                    n_flip_events=self.n_flip_events, n_configs=len(self.configs), object=self.obj.summary(),
                    cov_by_eff={e: {"|".join(map(str, k)): v for k, v in c.items()} for e, c in self.cov_by_eff.items()},
                    flips_by_eff={e: {"|".join(map(str, k)): v for k, v in c.items()} for e, c in self.flips_by_eff.items()},
                    pose_by_eff={e: {"|".join(map(str, k)): v for k, v in c.items()} for e, c in self.pose_by_eff.items()},
                    attempts_by_eff={e: {"|".join(map(str, k)): v for k, v in c.items()} for e, c in self.attempts_by_eff.items()}, transfer_mode=self.transfer_mode)

    @classmethod
    def from_dict(cls, d: dict, semantic_only: bool = False, obj=None) -> "ContactArchive":
        """semantic_only: transfer the object-surface / dynamics coverage but NOT the source effector's action snippets."""
        a = cls(obj if obj is not None else d["edge"])
        for k, v in d["cov"].items():
            p, pr, m = k.split("|"); a.cov[(int(p), pr, m)] = v
        for k, v in d["trans"].items():
            pr, m0, m1 = k.split("|"); a.trans[(pr, m0, m1)] = v
        for k, v in d["dyn_rot"].items():
            x, y = k.split("|"); a.dyn_rot[(int(x), int(y))] = v
        for k, v in d["dyn_trans"].items():
            x, y = k.split("|"); a.dyn_trans[(int(x), int(y))] = v
        for k, v in d["patch_pair"].items():
            p, pr = k.split("|"); a.patch_pair[(int(p), pr)] = v
        for k, v in d.get("pose_bins", {}).items():
            a.pose_bins[tuple(int(x) for x in k.split("|"))] = v
        for k, v in d.get("rest_states", {}).items():
            a.rest_states[tuple(int(x) for x in k.split("|"))] = v
        for k, v in d.get("flips", {}).items():
            a.flips[tuple(int(x) for x in k.split("|"))] = v
        a.n_flip_events = d.get("n_flip_events", 0)
        for e, c in d.get("cov_by_eff", {}).items():
            a.cov_by_eff[e] = Counter({(int(k.split("|")[0]), k.split("|")[1], k.split("|")[2]): v for k, v in c.items()})
        for e, c in d.get("flips_by_eff", {}).items():
            a.flips_by_eff[e] = Counter({tuple(int(x) for x in k.split("|")): v for k, v in c.items()})
        for e, c in d.get("pose_by_eff", {}).items():
            a.pose_by_eff[e] = Counter({tuple(int(x) for x in k.split("|")): v for k, v in c.items()})
        for e, c in d.get("attempts_by_eff", {}).items():
            a.attempts_by_eff[e] = {tuple(int(x) for x in k.split("|")): list(v) for k, v in c.items()}
        a.transfer_mode = d.get("transfer_mode", "v1")
        if not semantic_only:
            a.snippets = [dict(actions=np.asarray(s["actions"], np.float32), family=s["family"], score=s["score"]) for s in d["snippets"]]
        return a
