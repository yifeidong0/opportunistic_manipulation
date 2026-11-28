"""Phase 3.11 bounded random interaction ('rand'; CLAUDE_INSTRUCTIONS_311 §8.2 common mixture: 80 % primitive-parameter actions, 20 % bounded
random interactions). Executor: the Phase 3.8 navigation and acquisition of a 'poke' at a random surface point (same entry, IK and collision
checks), then T random TCP translation commands (Ornstein-Uhlenbeck noise, mean pointing into the object, per-axis cap) with the tool
orientation fixed, then release and settle. No goal, no outcome is read. Records use the common segment schema."""
from __future__ import annotations

import numpy as np

from opportunistic_play.phase38.prims38 import PRIMS38_SHA, Prim38


class RandInteract311(Prim38):
    VERSION = "rand_v1"

    def __init__(self, u, geom, obj, bx, cfg=None):
        u = dict(u); super().__init__(dict(u, family="poke"), geom, obj, bx, cfg); self.u = dict(u, family="rand"); self.fam = "rand"
        self.T = int(u.get("T", 20)); self.sig = float(u.get("sig", 0.4)); self.rs = np.random.default_rng(int(u.get("noise_seed", 0))); self.ou = np.zeros(3)

    def _start_core(self, m, agg):
        super()._start_core(m, agg); self.phase = "PUSH"; self.k_rand = 0; self._ev(f"rand:T={self.T}")

    def _core_action(self, m, agg, Rc, p, in_c, F):
        if self.phase != "PUSH":
            return super()._core_action(m, agg, Rc, p, in_c, F)
        self.k_rand += 1
        if self.k_rand > self.T or getattr(self, "ws_hit", 0.0) > 0.02:
            self._to_release(m, "rand_done" if self.k_rand > self.T else "ws_limit"); return self._cmd(m, self.rel_target, ms=1.0)
        self.ou = 0.7 * self.ou + self.sig * self.rs.normal(size=3); self.ou[2] *= 0.3; x = self._fp(m) + 0.01 * (0.6 * self.a_w + self.ou)
        return self._cmd(m, x, ms=float(self.u["ms"]), cap=(0.6, 0.6, 0.3))


def propose_rand(m, geom, obj, bx, rng, n=1):
    from opportunistic_play.phase38.prims38 import propose
    out = []
    for uu in propose("poke", m, geom, obj, bx, rng, n=n):
        out.append(dict(uu, family="rand", tag="rand", T=int(rng.integers(10, 31)), sig=float(rng.uniform(0.2, 0.6)), noise_seed=int(rng.integers(1 << 30)), ms=float(rng.choice([0.4, 0.6, 0.8])), version=RandInteract311.VERSION, prims38=PRIMS38_SHA))
    return out
