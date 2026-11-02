"""Fixture affordances as proposal geometry (Phase 2.9). From the object's hull in its measured pose and the boxes of the scene, propose contacts that use a fixture, whatever it is:
  drive   push the object up to a box;
  brace   push high against a box the object already touches, so the object turns about the contact with the box;
  slide   push along a box's face, keeping the box as a guide;
  pivot   rotation-following contact about the object's nearest point on the box.
Inputs are signed distances, horizontal directions and hull points; no object, tool, goal or fixture name appears, and these are parameter samples: the models and the simulator decide what they do."""
from __future__ import annotations

import numpy as np

from opportunistic_play.envs.fixtures import boxes, nearest_point
from opportunistic_play.play.arc import arc_theta, balance, contacts, rising_push


def relations(obj, Rc, p, fx, reach=0.25):
    """One entry per box within `reach` of the hull, nearest first: gap, horizontal unit direction from the object toward the box, the object point that is closest, the nearest box point, box height."""
    V = obj.world_vertices(Rc, np.asarray(p, float)); com = Rc.apply(np.asarray(obj.hull.center_mass, float)) + np.asarray(p, float); out = []
    for b in boxes(fx):
        q, d = nearest_point(V, b); k = int(np.argmin(d)); gap = float(d[k])
        if gap > reach:
            continue
        v = q[k] - com; v[2] = 0.0; n = float(np.linalg.norm(v))
        if n < 1e-6:
            continue
        out.append(dict(gap=gap, dir=v / n, x=V[k].copy(), q=q[k].copy(), top=float(np.asarray(b["center"], float)[2] + np.asarray(b["half"], float)[2]), box=b))
    return sorted(out, key=lambda e: e["gap"])


def fixture_thetas(obj, Rc, p, fx, rng, n=12, touch=0.012):
    """Parameter samples that use the scene's boxes, tagged by `src`, shuffled across the four kinds. Empty without a box in reach."""
    rel = relations(obj, Rc, p, fx)[:3]; out = []
    for e in rel:
        d, gap = e["dir"], e["gap"]; m = max(2, n // (2 * len(rel)))
        if gap > touch:
            for t in rising_push(obj, Rc, p, d, rng, n=m, zmin=0.25):
                t["L"] = float(gap + rng.uniform(0.002, 0.012)); t["ms"] = float(rng.choice([0.3, 0.4, 0.6])); out.append(dict(t, src="drive"))
        else:
            for t in rising_push(obj, Rc, p, d, rng, n=m, zmin=0.5):
                t["L"] = float(rng.uniform(0.08, 0.16)); t["ms"] = float(rng.choice([0.3, 0.4])); out.append(dict(t, src="brace"))
            u = np.cross([0, 0, 1.0], d); q = e["q"].copy(); q[2] = float(obj.world_vertices(Rc, np.asarray(p, float))[:, 2].min()) if e["top"] < 0.005 else q[2]; idx, Vh = contacts(obj, Rc, p, q, -u, rng, n=m)
            if len(idx):
                bal = balance(obj, Rc, p, q, -u)[2]; Phi = float(np.clip(bal + np.radians(rng.uniform(8, 30)), np.radians(15), np.radians(110))); out += [dict(arc_theta(obj, Rc, p, q, -u, Phi, i, Vh, rng), src="pivot") for i in idx]
        tn = np.array([-d[1], d[0], 0.0]) * float(rng.choice([-1.0, 1.0]))
        for t in rising_push(obj, Rc, p, tn, rng, n=max(1, m // 2), zmin=0.2):
            t["L"] = float(rng.uniform(0.04, 0.12)); out.append(dict(t, src="slide"))
    rng.shuffle(out); return out[:n]
