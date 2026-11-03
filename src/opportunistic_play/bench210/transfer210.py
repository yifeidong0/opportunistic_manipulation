"""Contact-effect transfer library (Phase 2.10, RQ2): a transparent nearest-neighbour baseline over labelled interactions of OTHER tools.

Each archived event: the contact in the target object's body frame (contact point s / object size, approach a, push direction v), the gravity
direction in the body frame at the start (which support the object rests on), and the realised settled effect bin (planar displacement, turn about
the vertical, tilt, fixture contact; play210.effect_bin). No tool or object identity is a feature; the archive is per target object only because the
contact frame is that object's body frame. For a candidate contact of the NEW tool:
  p(bin | a)  = kernel-weighted neighbours (16 nearest) in (s, a, v, g) space;
  confidence  = W / (W + 1), W the summed kernel weight (falls with distance to the archive: domain distance);
  T(a)        = confidence * sum_b p(b | a) * utility(b) * (1 - coverage_new(b)),  coverage_new(b) = n_new(b) / (n_new(b) + 5), utility 0.2 for a no-motion bin.
Feasibility for the new tool is not assumed: candidates are instantiated with the new tool's geometry and walked by the arm's inverse kinematics before
labelling (play29.walk); an archived contact that cannot be remapped is dropped there.
Archive: scripts/v210/build_archive.py -> results/oplay210/lib/archive.npz"""
from __future__ import annotations

import json

import numpy as np

SIG = np.array([0.15, 0.15, 0.15, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.3, 0.3, 0.3])


def features(th, Rc, size):
    g = Rc.inv().apply([0, 0, -1.0]); return np.r_[np.asarray(th["s"], float) / max(size, 1e-3), np.asarray(th["a"], float), np.asarray(th["v"], float), g]


class TransferLibrary:
    def __init__(self, X, bins, thetas, size):
        self.X = X; self.bins = bins; self.thetas = thetas; self.size = size; self.ub = sorted(set(bins)); self.bi = np.array([self.ub.index(b) for b in bins])

    @classmethod
    def load(cls, path, asset):
        z = np.load(path, allow_pickle=True); m = z["asset"] == asset
        return cls(z["X"][m], list(z["bin"][m]), [json.loads(t) for t in z["theta"][m]], float(z["size"][m][0]) if m.any() else 0.1)

    def __len__(self):
        return len(self.X)

    def predict(self, x, k=16):
        if not len(self.X):
            return np.zeros(0), 0.0
        d2 = (((self.X - x) / SIG) ** 2).sum(1); nn = np.argsort(d2)[:k]; w = np.exp(-0.5 * d2[nn]); W = float(w.sum()); p = np.bincount(self.bi[nn], weights=w, minlength=len(self.ub)) / max(W, 1e-12)
        return p, W / (W + 1.0)

    def _gain(self, p, coverage):
        util = np.array([0.2 if b.startswith("p0y0t0") else 1.0 for b in self.ub]); cov = np.array([coverage.get(b, 0) / (coverage.get(b, 0) + 5.0) for b in self.ub])
        return float((p * util * (1 - cov)).sum())

    def score(self, cands, Rc, coverage):
        T = np.zeros(len(cands))
        for i, c in enumerate(cands):
            th = c["meta"].get("theta")
            if th is None:
                continue
            p, conf = self.predict(features(th, Rc, self.size)); T[i] = conf * self._gain(p, coverage) if len(p) else 0.0
            c["meta"]["pred_lib"] = dict(T=float(T[i]), conf=float(conf), top=(self.ub[int(np.argmax(p))] if len(p) else None))
        return T

    def retrieve(self, Rc, rng, n, coverage):
        """Archived contacts recorded on the same support (gravity direction in the body frame within 25 deg) whose effect bin is still rare here."""
        if not len(self.X):
            return []
        g = Rc.inv().apply([0, 0, -1.0]); ok = np.flatnonzero(self.X[:, 9:12] @ g > np.cos(np.radians(25)))
        if not len(ok):
            return []
        util = np.array([0.2 if self.bins[i].startswith("p0y0t0") else 1.0 for i in ok]); gap = np.array([1 - coverage.get(self.bins[i], 0) / (coverage.get(self.bins[i], 0) + 5.0) for i in ok]); w = util * gap + 1e-6
        idx = rng.choice(ok, size=min(n, len(ok)), replace=False, p=w / w.sum()); out = []
        for i in idx:
            th = dict(self.thetas[int(i)]); th = {k: (np.asarray(v, float) if isinstance(v, list) else v) for k, v in th.items()}; th["face"] = None; th["psi"] = float(rng.uniform(-np.pi, np.pi)); out.append(th)
        return out
