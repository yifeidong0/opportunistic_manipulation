"""Phase 3.11 table-edge flip v5 ('eflip5'; CLAUDE_INSTRUCTIONS_311 §6.1 steps 1-3), developed 2026-11-17 on the G1 smoke diagnosis: v4
(phase310/edge310d) refused flat or narrow placements ('too_small_for_overhang': extent across the edge < 9.6 cm with the 2.5 cm centre-of-
mass margin and 1.8 cm minimum overhang), could not bring interior objects to the edge (at most 5 x 3 cm pushes), and had no way to choose
WHICH face ends up down (the inward-facing side face becomes the support after a 90 deg flip).
v5 = v4's push / lift / release / settle executor with
  * ALIGN (new): a contact-closed yaw arc (phase311/yaw311) turns the object until the chosen body side direction side_b points inward (+y,
    away from the edge), up to 3 arcs, residual <= 20 deg; abort on a failed arc; v5.1 (after the first diagnostic, where turning a box
    1.5 cm from the edge pushed it off): within 8 cm of the edge only arcs whose push direction does not point toward the edge (y >= -0.1),
    and the arc is released when the centre of mass comes within 3 cm of the edge;
  * transport: up to 10 pushes, 5 cm per push while the centre of mass is > 8 cm inside the edge, 3 cm closer (v4: 5 x 3 cm);
  * the v4 overhang gate evaluated in the aligned orientation at proposal time (extent along side_b).
Lift contact at 55 % of the overhang from the edge (y_frac 0.55; chosen on SMOKE311 development starts, where 0.75 let a held ball slip
off the outer edge and the only flip of the sweep occurred at 0.55).
Parameters: side_b (body-frame unit vector; the face it points to becomes the bottom after a 90 deg flip; flat objects can continue to
180 deg), Phi, overhang_frac, y_frac. Proposals: one per support-polygon edge direction (outward normal of the bottom footprint, deduplicated
25 deg apart), offered when the footprint is within 30 cm of the edge. Geometry only; no object names; same safety margins as v4."""
from __future__ import annotations

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase310.edge310 import EDGE_Y
from opportunistic_play.phase310.edge310d import EdgeFlip310d

EFLIP5_VERSION = "eflip_v5.1"
OFFER_GAP_M = 0.30


def _unit(v):
    v = np.asarray(v, float); n = float(np.linalg.norm(v)); return v / n if n > 1e-12 else v


def side_world(Rc, side_b):
    d = Rc.apply(np.asarray(side_b, float)); d[2] = 0.0; return _unit(d)


def yaw_to_inward(Rc, side_b):
    """Signed rotation about +z (rad, counter-clockwise positive) that turns the side direction onto +y (inward)."""
    d = side_world(Rc, side_b); return float(np.arctan2(d[0], d[1]))


class EdgeFlip311(EdgeFlip310d):
    VERSION = EFLIP5_VERSION

    def __init__(self, u, geom, obj, bx, env_u, cfg=None):
        super().__init__(u, geom, obj, bx, env_u, dict(dict(max_pushes=10, total=760), **(cfg or {}))); self.u = dict(self.u, family="eflip5", version=EFLIP5_VERSION); self.sub = None; self.n_align = 0
        self.rng = np.random.default_rng(int(u.get("seed", 0)))

    def _dpsi(self, m):
        return yaw_to_inward(wxyz_to_R(m["q"]), self.u["side_b"])

    def prepare(self, m):
        self.jaw = float(m.get("jaw_cmd", 1.0)); dpsi = self._dpsi(m); self.u["align_deg0"] = float(np.degrees(dpsi))
        if abs(dpsi) <= np.radians(15.0):
            return super().prepare(m)
        ok, why = self._new_sub(m, dpsi)
        if not ok:
            return False, why
        self.phase = "ALIGN"; self.prepared = True; self._ev(f"align:{np.degrees(dpsi):.0f}"); return True, "ok"

    def _new_sub(self, m, dpsi):
        from opportunistic_play.phase311.yaw311b import YawArc311b as YawArc311, propose_yawarc
        from opportunistic_play.phase38.exec38 import kin_walk
        # YawArc311 rotates by +theta about sign * z; a positive dpsi (counter-clockwise about +z) needs sign +1
        Rc, p, oh, cm, ext, V = self._state(m); near = cm < 0.08; props = propose_yawarc(m, self.g, self.obj, self.bx, self.rng, signs=(float(np.sign(dpsi)),), per_sign=6, phis_deg=(float(np.clip(np.degrees(abs(dpsi)), 20.0, 120.0)),))
        if near:                                                                      # near the edge: never push toward it while turning (v5.1)
            props = sorted([uu for uu in props if Rc.apply(np.asarray(uu["d"], float))[1] >= -0.1], key=lambda uu: -Rc.apply(np.asarray(uu["d"], float))[1])
        for uu in props:
            pr = YawArc311(uu, self.g, self.obj, self.bx); ok, why = pr.prepare(m)
            if ok and kin_walk(self.eu, pr.wps, m):
                self.sub = pr; self.wps = list(pr.wps); self.n_align += 1; return True, "ok"
        return False, "align_no_pose"

    def _slide(self, m):
        Rc, p, oh, cm, ext, V = self._state(m); self.c["push_step"] = 0.05 if cm - self.c["com_margin"] > 0.08 else 0.03; return super()._slide(m)

    def step(self, m, agg):
        if self.phase != "ALIGN" or self.done:
            return super().step(m, agg)
        z7 = np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32); self.t += 1; self.t_phase += 1
        if self.t > self.c["total"]:
            self._finish("timeout", "total_ticks"); return z7, self.info()
        if self.sub is None:
            dpsi = self._dpsi(m); ok, why = self._new_sub(m, dpsi)
            if not ok:
                self._finish("aborted", why)
            return z7, self.info()
        Rc, p, oh, cm, ext, V = self._state(m)
        if cm < 0.03 and self.sub.phase == "PIVOT":                                     # v5.1: stop turning when the centre of mass nears the edge
            self.sub._to_release(m, "edge_margin"); self._ev(f"align_edge_stop:cm={cm:.3f}")
        a, inf = self.sub.step(m, agg)
        if not self.sub.done:
            return a, self.info()
        self._ev(f"align_end:{self.sub.endpoint}:{self.sub.reason}")
        if self.sub.endpoint not in ("released_settled", "timeout"):
            self._finish("aborted", "align_" + str(self.sub.endpoint)); return z7, self.info()
        dpsi = self._dpsi(m); self.u["align_residual_deg"] = float(np.degrees(dpsi))
        if abs(dpsi) > np.radians(20.0) and self.n_align < 3:
            self.sub = None; return z7, self.info()
        self.sub = None; ok, why = EdgeFlip310d.prepare(self, m)
        if not ok:
            self._finish("aborted", "after_align:" + why)
        return z7, self.info()


def propose_eflip5(m, g, obj, bx, rng, max_n=4):
    """One v5 edge flip per support-polygon edge direction (outward normal of the bottom footprint, deduplicated 25 deg apart); gated by the
    footprint's distance to the edge (<= 30 cm) and by the v4 overhang rule in the aligned orientation."""
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); V = obj.world_vertices(Rc, p); gap = float(V[:, 1].min()) - EDGE_Y
    if gap > OFFER_GAP_M:
        return []
    z0 = float(V[:, 2].min()); B = V[V[:, 2] < z0 + 0.004][:, :2]; out = []; dirs = []
    if len(B) < 3:
        return out
    try:
        from scipy.spatial import ConvexHull
        H = ConvexHull(B); P = B[H.vertices]
    except Exception:
        return out
    c2 = P.mean(0)
    for k in range(len(P)):
        e = P[(k + 1) % len(P)] - P[k]
        if np.linalg.norm(e) < 0.01:
            continue
        n = np.array([e[1], -e[0]]); n = n / np.linalg.norm(n)
        if n @ (P[k] - c2) < 0:
            n = -n
        if any(abs(np.degrees(np.arctan2(n[0] * d[1] - n[1] * d[0], n @ d))) < 25.0 for d in dirs):
            continue
        dirs.append(n); n3 = np.array([n[0], n[1], 0.0]); side_b = Rc.inv().apply(n3); Va = V - V.mean(0); ext = float(np.ptp(Va[:, :2] @ n))
        if ext / 2.0 - 0.025 - 0.005 < 0.018:
            continue
        out.append(dict(family="eflip5", tag="eflip5", side_b=side_b.tolist(), Phi=float(np.radians(100.0)), overhang_frac=0.35, y_frac=0.55, version=EFLIP5_VERSION, seed=int(rng.integers(1 << 30)), ext_aligned_m=round(ext, 4)))
    out.sort(key=lambda d: -d["ext_aligned_m"]); return out[:max_n]
