"""Wrench-feasibility screen (no simulator, no teacher): smallest push force that starts a tip of a box about its far bottom edge,
for every candidate contact family (side face x height, top face x offset) and push direction inside the pad friction cone, with the
pivot reaction inside its own cone (plain table) or against a ledge. Used as a physics-derived prior for the planner
(method `wrench_informed`) and as a figure. See scripts/dexcanvas/wrench_screen.py for the figure.
"""
from __future__ import annotations

import numpy as np

G = 9.81

def screen(dims=(0.087, 0.087, 0.081), mass=0.30, mu_pad=0.8, mu_pivot=0.5, tip=np.array([0, 1.0, 0]), ledge=True, n_dir=48):
    L, W, H = dims
    half = np.array(dims) / 2
    axis = np.cross([0, 0, 1.0], tip)                          # rotation axis for tipping toward +t (top moves toward +t)
    e = tip * (half @ np.abs(tip)) + np.array([0, 0, 0.0])      # pivot edge (point on it, z = 0)
    c = np.array([0, 0, H / 2])
    tau_g = float(np.cross(c - e, [0, 0, -mass * G]) @ axis)    # gravity moment about the pivot (restoring, < 0)
    out = []
    # candidate contact points: side faces (4) x height x lateral=0, top face x offset along tip x lateral=0
    faces = {0: np.array([1.0, 0, 0]), 1: np.array([0, 1.0, 0]), 2: np.array([-1.0, 0, 0]), 3: np.array([0, -1.0, 0]), 4: np.array([0, 0, 1.0])}
    for face, n in faces.items():
        if face < 4:
            pts = [(f"face {face} h={h:.2f}", n * (half @ np.abs(n)) + np.array([0, 0, h * H]), h) for h in np.linspace(0.15, 0.95, 9)]   # table frame (z = 0 at the table)
        else:
            pts = [(f"top a={a:+.2f}", np.array([0, 0, H / 2]) + tip * (a * (half @ np.abs(tip))), a) for a in np.linspace(-0.9, 1.0, 11)]
        for name, p, coord in pts:
            best = None
            # push directions: inward normal rotated inside the pad friction cone (angle <= atan(mu_pad)), sampled on a cone grid
            inward = -n
            a_ = np.array([1.0, 0, 0]) if abs(inward[0]) < 0.9 else np.array([0, 1.0, 0])
            t1 = np.cross(inward, a_); t1 /= np.linalg.norm(t1); t2 = np.cross(inward, t1)
            amax = np.arctan(mu_pad)
            for ang in np.linspace(0, amax, 6):
                for ph in np.linspace(0, 2 * np.pi, n_dir, endpoint=False):
                    d = np.cos(ang) * inward + np.sin(ang) * (np.cos(ph) * t1 + np.sin(ph) * t2)
                    lever = float(np.cross(p - e, d) @ axis)
                    if lever <= 1e-6:
                        continue
                    F = -tau_g / lever                           # smallest force that starts the tip
                    r = -(F * d + np.array([0, 0, -mass * G]))   # pivot reaction
                    if r[2] < 0:
                        continue                                  # push lifts the pivot: not a tip about e
                    if not ledge and np.linalg.norm(r[:2]) > mu_pivot * r[2] + 1e-9:
                        continue                                  # pivot slides on the plain table
                    if ledge and (r @ tip) > 1e-9:               # the ledge can only push back toward -t
                        pass
                    if ledge and np.linalg.norm(r[:2] - (r @ tip) * tip[:2]) > mu_pivot * r[2] + 1e-9:
                        continue                                  # lateral slip along the ledge
                    if best is None or F < best["F"]:
                        best = dict(F=float(F), d=d.round(3).tolist(), elevation_deg=float(np.degrees(np.arcsin(-d[2]))), lever=lever)
            out.append(dict(face=face, name=name, coord=float(coord), p=p.round(4).tolist(), feasible=best is not None, **(best or {})))
    return out, dict(tau_g=tau_g, e=e.tolist(), axis=axis.tolist())




def wrench_prior(dims, mass, tip_world, ledge: bool, yaw0=0.0, max_side_elev=0.1):
    """Best feasible candidate of the screen -> (face, s, h, delta, elev) in the planner's parametrisation (box upright, start yaw yaw0).
    tip_world: horizontal unit vector the top should move toward. Effector constraint (jaw / grasped tool): the pad's contact strip extends
    upward from the TCP, so a side push that rises faster than `max_side_elev` leaves the edge within a centimetre (measured: a lifted push at
    39 deg made no contact); such candidates are excluded. Returns None when nothing is feasible."""
    rows, _ = screen(tuple(dims), mass, tip=np.asarray(tip_world, float), ledge=ledge)
    feas = [r for r in rows if r["feasible"] and (r["face"] == 4 or np.arcsin(-np.asarray(r["d"])[2]) >= -max_side_elev)]
    if not feas:
        return None
    b = min(feas, key=lambda r: r["F"])
    d = np.asarray(b["d"]); horiz = np.array([d[0], d[1]])
    delta_w = float(np.arctan2(horiz[1], horiz[0])) if np.linalg.norm(horiz) > 1e-6 else float(np.arctan2(tip_world[1], tip_world[0]))
    if b["face"] == 4:
        p = np.asarray(b["p"]); half = np.asarray(dims) / 2
        s = float(np.clip(p[0] / half[0], -0.9, 0.9)); h = float(np.clip((p[1] / half[1] + 1) / 2, 0.05, 0.95))
        elev = float(np.clip(np.arccos(np.clip(-d[2], -1, 1)), 0.0, 1.0))             # angle from straight down
        return dict(face=4, s=s, h=h, delta=delta_w, elev=elev, F=b["F"], name=b["name"])
    face = b["face"]
    n = {0: [1, 0], 1: [0, 1], 2: [-1, 0], 3: [0, -1]}[face]
    delta_face = float(np.arctan2(-n[1], -n[0]))
    elev = float(np.clip(np.arctan2(d[2], np.linalg.norm(horiz)), -0.3, 1.0))
    return dict(face=face, s=0.0, h=float(b["coord"]), delta=float(np.arctan2(np.sin(delta_w - delta_face), np.cos(delta_w - delta_face))), elev=elev, F=b["F"], name=b["name"])
