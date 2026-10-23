"""YCB tool indexing, agent shortlist (rule-based, rationale strings; optional LLM hook not required) and the
physics grasp preflight that validates a proposal. The planner never reads tool names; it reads the validated
effector contact frame (`effector_offset`) and the preflight-settled grasp state.

Geometry per tool (from the collision vertices): principal axis (tool x), handle end = the end with the smaller
cross-section, grasp point 3 cm inside the handle end with the jaws closing across the thinnest local extent, far
end = functional region (vertices within 3 cm of the far extreme). Everything is derived; no per-tool hand tuning.
"""

from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np
import trimesh

from bdex.envs.cube_contact_transfer import YCB_MS, YCB_TOOLS

INFO = YCB_MS.parent / "info_pick_v0.json"


def tool_vertices(tid: str) -> np.ndarray:
    d = YCB_TOOLS / tid
    files = sorted(glob.glob(str(d / "collision_*.obj")))
    if files:
        return np.concatenate([trimesh.load(f, force="mesh").vertices for f in files])
    m = trimesh.load(str(YCB_MS / tid / "collision.ply"), force="mesh")
    return np.asarray(m.vertices)


def index_ycb(ids=None) -> dict:
    info = json.loads(INFO.read_text())
    ids = ids or sorted(info)
    out = {}
    for tid in ids:
        if tid not in info or not (YCB_MS / tid / "collision.ply").exists() and not (YCB_TOOLS / tid).exists():
            continue
        bb = np.array(info[tid]["bbox"]["max"]) - np.array(info[tid]["bbox"]["min"])
        ext = np.sort(bb)[::-1]
        out[tid] = dict(id=tid, extents_sorted=ext.round(4).tolist(), length=float(ext[0]), thickness=float(ext[2]), width=float(ext[1]),
                        elongation=float(ext[0] / max(ext[1], 1e-6)), density=info[tid].get("density", 1000),
                        mass_est=float(np.prod(bb) * 0.35 * info[tid].get("density", 1000)))
    return out


def geometry_analysis(tid: str, jaw_open=0.089) -> dict:
    V = tool_vertices(tid)
    c = V.mean(0)
    U, S, Vt = np.linalg.svd(V - c, full_matrices=False)
    ax = Vt[0]
    along = (V - c) @ ax
    lo, hi = along.min(), along.max()
    # cross-section (perp extent) in each end quarter
    def perp_extent(mask):
        d = V[mask] - c
        p = d - np.outer(d @ ax, ax)
        return float(np.linalg.norm(p, axis=1).max() * 2) if mask.sum() > 3 else 1.0
    e_lo, e_hi = perp_extent(along < lo + 0.25 * (hi - lo)), perp_extent(along > hi - 0.25 * (hi - lo))
    handle_sign = -1.0 if e_lo <= e_hi else 1.0          # handle at the thinner end
    x_tool = ax * (-handle_sign)                            # tool x points from the handle to the functional end
    along = (V - c) @ x_tool
    g_along = along.min() + 0.03                            # grasp 3 cm inside the handle end
    near = V[np.abs(along - g_along) < 0.008]
    d = near - c
    d = d - np.outer(d @ x_tool, x_tool)
    if len(d) < 3:
        return dict(id=tid, graspable=False, reason="no material at the grasp section")
    # thinnest direction of the cross-section at the grasp point
    _, s2, vt2 = np.linalg.svd(d, full_matrices=False)
    y_close = vt2[-1] if len(vt2) > 1 else np.cross(x_tool, [0, 0, 1.0])
    y_close -= (y_close @ x_tool) * x_tool
    y_close /= np.linalg.norm(y_close)
    z_tool = np.cross(x_tool, y_close)
    thick = float((d @ y_close).max() - (d @ y_close).min())
    width = float((d @ z_tool).max() - (d @ z_tool).min())
    g_center = c + x_tool * g_along + y_close * float((d @ y_close).mean()) + z_tool * float((d @ z_tool).mean())
    far = V[along > along.max() - 0.03]
    f_center = far.mean(0)
    R_tool = np.stack([x_tool, y_close, z_tool], 1)          # columns: tool-grasp frame axes in the mesh frame
    return dict(id=tid, graspable=bool(thick < jaw_open - 0.01), grasp_thickness=thick, grasp_width=width,
                length=float(along.max() - along.min()), reach=float(along.max() - g_along), grasp_center=g_center.round(4).tolist(),
                functional_center=f_center.round(4).tolist(), R_tool=R_tool.round(5).tolist(), n_vertices=int(len(V)),
                reason="" if thick < jaw_open - 0.01 else f"grasp section {thick*1000:.0f} mm > jaw opening")


def agent_shortlist(index: dict, k=5) -> list[dict]:
    """Rule-based proposer for 'push a 0.25 kg cuboid against a wall': graspable handle, reach >= 0.12 m, stiff,
    light. Rationale strings make the proposal auditable; the physics preflight and planner validate it."""
    rows = []
    for tid, f in index.items():
        g = geometry_analysis(tid)
        if not g.get("graspable"):
            rows.append(dict(id=tid, score=-1, rationale=f"rejected: {g.get('reason')}"))
            continue
        score = 0.0
        why = []
        if g["reach"] >= 0.12:
            score += 2; why.append(f"reach {g['reach']*100:.0f} cm extends the jaw's reach past the wall")
        elif g["reach"] >= 0.08:
            score += 1; why.append(f"reach {g['reach']*100:.0f} cm")
        if f["mass_est"] < 0.4:
            score += 1; why.append(f"light (~{f['mass_est']*1000:.0f} g estimated): small grasp wrench")
        if g["grasp_thickness"] < 0.03:
            score += 1; why.append(f"thin handle ({g['grasp_thickness']*1000:.0f} mm): deep pad engagement")
        if g["grasp_width"] > 0.012:
            score += 0.5; why.append("handle wide enough against twisting in the pads")
        if f["elongation"] > 2.5:
            score += 1; why.append("elongated: functional end far from the grasp")
        rows.append(dict(id=tid, score=score, rationale="; ".join(why), geometry=g))
    rows.sort(key=lambda r: -r["score"])
    return rows[:k], rows


def heuristic_shortlist(index: dict, k=5) -> list[dict]:
    """Non-agent baseline under the same budget: the k most elongated graspable items."""
    rows = []
    for tid, f in index.items():
        g = geometry_analysis(tid)
        if g.get("graspable"):
            rows.append(dict(id=tid, score=f["elongation"], rationale="heuristic: elongation", geometry=g))
    rows.sort(key=lambda r: -r["score"])
    return rows[:k]
