"""Phase 3.5 geometry features for the skill outcome model O35 and the configuration selectors (no names, no outcome labels)."""
import json
import numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation as R

from opportunistic_play.phase35.lib35 import fall_direction, blocker_angle

CAT = json.load(open(Path("docs/cross_effector_wm_3_5/CATALOG_35.json")))
FAMS = ["T-handle", "A-handle", "T-head", "T-mid", "A-head"]
_OBJ = {}


def obj_geom(asset):
    if asset not in _OBJ:
        from opportunistic_play.objects import ObjectModel
        from opportunistic_play.planning.eval28 import object_spec
        TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); o = ObjectModel.from_spec(object_spec(TB, asset)); V = np.asarray(o.hull.vertices, float); e = np.sort(np.ptp(V, 0))
        _OBJ[asset] = dict(V=V, com=np.asarray(o.hull.center_mass, float), ext=e, thin=float(e[0] / e[2]), elong=float(e[1] / e[2]), fill=float(o.hull.volume / max(np.prod(e), 1e-9)), mass=float(getattr(o, "mass", 0.0) or 0.0))
    return _OBJ[asset]


def tip_ease_start(asset, q_start_xyzw):
    o = obj_geom(asset); Rs = R.from_quat(q_start_xyzw); Vw = Rs.apply(o["V"]); com = Rs.apply(o["com"]); z0 = Vw[:, 2].min(); S = Vw[Vw[:, 2] < z0 + 0.003][:, :2]
    h = float(com[2] - z0)
    if len(S) < 3:
        return h / 1e-3, h
    try:
        from scipy.spatial import ConvexHull
        H = ConvexHull(S); d = min(abs(eq[0] * com[0] + eq[1] * com[1] + eq[2]) for eq in H.equations)
    except Exception:
        d = 1e-3
    return h / max(d, 1e-3), h


NAMES = ["obj_e0", "obj_e1", "obj_e2", "obj_thin", "obj_elong", "obj_fill", "tip_ease", "com_h", "need_deg", "has_goal_R", "has_goal_p", "d_goal_cm", "blocker", "blocker_ang", "blocker_dist", "n_fix", "fix_h", "tool_reach", "tool_mass", "tool_len", "grasp_station", "grasp_depth", "exposed_working"] + [f"fam_{f}" for f in FAMS] + ["hfrac", "F_target", "lead"]


def features(task, tool, grasp_id, params=None):
    """Task (manifest record), tool id, catalog grasp id, optional skill parameters -> feature vector (list) aligned with NAMES."""
    o = obj_geom(task["asset"]); ease, h = tip_ease_start(task["asset"], task["q_start_xyzw"])
    need = fall_direction(task["q_start_xyzw"], task["q_goal_xyzw"])[1] if task.get("q_goal_xyzw") else 0.0; ba = blocker_angle(task) if task.get("q_goal_xyzw") else None
    boxes = task.get("boxes") or []; fix_h = float(2 * boxes[0]["half"][2]) if boxes else 0.0
    T = CAT["tools"][tool]; G = CAT["grasps"][grasp_id]; p = params or {}
    f = [o["ext"][0], o["ext"][1], o["ext"][2], o["thin"], o["elong"], o["fill"], min(ease, 10.0), h, need, float(task.get("q_goal_xyzw") is not None), float(task.get("p_goal_xy") is not None), float(task.get("d_cm") or 0.0),
         float(ba is not None and ba[0] < 45 and ba[1] < 0.30), (ba[0] if ba else 180.0), (ba[1] if ba else 1.0), float(len(boxes)), fix_h, G["tip_reach_m"], T.get("mass_kg", 0.0), T.get("length_m", 0.0), G["station_frac"], float(G.get("depth") or 0.0), float((G.get("exposed") or {}).get("working", 0.0))]
    f += [float(G["family"] == x) for x in FAMS]; f += [float(p.get("contact_hfrac", 0.8)), float(p.get("F_target_N", 5.0)), float(p.get("lead_deg", 8.0))]
    return f
