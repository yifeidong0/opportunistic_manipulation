"""Development adapter (ITERATION_311 S2): lets the frozen planners (Planner38 / Planner311, which average a cost over L2 ensemble members and
gate on its spread) use the contact-mode-conditioned macro model (phase311/macro311m.Macro311M) as an EXPECTED cost over tip directions
instead of one point prediction. Every ensemble member k is expanded into n_per pseudo-members whose outcomes are the member's per-mode
heads, allocated to the modes in proportion to the member's mode probabilities (largest-remainder rounding, deterministic). The planner's
member mean then approximates sum_m p_m * cost(mu_m), and the member spread grows when the tip direction is uncertain (the existing
uncertainty gate then withholds the route). Endpoint and flag heads are replicated per member."""
from __future__ import annotations

import numpy as np

from opportunistic_play.phase311.macro311 import Macro311


def allocate(p, n):
    """Largest-remainder allocation of n slots to probabilities p (K,) -> list of n mode indices."""
    raw = np.asarray(p, float) * n; c = np.floor(raw).astype(int); rem = n - int(c.sum())
    if rem > 0:
        c[np.argsort(-(raw - c))[:rem]] += 1
    return np.repeat(np.arange(len(p)), c)


class ModeEnsembleL2(Macro311):
    """Subclasses Macro311 only so that Planner311 recognises a v311 macro model (u_vec311 rows); Macro311.__init__ is not called."""

    def __init__(self, model, n_per=4):
        self.m = model; self.n_per = int(n_per); self.cfg = dict(model.cfg, adapter="mode_ensemble", n_per=self.n_per)

    def predict(self, X, oid, tid, batch=512):
        P = self.m.predict(X, oid, tid, batch); MU = P["mu_modes"]; PK = P["pk"]; M, B, K, NY = MU.shape; n = self.n_per
        mu = np.zeros((M * n, B, NY), MU.dtype)
        for k in range(M):
            for j in range(B):
                idx = allocate(PK[k, j], n); mu[k * n:(k + 1) * n, j] = MU[k, j, idx]
        rep = lambda A: np.repeat(A, n, axis=0)
        return dict(mu=mu, sd=np.zeros_like(mu), ep=rep(P["ep"]), fl=rep(P["fl"]), pk=rep(PK))
