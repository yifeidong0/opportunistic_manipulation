"""mpc57sd.py (2026-11-27 08:40): copy of scripts/v57/mpc57s.py whose only change is the dit57:<dir> predictor spec (as in scripts/v56/mpc56x.py);
mpc57s.py itself is left untouched because collection workers run it.
Phase 5.7 item 4 (other geometries): copy of scripts/v56/mpc56x.py (unchanged; sha256 prefix 12676445e7e66148 at copy time) with
  --system <id>   fixed system of --assets (default B); systems absent from play5.ASSETS (docs/cross_effector_wm_5/ASSETS_5.json, loaded at import)
                  are injected into P5.ASSETS["systems"]; the asset must be a SPLIT_V3 object; physics must equal ASSETS_5 (asserted)
  --assets <json> registry (default docs/cross_effector_wm_5/ASSETS_5.json; new systems: docs/cross_effector_wm_5_7/ASSETS_57.json, scripts/v57/assets57.py)
  --grasp <id>    CATALOG_35 grasp id (= play38.CAT; 'ycb:' prefix accepted; default ASSETS chosen_grasp); the held tool is that grasp's tool
  thin-box rule   (user standard 2026-11-09, scripts/v33/bench01_33.py): a goal whose object has thinnest / longest hull extent < 0.4 and whose goal
                  orientation is >= 1.8 x as tall as the start rest pose is rejected and redrawn from the same goal rng (up to 20 draws), else
                  the trial is written with status NO_GOAL_RULE; counts in res["goal_rule57"]. The check runs only after a draw, so systems the
                  rule never touches (the wood block: ratio 0.44) consume exactly the same random numbers as mpc56x.
  pivot shift     non-B systems: mpc52.GOAL['pivot_shift_m'] (planar reference of face-change goals) = 0.12 x longest hull extent of the object /
                  longest hull extent of 036_wood_block (coordinator decision 2026-11-27; exactly 0.12 for the wood block; system B untouched)
  records         res["system57"] and manifest.json["system57"]: system id, asset, tool, grasp id, assets file and its sha256 prefix, pivot shift.
Defaults (--system B, default --assets, default --grasp) reproduce mpc56x bit-for-bit (verified on reposition root 200, C_all, Phase 5.7).
Note: play5 hashes the asset and tool into every scene seed, so a different system has different starts / goals for the same root index.
  bash scripts/v57/q57s.sh <task> <roots> -- --system FB --assets docs/cross_effector_wm_5_7/ASSETS_57.json --grasp 043_phillips_screwdriver:g0 ...
Original header of mpc56x:
Phase 5.6 runner: copy of scripts/v55b/mpc55o.py (Phase 5.5b oracle-mode copy of scripts/v55/mpc55x.py; both unchanged) with feature flags
(defaults reproduce mpc55o exactly): --tick-scale s multiplies every task tick cap (LIMITS54; the decision count is set by --max-decisions);
--pool-mult k multiplies every candidate-family count of make_pool (library draws, table pivots, route, edge flips, refinement yaw arcs and slides);
--kin-check rejects candidates whose approach waypoints fail the executor's IK walk (kin_walk; pure kinematics from the measured joints);
--stop-rot / --stop-pos set the measured early-stop tolerances (default 8 deg / 1.5 cm = STOP54; the success evaluator is unchanged);
--wm-sel hinge scores LEARNED candidates with the T1 tolerance-aware hinge cost on each predicted landing-face mode (expectation over the face
probabilities, + loss penalty), mirroring hinge_sel for simulated outcomes. Adds dec["counts"] (proposed / valid / simulated) and res["termination"].
Original header of mpc55o:
Phase 5.5b ORACLE-MODE copy of scripts/v55/mpc55x.py (the original is unchanged). Privileged diagnostic, PLAN_55b step 3 in closed loop:
with --rank-all every candidate is also simulated; --oracle mode scores candidates with the learned face head's pose for the SIMULATED landing face
and the simulated loss flag (0/1); --oracle face keeps the learned p(loss). Selection then uses the same stage cost as the learned arm. Also accepts
the pc55b:<dir>[:<ratio>] predictor spec (scripts/v55b/mpc55b.py).
  bash scripts/v55b/q55o.sh <task> <lo> <hi> <chunk> -- --arm wm --rank-all --oracle mode --pool full --max-decisions 24 --model pc55b:results/phase_5_5b/models/pc_face --tag OM_face --log --out results/phase_5_5/eval/dev55
"""
"""Phase 5.5 TEACHER-IMPROVEMENT runner (T1, PLAN_55 §5): scripts/v55/mpc55.py plus flag-gated changes (all OFF by default = mpc55):
  --max-decisions N   extended-decision protocol: every goal kind may use up to N decisions; tick caps are UNCHANGED (registered for every arm
                      that is compared under it: T0-ext, T1, Full54-ext, Route B)
  --refine-multi      calibrated refinement candidates once no face change is needed: goal-directed slides at 0.35 / 0.6 / 1.0 x the remaining
                      planar distance (clipped to 5-120 mm, triggered above 1 cm) with 2 contact draws each, and 4 goal-signed yaw arcs above 5 deg
  --sel-cost hinge    tolerance-aware selection cost for the privileged selector: max(rot - 6, 0) [+ w x max(pos - 1, 0)] (reposition:
                      2 x max(pos - 1, 0) + max(rot - 40, 0)) + 180 x loss + the preparation term, + 0.1 x the Phase 5.4 cost as tie-break
Phase 5.5 copy of scripts/v54/mpc54.py (PLAN_55 §3, §5, §6). Unchanged task, goal, cost, pool, executor and success rules; additions:
  * --log stores per-STATE arrays with the native post-reflex action applied at that state (action[t]: state t -> t+1; NaN after the last
    state), velocities, a restore flag at every primitive start (canonical restore happened there) and an explicit ROOT state; HOLD ticks
    store their zero actions;
  * every root saves its start snapshot (root_XXX_root.pt) and a SHA-256 of the start state (independence audit against Phase 5.4);
  * --recover-at k: at decision k the selector executes a sub-optimal but non-lost simulated candidate (labeled perturbation, training only),
    then the teacher continues (recovery continuation, PLAN_55 §5.3);
  * --start <file.pt>: teacher continuation from a saved learner state with its goal, root COM and elapsed ticks (policy DAgger labels);
  * default --seed 5590 (Phase 5.5 salt).
Phase 5.4 three-task MPC on the 10 mm rail (CLAUDE_INSTRUCTIONS_54 §13–14; PLAN_54 §6). Built on the Phase 5.2 controller (mpc52: route
decision, preparation progress, candidate library, nominal-command contract, executor, hold-and-measure) with:
  tasks     reorient  even roots: yaw-only goal Rz(±U(30°, 90°))·R0; odd roots: 90° support-face change (5.2 tilt rule); rotation scored only
            reposition planar COM displacement U(5, 15) cm (workspace margins 4 cm, ≥ 10 cm from the table edge, ≥ 8 cm from the rail
                      centre line inside its span); rotation loose (≤ 45° from the start orientation)
            repose    odd roots: 5.2 full-pose goal (face change + yaw ±U(20°, 60°) + planar target); even roots: yaw ±U(30°, 90°) +
                      displacement U(5, 12) cm; orientation-first staging: while the support face differs from the goal face the position
                      weight is 0.25 × 2 / cm, afterwards 2 / cm (the same rule for every selector)
  cost      J = rotation error (deg) [+ w_pos × position error (cm) when scored] [+ max(rot − 45°, 0) for reposition] + 180 × p(loss)
            [+ 2 × remaining preparation distance (cm) for route-preparation candidates while the pre-pivot condition is unmet]
  pools     fixed = the Phase 5.2/5.3 pool (8 library draws + 3 table-pivot + 2 route-stage proposals; the edge flip has no nominal command
            contract and is excluded); full = fixed + 2 edge-flip proposals while a face change is still needed + post-flip refinement
            (2 yaw arcs toward the goal yaw, 2 slides toward the goal position) once no face change is needed
  selectors random | wm (any predictor; candidates without a nominal contract are scored only by predictors with needs_nominal = False)
            | sim (privileged: every candidate simulated from the saved decision state, ranked by the settled primitive end)
  --rank-all  simulate every candidate at every decision (online regret; on-policy labels)
  --record    save per decision: input tensors, candidate parameters, simulated window-end and settled-end outcomes (root_XXX_dec.npz) and
              the simulator snapshot (root_XXX_snap.pt) for DAgger branching and frozen on-policy evaluation
Success (frozen): rotation ≤ 15°, position ≤ 3 cm (when scored), reposition also rotation ≤ 45°; after 30 hold ticks; no loss.
  P39_CTX=p54 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v54/mpc54.py \\
    --task reorient --arm sim --roots 50-61 --rank-all --record --out results/phase_5_4/mpc/smoke"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import scene54 as S54                                                                              # must precede mpc52 / play52
import branch54 as B54
import mpc52 as M52
M = M52.M; P5 = M52.P5; P311 = M52.P311; P38 = M52.P38; P39 = M52.P39; P52 = M52.P52; C52 = M52.C52; C312 = M52.C312; D = M52.D
from play36gr import to_np, to_torch
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX as PI, aggregate_pairs
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase311.exec311 import make_prim, run_prim_full
from opportunistic_play.phase38.exec38 import kin_walk                                            # Phase 5.6 --kin-check (the executor's own entry check)
from opportunistic_play.phase38.prims38 import propose as propose38
from opportunistic_play.envs.robot_controller import WORKSPACE
assert P52.LAYOUT["version"] == "layout54_v1"

MPC54_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]                       # hash of THIS file (mpc55); key "mpc55" in records
EXEC_PROTOCOL = "restore_canonical_v1"                                                              # executed primitive starts from the restored decision snapshot (controller reset), as every simulated candidate does
TASKS = ("reorient", "reposition", "repose"); ARMS = ("random", "wm", "sim", "sim2")      # sim2 = Oracle-2step diagnostic (privileged two-macro lookahead)
GOAL54 = dict(yaw_deg=(30.0, 90.0), repos_m=(0.05, 0.15), repose_m=(0.05, 0.12), ws_margin_m=0.04, min_edge_m=0.10, rail_clear_m=0.08, loose_rot_deg=45.0, stage_pos_w=0.25)
COST54 = dict(w_pos_per_cm=2.0, w_prep_per_cm=2.0, lost=180.0)
SUCCESS54 = dict(rot_deg=15.0, pos_cm=3.0, loose_rot_deg=45.0); STOP54 = dict(rot_deg=8.0, pos_cm=1.5); HOLD_TICKS = 30
LIMITS54 = dict(yaw=dict(decisions=6, cap=900), tilt=dict(decisions=8, cap=1200), tilt_prep=dict(decisions=10, cap=1500), pos=dict(decisions=6, cap=900), full_face=dict(decisions=10, cap=1500), full_yawpos=dict(decisions=8, cap=1200))
LOSS54 = dict(dz_m=0.12, xy_max_m=0.6)                                                             # PHYSICAL object loss (registered 13:40): settled COM moved > 12 cm vertically, crossed the table edge (y < edge_y) or left a 0.6 m radius; executor endpoints 'lost' (= the TOOL lost contact) and 'safety' are logged, not losses
POOL = dict(k_lib=8, tpivot=3, route=2, eflip5=2, refine_yaw=2, refine_slide=2)
RISK = dict(lam_spread=0.5, cvar_alpha=0.4, guard_disp_m=0.15, guard_plost=0.3)                  # A6 variants (--risk): mean | ploss (default) | spread | cvar | guard


def flat_state(st, pre=""):
    """Flatten a (numpy) ManiSkill state dict into {path: array} (for snapshot hashes)."""
    out = {}
    for k, v in (st.items() if isinstance(st, dict) else []):
        if isinstance(v, dict):
            out.update(flat_state(v, f"{pre}{k}/"))
        else:
            out[f"{pre}{k}"] = np.asarray(v)
    return out


def hinge_sel(si, goal, fnow):
    """T1 tolerance-aware selection cost from one simulated candidate record (rot_end / pos_end / J_end / J_stage / lost)."""
    rot = float(si["rot_end"]); pos = float(si["pos_end"]); lost = float(bool(si.get("lost"))); prep = float(si["J_stage"]) - float(si["J_end"])
    if goal["kind"] in ("yaw", "tilt"):
        h = max(rot - 6.0, 0.0)
    elif goal["kind"] == "pos":
        h = 2.0 * max(pos - 1.0, 0.0) + max(rot - 40.0, 0.0)
    else:
        w = COST54["w_pos_per_cm"] * (GOAL54["stage_pos_w"] if (goal["needs_face"] and fnow != goal["face"]) else 1.0); h = max(rot - 6.0, 0.0) + w * max(pos - 1.0, 0.0)
    return h + COST54["lost"] * lost + prep + 0.1 * (float(si["J_end"]) - COST54["lost"] * lost)


def hinge_modes(vc, com, com_k, R_k, goal, dnow, route, need_prep, bx, edge_y, fnow):
    """Phase 5.6 --wm-sel hinge: hinge_sel applied to one predicted outcome mode per candidate (rot / pos / staged prep term, + 0.1 J tie-break)."""
    Js, _ = stage_cost54(vc, com, com_k, R_k, np.zeros(len(vc)), goal, dnow, route, need_prep, bx, edge_y, fnow); out = np.zeros(len(vc))
    for i in range(len(vc)):
        c = cost54(com_k[i], R_k[i], goal, fnow); prep = float(Js[i]) - float(c["J"]); rot = float(c["rot"]); pos = float(c["pos_cm"])
        if goal["kind"] in ("yaw", "tilt"):
            h = max(rot - 6.0, 0.0)
        elif goal["kind"] == "pos":
            h = 2.0 * max(pos - 1.0, 0.0) + max(rot - 40.0, 0.0)
        else:
            w = COST54["w_pos_per_cm"] * (GOAL54["stage_pos_w"] if (goal["needs_face"] and fnow != goal["face"]) else 1.0); h = max(rot - 6.0, 0.0) + w * max(pos - 1.0, 0.0)
        out[i] = h + prep + 0.1 * float(c["J"])
    return out


def phys_lost(com_end, com0, edge_y):
    com_end = np.asarray(com_end, float); return bool(abs(com_end[2] - com0[2]) > LOSS54["dz_m"] or com_end[1] < edge_y or np.linalg.norm(com_end[:2]) > LOSS54["xy_max_m"])


def yaw_of(Rg, Rm):
    """Signed rotation about world z that best aligns Rm to Rg (deg)."""
    dR = R.from_matrix(np.asarray(Rg)) * R.from_matrix(np.asarray(Rm)).inv(); rv = dR.as_rotvec(); return float(np.degrees(rv[2])) if abs(rv[2]) > 1e-9 else 0.0


def ok_xy(xy, edge_y, bx):
    if not (WORKSPACE["x"][0] + GOAL54["ws_margin_m"] <= xy[0] <= WORKSPACE["x"][1] - GOAL54["ws_margin_m"] and WORKSPACE["y"][0] + GOAL54["ws_margin_m"] <= xy[1] <= WORKSPACE["y"][1] - GOAL54["ws_margin_m"]):
        return False
    if xy[1] - edge_y < GOAL54["min_edge_m"]:
        return False
    b = bx[0]; c = np.asarray(b["center"], float); h = np.asarray(b["half"], float); yw = float(b.get("yaw", 0.0)); rel = np.array([[np.cos(yw), np.sin(yw)], [-np.sin(yw), np.cos(yw)]]) @ (np.asarray(xy) - c[:2])
    return not (abs(rel[0]) <= h[0] + 0.03 and abs(rel[1]) < GOAL54["rail_clear_m"])          # inside the rail span: keep the COM ≥ 8 cm from the rail centre line


def draw_goal54(task, r, g_rng, com0, R0, obj, bx, edge_y):
    """Frozen goal of (task, root): dict(kind in {yaw, tilt, pos, full}, Rg (Rotation), xy, face, scored_pos, needs_face, ...)."""
    R0r = R0 if isinstance(R0, R) else R.from_matrix(R0)
    def disp(rng_, lo, hi):
        for _ in range(400):
            ang = float(rng_.uniform(0, 2 * np.pi)); dist = float(rng_.uniform(lo, hi)); xy = np.asarray(com0[:2], float) + dist * np.array([np.cos(ang), np.sin(ang)])
            if ok_xy(xy, edge_y, bx):
                return xy, dist, float(np.degrees(ang))
        return None, None, None
    def yaw_goal(rng_):
        y = float(rng_.choice([-1.0, 1.0]) * rng_.uniform(*GOAL54["yaw_deg"])); return y, R.from_euler("z", y, degrees=True) * R0r
    if task == "reorient":
        if r % 2 == 0:
            y, Rg = yaw_goal(g_rng); return dict(kind="yaw", Rg=Rg, xy=np.asarray(com0[:2], float), yaw_deg=y, scored_pos=False, needs_face=False)
        g = M52.draw_goal(g_rng, com0, R0r, obj, bx, edge_y, False)
        return None if g is None else dict(g, kind="tilt", scored_pos=False, needs_face=True)
    if task == "reposition":
        xy, dist, ang = disp(g_rng, *GOAL54["repos_m"]); return None if xy is None else dict(kind="pos", Rg=R0r, xy=xy, dist_m=dist, dir_deg=ang, yaw_deg=0.0, scored_pos=True, needs_face=False)
    if r % 2 == 1:
        g = M52.draw_goal(g_rng, com0, R0r, obj, bx, edge_y, True)
        return None if g is None else dict(g, kind="full", scored_pos=True, needs_face=True)
    y, Rg = yaw_goal(g_rng); xy, dist, ang = disp(g_rng, *GOAL54["repose_m"])
    return None if xy is None else dict(kind="full", Rg=Rg, xy=xy, yaw_deg=y, dist_m=dist, dir_deg=ang, scored_pos=True, needs_face=False)


THIN57 = dict(thin=0.4, tall=1.8, max_draws=20)                                                      # user standard (CLAUDE.md, 2026-11-09)


def thin_rule57(goal, R0, obj):
    """(violates, thin ratio, goal / start rest-height ratio) of the 'stand a thin lying box upright' rule (scripts/v33/bench01_33.py geometry)."""
    V = np.asarray(obj.hull.vertices, float); e = np.sort(np.ptp(V, 0)); thin = float(e[0] / e[2]); R0r = R0 if isinstance(R0, R) else R.from_matrix(R0)
    h0 = float(np.ptp(R0r.apply(V)[:, 2])); hg = float(np.ptp(goal["Rg"].apply(V)[:, 2])); ratio = hg / max(h0, 1e-9)
    return bool(thin < THIN57["thin"] and ratio >= THIN57["tall"]), thin, ratio


def draw_goal57(task, r, g_rng, com0, R0, obj, bx, edge_y):
    """draw_goal54 + thin-box rule: rejected goals are redrawn from the same goal rng; returns (goal or None, info, rule_failed)."""
    info = dict(rejected=0, thin_ratio=None, height_ratio=None); goal = draw_goal54(task, r, g_rng, com0, R0, obj, bx, edge_y)
    while goal is not None:
        bad, thin, ratio = thin_rule57(goal, R0, obj); info.update(thin_ratio=round(thin, 4), height_ratio=round(ratio, 4))
        if not bad:
            return goal, info, False
        info["rejected"] += 1
        if info["rejected"] >= THIN57["max_draws"]:
            return None, info, True
        goal = draw_goal54(task, r, g_rng, com0, R0, obj, bx, edge_y)
    return None, info, False


def cost54(com, Rm, goal, face_now=None, lost=0.0):
    """Task cost of one state (com (3,), Rm (3, 3)). face_now = support face at the DECISION state (orientation-first staging for repose)."""
    rot = float(geodesic_deg(R.from_matrix(np.asarray(Rm)), goal["Rg"])); pos = 100.0 * float(np.linalg.norm(np.asarray(com)[:2] - goal["xy"])) if goal["scored_pos"] else 0.0
    if goal["kind"] in ("yaw", "tilt"):
        J = rot
    elif goal["kind"] == "pos":
        J = COST54["w_pos_per_cm"] * pos + max(rot - GOAL54["loose_rot_deg"], 0.0)
    else:
        w = COST54["w_pos_per_cm"] * (GOAL54["stage_pos_w"] if (goal["needs_face"] and face_now is not None and face_now != goal["face"]) else 1.0); J = rot + w * pos
    return dict(J=J + COST54["lost"] * float(lost), rot=rot, pos_cm=pos)


def success54(fin, goal, lost):
    if lost or fin.get("rot") is None:
        return False
    if goal["kind"] == "pos":
        return fin["pos_cm"] <= SUCCESS54["pos_cm"] and fin["rot"] <= SUCCESS54["loose_rot_deg"]
    return fin["rot"] <= SUCCESS54["rot_deg"] and (not goal["scored_pos"] or fin["pos_cm"] <= SUCCESS54["pos_cm"])


def stage_cost54(cands, com_now, com_end, R_end, p_lost, goal, d, route, need_prep, bx, edge_y, face_now):
    K = len(cands); J = np.zeros(K); rot = np.zeros(K); pos = np.zeros(K); prep = np.zeros(K)
    for i, u in enumerate(cands):
        c = cost54(com_end[i], R_end[i], goal, face_now); rot[i] = c["rot"]; pos[i] = c["pos_cm"]; J[i] = c["J"]; fam = u["family"]
        if need_prep and M52.PREP.get(fam) == route:
            prep[i] = M52.prep_progress_cm(fam, d, com_now, com_end[i], bx, edge_y); J[i] += COST54["w_prep_per_cm"] * (prep[i] - M52.prep_progress_cm(fam, d, com_now, com_now, bx, edge_y))
        J[i] += COST54["lost"] * float(p_lost[i])
    return J, dict(rot=rot, pos=pos, prep=prep)


def limits_of(goal):
    return dict(yaw=LIMITS54["yaw"], tilt=LIMITS54["tilt"], pos=LIMITS54["pos"]).get(goal["kind"]) or (LIMITS54["full_face"] if goal["needs_face"] else LIMITS54["full_yawpos"])


def face_of(Rm):
    return M52.face_of(Rm)


# ---------------------------------------------------------------------------- predictors behind one interface
class Pred52:
    """Phase 5.2 ensemble / Phase 5 DiT (40-tick window end) behind the 5.4 interface."""
    needs_nominal = True; horizon = "window"

    def __init__(self, inner):
        self.inner = inner; self.path = inner.path; self.ckpt = inner.ckpt; self.lat = inner.lat

    def __call__(self, ctx):
        P = self.inner(ctx["st"], ctx["A"], ctx["hraw"], ctx["edge_y"], ctx["desc"]); self.lat = self.inner.lat; return P


FACES55B = ("+c0", "-c0", "+c1", "-c1", "+c2", "-c2")                                             # = scripts/v55b/pc55b.FACES (face-head order)


def load_predictor(spec, seed=0):
    """spec 'ens52:<dir>[:ckpt]' | 'dit:<dir>' | 'p54:<dir>[:ckpt]' (Phase 5.4 models, phase54/model54)."""
    if spec.startswith("dit57:"):                                                                     # mpc57sd: Phase 5.7 DiT outcome model (scripts/v57/dit57.py)
        sys.path.insert(0, "scripts/v57"); import dit57 as D57; return D57.make(spec.split(":", 1)[1])
    if spec.startswith("pc57:"):                                                                      # Phase 5.7 adapter (any MLP width / depth / members)
        sys.path.insert(0, "scripts/v57"); import pc57 as P57; return P57.PC57(spec.split(":")[1])
    if spec.startswith("pc56r:"):                                                                     # Phase 5.6 risk-averse adapter (max member loss probability)
        sys.path.insert(0, "scripts/v56"); import pc56r as PR; return PR.make(spec.split(":")[1])
    if spec.startswith("pc55b:"):
        sys.path.insert(0, "scripts/v55b"); import mpc55b as MB; parts = spec.split(":"); return MB.PCPred(parts[1], float(parts[2]) if len(parts) > 2 else None)
    kind, path = spec.split(":", 1); ck = "best.pt"
    if path.count(":"):
        path, ck = path.rsplit(":", 1)
    if kind == "p54cal":                                                                            # A6: Platt-calibrated loss probability (fitted on development data only; scripts/v54/calib54.py)
        from opportunistic_play.phase54 import model54 as W54
        pr = W54.Predictor54(path, "cpu", ck); c = json.loads((Path(path) / "calib_loss.json").read_text()); pr.calib = (c["a"], c["b"]); return pr
    if kind == "p54win":                                                                            # A2 control: a terminal-head model scored at the 40-tick window
        from opportunistic_play.phase54 import model54 as W54
        return W54.Predictor54(path, "cpu", ck, score="window")
    if kind in ("ens52", "p54"):
        p = Path(path); cfg = torch.load(p / ck if p.is_dir() else p, map_location="cpu", weights_only=False)["cfg"]          # the checkpoint decides the class
        if cfg.get("kind") == "ens54":
            from opportunistic_play.phase54 import model54 as W54
            return W54.Predictor54(path, "cpu", ck)
        return Pred52(M52.Predictor52(path, "cpu", ck))
    if kind == "dit":
        return Pred52(M52.PredictorDiT(path, "cpu", seed=seed))
    if kind == "p54":
        from opportunistic_play.phase54 import model54 as W54
        return W54.Predictor54(path, "cpu", ck)
    raise ValueError(spec)


def make_pool(a, C, m, geom, obj, bx, rng, goal, route, need_prep, face_needed, Rm, com):
    """Candidate pool at one decision state (fixed = Phase 5.2/5.3 pool; full adds edge flips while a face change is needed and post-flip refinement)."""
    PM = int(getattr(a, "pool_mult", 1)); PL = {k_: v_ * PM for k_, v_ in POOL.items()}                  # Phase 5.6 --pool-mult
    w = C.fam_weights(m, obj, bx, None); fams = [x for x in w if w[x] > 0]; pr = np.array([w[x] for x in fams]); pr /= pr.sum(); cands = []; tries = 0
    while len(cands) < PL["k_lib"] and tries < 6 * PL["k_lib"]:
        tries += 1; fam = str(rng.choice(fams, p=pr)); us = C.one(fam, m, geom, obj, bx, rng)
        if us:
            cands.append(dict(us[0], route=None, stage=None, src="lib"))
    adds = [("tpivot", PL["tpivot"])] + ([(M52.ROUTE_FAMS[route][0], PL["route"])] if (route != "table" and need_prep) else []) + ([(M52.ROUTE_FAMS[route][1], PL["route"])] if (route != "table" and face_needed and not need_prep) else [])
    if a.pool == "full" and face_needed:
        adds.append(("eflip5", PL["eflip5"]))
    for fam, n_ in adds:
        got = 0; t2 = 0
        while got < n_ and t2 < 8 * n_:
            t2 += 1; us = C.one(fam, m, geom, obj, bx, rng)
            if us:
                rt = "table" if fam == "tpivot" else ("edge" if fam == "eflip5" else route); stg = 1 if fam in ("tpivot", "seat", "to_edge") else 2; cands.append(dict(us[0], route=rt, stage=stg, src="route" if fam != "eflip5" else "full_eflip")); got += 1
    if a.pool == "full" and not face_needed and goal["kind"] != "tilt":
        yerr = yaw_of(goal["Rg"].as_matrix(), Rm); dxy = np.asarray(goal["xy"], float) - com[:2]; dist = float(np.linalg.norm(dxy))
        if abs(yerr) > (5.0 if a.refine_multi else 10.0):
            got = 0; t2 = 0
            while got < (4 * PM if a.refine_multi else PL["refine_yaw"]) and t2 < 24 * PM:
                t2 += 1; us = C.one("yawarc", m, geom, obj, bx, rng)
                if us and (float(us[0].get("yaw_sign", 1.0)) > 0) == (yerr > 0):
                    cands.append(dict(us[0], route=None, stage=None, src="full_refine")); got += 1
        if goal["scored_pos"] and dist > 0.02 and not a.refine_multi:
            for us in propose38("slide", m, geom, obj, bx, rng, n=PL["refine_slide"], d_w=np.array([dxy[0], dxy[1], 0.0]) / max(dist, 1e-9)):
                cands.append(dict(us, tag="refine_slide", L=float(np.clip(dist, 0.02, 0.12)), route=None, stage=None, src="full_refine"))
        if goal["scored_pos"] and dist > 0.01 and a.refine_multi:
            for sc_ in [float(x) for x in getattr(a, "refine_scales", "0.35,0.6,1.0").split(",")]:   # Phase 5.6 --refine-scales (default = T1)
                for us in propose38("slide", m, geom, obj, bx, rng, n=2 * PM, d_w=np.array([dxy[0], dxy[1], 0.0]) / max(dist, 1e-9)):
                    cands.append(dict(us, tag=f"refine_slide_{sc_}", L=float(np.clip(sc_ * dist, 0.005, 0.12)), route=None, stage=None, src="t1_refine"))
    return cands


def two_step(a, C, env, u, geom, obj, bx, saved, prepared, valid, sim, goal, com_b, com0, edge_y, perm, r, d, k_short=3):
    """Privileged two-macro lookahead (diagnostic, not deployable): shortlist the k_short best first candidates by simulated settled-end stage cost; from
    each one's simulated end state build a fresh pool (same rules) and simulate every second candidate; value = min(first cost, best second cost)."""
    J1 = {i: sim[i]["J_stage"] for i in valid if sim[i].get("J_stage") is not None}; short = sorted(J1, key=J1.get)[:k_short]; vals = {}; info = []
    rng2 = np.random.default_rng(int(hashlib.sha256(f"two_step|{r}|{d}".encode()).hexdigest(), 16) % (2 ** 31))
    for i in short:
        uu = {k: v for k, v in prepared[valid.index(i)][1].items() if k not in ("route", "stage", "src")}; rec, tr, _ = run_prim_full(env, u, geom, obj, bx, uu, saved=to_torch(saved, u.get_state_dict()), log=False)
        m2 = u.measure(); Rm2 = wxyz_to_R(m2["q"]).as_matrix(); com2 = np.asarray(m2["p"], float) + Rm2 @ com_b
        if phys_lost(com2, com0, edge_y):
            vals[i] = J1[i]; info.append(dict(i=int(i), J1=J1[i], J2=None, lost=True)); continue
        f2 = face_of(Rm2); dn2, _ = M52.desc_now(m2, None, obj, bx, edge_y, perm); fn2 = goal["needs_face"] and f2 != goal["face"]; rt2 = M52.route_decision(dn2) if fn2 else "table"; np2 = bool(fn2 and not M52.pre_pivot_ok(rt2, dn2))
        C._in_c = bool(aggregate_pairs(m2)["active"][PI["robot"]]); c2 = make_pool(a, C, m2, geom, obj, bx, rng2, goal, rt2, np2, fn2, Rm2, com2); saved2 = to_np(u.get_state_dict()); best2 = np.inf
        for uu2 in c2:
            pr2 = make_prim({k: v for k, v in uu2.items() if k not in ("route", "stage", "src")}, geom, obj, bx, u); ok2, _ = pr2.prepare(m2)
            if not ok2 or (a.pool == "fixed" and getattr(pr2, "pre_p", None) is None):
                continue
            rec2, tr2, _ = run_prim_full(env, u, geom, obj, bx, {k: v for k, v in uu2.items() if k not in ("route", "stage", "src")}, saved=to_torch(saved2, u.get_state_dict()), log=True)
            if rec2["endpoint"] == "entry_fail" or tr2 is None:
                continue
            q = tr2["cube_q"]; Rk = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix(); ck = tr2["cube_p"] + Rk @ com_b; lo = phys_lost(ck[-1], com0, edge_y)
            J2 = float(stage_cost54([uu2], com2, ck[-1:], Rk[-1:], np.array([float(lo)]), goal, dn2, rt2, np2, bx, edge_y, f2)[0][0]); best2 = min(best2, J2)
        vals[i] = float(min(J1[i], best2)); info.append(dict(i=int(i), J1=J1[i], J2=(None if not np.isfinite(best2) else float(best2)), n2=len(c2)))
    ch = min(vals, key=lambda i: (vals[i], J1[i])); return dict(choice=int(ch), short=info, value=float(vals[ch]))


# ---------------------------------------------------------------------------- on-policy branch store (A1)
def write_branches(a, C, store, env, u, geom, obj, bx, m, com_b, saved, prepared, valid, vc, TRS, sim, pred, P, choice, sel, dec, dnow, goal, fnow, route, need_prep, r, d, rng):
    K = len(valid); Jwm = pred.get("wm"); order = (np.argsort(np.argsort(np.where(np.isfinite(Jwm), Jwm, 1e9))) if Jwm is not None else None); spread = (P["spread"] if P is not None else None)
    faces = [sim[i].get("face_end") for i in valid if sim[i].get("face_end")]; S, admit, parts = store.priority(dnow, spread, (dec.get("regret") or {}).get("wm") if Jwm is not None else (dec.get("regret") or {}).get(a.arm), faces, fnow)
    sid = f"r{r}d{d}"; store.add_state(sid, dnow); i_max = int(valid[int(np.nanargmax(spread))]) if spread is not None and len(spread) else None; sb = (dec.get("sim_best") or {}).get("i")
    mpc = lambda i, js: dict(task=a.task, root=r, decision=d, tag=a.tag, J_stage=js, goal=dict(kind=goal["kind"], q_wxyz=np.asarray(R_to_wxyz(goal["Rg"]), float).round(6).tolist(), xy=np.asarray(goal["xy"], float).round(5).tolist(), scored_pos=goal["scored_pos"], needs_face=goal["needs_face"], face=goal["face"]), face_now=fnow, route=route, need_prep=need_prep, d_now=dec["d_now"], cand=i, S=S, S_parts=parts)
    def ann(uu, i_c):
        return dict(route=uu.get("route"), stage=uu.get("stage"), control=bool(uu.get("control")), source_class="reached", axis_class=dec["cands"][i_c]["axis_class"] if i_c is not None else P52.axis_class(uu, dnow), moment_arm_m=(dec["cands"][i_c]["moment_arm_m"] if i_c is not None else M52.moment_arm(obj, m, uu, bx)), fixture_gap_src=dnow.get("step_gap"), overhang_src=dnow.get("overhang"))
    def face_change(rec, tr):
        q = tr["cube_q"]; Rk = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix(); return bool(face_of(Rk[0]) != face_of(Rk[-1]) and rec.get("effect", {}).get("rest"))
    for j, i in enumerate(valid):
        if j not in TRS:
            continue
        rec, tr = TRS[j]; uu = {k: v for k, v in prepared[j][1].items() if k not in ("src",)}
        flags = dict(selected=bool(i == sel), wm_rank=(int(order[j]) if order is not None else None), sim_best=bool(i == sb), max_spread=bool(i == i_max), random_pick=bool(i == choice.get("random")), perturb_of=None, S=S, admitted=bool(admit), family=uu["family"], src=prepared[j][1].get("src"))
        store.add(dict(rec, face_change=face_change(rec, tr)), tr, uu, sid, d, j, flags, mpc(i, sim[i].get("J_stage")), ann(uu, i))
    if admit and a.perturb > 0:
        rng = np.random.default_rng(int(hashlib.sha256(f"perturb54|{r}|{d}".encode()).hexdigest(), 16) % (2 ** 31))   # independent stream: branch perturbations never change the controller's own candidate pools (15:10)
        C._g_body = wxyz_to_R(m["q"]).inv().apply(np.array([0.0, 0.0, 1.0])); bases = [("wm", choice.get("wm"))] + ([("sim", sb)] if sb is not None and sb != choice.get("wm") else [])
        jj = len(valid)
        for kind, i_b in bases:
            if i_b is None:
                continue
            base = {k: v for k, v in prepared[valid.index(i_b)][1].items() if k not in ("src",)}
            for _ in range(a.perturb):
                v_, pert = C.perturb({k: v for k, v in base.items() if k not in ("route", "stage", "pert", "sib")}, obj, rng); v_ = dict(v_, route=base.get("route"), stage=base.get("stage"), pert=pert)
                rec, tr, _ = run_prim_full(env, u, geom, obj, bx, {k: vv for k, vv in v_.items() if k not in ("route", "stage", "pert")}, saved=to_torch(saved, u.get_state_dict()), log=True)
                if rec["endpoint"] == "entry_fail" or tr is None:
                    continue
                q = tr["cube_q"]; Rk = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix(); ck = tr["cube_p"] + Rk @ com_b; lo = phys_lost(ck[-1], np.asarray(dec["com0"]), M52.P311.EDGE_Y)
                J_true = float(stage_cost54([v_], np.asarray(m["p"], float) + wxyz_to_R(m["q"]).as_matrix() @ com_b, ck[-1:], Rk[-1:], np.array([float(lo)]), goal, dnow, route, need_prep, bx, M52.P311.EDGE_Y, fnow)[0][0])
                flags = dict(selected=False, wm_rank=None, sim_best=False, max_spread=False, random_pick=False, perturb_of=kind, S=S, admitted=True, family=v_["family"], src="perturb")
                store.add(dict(rec, face_change=face_change(rec, tr)), tr, v_, sid, d, jj, flags, mpc(None, J_true), ann(v_, None)); jj += 1
    dec["branch"] = dict(S=S, admitted=bool(admit), parts=parts)


# ---------------------------------------------------------------------------- one trial
def run_root(a, C, models, r, out_dir, start=None):
    f = out_dir / f"root_{r:03d}.json"
    if f.exists():
        return json.loads(f.read_text())
    t_root = time.time(); sc = C.scene5(r); ti = TASKS.index(a.task); rng = np.random.default_rng(sc["seed"] + 311); g_rng = np.random.default_rng(sc["seed"] + 529 + 1000 * ti); sel_rng = np.random.default_rng(sc["seed"] + 5290 + ARMS.index(a.arm))
    P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
    fx8 = np.zeros(8, np.float32); fx8[0] = 1.0; fx8[1:4] = bx[0]["center"]; fx8[4:7] = bx[0]["half"]; fx8[7] = float(bx[0]["yaw"]); edge_y = float(P311.EDGE_Y)
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    store = models.get("store")
    store = store if (store is not None and not store.has_root(r)) else None
    if store is not None:
        store.begin_root(r, dict(root=r, seed=int(sc["seed"]), task=a.task, tag=a.tag))
    wm = models.get("wm"); res = dict(mpc55=MPC54_SHA, exec_protocol=EXEC_PROTOCOL, scene={k: v for k, v in sc.items() if k != 'track'}, root=r, task=a.task, arm=a.arm, tag=a.tag, pool=a.pool, seed=int(sc["seed"]), k=a.k, decisions=[], ticks=0, status="RUNNING", mpc54=MPC54_SHA, mpc52=M52.MPC52_SHA, mpc5=M.MPC5_SHA, exec311=P311.EXEC311_SHA, layout=P52.LAYOUT["sha"], commit=M.commit(), model=(dict(path=wm.path, ckpt=wm.ckpt, kind=type(wm).__name__) if wm is not None else None), cost=COST54, success_rule=SUCCESS54, goal_rule=GOAL54, pool_rule=POOL, risk=a.risk, risk_rule=RISK, loss_rule=LOSS54)
    res["oracle55b"] = a.oracle
    res["system57"] = dict(a.system57)
    LOG = {k: [] for k in ("qpos", "cube_p", "cube_q", "cube_v", "cube_w", "tool_p", "tool_q", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "agg_J", "phase", "decision", "family", "action", "restored", "perturbed")}; REC = {}; SNAP = {}; PERT = set()
    def log_measure(m_, phase_, d_, fam_, restored_=0):
        from opportunistic_play.contacts.extract import contact_tokens, label_modes
        for k, v_ in (("qpos", m_["qpos"]), ("cube_p", m_["p"]), ("cube_q", m_["q"]), ("cube_v", m_["v"]), ("cube_w", m_["w"]), ("tool_p", m_["tool_p"]), ("tool_q", m_["tool_q"]), ("tcp_p", m_["tcp_p"]), ("tcp_q", m_["tcp_q"]), ("tcp_v", m_["tcp_v"]), ("tcp_w", m_["tcp_w"])):
            LOG[k].append(np.asarray(v_, np.float32))
        ag_ = aggregate_pairs(m_); md_, _ = label_modes(None, ag_, m_["w"], M52.DT); LOG["tokens"].append(np.asarray(contact_tokens(ag_, md_), np.float32)); LOG["agg_J"].append(np.asarray(ag_["J"], np.float32)); LOG["phase"].append(phase_); LOG["decision"].append(d_); LOG["family"].append(fam_)
        LOG["action"].append(np.full(7, np.nan, np.float32)); LOG["restored"].append(int(restored_)); LOG["perturbed"].append(int(d_ in PERT))

    def log_arrays(tr, d_, fam_, skip0):
        # per-state alignment: LOG["action"][t] is the native post-reflex command applied at state t (NaN = none yet / final state)
        n_ = len(tr["cube_q"]); acts = np.asarray(tr["action"], np.float32); assert len(acts) == n_ - 1, (len(acts), n_)
        if skip0:
            assert LOG["phase"], "skip0 needs a previously logged state"
            if len(acts):
                LOG["action"][-1] = acts[0]
            LOG["restored"][-1] = 1; LOG["perturbed"][-1] = int(d_ in PERT)
        sl = slice(1 if skip0 else 0, n_)
        for k in ("qpos", "cube_p", "cube_q", "cube_v", "cube_w", "tool_p", "tool_q", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "agg_J", "phase"):
            LOG[k] += list(tr[k][sl])
        LOG["decision"] += [d_] * (n_ - sl.start); LOG["family"] += [fam_] * (n_ - sl.start)
        for t_ in range(sl.start, n_):
            LOG["action"].append(acts[t_] if t_ < len(acts) else np.full(7, np.nan, np.float32)); LOG["restored"].append(int(t_ == 0)); LOG["perturbed"].append(int(d_ in PERT))
    try:
        RG = P5.RootGen5(env, u, u.obj, C.entry, bx, C.T_GT, rng, pose_i=C.sysd["start_pose_index"]); rec_root = None
        if start is not None:                                                                       # teacher continuation from a saved learner state
            u.set_state_dict(to_torch(start["state"], u.get_state_dict())); u.agent.controller.reset(); rec_root = dict(continuation=start.get("source"), tick=int(start.get("ticks", 0)))
        else:
            for _ in range(8):
                rec_root, snap = RG.sample("ordinary", C.a.tool)
                if snap is not None:
                    break
                rec_root = None
        if rec_root is None:
            res.update(status="NO_ROOT"); M.atomic(res, f); return res
        root_state = to_np(u.get_state_dict()); res["root_sha"] = hashlib.sha256(b"".join(np.ascontiguousarray(np.asarray(v_, np.float64).round(7)).tobytes() for _, v_ in sorted(flat_state(root_state).items()))).hexdigest()[:20]
        torch.save(dict(state=root_state, scene_root=r, seed=int(sc["seed"]), task=a.task), out_dir / f"root_{r:03d}_root.pt.tmp"); os.replace(out_dir / f"root_{r:03d}_root.pt.tmp", out_dir / f"root_{r:03d}_root.pt")
        m = u.measure(); obj = u.obj; geom = P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); com_b = np.asarray(models["F"].O["com"][models["oid"]], np.float32); perm = D.canon_perm(obj.hull)[0]
        R0 = wxyz_to_R(m["q"]); com0 = np.asarray(m["p"], float) + R0.as_matrix() @ com_b; rule_failed = False
        if start is None:
            goal, res["goal_rule57"], rule_failed = draw_goal57(a.task, r, g_rng, com0, R0, obj, bx, edge_y)   # Phase 5.7: draw_goal54 + thin-box rule
        else:
            goal = dict(start["goal"])
        if start is not None:
            com0 = np.asarray(start["com0"], float); R0 = wxyz_to_R(start["q0"])                    # the episode's ORIGINAL root (loss rule and face-change reference)
        if rule_failed:
            res.update(status="NO_GOAL_RULE"); M.atomic(res, f); return res
        if goal is None:
            res.update(status="NO_GOAL"); M.atomic(res, f); return res
        goal["face"] = goal.get("face") or face_of(goal["Rg"].as_matrix()); face0 = face_of(R0.as_matrix())
        res["start"] = dict(p=np.asarray(m["p"], float).round(5).tolist(), q=np.asarray(m["q"], float).round(5).tolist(), com=com0.round(5).tolist(), face=face0, root=rec_root)
        res["goal"] = dict(kind=goal["kind"], needs_face=goal["needs_face"], scored_pos=goal["scored_pos"], yaw_deg=goal.get("yaw_deg"), xy=np.asarray(goal["xy"], float).round(5).tolist(), q_wxyz=np.asarray(R_to_wxyz(goal["Rg"]), float).round(6).tolist(), face=goal["face"], tilt_sign=goal.get("tilt_sign"), axis_world=goal.get("axis_world"), dist_m=goal.get("dist_m"))
        H = M.Hist(com_b); H.push_measure(m); c0 = cost54(com0, R0.as_matrix(), goal, face0); res["J0"] = c0; ticks = int(start.get("ticks", 0)) if start is not None else 0; d = 0; lost = False; early = False; prev_agg = None; lim = dict(limits_of(goal)); lim["decisions"] = int(a.max_decisions) if a.max_decisions else lim["decisions"]; lim["cap"] = int(round(lim["cap"] * a.tick_scale)); res["limit"] = dict(lim); res["t1"] = dict(max_decisions=a.max_decisions, refine_multi=a.refine_multi, sel_cost=a.sel_cost); res["p56"] = dict(tick_scale=a.tick_scale, pool_mult=a.pool_mult, wm_sel=a.wm_sel, kin_check=a.kin_check, stop_rot=a.stop_rot, stop_pos=a.stop_pos, refine_scales=a.refine_scales)
        res["goal_pickle"] = f"root_{r:03d}_goal.pt"; torch.save(dict(goal=goal, com0=com0, q0=np.asarray(R_to_wxyz(R0), float), face0=face0), out_dir / f"root_{r:03d}_goal.pt.tmp"); os.replace(out_dir / f"root_{r:03d}_goal.pt.tmp", out_dir / f"root_{r:03d}_goal.pt")
        rec_rng = np.random.default_rng(int(sc["seed"]) + 5591); rec_at = None if a.recover_at is None else (int(rec_rng.integers(0, 3)) if a.recover_at == "rand" else int(a.recover_at)); res["recover_at"] = rec_at
        if start is not None:
            res["continuation"] = dict(source=start.get("source"), ticks_before=int(start.get("ticks", 0)), J_start=cost54(np.asarray(m["p"], float) + wxyz_to_R(m["q"]).as_matrix() @ com_b, wxyz_to_R(m["q"]).as_matrix(), goal, face_of(wxyz_to_R(m["q"]).as_matrix())))
        if a.log:
            log_measure(m, "ROOT", 0, "root")
        while d < lim["decisions"] and ticks < lim["cap"] and not lost:
            m = u.measure(); agg = aggregate_pairs(m); C._in_c = bool(agg["active"][PI["robot"]]); C._u_env = u; Rm = wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"], float) + Rm @ com_b; fnow = face_of(Rm); cur = cost54(com, Rm, goal, fnow)
            dnow, prev_agg = M52.desc_now(m, prev_agg, obj, bx, edge_y, perm); face_needed = goal["needs_face"] and fnow != goal["face"]
            route = M52.route_decision(dnow) if face_needed else "table"; need_prep = bool(face_needed and not M52.pre_pivot_ok(route, dnow))
            if goal["kind"] == "tilt" and route != "table" and need_prep and lim["decisions"] < LIMITS54["tilt_prep"]["decisions"]:
                lim = dict(LIMITS54["tilt_prep"]); lim["decisions"] = int(a.max_decisions) if a.max_decisions else lim["decisions"]; lim["cap"] = int(round(lim["cap"] * a.tick_scale)); res["limit"] = dict(lim, raised_at_decision=d)
            if cur["rot"] <= a.stop_rot * (GOAL54["loose_rot_deg"] / a.stop_rot if goal["kind"] == "pos" else 1.0) and (not goal["scored_pos"] or cur["pos_cm"] <= a.stop_pos):   # Phase 5.6 --stop-rot / --stop-pos (defaults = STOP54)
                early = True; break
            # ---- candidate pool (fixed = 5.2/5.3; full adds edge flips while a face change is needed and refinement proposals afterwards)
            cands = make_pool(a, C, m, geom, obj, bx, rng, goal, route, need_prep, face_needed, Rm, com)
            dec = dict(decision=d, com0=com0.round(5).tolist(), tick=ticks, J_now=cur, in_contact=C._in_c, route=route, need_prep=need_prep, face_needed=face_needed, face_now=fnow, d_now=dict(step_gap=dnow.get("step_gap"), overhang=dnow.get("overhang"), edge_margin=dnow.get("edge_margin"), stable=bool(dnow.get("stable")), support=dnow.get("support_red")), cands=[], wall=None); t_dec = time.time(); prepared = []
            for i, uu in enumerate(cands):
                pr_ = make_prim({k: v for k, v in uu.items() if k not in ("route", "stage", "src")}, geom, obj, bx, u); ok, why = pr_.prepare(m); ma = M52.moment_arm(obj, m, uu, bx); axc = P52.axis_class(uu, dnow)
                if ok and getattr(a, "kin_check", False) and getattr(pr_, "wps", None) and not kin_walk(u, pr_.wps, m):   # Phase 5.6: reject candidates whose approach the arm cannot reach (IK walk; no physics)
                    ok, why = False, "kin_pre"
                c = dict(i=i, family=uu["family"], tag=uu.get("tag", uu["family"]), src=uu["src"], route=uu["route"], stage=uu["stage"], ok=bool(ok), why=why, axis_class=axc, moment_arm_m=ma, nominal=False, u={k: (np.asarray(v, float).round(5).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in uu.items()})
                if ok:
                    has_nom = getattr(pr_, "pre_p", None) is not None
                    if has_nom:
                        A, n_live, ph = M.nominal_commands(pr_, m); c.update(nominal=True, nominal_ticks=int(n_live)); pre_p = np.asarray(pr_.pre_p, np.float32); Rt = pr_.Rt.as_matrix().astype(np.float32)
                    elif a.pool == "full":
                        A = torch.zeros(M52.H41, 7); pre_p = np.asarray(m["tcp_p"], np.float32); Rt = wxyz_to_R(m["tcp_q"]).as_matrix().astype(np.float32)   # macro primitive without a nominal contract (edge flip): token-only candidate
                    else:
                        ok = False; c.update(ok=False, why="no_nominal_contract")
                    if ok:
                        prepared.append((i, uu, A, pre_p, Rt, C52.descriptor_from_proposal(uu, dnow, uu["route"], uu["stage"], ma, axc), has_nom))
                dec["cands"].append(c)
            if wm is not None and getattr(wm, "needs_nominal", True):
                usable = [x for x in prepared if x[6]]
            else:
                usable = prepared
            valid = [x[0] for x in prepared]; dec["counts"] = dict(proposed=len(cands), valid=len(valid))
            if not valid:
                dec["selected"] = None; dec["why"] = "no_valid_candidate"; res["decisions"].append(dec); d += 1; continue
            K = len(prepared); hraw = H.raw(K, "cpu"); A_nom = torch.as_tensor(np.stack([np.asarray(x[2], np.float32) for x in prepared])); st = M.state_tensors(m, com_b, fx8, K, [x[3] for x in prepared], [x[4] for x in prepared], "cpu"); desc = np.stack([x[5] for x in prepared]); vc = [cands[i] for i in valid]; pred = {}
            nom_mask = np.array([x[6] for x in prepared])
            if wm is not None:
                ctx = dict(st=st, A=A_nom, hraw=hraw, edge_y=edge_y, desc=desc, cands=vc, m=m, obj=obj, bx=bx, com_b=com_b, nominal=nom_mask, dnow=dnow, goal=goal)
                P = wm(ctx); pl = np.zeros_like(P["p_lost"]) if a.risk == "mean" else P["p_lost"]; J, parts = stage_cost54(vc, com, P["com"], P["R"], pl, goal, dnow, route, need_prep, bx, edge_y, fnow)
                if "modes" in P:                                                                  # A5 mixture: expected stage cost over the predicted outcome modes
                    pm = P["modes"]["prob"]; Jm = np.stack([stage_cost54(vc, com, P["modes"]["com"][:, k], P["modes"]["R"][:, k], np.zeros(len(vc)), goal, dnow, route, need_prep, bx, edge_y, fnow)[0] for k in range(pm.shape[1])], 1); J = (pm * Jm).sum(1) + COST54["lost"] * pl
                if getattr(a, "wm_sel", "stage") == "hinge":                                       # Phase 5.6: tolerance-aware hinge on each predicted mode
                    if "modes" in P:
                        Hm = np.stack([hinge_modes(vc, com, P["modes"]["com"][:, k], P["modes"]["R"][:, k], goal, dnow, route, need_prep, bx, edge_y, fnow) for k in range(P["modes"]["prob"].shape[1])], 1); J = (P["modes"]["prob"] * Hm).sum(1) + COST54["lost"] * pl
                    else:
                        J = hinge_modes(vc, com, P["com"], P["R"], goal, dnow, route, need_prep, bx, edge_y, fnow) + COST54["lost"] * pl
                if a.risk == "spread":
                    J = J + RISK["lam_spread"] * P["spread"]
                elif a.risk == "cvar" and "members" in P:
                    Jmem = np.stack([stage_cost54(vc, com, P["members"]["com"][i], P["members"]["R"][i], np.zeros(len(vc)), goal, dnow, route, need_prep, bx, edge_y, fnow)[0] for i in range(P["members"]["com"].shape[0])]); kq = max(1, int(np.ceil(RISK["cvar_alpha"] * Jmem.shape[0]))); J = np.sort(Jmem, 0)[-kq:].mean(0) + COST54["lost"] * pl
                elif a.risk == "guard":
                    bad = (np.linalg.norm(P["com"][:, :2] - com[None, :2], axis=1) > RISK["guard_disp_m"]) | (P["p_lost"] > RISK["guard_plost"])
                    if (~bad).any():
                        J = np.where(bad, np.inf, J)
                    dec["guard_filtered"] = int(bad.sum())
                if getattr(wm, "needs_nominal", True):
                    J = np.where(nom_mask, J, np.inf)
                if "risk" in P:
                    J = J + P["risk"]
                pred["wm"] = J
                for j, i in enumerate(valid):
                    dec["cands"][i]["wm"] = dict(J=float(J[j]) if np.isfinite(J[j]) else None, rot=float(parts["rot"][j]), pos=float(parts["pos"][j]), prep=float(parts["prep"][j]), p_lost=float(P["p_lost"][j]), spread=float(P["spread"][j]), face=face_of(P["R"][j]))
            sim = None
            if a.arm in ("sim", "sim2") or a.rank_all:
                saved = to_np(u.get_state_dict()); sim = {}; TRS = {}; com_e = np.zeros((K, 3)); R_e = np.zeros((K, 3, 3)); lost_e = np.zeros(K); rec_arr = dict(win_com=np.zeros((K, 3), np.float32), win_R=np.zeros((K, 3, 3), np.float32), end_com=np.zeros((K, 3), np.float32), end_R=np.zeros((K, 3, 3), np.float32), lost=np.zeros(K, np.float32), T=np.zeros(K, np.int32), t_acq=np.zeros(K, np.int32), te=np.zeros(K, np.int32), ok=np.zeros(K, bool), end_v=np.zeros((K, 3), np.float32), end_w=np.zeros((K, 3), np.float32))
                for j, i in enumerate(valid):
                    uu = {k: v for k, v in prepared[j][1].items() if k not in ("route", "stage", "src")}; rec, tr, _ = run_prim_full(env, u, geom, obj, bx, uu, saved=to_torch(saved, u.get_state_dict()), log=True)
                    if rec["endpoint"] == "entry_fail" or tr is None:
                        sim[i] = dict(J_stage=None, endpoint=rec["endpoint"], why=rec.get("reason")); com_e[j] = com; R_e[j] = Rm; lost_e[j] = 1.0; continue
                    ph = tr["phase"]; nav = np.array([str(p_) == "NAV" for p_ in ph]); T_ = len(ph); t_acq = int(np.argmin(nav)) if not nav.all() else T_ - 1; te = min(t_acq + M52.H41, T_ - 1)
                    q = tr["cube_q"]; Rk = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix(); ck = tr["cube_p"] + Rk @ com_b; lo = phys_lost(ck[-1], com0, edge_y); com_e[j] = ck[-1]; R_e[j] = Rk[-1]; lost_e[j] = float(lo)
                    rec_arr["win_com"][j] = ck[te]; rec_arr["win_R"][j] = Rk[te]; rec_arr["end_com"][j] = ck[-1]; rec_arr["end_R"][j] = Rk[-1]; rec_arr["lost"][j] = float(lo); rec_arr["T"][j] = T_; rec_arr["t_acq"][j] = t_acq; rec_arr["te"][j] = te; rec_arr["ok"][j] = True; rec_arr["end_v"][j] = tr["cube_v"][-1]; rec_arr["end_w"][j] = tr["cube_w"][-1]
                    TRS[j] = (rec, tr); ce = cost54(ck[-1], Rk[-1], goal, fnow, lo); cw_ = cost54(ck[te], Rk[te], goal, fnow, lo and te == T_ - 1); sim[i] = dict(J_end=ce["J"], rot_end=ce["rot"], pos_end=ce["pos_cm"], J_win=cw_["J"], rot_win=cw_["rot"], lost=bool(lo), endpoint=rec["endpoint"], ticks=int(rec["charged"]), face_end=face_of(Rk[-1]), face_win=face_of(Rk[te]), T=T_, te=te)
                u.set_state_dict(to_torch(saved, u.get_state_dict())); u.agent.controller.reset()
                Js, parts = stage_cost54(vc, com, com_e, R_e, lost_e, goal, dnow, route, need_prep, bx, edge_y, fnow)
                for j, i in enumerate(valid):
                    if sim[i].get("endpoint") != "entry_fail" and "J_end" in sim[i]:
                        sim[i]["J_stage"] = float(Js[j])
                    dec["cands"][i]["sim"] = sim[i]
                Jw = np.array([sim[i]["J_stage"] if sim[i].get("J_stage") is not None else np.inf for i in valid])
                if a.sel_cost == "hinge":
                    Jw = np.array([hinge_sel(sim[i], goal, fnow) if sim[i].get("J_stage") is not None else np.inf for i in valid])
                    for j_, i_ in enumerate(valid):
                        dec["cands"][i_].setdefault("sim", {})["J_sel"] = float(Jw[j_]) if np.isfinite(Jw[j_]) else None
                dec["sim_best"] = dict(i=int(valid[int(np.argmin(Jw))]), J_stage=float(Jw.min()), useful=bool(Jw.min() < cur["J"] - 5.0)) if np.isfinite(Jw).any() else None
                if a.record:
                    REC.update({f"d{d}/{k}": v for k, v in rec_arr.items()}); REC.update({f"d{d}/st_{k}": v.numpy() for k, v in st.items() if torch.is_tensor(v)}); REC[f"d{d}/A_nom"] = A_nom.numpy(); REC[f"d{d}/desc"] = desc.astype(np.float32); REC[f"d{d}/valid"] = np.array(valid); REC[f"d{d}/nominal"] = nom_mask; REC[f"d{d}/J_stage"] = Js.astype(np.float32); REC[f"d{d}/m_p"] = np.asarray(m["p"], np.float32); REC[f"d{d}/m_q"] = np.asarray(m["q"], np.float32); REC[f"d{d}/m_v"] = np.asarray(m["v"], np.float32); REC[f"d{d}/m_w"] = np.asarray(m["w"], np.float32); REC[f"d{d}/tcp_p"] = np.asarray(m["tcp_p"], np.float32); REC[f"d{d}/tcp_q"] = np.asarray(m["tcp_q"], np.float32)
                    if hraw is not None:
                        REC.update({f"d{d}/h_{k}": v.numpy() for k, v in hraw.items()})
                    if wm is not None:
                        REC[f"d{d}/J_wm"] = np.asarray(pred["wm"], np.float32)
                    SNAP[d] = saved
            if a.arm == "sim2" and sim is not None and dec.get("sim_best") is not None:
                dec["two_step"] = two_step(a, C, env, u, geom, obj, bx, saved, prepared, valid, sim, goal, com_b, com0, edge_y, perm, r, d); u.set_state_dict(to_torch(saved, u.get_state_dict())); u.agent.controller.reset()
            if a.oracle != "none" and sim is not None and wm is not None and "modes" in P:            # Phase 5.5b privileged: simulated outcome mode, learned within-face pose
                kf = np.array([FACES55B.index(sim[i]["face_end"]) if sim[i].get("face_end") else FACES55B.index(fnow) for i in valid]); ar = np.arange(len(valid))
                pl_o = lost_e if a.oracle == "mode" else np.asarray(P["p_lost"], float); Jo, _ = stage_cost54(vc, com, P["modes"]["com"][ar, kf], P["modes"]["R"][ar, kf], pl_o, goal, dnow, route, need_prep, bx, edge_y, fnow)
                dec["oracle55b"] = dict(kind=a.oracle, J_learned=[float(x) if np.isfinite(x) else None for x in pred["wm"]], J_oracle=[float(x) for x in Jo], face_sim=[FACES55B[k] for k in kf]); pred["wm"] = Jo
            choice = dict(random=int(sel_rng.choice(valid)))
            if dec.get("two_step"):
                choice["sim2"] = int(dec["two_step"]["choice"])
            if "wm" in pred and np.isfinite(pred["wm"]).any():
                choice["wm"] = int(valid[int(np.argmin(pred["wm"]))])
            if sim is not None and dec.get("sim_best") is not None:
                choice["sim"] = dec["sim_best"]["i"]
            sel = choice.get(a.arm, choice["random"]); dec["choice"] = choice; dec["selected"] = int(sel); dec["counts"]["simulated"] = int(len(sim)) if sim is not None else 0
            if rec_at is not None and d == rec_at and sim is not None and dec.get("sim_best") is not None:       # labeled training-only perturbation: a simulated, non-lost, clearly sub-optimal candidate
                best_ = dec["sim_best"]["J_stage"]; bad = [i for i in valid if sim[i].get("J_stage") is not None and not sim[i].get("lost") and sim[i]["J_stage"] >= best_ + 10.0]
                if bad:
                    sel = int(rec_rng.choice(bad)); PERT.add(d); dec["perturbation"] = dict(kind="suboptimal_nonlost", J_stage=float(sim[sel]["J_stage"]), best=float(best_), n_bad=len(bad)); dec["selected"] = int(sel); res["perturbed_at"] = d
            if sim is not None:
                Jd = {i: sim[i]["J_stage"] for i in valid if sim[i].get("J_stage") is not None}
                if Jd:
                    best = min(Jd.values()); dec["regret"] = {k: (float(Jd[v] - best) if v in Jd else None) for k, v in choice.items()}
            if store is not None and sim is not None:
                write_branches(a, C, store, env, u, geom, obj, bx, m, com_b, saved, prepared, valid, vc, TRS, sim, pred, P if wm is not None else None, choice, sel, dec, dnow, goal, fnow, route, need_prep, r, d, rng)
                u.set_state_dict(to_torch(saved, u.get_state_dict())); u.agent.controller.reset()
            saved_exec = saved if sim is not None else to_np(u.get_state_dict())                           # canonical execution (registered 15:05): every executed primitive starts from the restored decision snapshot with a controller reset — the same state from which candidates are simulated
            uu = {k: v for k, v in cands[sel].items() if k not in ("route", "stage", "src")}; rec, tr, end = run_prim_full(env, u, geom, obj, bx, uu, saved=to_torch(saved_exec, u.get_state_dict()), log=True); dec["selected_family"] = uu["family"]; dec["selected_route"] = cands[sel]["route"]; dec["selected_src"] = cands[sel]["src"]
            if rec["endpoint"] == "entry_fail" or tr is None:
                dec["exec"] = dict(endpoint=rec["endpoint"], why=rec.get("reason"), ticks=0); res["decisions"].append(dec); d += 1; continue
            dec["exec"] = dict(endpoint=rec["endpoint"], reason=rec.get("reason"), ticks=int(rec["charged"]), safety=rec.get("safety")); H.push_arrays(tr); ticks += int(rec["charged"]); res["ticks"] = ticks
            if a.log:
                log_arrays(tr, d, uu["family"], skip0=len(LOG["phase"]) > 0)
            m2 = u.measure(); Rm2 = wxyz_to_R(m2["q"]).as_matrix(); com2 = np.asarray(m2["p"], float) + Rm2 @ com_b; dec["J_after"] = cost54(com2, Rm2, goal, fnow); dec["face_after"] = face_of(Rm2)
            if phys_lost(com2, com0, edge_y):
                lost = True; dec["J_after"]["off_table"] = True
            dec["wall"] = round(time.time() - t_dec, 1); res["decisions"].append(dec); d += 1
            print(f"[mpc55x {a.task} {a.tag}] root {r} dec {d} route {route}{'/prep' if need_prep else ''} sel {sel} ({uu['family']}, {cands[sel]['src']}) J {cur['J']:.1f} -> {dec['J_after']['J']:.1f} (rot {dec['J_after']['rot']:.1f} pos {dec['J_after']['pos_cm']:.1f} face {dec['face_after']}) ticks {ticks} regret {dec.get('regret', {}).get(a.arm)} wall {dec['wall']}s", flush=True)
        hold = 0
        if not lost:
            for _ in range(HOLD_TICKS):
                if a.log:
                    LOG["action"][-1] = np.zeros(7, np.float32)
                env.step(torch.zeros(1, 7)); hold += 1
                if a.log:
                    log_measure(u.measure(), "HOLD", d, "hold")
            m3 = u.measure(); Rm3 = wxyz_to_R(m3["q"]).as_matrix(); com3 = np.asarray(m3["p"], float) + Rm3 @ com_b; fin = cost54(com3, Rm3, goal, face_of(Rm3)); fin["face"] = face_of(Rm3); dn, _ = M52.desc_now(m3, None, obj, bx, edge_y, perm); fin["stable"] = bool(dn.get("stable"))
            if phys_lost(com3, com0, edge_y):
                lost = True
        if lost:
            fin = dict(J=COST54["lost"], rot=None, pos_cm=None, face=None, stable=False)
        succ = success54(fin, goal, lost)
        res["termination"] = "success" if succ else ("lost" if lost else ("early_stop_not_held" if early else ("decision_limit" if d >= lim["decisions"] else ("tick_cap" if ticks >= lim["cap"] else "other"))))
        res.update(final=fin, lost=bool(lost), early_stop=bool(early), n_decisions=d, hold_ticks=hold, success=succ, rot_ok=bool(not lost and fin["rot"] is not None and fin["rot"] <= SUCCESS54["rot_deg"]), pos_ok=bool(not lost and fin.get("pos_cm") is not None and (fin["pos_cm"] <= SUCCESS54["pos_cm"] if goal["scored_pos"] else True)),
                   face_change=bool(not lost and fin.get("face") is not None and fin["face"] != face0 and fin.get("stable", True)), goal_face_reached=bool(not lost and fin.get("face") == goal["face"]), routes_selected=[x.get("selected_route") for x in res["decisions"] if x.get("selected") is not None], families_selected=[x.get("selected_family") for x in res["decisions"] if x.get("selected") is not None], status="DONE", wall=round(time.time() - t_root, 1))
        if wm is not None and getattr(wm, "lat", None):
            res["tool_contact_lost_ends"] = sum(1 for x in res["decisions"] if (x.get("exec") or {}).get("endpoint") == "lost"); res["safety_aborts"] = sum(1 for x in res["decisions"] if (x.get("exec") or {}).get("endpoint") == "safety")
            res["latency_s"] = dict(n=len(wm.lat), mean=float(np.mean(wm.lat)), max=float(np.max(wm.lat))); wm.lat.clear() if isinstance(wm.lat, list) else None
    finally:
        env.close()
    if store is not None and res.get("status") == "DONE":
        store.end_root([dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in bx], float(S54.RAIL["height_m"]), C.a.tool, C.grasp["id"], edge_y, extra=dict(task=a.task, goal_kind=res["goal"]["kind"])); res["branches"] = True
    if REC:
        np.savez_compressed(out_dir / f"root_{r:03d}_dec.tmp.npz", **REC); os.replace(out_dir / f"root_{r:03d}_dec.tmp.npz", out_dir / f"root_{r:03d}_dec.npz"); res["record"] = f"root_{r:03d}_dec.npz"
    if SNAP:
        tmp = out_dir / f"root_{r:03d}_snap.pt.tmp"; torch.save(SNAP, tmp); os.replace(tmp, out_dir / f"root_{r:03d}_snap.pt"); res["snapshots"] = f"root_{r:03d}_snap.pt"
    if a.log and LOG["phase"]:
        arr = {k: (np.asarray(v_, np.float32) if k not in ("phase", "family", "decision") else np.asarray(v_)) for k, v_ in LOG.items()}
        np.savez_compressed(out_dir / f"root_{r:03d}_log.tmp.npz", **arr); os.replace(out_dir / f"root_{r:03d}_log.tmp.npz", out_dir / f"root_{r:03d}_log.npz"); res["log"] = f"root_{r:03d}_log.npz"; res["log_ticks"] = int(len(LOG["phase"]))
    M.atomic(res, f); print(f"[mpc55x {a.task} {a.tag}] root {r} {res['status']} success {res.get('success')} face_change {res.get('face_change')} lost {res.get('lost')} final {res.get('final')} decisions {res.get('n_decisions')} ticks {res.get('ticks')} wall {res.get('wall')}s", flush=True); return res


def load_system57(a, split):
    """Phase 5.7: (system dict, grasp dict) for --system / --assets / --grasp; injects a new system into P5.ASSETS["systems"] and records
    a.system57. Defaults return P5.ASSETS["systems"]["B"] and the chosen grasp unchanged."""
    ap_ = Path(a.assets); A = json.loads(ap_.read_text()); assert a.system in A["systems"], f"system {a.system} not in {ap_}"
    for k in ("density", "obj_mu", "table_mu", "tool_mu", "fixture_mu", "scale"):
        assert abs(float(A["physics"][k]) - float(P5.ASSETS["physics"][k])) < 1e-12, f"{ap_}: physics {k} differs from ASSETS_5 (the collector uses ASSETS_5 physics)"
    sysd = A["systems"][a.system]
    if a.system in P5.ASSETS["systems"]:
        assert json.dumps(P5.ASSETS["systems"][a.system], sort_keys=True) == json.dumps(sysd, sort_keys=True), f"system id {a.system} already in ASSETS_5 with different content"
        sysd = P5.ASSETS["systems"][a.system]
    else:
        P5.ASSETS["systems"][a.system] = sysd
    assert sysd["asset"] in split["objects"], f"{sysd['asset']} is not a SPLIT_V3 object"
    gid = a.grasp or A.get("chosen_grasp") or P5.ASSETS["chosen_grasp"]; gid = gid[4:] if gid.startswith("ycb:") else gid
    assert gid in P38.CAT["grasps"], f"grasp {gid} not in the runtime catalogue (CATALOG_35)"
    grasp = P38.CAT["grasps"][gid]; assert grasp.get("id", gid) == gid, (grasp.get("id"), gid)
    ps = pivot_shift57(a.system, sysd["asset"], split)                                               # coordinator decision 2026-11-27: size-scaled pivot shift, non-B systems only
    a.system57 = dict(id=a.system, asset=sysd["asset"], tool=grasp["tool"], grasp_id=gid, grasp_width=grasp["width"], assets_file=str(ap_), assets_sha=hashlib.sha256(ap_.read_bytes()).hexdigest()[:16],
                      mass_kg=sysd["mass_kg"], start_pose_index=sysd["start_pose_index"], thin_rule=THIN57, **ps)
    return sysd, grasp


PIVOT57 = dict(ref_asset="036_wood_block", base_m=0.12, rule="pivot_shift_m = 0.12 x longest hull extent(system) / longest hull extent(036_wood_block); system B unchanged (coordinator, 2026-11-27)")


def pivot_shift57(system, asset, split):
    """Sets mpc52.GOAL['pivot_shift_m'] (the planar reference of face-change goals: COM moved this far along the tilt direction) for non-B systems
    to 0.12 x (longest hull extent of the system's object) / (longest hull extent of the wood block); the same asset gives exactly 0.12.
    System B (the Phase 5.4-5.6 block) is left untouched (bit-identical runs). Returns the record for system57."""
    base = float(M52.GOAL["pivot_shift_m"]); assert base == PIVOT57["base_m"], base
    if system == "B":
        return dict(pivot_shift_m=base, pivot_scale=1.0, pivot_rule="system B: unchanged mpc52 GOAL")
    def longest(a_):
        return float(np.ptp(np.asarray(ObjectModel.from_spec(dict(kind="mesh", asset=a_, name=a_, scale=1.0)).hull.vertices, float), 0).max())
    scale = 1.0 if asset == PIVOT57["ref_asset"] else longest(asset) / longest(PIVOT57["ref_asset"])
    M52.GOAL["pivot_shift_m"] = base * scale if scale != 1.0 else base
    return dict(pivot_shift_m=float(M52.GOAL["pivot_shift_m"]), pivot_scale=float(scale), pivot_rule=PIVOT57["rule"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--task", required=True, choices=TASKS); ap.add_argument("--arm", default="wm", choices=ARMS); ap.add_argument("--tag", default=None); ap.add_argument("--roots", default="50-61"); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=5590); ap.add_argument("--max-decisions", type=int, default=None); ap.add_argument("--refine-multi", action="store_true"); ap.add_argument("--sel-cost", default="stage", choices=["stage", "hinge"]); ap.add_argument("--recover-at", default=None, help="decision index (int) or 'rand' (0-2 drawn per root) for the labeled sub-optimal perturbation"); ap.add_argument("--start", default=None, help="continuation start file(s): glob of *.pt written by the learner rollouts")
    ap.add_argument("--model", default=None, help="ens52:<dir>[:ckpt] | dit:<dir> | p54:<dir>[:ckpt]"); ap.add_argument("--pool", default="fixed", choices=["fixed", "full"]); ap.add_argument("--k", type=int, default=8); ap.add_argument("--rank-all", action="store_true"); ap.add_argument("--oracle", default="none", choices=["none", "face", "mode"]); ap.add_argument("--tick-scale", type=float, default=1.0); ap.add_argument("--pool-mult", type=int, default=1); ap.add_argument("--wm-sel", default="stage", choices=["stage", "hinge"]); ap.add_argument("--kin-check", action="store_true"); ap.add_argument("--stop-rot", type=float, default=8.0); ap.add_argument("--refine-scales", default="0.35,0.6,1.0"); ap.add_argument("--stop-pos", type=float, default=1.5); ap.add_argument("--record", action="store_true"); ap.add_argument("--log", action="store_true"); ap.add_argument("--risk", default="ploss", choices=["mean", "ploss", "spread", "cvar", "guard"]); ap.add_argument("--branch-out", default=None, help="on-policy branch store run dir (needs --rank-all)"); ap.add_argument("--perturb", type=int, default=2)
    ap.add_argument("--system", default="B", help="Phase 5.7: system id of --assets"); ap.add_argument("--assets", default="docs/cross_effector_wm_5/ASSETS_5.json", help="Phase 5.7: system registry"); ap.add_argument("--grasp", default=None, help="Phase 5.7: CATALOG_35 grasp id (default ASSETS chosen_grasp)"); a = ap.parse_args()
    a.tag = a.tag or a.arm; split = json.loads(P38.P31.split_file().read_text()); sysd, grasp = load_system57(a, split)
    ns = argparse.Namespace(asset=sysd["asset"], tool=grasp["tool"], seed=a.seed, pool=30, k=a.k, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, a.system); models = {}; F = C312.feature_builder(); oid = F.add_object(C.spec.get("name"), ObjectModel.from_spec(C.spec)); F._stack(); models["F"] = F; models["oid"] = oid
    if a.model:
        models["wm"] = load_predictor(a.model, a.seed)
    assert a.arm != "wm" or "wm" in models, "arm wm needs --model"
    out_dir = Path(a.out) / a.task / a.tag; out_dir.mkdir(parents=True, exist_ok=True)
    M.atomic(dict(args=vars(a), mpc55=MPC54_SHA, mpc52=M52.MPC52_SHA, layout=P52.LAYOUT, commit=M.commit(), goal=GOAL54, cost=COST54, success=SUCCESS54, stop=STOP54, hold=HOLD_TICKS, limits=LIMITS54, pool=POOL, system=sysd, com_b=np.asarray(F.O["com"][oid], float).round(6).tolist(), system57=a.system57), out_dir / "manifest.json")
    if a.branch_out:
        assert a.rank_all or a.arm == "sim", "--branch-out needs --rank-all"; models["store"] = B54.BranchStore(a.branch_out, dict(object_spec=C.spec, tool=C.a.tool, grasp_id=C.grasp["id"], T_GT=C.grasp["T_GT"], task=a.task, tag=a.tag, model=a.model, pool=a.pool, roots=a.roots, mpc54=MPC54_SHA, layout=P52.LAYOUT["sha"], play_version="54_onpolicy"))
    if a.start:
        import glob as _g
        for fp in sorted(_g.glob(a.start)):
            st_ = torch.load(fp, weights_only=False); run_root(a, C, models, int(st_["cont_id"]), out_dir, start=dict(st_, source=str(fp)))
    else:
        for r in M.parse_roots(a.roots):
            run_root(a, C, models, r, out_dir)
    if a.branch_out:
        models["store"].close(True)
    print("done", flush=True)


if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp", "Phase 5.4 MPC uses decomposed object collision"
    main()
