"""Effect-indexed experience for generic contact primitives (Phase 2.2).

Every executed primitive is one record: its object-centric parameters theta (contact point, approach, motion, all in the object body
frame at the start), the effector that ran it, gravity in the body frame, and the MEASURED effect on the object: world rotation axis
expressed in the start body frame, angle, body-frame translation, fixture contact, resting-face change, peak robot force, status.
Effects are binned (axis6 x angle x translation x fixture contact) for quality-diversity exploration; a kNN predictor over
(theta, gravity, effector shape) gives expected effects for unseen parameters and for new effectors (pooled experience);
goal-directed retrieval returns the records whose measured effect would move the object closest to a goal orientation.
Nothing here names a primitive family or a task."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

ANG_EDGES = np.radians([5.0, 20.0, 45.0, 100.0])
TRANS_EDGES = np.array([0.01, 0.04])
THETA_KEYS = ("s", "a", "v", "L", "delta", "ms", "w", "phi", "v2", "L2", "psi", "leg2", "s2", "arc")
UNSAFE_FORCE = 60.0


def theta_features(theta: dict, g_b, shape, size: float) -> np.ndarray:
    """Normalised feature vector of a primitive (object-centric) + gravity in the body frame + effector shape (protrusion, lateral radius)."""
    v2 = np.asarray(theta["v2"] if theta.get("v2") is not None else [0, 0, 0], float); L2 = float(theta.get("L2") or 0.0)
    leg = theta.get("leg2", "continue" if theta.get("v2") is not None else "none"); oh = [float(leg == k) for k in ("continue", "maintain", "recontact")]
    return np.concatenate([np.asarray(theta["s"], float) / max(size, 1e-6), np.asarray(theta["a"], float), np.asarray(theta["v"], float),
                           [theta["L"] / 0.1, theta["delta"] / 0.03, theta["ms"]], np.asarray(theta["w"], float) * theta["phi"] / 0.6,
                           v2 * (L2 > 0), [L2 / 0.1], oh, np.asarray(g_b, float), np.asarray(shape, float) / np.array([0.1, 0.05])]).astype(np.float32)


def effect_bin(eff: dict) -> tuple:
    ang = float(eff["ang"]); ab = int(np.searchsorted(ANG_EDGES, ang))
    ax = -1
    if ab > 0:
        a = np.asarray(eff["axis_b"], float); i = int(np.argmax(np.abs(a))); ax = i * 2 + (0 if a[i] >= 0 else 1)
    tb = int(np.searchsorted(TRANS_EDGES, float(np.linalg.norm(eff["dp_b"]))))
    return (ax, ab, tb, int(bool(eff["env"])))


class EffectLibrary:
    def __init__(self, obj, k_nn: int = 8):
        self.obj = obj; self.size = float(obj.size); self.k = int(k_nn)
        self.records = []; self.bins = Counter(); self.bins_by_eff = {}; self._F = None; self.shapes = {}
        self.model = None; self.model_n = 0                 # learned skill-effect model (fit_model); None -> kNN prediction

    def fit_model(self, steps: int = 800, seed: int = 0, min_records: int = 40, verbose=False):
        """Fit the skill-effect ensemble on all records (pooled over effectors). Cheap (seconds); call periodically during play."""
        if len(self.records) < min_records:
            return None
        from opportunistic_play.models.effect_model import EffectModel
        X = self._feats(); Y, F = EffectModel.targets(self.records)
        self.model = EffectModel(X.shape[1], seed=seed).fit(X, Y, F, steps=steps, seed=seed, verbose=verbose); self.model_n = len(self.records)
        return self.model

    def predict_many(self, thetas, g_b, shape, effector=None) -> list:
        """Batch prediction for goal-directed parameter optimisation (learned model only; kNN fallback per item)."""
        if self.model is None:
            return [self.predict(t, g_b, shape, effector) for t in thetas]
        X = np.stack([theta_features(t, g_b, shape, self.size) for t in thetas]); o = self.model.predict(X)
        return [dict(rotvec_b=o["rotvec_b"][i], dp_b=o["dp_b"][i], p_env=float(o["p_env"][i]), p_flip=float(o["p_flip"][i]), p_move=float(o["p_move"][i]),
                     p_unsafe=float(o["p_unsafe"][i]), p_complete=float(o["p_complete"][i]), novelty=float(min(o["disagreement"][i] / 0.3, 2.0)), force=float(UNSAFE_FORCE * o["p_unsafe"][i] + 20.0), dist=0.0, learned=True)
                for i in range(len(thetas))]

    # ------------------------------------------------------------------ records
    def add(self, theta: dict, effector: str, g_b, shape, effect: dict, graph: dict | None = None, tick: int | None = None):
        """graph: contact-graph transition of the primitive: edges (robot-object, object-fixture, object-support face) before / after."""
        rec = dict(theta={k: (np.asarray(theta[k]).tolist() if isinstance(theta.get(k), (list, tuple, np.ndarray)) else theta.get(k)) for k in THETA_KEYS if k in theta},
                   face=theta.get("face"), eff=effector, g_b=np.asarray(g_b, float).tolist(), shape=list(map(float, shape)),
                   effect=dict(axis_b=np.asarray(effect["axis_b"], float).tolist(), ang=float(effect["ang"]), dp_b=np.asarray(effect["dp_b"], float).tolist(),
                               env=bool(effect["env"]), flip=bool(effect["flip"]), force=float(effect.get("force", 0.0)), ticks=int(effect.get("ticks", 0)),
                               status=str(effect.get("status", "")), contact=int(effect.get("contact", 0))))
        rec["graph"] = graph or {}; rec["tick"] = tick
        b = effect_bin(rec["effect"]); rec["bin"] = b
        self.records.append(rec); self.bins[b] += 1; self.bins_by_eff.setdefault(effector, Counter())[b] += 1; self.shapes[effector] = list(map(float, shape))
        self._F = None
        return b

    def _feats(self):
        if self._F is None or len(self._F) != len(self.records):
            self._F = np.stack([theta_features(r["theta"], r["g_b"], r["shape"], self.size) for r in self.records]) if self.records else np.zeros((0, 1), np.float32)
        return self._F

    def __len__(self):
        return len(self.records)

    # ------------------------------------------------------------------ prediction (pooled kNN; same-effector neighbours count double)
    def predict(self, theta: dict, g_b, shape, effector: str | None = None) -> dict | None:
        if self.model is not None:
            return self.predict_many([theta], g_b, shape, effector)[0]
        if len(self.records) < 8:
            return None
        F = self._feats(); f = theta_features(theta, g_b, shape, self.size)
        d = np.linalg.norm(F - f[None], axis=1)
        k = min(self.k, len(d)); idx = np.argpartition(d, k - 1)[:k]
        w = 1.0 / (d[idx] + 0.15); w = w * np.array([2.0 if self.records[i]["eff"] == effector else 1.0 for i in idx]); w /= w.sum()
        rv = np.zeros(3); dp = np.zeros(3); p_env = 0.0; p_flip = 0.0; p_move = 0.0; nov = 0.0; force = 0.0
        for wi, i in zip(w, idx):
            e = self.records[i]["effect"]; rv += wi * np.asarray(e["axis_b"]) * e["ang"]; dp += wi * np.asarray(e["dp_b"])
            p_env += wi * e["env"]; p_flip += wi * e["flip"]; p_move += wi * (e["ang"] > ANG_EDGES[0] or np.linalg.norm(e["dp_b"]) > TRANS_EDGES[0]); force += wi * e["force"]
            nov += wi / np.sqrt(1.0 + self.bins[self.records[i]["bin"]])
        return dict(rotvec_b=rv, dp_b=dp, p_env=p_env, p_flip=p_flip, p_move=p_move, novelty=float(nov), force=force, dist=float(d[idx].mean()))

    def expected_R(self, pred: dict, Rc: R) -> R:
        rv = np.asarray(pred["rotvec_b"]); ang = np.linalg.norm(rv)
        if ang < 1e-6:
            return Rc
        return R.from_rotvec(Rc.apply(rv / ang) * ang) * Rc

    # ------------------------------------------------------------------ exploration helpers
    def rare_records(self, effector: str | None, n: int, rng, same_eff=True, min_move=True) -> list:
        """Records (same effector or any other) sampled with weight 1/sqrt(bin count) among those that moved the object."""
        pool = [r for r in self.records if ((r["eff"] == effector) == same_eff) and (not min_move or r["bin"][1] > 0 or r["bin"][2] > 0)]
        if not pool:
            return []
        w = np.array([1.0 / np.sqrt(1.0 + self.bins[r["bin"]]) for r in pool]); w /= w.sum()
        return [pool[i] for i in rng.choice(len(pool), size=min(n, len(pool)), replace=False, p=w)]

    def retrieve_for_translation(self, Rc: R, g_b, effector: str | None, n: int, dir_w, exclude=(), min_cos_g=0.8, same_eff_bonus=0.8, max_ang=None) -> list:
        """Sub-goal retrieval (Phase 2.5 two-stage proposals): records whose measured translation, applied at the current pose, moves the
        object along world direction dir_w (e.g. toward a fixture to brace) with little rotation. Generic: reads effects only."""
        import numpy as _np
        g_b = _np.asarray(g_b, float); dir_w = _np.asarray(dir_w, float); dir_w = dir_w / max(_np.linalg.norm(dir_w), 1e-9); exclude = set(exclude)
        max_ang = ANG_EDGES[1] if max_ang is None else max_ang; cands = []
        for ri, r in enumerate(self.records):
            e = r["effect"]; r["_id"] = ri
            if ri in exclude or e["ang"] > max_ang or float(_np.asarray(r["g_b"]) @ g_b) < min_cos_g:
                continue
            dp_w = Rc.apply(_np.asarray(e["dp_b"], float)); adv = float(dp_w @ dir_w)
            if adv < TRANS_EDGES[0]:
                continue
            cands.append((-(adv + (same_eff_bonus * 0.01 if r["eff"] == effector else 0.0)), r))
        cands.sort(key=lambda t: t[0])
        return [r for _, r in cands[:n]]

    def retrieve_for_goal(self, Rc: R, R_goal: R, g_b, effector: str | None, n: int, rng, same_eff_bonus=0.8, min_cos_g=0.8, exclude=(), env_now=None, flip_boost=False, down_now=None, per_bin=0, fix_rel=None) -> list:
        """Records whose measured effect, applied at the current pose, brings the object closest to the goal (soft top-n).
        exclude: record indices already tried without effect in this episode."""
        from opportunistic_play.common import geodesic_deg
        g_b = np.asarray(g_b, float); th_now = geodesic_deg(Rc, R_goal); cands = []; exclude = set(exclude)
        # does the goal need a resting-face change? (required rotation has a large horizontal-axis component)
        dr = (R_goal * Rc.inv()).as_rotvec(); need_flip = bool(flip_boost and np.linalg.norm(dr) > np.radians(45) and np.linalg.norm(dr[:2]) > 0.6 * np.linalg.norm(dr))
        for ri, r in enumerate(self.records):
            e = r["effect"]; r["_id"] = ri
            if ri in exclude or e["ang"] < ANG_EDGES[0] or float(np.asarray(r["g_b"]) @ g_b) < min_cos_g:
                continue
            Re = R.from_rotvec(Rc.apply(np.asarray(e["axis_b"])) * e["ang"]) * Rc
            err = geodesic_deg(Re, R_goal) - (same_eff_bonus * 10.0 if r["eff"] == effector else 0.0)
            if need_flip:                                             # prefer measured face changes recorded from the same resting face
                err -= 15.0 if e["flip"] else 0.0
                if down_now is not None and r.get("graph", {}).get("down0") is not None and int(r["graph"]["down0"]) != int(down_now):
                    err += 10.0
            if env_now is not None and r.get("graph", {}).get("env0") is not None and bool(r["graph"]["env0"]) != bool(env_now):
                err += 10.0                                           # recorded from a different object-environment contact state
            if fix_rel is not None and r.get("graph", {}).get("fix_dir_b") is not None and r["graph"].get("env_any"):
                # contact precondition match for fixture-mediated records: the fixture must lie in a similar body-frame direction at a similar distance
                cosd = float(np.asarray(r["graph"]["fix_dir_b"]) @ np.asarray(fix_rel["dir_b"])); dd = abs(float(r["graph"]["fix_dist"]) - float(fix_rel["dist"]))
                if cosd < 0.7 or dd > 0.03:
                    err += 20.0
                elif r["graph"].get("tilt0") is not None and int(r["graph"]["tilt0"]) != int(fix_rel.get("tilt", 0)):
                    err += 8.0
            cands.append((err, r))
        if not cands:
            return []
        cands.sort(key=lambda t: t[0])
        if per_bin > 0:                                                   # effect-space diversity: at most per_bin records per effect bin
            cnt = Counter(); kept = []
            for err, r in cands:
                if cnt[r["bin"]] < per_bin:
                    kept.append((err, r)); cnt[r["bin"]] += 1
            cands = kept
        top = cands[: max(n * 3, 6)]
        errs = np.array([t[0] for t in top]); w = np.exp(-(errs - errs.min()) / 15.0); w /= w.sum()
        pick = rng.choice(len(top), size=min(n, len(top)), replace=False, p=w)
        return [dict(top[i][1], goal_err=float(errs[i]), gain=float(th_now - errs[i])) for i in pick]

    # ------------------------------------------------------------------ io
    def summary(self) -> dict:
        moved = [r for r in self.records if r["bin"][1] > 0 or r["bin"][2] > 0]
        gt = Counter((bool(r.get("graph", {}).get("env0", False)), bool(r.get("graph", {}).get("env1", False)), bool(r["effect"]["flip"])) for r in self.records)
        return dict(n_records=len(self.records), n_bins=len(self.bins), n_moved=len(moved), n_flips=sum(r["effect"]["flip"] for r in self.records), model_records=self.model_n,
                    graph_transitions={f"env{int(a)}->env{int(b)}{'+face' if c else ''}": v for (a, b, c), v in gt.items()},
                    n_rot45=sum(r["effect"]["ang"] > np.radians(45) for r in self.records), n_env=sum(r["effect"]["env"] for r in self.records),
                    bins_by_eff={e: len(c) for e, c in self.bins_by_eff.items()}, effectors=sorted(self.bins_by_eff),
                    completion=float(np.mean([r["effect"]["status"] == "completed" for r in self.records])) if self.records else 0.0,
                    axis_bins={str(k): v for k, v in sorted(Counter(b[0] for b in self.bins.elements() if b[1] > 0).items())})

    def to_dict(self) -> dict:
        return dict(size=self.size, k_nn=self.k, records=self.records, shapes=self.shapes)

    @classmethod
    def from_dict(cls, d: dict, obj) -> "EffectLibrary":
        lib = cls(obj, d.get("k_nn", 8)); lib.shapes = dict(d.get("shapes", {}))
        for r in d["records"]:
            r = dict(r); r["bin"] = tuple(r["bin"]) if "bin" in r else effect_bin(r["effect"])
            lib.records.append(r); lib.bins[r["bin"]] += 1; lib.bins_by_eff.setdefault(r["eff"], Counter())[r["bin"]] += 1
        return lib

    @staticmethod
    def _key(r: dict) -> tuple:
        th = r["theta"]; e = r["effect"]
        return (r["eff"], tuple(np.round(np.asarray(th["s"], float), 4)), tuple(np.round(np.asarray(th["v"], float), 3)), round(float(th["L"]), 4), round(float(e["ang"]), 4), int(e.get("ticks", 0)))

    @classmethod
    def load_many(cls, paths, obj) -> "EffectLibrary":
        """Union of several libraries; records are de-duplicated (a seeded pass saves its initial library together with its own records)."""
        lib = cls(obj); seen = set()
        for p in paths:
            d = json.loads(Path(p).read_text()); lib.k = d.get("k_nn", lib.k); lib.shapes.update(d.get("shapes", {}))
            for r in d["records"]:
                k = cls._key(r)
                if k in seen:
                    continue
                seen.add(k); r = dict(r); r["bin"] = tuple(r["bin"]) if "bin" in r else effect_bin(r["effect"])
                lib.records.append(r); lib.bins[r["bin"]] += 1; lib.bins_by_eff.setdefault(r["eff"], Counter())[r["bin"]] += 1
        return lib


def measure_effect(R0: R, p0, R1: R, p1, env: bool, flip: bool, force: float, ticks: int, status: str, contact: int) -> dict:
    """Object-centric effect of one primitive: world rotation R1 R0^-1 with its axis in the start body frame; translation in the start body frame."""
    rv = (R1 * R0.inv()).as_rotvec(); ang = float(np.linalg.norm(rv)); axis_w = rv / ang if ang > 1e-9 else np.array([0, 0, 1.0])
    return dict(axis_b=R0.inv().apply(axis_w), ang=ang, dp_b=R0.inv().apply(np.asarray(p1) - np.asarray(p0)), env=bool(env), flip=bool(flip),
                force=float(force), ticks=int(ticks), status=status, contact=int(contact))
