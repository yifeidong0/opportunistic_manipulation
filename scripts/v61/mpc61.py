"""Phase 6.1 collection / evaluation runner (EXECUTION_61 §2-§6): wrapper around scripts/v57/mpc57sd.py (imported, never edited) that sets a
per-root scene VARIANT before each root and adds a goal-validity filter. Everything else (privileged teacher with --rank-all, executor,
measured stop, per-tick branch store, records) is the Phase 5.7 runner unchanged.

Per root r of cell (tool, grasp, object) the variant is a pure function of (cell, task, r, source) through a sha256 random stream:
  start   stable rest pose (uniform over SPLIT_V3 rest poses with probability >= 0.02), yaw uniform, planar position by source:
          teacher / coverage: x in [-0.16, 0.04], y in [-0.10, 0.10] m; edge: COM 1-4 cm (+ footprint radius) from the table edge y = -0.22;
          fixture: as teacher, fixture placed 1-3 cm from the footprint (fixture pivots / second tips);
          coverage: the least-visited (rest pose, yaw bin) of the cell (counts passed by the orchestrator in --coverage)
  fixture one of rail10 (10 x 10 mm), rail20 (20 x 20 mm), step8 (60 mm wide x 8 mm), wall40 (10 mm wide x 40 mm tall), all 0.30 m long, or none
          (5 %; parked out of reach at (0.0, 0.60), so the scene has no reachable fixture); pose: centre direction uniform, long side facing
          the object (yaw noise +-30 deg), gap to the object's footprint circle >= 2 cm (fixture source 1-3 cm), whole box on the table
  physics Phase 3.9 ranges (density log-uniform 150-1000 kg/m3, friction object 0.35-0.90, table 0.40-0.80, tool 0.40-0.90, fixture 0.35-0.90);
          training draws inside the held-out region (object friction > 0.80 and density > 700) are redrawn; --phys heldout draws only there
Goal validity (EXECUTION_61 §6): the object's hull at the goal pose resting on the table must not intersect the fixture footprint (2 cm
clearance; low fixtures included), must stay on the table (y > edge + 5 mm) and inside the workspace, and the goal rest pose must be
statically stable (COM projection inside the support polygon of the hull vertices within 3 mm of the lowest, margin 3 mm). Invalid goals are
redrawn from the goal stream (up to 20); otherwise the trial is written as NO_GOAL_RULE with goal_valid61 = false (excluded from rates).
Grasps of Phase 6.1 (docs/cross_effector_wm_6_1/GRASPS_61.json) are injected into the runtime grasp catalogue.
Outputs: the Phase 5.7 files + root_XXX.json["phase61"] (variant, splits, validity) and <out>/<task>/<tag>/variants.jsonl.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src \\
    python scripts/v61/mpc61.py --task repose --roots 10000-10002 --system T01 --assets docs/cross_effector_wm_6_1/ASSETS_61.json \\
      --grasp 043_phillips_screwdriver:g61_0 --source teacher --arm sim --pool full --rank-all --record --branch-out <dir> --out <dir> ..."""
import hashlib, json, os, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v52")
import mpc57sd as M7                                                                               # noqa: E402  (module import only; main() not run)
import scene52 as S52                                                                              # noqa: E402

P5 = M7.P5; P38 = M7.P38
FIXTURES61_V1 = dict(rail10=[0.15, 0.005, 0.005], rail20=[0.15, 0.010, 0.010], step8=[0.15, 0.030, 0.004], wall40=[0.15, 0.005, 0.020])   # until DW1
# Collection v2 (DECISIONS_61 DW1, COLLECTION_V2_61.md): every fixture at most 15 mm tall
FIXTURES61 = dict(rail10=[0.15, 0.005, 0.005], rail15=[0.15, 0.0075, 0.0075], step8=[0.15, 0.030, 0.004], ledge15=[0.15, 0.015, 0.0075])
COLLECTION_VERSION = "v2"
FIXTURES61_LAPTOP = dict(ledge12=[0.15, 0.020, 0.006])   # drawn by the laptop's own low-fixture rule (its D26, 11-28 11:13 until the merge with v2 / v3); kept for reading those data
V2 = dict(large_m=0.07, small_m=0.055, small_edge_clear_m=0.06, medium_edge=(0.03, 0.06), large_edge=(0.01, 0.04), large_prep=(0.06, 0.12), p_prep=0.5,
          fixture_gap=(0.005, 0.02), hpivot_gap_m=0.01, seat_gap_m=0.10, to_edge_margin_m=0.12, n_hpivot=4, n_seat=2, n_to_edge=3)
PHYS61 = dict(density=(150.0, 1000.0), obj_mu=(0.35, 0.90), table_mu=(0.40, 0.80), tool_mu=(0.40, 0.90), fixture_mu=(0.35, 0.90), heldout=dict(obj_mu_gt=0.80, density_gt=700.0))
EDGE_Y = -0.22; P_NONE = 0.05; VALID61 = dict(fix_clear_m=0.02, edge_margin_m=0.005, support_tol_m=0.008, com_margin_m=0.003, max_draws=20)
CUR = {}


def rng_of(*key):
    return np.random.default_rng(int(hashlib.sha256(":".join(map(str, key)).encode()).hexdigest(), 16) % 2 ** 63)


def footprint_radius(obj, q_xyzw):
    V = R.from_quat(q_xyzw).apply(np.asarray(obj.hull.vertices, float)); c = V.mean(0); return float(np.max(np.linalg.norm(V[:, :2] - c[:2], axis=1)))


def min_width(obj, q_xyzw):
    """Smallest planar width (m) of the object's convex hull at orientation q (projection over 90 directions)."""
    V = R.from_quat(q_xyzw).apply(np.asarray(obj.hull.vertices, float))[:, :2]; a = np.linspace(0, np.pi, 90, endpoint=False)
    return float(np.ptp(V @ np.stack([np.cos(a), np.sin(a)]), axis=0).min())


def size_class(w):
    """v2 size class from the smallest planar width: large >= 7 cm (corner can overhang about 2 cm while the COM stays >= 1.5 cm inside the
    edge), small < 5.5 cm, else medium (COLLECTION_V2_61.md §3.3-3.4)."""
    return "large" if w >= V2["large_m"] else ("small" if w < V2["small_m"] else "medium")


def rect_corners(center, half, yaw, pad=0.0):
    c, s = np.cos(yaw), np.sin(yaw); hx, hy = half[0] + pad, half[1] + pad
    return np.array([[center[0] + c * x - s * y, center[1] + s * x + c * y] for x, y in ((hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy))])


def sat_overlap(P, Q):
    """Convex polygons (n, 2), (m, 2): True if they overlap (separating-axis test)."""
    for poly in (P, Q):
        for i in range(len(poly)):
            e = poly[(i + 1) % len(poly)] - poly[i]; n = np.array([-e[1], e[0]])
            if np.linalg.norm(n) < 1e-12:
                continue
            a, b = P @ n, Q @ n
            if a.max() < b.min() or b.max() < a.min():
                return False
    return True


def hull2d(pts):
    from scipy.spatial import ConvexHull
    pts = np.asarray(pts, float)
    try:
        return pts[ConvexHull(pts).vertices]
    except Exception:
        return pts


def draw_variant(cell, task, r, source, poses, obj, phys_mode="train", coverage=None):
    g = rng_of("p61", cell, task, r, source); good = [i for i, p in enumerate(poses) if float(p.get("prob", 1.0)) >= 0.02] or list(range(len(poses)))
    pose_i = int(g.choice(good)); yaw = float(g.uniform(-180, 180))
    if source == "coverage" and coverage:
        cnt = {tuple(map(int, k.split(","))): v for k, v in coverage.items()}; bins = [(i, b) for i in good for b in range(8)]
        lo = min(cnt.get(k, 0) for k in bins); cand = [k for k in bins if cnt.get(k, 0) == lo]; pose_i, yb = cand[int(g.integers(len(cand)))]; yaw = float(-180 + 45 * yb + g.uniform(0, 45))
    q0 = (R.from_euler("z", yaw, degrees=True) * R.from_quat(poses[pose_i]["q_xyzw"])).as_quat(); rad = footprint_radius(obj, q0)
    wmin = min_width(obj, q0); size = size_class(wmin); src = "fixture" if (source == "edge" and size == "small") else source; edge_mode = None   # v2: small objects never edge source
    if src == "edge" and size == "large":
        edge_mode = "prep" if g.uniform() < V2["p_prep"] else "at_edge"; lo, hi = V2["large_prep"] if edge_mode == "prep" else V2["large_edge"]
        xy = np.array([g.uniform(-0.16, 0.04), EDGE_Y + rad + g.uniform(lo, hi)])
    elif src == "edge":
        edge_mode = "medium"; xy = np.array([g.uniform(-0.16, 0.04), EDGE_Y + rad + g.uniform(*V2["medium_edge"])])
    else:
        xy = np.array([g.uniform(-0.16, 0.04), g.uniform(-0.10, 0.10)])
    xy[1] = max(xy[1], EDGE_Y + rad + (V2["small_edge_clear_m"] if size == "small" else 0.01))
    fx = None; kind = "none"
    if g.uniform() >= P_NONE:
        kind = str(g.choice(list(FIXTURES61))); half = FIXTURES61[kind]
        for _ in range(60):
            th = g.uniform(0, 2 * np.pi); gap = g.uniform(*V2["fixture_gap"]) if src == "fixture" else g.uniform(0.02, 0.10)
            yw = th + np.pi / 2 + np.radians(g.uniform(-30, 30)); d = rad + gap + half[1]
            ctr = xy + d * np.array([np.cos(th), np.sin(th)]); cor = rect_corners(ctr, half, yw)
            if cor[:, 1].min() < EDGE_Y + 0.005 or cor[:, 0].max() > 0.30 or cor[:, 0].min() < -0.40 or abs(cor[:, 1]).max() > 0.36:
                continue
            circ = xy + (rad + 0.01) * np.stack([np.cos(np.linspace(0, 2 * np.pi, 24)), np.sin(np.linspace(0, 2 * np.pi, 24))], 1)
            if sat_overlap(cor, circ):
                continue
            fx = dict(kind=kind, center=[float(ctr[0]), float(ctr[1]), float(half[2])], half=list(half), yaw=float(yw)); break
    if fx is None:
        kind = "none"; fx = dict(kind="none", center=[0.0, 0.60, 0.005], half=list(FIXTURES61["rail10"]), yaw=0.0)
    gp = rng_of("p61phys", cell, task, r)
    for _ in range(200):
        lo, hi = PHYS61["density"]; dens = float(np.exp(gp.uniform(np.log(lo), np.log(hi)))); mu = float(gp.uniform(*PHYS61["obj_mu"]))
        held = mu > PHYS61["heldout"]["obj_mu_gt"] and dens > PHYS61["heldout"]["density_gt"]
        if held == (phys_mode == "heldout"):
            break
        if phys_mode == "heldout":
            dens = float(gp.uniform(PHYS61["heldout"]["density_gt"], hi)); mu = float(gp.uniform(PHYS61["heldout"]["obj_mu_gt"], PHYS61["obj_mu"][1])); break
    phys = dict(density=round(dens, 1), obj_mu=round(mu, 3), table_mu=round(float(gp.uniform(*PHYS61["table_mu"])), 3), tool_mu=round(float(gp.uniform(*PHYS61["tool_mu"])), 3),
                fixture_mu=round(float(gp.uniform(*PHYS61["fixture_mu"])), 3), heldout_region=bool(mu > PHYS61["heldout"]["obj_mu_gt"] and dens > PHYS61["heldout"]["density_gt"]))
    return dict(cell=cell, task=task, root=int(r), source=source, source_eff=src, collection_version=COLLECTION_VERSION,
                start=dict(pose_i=pose_i, yaw_deg=round(yaw, 3), xy=[round(float(xy[0]), 5), round(float(xy[1]), 5)], footprint_radius_m=round(rad, 4), min_width_m=round(wmin, 4), size_class=size, edge_mode=edge_mode),
                fixture=fx, physics=phys, phys_mode=phys_mode)


def apply_variant(C, v):
    """Install the variant for the next root: fixture in the scene layout, start pose via RootGen5, physics via play39's per-env hook."""
    f = v["fixture"]; S52.LAYOUT["fixture"] = dict(center=list(f["center"]), half=list(f["half"]), yaw=float(f["yaw"]), height_m=2 * float(f["half"][2]), mu=float(v["physics"]["fixture_mu"]))
    ph = v["physics"]; vol = float(C.sysd["decomposition"]["volume_m3"])
    C.phys5 = dict(version="phase61_dr", obj=dict(density=ph["density"], mu=ph["obj_mu"], scale=1.0, mass=round(ph["density"] * vol, 5), volume_m3=vol, mass_rule="density x decomposition volume", name=C.spec["name"]),
                   table_mu=ph["table_mu"], tool_mu=ph["tool_mu"], fixture_mu=ph["fixture_mu"], geom="geom310_v1")
    CUR["v"] = v


def _ordinary61(self, uniform_face=False):
    s = CUR["v"]["start"]; P = self.entry["poses"]; i = int(s["pose_i"]) % len(P)
    return i, np.array(s["xy"], float), R.from_euler("z", s["yaw_deg"], degrees=True) * R.from_quat(P[i]["q_xyzw"])


P5.RootGen5._ordinary = _ordinary61


def goal_valid(goal, obj, bx, edge_y):
    """(valid, reason) of a goal pose (EXECUTION_61 §6)."""
    from matplotlib.path import Path as MPath
    Rg = goal["Rg"]; V = np.array(obj.hull.vertices, dtype=float); c = Rg.apply(np.array(obj.hull.centroid, dtype=float)); W = Rg.apply(V) - c; W[:, 2] -= W[:, 2].min()
    xy = np.array(goal["xy"], dtype=float)[:2]; fp = hull2d(W[:, :2] + xy)
    if fp[:, 1].min() < edge_y + VALID61["edge_margin_m"]:
        return False, "table_edge"
    if not ok_xy61(xy, edge_y, bx):
        return False, "workspace"
    for b in bx:
        cor = rect_corners(np.array(b["center"], dtype=float)[:2], b["half"], float(b.get("yaw", 0.0)), pad=VALID61["fix_clear_m"])
        if sat_overlap(fp, cor):
            return False, "fixture_overlap"
    sup = W[W[:, 2] < VALID61["support_tol_m"]][:, :2]
    if len(sup) < 3:
        return False, "unstable_point_support"
    com = (Rg.apply(np.array(obj.hull.center_mass, dtype=float)) - c)[:2]; H = hull2d(sup)
    if not MPath(H).contains_point(com):
        return False, "unstable_com_outside_support"
    return True, "ok"


def ok_xy61(xy, edge_y, bx):
    """Phase 6.1 planar goal check: workspace margin and >= 10 cm from the table edge (GOAL54); the Phase 5.4 rail-band rule (COM >= 8 cm
    from the registered rail line) is replaced by the footprint-vs-fixture test of goal_valid, because fixtures are now placed anywhere."""
    W_, G_ = M7.WORKSPACE, M7.GOAL54
    if not (W_["x"][0] + G_["ws_margin_m"] <= xy[0] <= W_["x"][1] - G_["ws_margin_m"] and W_["y"][0] + G_["ws_margin_m"] <= xy[1] <= W_["y"][1] - G_["ws_margin_m"]):
        return False
    return xy[1] - edge_y >= G_["min_edge_m"]


M7.ok_xy = ok_xy61
_load_pred = M7.load_predictor


def load_predictor61(spec, seed=0):
    if spec.startswith("g61:"):
        sys.path.insert(0, "scripts/v61")
        import pred61 as PR61
        return PR61.make(spec, seed)
    return _load_pred(spec, seed)


M7.load_predictor = load_predictor61
_draw57 = M7.draw_goal57


def snap_rest(goal, R0):
    """Nearest statically stable rest orientation (SPLIT_V3 rest pose x yaw) to the drawn goal orientation whose world-down body direction
    differs from the start's (keeps the face change). D23: the Phase 5.2 face goal is a 90 deg tilt about the long horizontal axis, a rest
    pose only for box-like objects."""
    poses = CUR.get("poses") or []; Rg = goal["Rg"].as_matrix(); R0m = (R0 if isinstance(R0, R) else R.from_matrix(R0)).as_matrix(); down0 = R0m.T @ np.array([0, 0, -1.0]); best = None
    for P in poses:
        if float(P.get("prob", 1.0)) < 0.02:
            continue
        Rk = R.from_quat(P["q_xyzw"])
        if np.dot(Rk.inv().apply([0, 0, -1.0]), down0) > 0.9:
            continue
        for psi in np.linspace(-180, 180, 72, endpoint=False):
            Rc = (R.from_euler("z", psi, degrees=True) * Rk).as_matrix(); ang = float(np.degrees(np.arccos(np.clip((np.trace(Rc @ Rg.T) - 1) / 2, -1, 1))))
            if best is None or ang < best[0]:
                best = (ang, Rc)
    if best is None:
        return None
    g = dict(goal); g["Rg"] = R.from_matrix(best[1]); g["snapped61_deg"] = round(best[0], 2); return g


def draw_goal61(task, r, g_rng, com0, R0, obj, bx, edge_y):
    rej = {}
    for _ in range(VALID61["max_draws"]):
        goal, info, rule_failed = _draw57(task, r, g_rng, com0, R0, obj, bx, edge_y)
        if goal is None:
            CUR["goal61"] = dict(valid=False, reason="no_goal_drawn", rejected=rej); return goal, info, rule_failed
        ok, why = goal_valid(goal, obj, bx, edge_y)
        if not ok and why.startswith("unstable") and goal.get("needs_face"):
            g2 = snap_rest(goal, R0)
            if g2 is not None:
                ok2, why2 = goal_valid(g2, obj, bx, edge_y)
                if ok2:
                    CUR["goal61"] = dict(valid=True, reason="ok_snapped_to_rest_pose", snapped_deg=g2["snapped61_deg"], rejected=rej); return g2, info, rule_failed
                why = why2
        if ok:
            CUR["goal61"] = dict(valid=True, reason="ok", rejected=rej); return goal, info, rule_failed
        rej[why] = rej.get(why, 0) + 1
    CUR["goal61"] = dict(valid=False, reason="no_valid_goal", rejected=rej); return None, info, True


M7.draw_goal57 = draw_goal61


def inject_grasps():
    p = Path("docs/cross_effector_wm_6_1/GRASPS_61.json")
    if p.exists():
        for gid, gd in json.loads(p.read_text())["grasps"].items():
            P38.CAT["grasps"][gid] = gd


def install_contact3(n_tool=12, p_incl=0.3, tries=3):
    """Collection / control v3 (DECISIONS_61 DW4, COLLECTION_V3_61.md): (1) tool contact points = the 3 working faces + n_tool points sampled from
    the tool surface (physical_tool.SURFACE_FACES); (2) inclined upper-rim object contacts with probability p_incl (prims38.INCLINED); (3) a
    proposal-time feasibility check: a candidate whose preparation fails (no tool pose, approach from below, ...) is redrawn from the same family up
    to `tries` times (route / stage / src kept; t1 refinement candidates are kept as they are). The teacher still selects by simulated outcome."""
    global COLLECTION_VERSION
    from opportunistic_play.envs import physical_tool as PT
    from opportunistic_play.phase38 import prims38 as PR
    PT.PhysicalToolGeometry.SURFACE_FACES = n_tool; PR.INCLINED = p_incl; COLLECTION_VERSION = "v3"; _pool = M7.make_pool

    def make_pool_f(a, C, m, geom, obj, bx, rng, goal, route, need_prep, face_needed, Rm, com):
        cands = _pool(a, C, m, geom, obj, bx, rng, goal, route, need_prep, face_needed, Rm, com); u_env = C._u_env; st = CUR.setdefault("feas", dict(proposed=0, infeasible=0, redrawn=0))
        ok = lambda uu: M7.make_prim({k: v for k, v in uu.items() if k not in ("route", "stage", "src")}, geom, obj, bx, u_env).prepare(m)[0]
        out = []
        for uu in cands:
            st["proposed"] += 1
            if uu.get("src") == "t1_refine" or ok(uu):
                out.append(uu); continue
            st["infeasible"] += 1; rep_ = None
            for _ in range(tries):
                us = C.one(uu["family"], m, geom, obj, bx, rng)
                if us and ok(us[0]):
                    rep_ = dict(us[0], route=uu.get("route"), stage=uu.get("stage"), src=uu.get("src")); break
            st["redrawn"] += rep_ is not None; out.append(rep_ if rep_ is not None else uu)
        return out
    M7.make_pool = make_pool_f


def install_pool_v2():
    """Collection v2 (DW1), collection only: extra fixture-pivot / push-into-fixture / push-to-edge PROPOSALS from the current geometry
    (fixture gap, edge margin, object width); the teacher still selects by simulated outcome and --rank-all records every candidate."""
    _desc, _pool = M7.M52.desc_now, M7.make_pool

    def desc_now61(*a_, **k_):
        out = _desc(*a_, **k_); CUR["dnow"] = out[0]; return out

    def make_pool61(a, C, m, geom, obj, bx, rng, goal, route, need_prep, face_needed, Rm, com):
        cands = _pool(a, C, m, geom, obj, bx, rng, goal, route, need_prep, face_needed, Rm, com); d = CUR.get("dnow") or {}; adds = []
        sg, em, ov = d.get("step_gap"), d.get("edge_margin"), d.get("overhang") or 0.0
        if bx and sg is not None and sg < V2["hpivot_gap_m"]:
            adds.append(("hpivot", V2["n_hpivot"]))
        elif bx and sg is not None and sg < V2["seat_gap_m"]:
            adds.append(("seat", V2["n_seat"]))
        q = R.from_matrix(np.asarray(Rm, float)).as_quat()
        if em is not None and em < V2["to_edge_margin_m"] and ov <= 0.0 and size_class(min_width(obj, q)) == "large":
            adds.append(("to_edge", V2["n_to_edge"]))
        for fam, n_ in adds:
            got = t2 = 0
            while got < n_ and t2 < 8 * n_:
                t2 += 1; us = C.one(fam, m, geom, obj, bx, rng)
                if us:
                    cands.append(dict(us[0], route="edge" if fam == "to_edge" else "fixture", stage=1 if fam in ("seat", "to_edge") else 2, src="v2_" + fam)); got += 1
        return cands
    M7.M52.desc_now = desc_now61; M7.make_pool = make_pool61


def main():
    import argparse
    sys_argv = sys.argv[1:]; ap = argparse.ArgumentParser(add_help=False, allow_abbrev=False); ap.add_argument("--source", default="teacher"); ap.add_argument("--phys", default="train"); ap.add_argument("--cell", required=True)
    ap.add_argument("--coverage", default=None); ap.add_argument("--splits", default="{}"); ap.add_argument("--pool-rare", action="store_true"); ap.add_argument("--contact3", action="store_true"); x, rest = ap.parse_known_args(sys_argv)
    if x.pool_rare:                                                                                    # collection only (DECISIONS_61 D17): more pivot / flip / route candidates per decision
        M7.POOL.update(tpivot=9, eflip5=5, route=3); install_pool_v2()
    if x.contact3:                                                                                     # collection and control v3 (DW4); after install_pool_v2 so the check covers the v2 proposals too
        install_contact3()
    inject_grasps(); cov = json.loads(Path(x.coverage).read_text()) if x.coverage and Path(x.coverage).exists() else None
    sys.argv = [sys.argv[0]] + rest; orig_run = M7.run_root

    def run_root61(a, C, models, r, out_dir, start=None):
        f = out_dir / f"root_{r:03d}.json"
        if f.exists():
            return json.loads(f.read_text())
        v = draw_variant(x.cell, a.task, r, x.source, C.entry["poses"], C._obj61, x.phys, cov); apply_variant(C, v); CUR.pop("goal61", None); CUR.pop("feas", None); CUR["poses"] = C.entry["poses"]
        res = orig_run(a, C, models, r, out_dir, start)
        import socket
        res["phase61"] = dict(variant=v, goal_validity=CUR.get("goal61"), splits=json.loads(x.splits), runner="mpc61", host=socket.gethostname(), contact3=dict(on=bool(x.contact3), feasibility=CUR.get("feas"))); M7.M.atomic(res, f)
        with open(out_dir / "variants.jsonl", "a") as fh:
            fh.write(json.dumps(dict(root=r, status=res.get("status"), **res["phase61"])) + "\n")
        return res
    M7.run_root = run_root61
    _init = P5.Collector5.__init__

    def init61(self, *a_, **k_):
        _init(self, *a_, **k_)
        from opportunistic_play.objects import ObjectModel
        self._obj61 = ObjectModel.from_spec(self.spec)
    P5.Collector5.__init__ = init61
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    M7.main()


if __name__ == "__main__":
    main()
