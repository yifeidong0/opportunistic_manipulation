"""Phase 3.11 common scene (CLAUDE_INSTRUCTIONS_311 §5.1): every arm, collector and oracle uses the SAME finite table with one reachable
physical edge (phase310/edge310.install_edge_scene: table top y >= -0.22 m; TCP may go below the table plane only outside the table footprint),
the target object collided as its convex decomposition (OPLAY_OBJ_COLLISION=decomp, objdecomp.py) and the held tool collided as its convex
decomposition (physical_tool 'coacd'; Phase 3.10 used the tool's convex hull). Nothing here depends on the method being evaluated.

A scene dict carries: tool ('ycb:<asset>'), grasp (T_GT 4x4, width, id), asset (target), phys (Phase 3.9 domain-randomisation record or None),
origin_xy, q_start_xyzw, boxes (0 or 1 fixture box: center, half, yaw, mu), entry_k (reset seed), and optionally the goal fields of a trial.
  make(scene) -> (env, u, info) with the object placed, three zero ticks run and settled; info has init_touch / settled / provenance.
Diagnostic override (physics sensitivity only, never an evaluation arm): OPLAY311_TOOL_COLLISION=hull collides the tool as its convex hull."""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

ROOT = Path(__file__).resolve().parents[3]
CFG = json.loads((Path(__file__).with_name("config311.json")).read_text())
SPLIT_V3 = ROOT / "docs/cross_object_2_8b/SPLIT_V3.json"
_split = None


def install():
    """Finite-table scene for this process (idempotent) and the decomposed-object default."""
    os.environ.setdefault("OPLAY_OBJ_COLLISION", CFG["scene"]["object_collision"])
    assert os.environ["OPLAY_OBJ_COLLISION"] == "decomp", "Phase 3.11 uses decomposed object collision only"
    from opportunistic_play.phase310.edge310 import install_edge_scene
    return install_edge_scene(CFG["scene"]["edge_y_m"])


def split():
    global _split
    if _split is None:
        _split = json.loads(SPLIT_V3.read_text())
    return _split


def obj_specs(scene):
    """(simulator spec, nominal planner spec) of the target: domain-randomised mass / friction / scale in the simulator, nominal mass and
    friction with the same geometry for planners and models (Phase 3.9 rule)."""
    from opportunistic_play.planning.eval28 import object_spec
    from opportunistic_play.phase39 import dr39 as DR
    base = object_spec(split(), scene["asset"]); ph = scene.get("phys"); return DR.sim_spec(base, ph), DR.nominal_spec(base, ph)


def make(scene, render=False, render_size=(640, 480), cam=None, settle_scene=True):
    install()
    from opportunistic_play.common import R_to_wxyz
    from opportunistic_play.phase35.env35 import make_rigid_env
    from opportunistic_play.phase39 import dr39 as DR
    from opportunistic_play.planning.eval28 import settle
    G = scene["grasp"]; boxes = scene.get("boxes") or None; sim, _ = obj_specs(scene)
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0), mu=b.get("mu", 0.6)) for i, b in enumerate(boxes)] if boxes else None
    env = make_rigid_env(scene["tool"], np.asarray(G["T_GT"], float), grasp_width=G["width"], tool_collision=os.environ.get("OPLAY311_TOOL_COLLISION", CFG["scene"]["tool_collision"]), coacd_threshold=CFG["scene"]["tool_coacd_threshold"],
                         object_spec=sim, fixtures=fx, render=render, render_size=render_size, cam=cam, **DR.env_kw(scene.get("phys")))
    u = env.unwrapped; q0 = R.from_quat(scene["q_start_xyzw"]); u.set_start(np.array([*scene["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(scene.get("entry_k", 0)) + 31 * int(scene.get("seed", 0)))
    for _ in range(3):
        u.step(torch.zeros(1, 7))
    tc = u.tool_contacts() if hasattr(u, "tool_contacts") else []; init_touch = sorted({c["role"] for c in tc if c["role"] in ("cube", "table", "fixture", "hand", "finger", "nest")})
    info = dict(init_touch=init_touch, n_tool_pieces=int(getattr(u, "n_collision_pieces", 0)), edge_y=CFG["scene"]["edge_y_m"], tool_collision=os.environ.get("OPLAY311_TOOL_COLLISION", CFG["scene"]["tool_collision"]), object_collision=os.environ["OPLAY_OBJ_COLLISION"])
    if settle_scene and not init_touch:
        ok, n = settle(env, u); info.update(settled=bool(ok), settle_ticks=int(n))
    return env, u, info


def bodies(scene, u):
    """Planner-side models built from the measured scene: tool geometry (PhysicalToolGeometry at the measured T_GT) and the nominal object."""
    from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
    from opportunistic_play.objects import ObjectModel
    m = u.measure(); g = PhysicalToolGeometry(scene["tool"], u.tool_info, m["T_GT"], working=(0.0, 0.3)); _, nom = obj_specs(scene); obj = ObjectModel.from_spec(nom) if scene.get("phys") else u.obj
    bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in (scene.get("boxes") or [])]; return m, g, obj, bx


_cat = None


def catalog():
    global _cat
    if _cat is None:
        _cat = json.loads((ROOT / "docs/cross_effector_wm_3_9/CATALOG_39.json").read_text())
    return _cat


def scene_from_trial(t, seed=0):
    """Scene dict of a Phase 3.8-3.10 manifest trial (grasp from CATALOG_39)."""
    tool = t["tool"] if t["tool"].startswith("ycb:") else f"ycb:{t['tool']}"; G = catalog()["grasps"][t["grasp_id"]]
    return dict(id=t["id"], tool=tool, grasp=dict(id=t["grasp_id"], T_GT=G["T_GT"], width=G["width"], family=G["family"]), asset=t["asset"], phys=t.get("phys"), origin_xy=list(t["origin_xy"]), q_start_xyzw=list(t["q_start_xyzw"]),
                boxes=t.get("boxes"), entry_k=int(t["entry_k"]), seed=int(seed), q_goal_xyzw=t.get("q_goal_xyzw"), p_goal_xy=t.get("p_goal_xy"), family=t.get("family"), stratum=t.get("stratum"),
                tol_deg=t.get("tol_deg", 30.0), tol_m=t.get("tol_m", 0.03), tol2_deg=t.get("tol2_deg"), tol2_m=t.get("tol2_m"))
