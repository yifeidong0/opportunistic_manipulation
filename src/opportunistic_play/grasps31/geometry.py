"""Phase 3.1 grasp geometry on a known tool mesh (tool body frame T = the YCB mesh frame). The tool's long axis is its principal axis (PCA of the
collision-mesh vertices); a slab of the mesh at an axial offset gives the local cross-section (centre, extents) so that the pads close on the real
material and not on the hull's bounding box. A grasp is returned as T_GT (tool pose in the TCP frame G: z = approach out of the fingers, y = closing).
Families (rod-like tools lying on their rest face, body -z down when resting):
  transverse: the tool axis lies along TCP x (across the pads); closing along the slab's narrow horizontal direction; approach from above
              (TCP z = body -z) or, with `roll`, rotated about the tool axis; the contact centre sits `pad_depth` inside the pads.
  axial:      the tool axis lies along TCP z (the tool points out of the fingers); `depth` of the near end inside the pads; `roll` about the axis.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R


def principal_frame(V):
    """Axis (unit, body frame) and centroid of the point set; the axis sign points toward +y of the body when possible (YCB rods lie along y)."""
    V = np.asarray(V, float); c = V.mean(0); U, S, Wt = np.linalg.svd(V - c, full_matrices=False); ax = Wt[0]
    if abs(ax[1]) >= max(abs(ax[0]), abs(ax[2])) and ax[1] < 0:
        ax = -ax
    elif abs(ax[1]) < max(abs(ax[0]), abs(ax[2])) and ax[int(np.argmax(np.abs(ax)))] < 0:
        ax = -ax
    return ax, c


def slab(V, axis, centroid, s, half=0.006):
    """Vertices within |(v - c)·axis - s| < half: local centre and the extents across the axis (in the plane orthogonal to the axis)."""
    V = np.asarray(V, float); t = (V - centroid) @ axis; sel = V[np.abs(t - s) < half]
    if len(sel) < 6:
        return None
    ctr = sel.mean(0); ctr = centroid + axis * s + (ctr - centroid - axis * ((ctr - centroid) @ axis))   # centre of the slab, on the requested axial station
    return dict(center=ctr, points=sel)


def profile(V, axis, centroid, step=0.005):
    """Cross-section width (max extent orthogonal to the axis) at stations along the axis; returns (stations, widths)."""
    V = np.asarray(V, float); t = (V - centroid) @ axis; st = np.arange(t.min() + step, t.max() - step, step); w = []
    for s in st:
        sb = slab(V, axis, centroid, s, half=step)
        if sb is None:
            w.append(np.nan); continue
        P = sb["points"] - sb["center"]; P = P - np.outer(P @ axis, axis); w.append(float(np.linalg.norm(P, axis=1).max() * 2))
    return st, np.asarray(w)


def handle_axis(V):
    """Principal axis oriented so that +axis points toward the thinner half (the handle end of a spoon / wrench / rod): a geometric category prior."""
    ax, c = principal_frame(V); st, w = profile(V, ax, c); ok = np.isfinite(w)
    pos = np.nanmean(w[ok & (st > 0)]) if (ok & (st > 0)).any() else np.inf; neg = np.nanmean(w[ok & (st < 0)]) if (ok & (st < 0)).any() else np.inf
    return (ax if pos <= neg else -ax), c, dict(mean_width_pos=float(pos), mean_width_neg=float(neg), length=float(st.max() - st.min()))


def grasp_pose(V, family, s, roll=0.0, depth=0.03, pad_depth=0.012, up_body=np.array([0, 0, 1.0])):
    """T_GT for the family at station s (m from the centroid along the handle-oriented principal axis: s > 0 toward the handle end). Returns (T_GT, info) or (None, reason)."""
    ax, c, prof = handle_axis(V); sb = slab(V, ax, c, s)
    if sb is None:
        return None, "no material at station"
    P = sb["points"]; ctr = sb["center"]
    if family == "transverse":
        up = up_body - ax * (up_body @ ax); up /= max(np.linalg.norm(up), 1e-9)   # body up projected orthogonal to the axis
        side = np.cross(ax, up)                                                   # horizontal across the tool
        Rr = R.from_rotvec(ax * roll)                                             # roll the gripper about the tool axis (0 = top-down)
        g_z = Rr.apply(-up); g_y = Rr.apply(side); g_x = np.cross(g_y, g_z)      # G axes expressed in T: approach toward the tool from above, closing across
        width = float(np.ptp((P - ctr) @ g_y)); height = float(np.ptp((P - ctr) @ g_z))
        R_TG = np.stack([g_x, g_y, g_z], 1); t_TG = ctr + g_z * pad_depth       # the slab centre sits at G (0, 0, -pad_depth): inside the pads, pad_depth from the tips
        T_TG = np.eye(4); T_TG[:3, :3] = R_TG; T_TG[:3, 3] = t_TG; return np.linalg.inv(T_TG), dict(width=width, height=height, station=float(s), axis=ax.tolist(), center=ctr.tolist(), family=family, roll=float(roll), profile=prof)
    if family == "axial":
        g_z = -ax                                                                 # grasped at the handle end (s > 0): the tool points out of the fingers toward the working end (-axis)
        up = up_body - g_z * (up_body @ g_z); up /= max(np.linalg.norm(up), 1e-9); Rr = R.from_rotvec(g_z * roll)
        g_y = Rr.apply(np.cross(g_z, up)); g_x = np.cross(g_y, g_z)
        width = float(np.ptp((P - ctr) @ g_y)); R_TG = np.stack([g_x, g_y, g_z], 1); t_TG = ctr + g_z * depth   # the station sits at G (0, 0, -depth)
        T_TG = np.eye(4); T_TG[:3, :3] = R_TG; T_TG[:3, 3] = t_TG; return np.linalg.inv(T_TG), dict(width=width, station=float(s), axis=ax.tolist(), center=ctr.tolist(), family=family, roll=float(roll), depth=float(depth))
    return None, "unknown family"
