"""Load collected play datasets into transition tensors; deterministic episode-level train/validation split."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.effectors import EFFECTOR_IDS, effector_index
from opportunistic_play.models.features import step_vector

FIXTURE_IDX = {"no_step": 0, "step": 1}


def load_episodes(dirs, min_ticks: int = 8) -> list[dict]:
    eps = []
    for d in map(Path, dirs):
        idx = json.loads((d / "index.json").read_text()); man = idx.get("manifest", {})
        ospec = man.get("object_spec") or dict(kind="box", size=[float(man.get("cube", {}).get("edge", 0.057))] * 3)
        okey = json.dumps(ospec, sort_keys=True)
        for e in idx["episodes"]:
            if e["n_ticks"] < min_ticks:
                continue
            z = np.load(d / e["file"], allow_pickle=True)
            ep = {k: z[k] for k in z.files}
            ep.update(meta=e, effector=e["effector_id"], fixture=e["fixture"], eff_index=effector_index(e["effector_id"]),
                      step=step_vector({k: np.asarray(v) for k, v in e["step_geometry"].items()} if e.get("step_geometry") else None), dataset=d.name,
                      object_spec=ospec, object_key=okey)
            eps.append(ep)
    return eps


def split_episodes(eps: list[dict], val_frac: float = 0.2, seed: int = 0):
    """Deterministic split by episode id (hash), never by transition."""
    import hashlib
    tr, va = [], []
    for e in eps:
        h = int(hashlib.sha256((e["meta"]["episode_id"] + str(seed)).encode()).hexdigest(), 16) % 1000
        (va if h < val_frac * 1000 else tr).append(e)
    return tr, va


def episode_states(ep: dict, eff_map: dict | None = None) -> dict:
    """World-state tensors (T+1, ...) for an episode. eff_map: effector id -> index in the MODEL's descriptor table."""
    T1 = len(ep["cube_p"]); eff_i = eff_map[ep["effector"]] if eff_map is not None else ep["eff_index"]
    cR = np.stack([wxyz_to_R(q).as_matrix() for q in ep["cube_q"]]).astype(np.float32)
    tR = np.stack([wxyz_to_R(q).as_matrix() for q in ep["tcp_q"]]).astype(np.float32)
    st = dict(cp=ep["cube_p"].astype(np.float32), cR=cR, cv=ep["cube_v"].astype(np.float32), cw=ep["cube_w"].astype(np.float32),
              tp=ep["tcp_p"].astype(np.float32), tR=tR, tv=ep["tcp_v"].astype(np.float32), tw=ep["tcp_w"].astype(np.float32),
              gap=ep["gap"].astype(np.float32).reshape(-1, 1), tok=ep["tokens"].astype(np.float32),
              step=np.repeat(ep["step"][None], T1, 0).astype(np.float32), eff=np.full(T1, eff_i, np.int64))
    return {k: torch.as_tensor(v) for k, v in st.items()}


class TransitionSet:
    """All transitions of a list of episodes, concatenated, with episode boundaries for window sampling."""

    def __init__(self, eps: list[dict], per_condition_balance: bool = True, eff_map: dict | None = None):
        self.eps = eps
        S = [episode_states(e, eff_map) for e in eps]
        self.T = [len(e["action"]) for e in eps]
        self.state = {k: torch.cat([s[k] for s in S]) for k in S[0]}
        self.action = torch.cat([torch.as_tensor(e["action"], dtype=torch.float32) for e in eps])
        self.offsets = np.cumsum([0] + [len(s["cp"]) for s in S])            # state offsets (T+1 per episode)
        idx, cond = [], []
        for i, e in enumerate(eps):
            o = self.offsets[i]
            idx.append(np.arange(o, o + self.T[i])); cond.append(np.full(self.T[i], self._cond(e)))
        self.t_idx = np.concatenate(idx); self.cond = np.concatenate(cond)
        self.modes_next = torch.as_tensor(np.concatenate([e["modes"][1:] for e in eps]), dtype=torch.long)
        self.conf_next = torch.as_tensor(np.concatenate([e["conf"][1:] for e in eps]), dtype=torch.float32)
        self.J_next = torch.as_tensor(np.concatenate([e["agg_J"][1:] for e in eps]), dtype=torch.float32)
        w = np.ones(len(self.t_idx))
        if per_condition_balance:
            for c in np.unique(self.cond):
                w[self.cond == c] = 1.0 / (self.cond == c).sum()
        self.weights = w / w.sum()
        self.rare_mask = self._rare_mask(eps)

    @staticmethod
    def _cond(e):
        return f"{e['effector']}/{e['fixture']}"

    def _rare_mask(self, eps):
        """Transitions with robot contact AND cube motion (rare events for 50/50 replay balancing)."""
        m = []
        for e in eps:
            tok = e["tokens"][:-1]; w = np.linalg.norm(e["cube_w"][1:], axis=1)
            m.append((tok[:, 0, 0] > 0.5) & (w > 0.2))
        return np.concatenate(m)

    def sample(self, n: int, rng: np.random.Generator, rare_frac: float = 0.5):
        n_r = int(n * rare_frac); rare = np.flatnonzero(self.rare_mask)
        if len(rare) == 0:
            n_r = 0
        i_r = rng.choice(rare, n_r, p=self.weights[rare] / self.weights[rare].sum()) if n_r else np.array([], int)
        i_u = rng.choice(len(self.t_idx), n - n_r, p=self.weights)
        return np.concatenate([i_r, i_u])

    def sample_windows(self, n: int, K: int, rng: np.random.Generator):
        """Start indices (into t_idx) of windows of K consecutive transitions inside one episode."""
        starts = []
        ep_ok = [i for i, T in enumerate(self.T) if T > K]
        if not ep_ok:
            return np.array([], int)
        for _ in range(n):
            i = ep_ok[int(rng.integers(len(ep_ok)))]
            s = int(rng.integers(self.T[i] - K))
            starts.append(int(np.flatnonzero(self.t_idx == self.offsets[i] + s)[0]))
        return np.array(starts)

    def to(self, device):
        """Move all tensors to a device (GPU training); index arrays stay numpy and are converted in ix()."""
        self.state = {k: v.to(device) for k, v in self.state.items()}
        self.action = self.action.to(device); self.modes_next = self.modes_next.to(device); self.conf_next = self.conf_next.to(device); self.J_next = self.J_next.to(device)
        return self

    def ix(self, i):
        return torch.as_tensor(np.asarray(i), dtype=torch.long, device=self.action.device)

    def gather_state(self, s_idx):
        j = self.ix(s_idx)
        return {k: v[j] for k, v in self.state.items()}
