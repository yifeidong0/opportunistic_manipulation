"""Phase 5.7 item 4 checks (no simulation):
  repro  compare a mpc57s trial with its mpc56x reference (decisions, selections, candidate counts, final state, ticks, log arrays)
  smoke  table of the geo_smoke trials: status, success, termination, wall, decisions, simulated candidates per decision, start clearance to the
         rail / table edge (hull of the measured start pose), goal kind / validity (workspace, edge, rail clearance as in mpc56x ok_xy, thin rule)
  PYTHONPATH=src python scripts/v57/geocheck57.py repro <new_root.json> <ref_root.json>
  PYTHONPATH=src python scripts/v57/geocheck57.py smoke results/phase_5_7/geo_smoke [--out results/phase_5_7/analysis/geo_smoke.json]"""
import argparse, glob, json, os, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
RAIL = dict(cx=0.09, cy=0.02, half_len=0.15, half_w=0.005); EDGE_Y = -0.22; WS_MARGIN = 0.04; MIN_EDGE = 0.10; RAIL_CLEAR = 0.08
VOLATILE = ("wall", "latency_s", "mpc55", "mpc54", "commit", "system57", "goal_rule57", "goal_pickle", "log", "log_ticks")


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in VOLATILE}
    if isinstance(x, list):
        return [strip(v) for v in x]
    return x


def repro(new, ref):
    a = json.loads(Path(new).read_text()); b = json.loads(Path(ref).read_text()); sa, sb = strip(a), strip(b); diffs = []
    def walk(x, y, p):
        if type(x) != type(y):
            diffs.append((p, "type")); return
        if isinstance(x, dict):
            for k in sorted(set(x) | set(y)):
                if k not in x or k not in y:
                    diffs.append((f"{p}/{k}", "missing in " + ("new" if k not in x else "ref"))); continue
                walk(x[k], y[k], f"{p}/{k}")
        elif isinstance(x, list):
            if len(x) != len(y):
                diffs.append((p, f"len {len(x)} vs {len(y)}")); return
            for i, (u, v) in enumerate(zip(x, y)):
                walk(u, v, f"{p}[{i}]")
        elif x != y:
            diffs.append((p, f"{x} vs {y}"))
    walk(sa, sb, "")
    out = dict(new=new, ref=ref, n_diff=len(diffs), diffs=diffs[:40], selections_equal=[d.get("selected") for d in a["decisions"]] == [d.get("selected") for d in b["decisions"]],
               final_equal=a.get("final") == b.get("final"), ticks=(a.get("ticks"), b.get("ticks")), n_decisions=(a.get("n_decisions"), b.get("n_decisions")), success=(a.get("success"), b.get("success")))
    la, lb = Path(new).with_name(Path(new).stem + "_log.npz"), Path(ref).with_name(Path(ref).stem + "_log.npz")
    if la.exists() and lb.exists():
        A, B = np.load(la, allow_pickle=True), np.load(lb, allow_pickle=True); out["log_keys_equal"] = sorted(A.files) == sorted(B.files)
        out["log_max_abs_diff"] = {k: (float(np.nanmax(np.abs(A[k].astype(float) - B[k].astype(float)))) if A[k].dtype.kind in "fi" and A[k].shape == B[k].shape else (bool(np.array_equal(A[k], B[k])))) for k in A.files if k in B.files}
    print(json.dumps(out, indent=1)); return out


def footprint(V, p, q_wxyz):
    W = R.from_quat([q_wxyz[1], q_wxyz[2], q_wxyz[3], q_wxyz[0]]).apply(V) + np.asarray(p, float); return W


def rail_gap(W):
    """Planar distance (m) of the object's hull footprint to the rail box (0 = touching / overlapping) and the table-edge margin."""
    rel = W[:, :2] - np.array([RAIL["cx"], RAIL["cy"]]); d = np.maximum(np.abs(rel) - np.array([RAIL["half_w"], RAIL["half_len"]]), 0.0)
    return float(np.linalg.norm(d, axis=1).min()), float(W[:, 1].min() - EDGE_Y)


def smoke(root, out=None):
    from opportunistic_play.objects import ObjectModel
    from opportunistic_play.envs.robot_controller import WORKSPACE
    split = json.loads(Path("docs/cross_object_2_8b/SPLIT_V3.json").read_text()); objs = {}; rows = []
    for f in sorted(glob.glob(f"{root}/*/*/*/root_[0-9][0-9][0-9].json")):
        r = json.loads(Path(f).read_text()); combo = Path(f).parts[-4]; s57 = r.get("system57") or {}; asset = s57.get("asset", "036_wood_block")
        if asset not in objs:
            o = ObjectModel.from_spec(dict(kind="mesh", asset=asset, name=asset, stable=split["objects"][asset]["poses"], scale=1.0)); objs[asset] = np.asarray(o.hull.vertices, float)
        V = objs[asset]; row = dict(combo=combo, task=r["task"], root=r["root"], system=s57.get("id"), grasp=s57.get("grasp_id"), status=r["status"], success=r.get("success"), termination=r.get("termination"), wall_s=r.get("wall"), decisions=r.get("n_decisions"), ticks=r.get("ticks"), lost=r.get("lost"), final=r.get("final"), goal_rule=r.get("goal_rule57"))
        if r.get("start"):
            W = footprint(V, r["start"]["p"], r["start"]["q"]); g, e = rail_gap(W); root_rec = r["start"].get("root") or {}
            row["start"] = dict(rail_gap_m=round(g, 4), edge_margin_m=round(e, 4), z_min_m=round(float(W[:, 2].min()), 4), face=r["start"].get("face"), accepted=root_rec.get("accepted"), root_keys=sorted(root_rec)[:12])
        if r.get("goal"):
            gx = np.asarray(r["goal"]["xy"], float); rel = gx - np.array([RAIL["cx"], RAIL["cy"]])
            ws = bool(WORKSPACE["x"][0] + WS_MARGIN <= gx[0] <= WORKSPACE["x"][1] - WS_MARGIN and WORKSPACE["y"][0] + WS_MARGIN <= gx[1] <= WORKSPACE["y"][1] - WS_MARGIN)
            row["goal"] = dict(kind=r["goal"]["kind"], needs_face=r["goal"]["needs_face"], scored_pos=r["goal"]["scored_pos"], yaw_deg=r["goal"].get("yaw_deg"), dist_m=r["goal"].get("dist_m"), in_workspace=ws, edge_ok=bool(gx[1] - EDGE_Y >= MIN_EDGE),
                               rail_clear_ok=bool(not (abs(rel[1]) <= RAIL["half_len"] + 0.03 and abs(rel[0]) < RAIL_CLEAR)), J0=r.get("J0"))
        decs = r.get("decisions") or []; sim = [d.get("counts", {}).get("simulated", 0) for d in decs]; val = [d.get("counts", {}).get("valid", 0) for d in decs]; prop = [d.get("counts", {}).get("proposed", 0) for d in decs]
        row["per_decision"] = dict(proposed=round(float(np.mean(prop)), 1) if prop else None, valid=round(float(np.mean(val)), 1) if val else None, simulated=round(float(np.mean(sim)), 1) if sim else None, kin_rejects=int(sum(1 for d in decs for c in d.get("cands", []) if c.get("why") == "kin_pre")),
                                 no_valid=int(sum(1 for d in decs if d.get("why") == "no_valid_candidate")), entry_fail_exec=int(sum(1 for d in decs if (d.get("exec") or {}).get("endpoint") == "entry_fail")), s_per_sim=round(float(r["wall"]) / max(1, sum(sim)), 2) if r.get("wall") else None)
        row["families"] = r.get("families_selected"); rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k not in ("final",)}, default=str), flush=True)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True); t = Path(out).with_name(Path(out).name + ".tmp"); t.write_text(json.dumps(rows, indent=1, default=str)); os.replace(t, out)
    return rows


def facegoal(root, out=None, n=20):
    """Face-change goals the runner WOULD draw (mpc52.draw_goal, unchanged) from each combo's measured reorient start state: tilt (orientation-only,
    odd reorient roots) and full-pose (odd repose roots, n goal rngs): thin rule, goal / start rest height, goal face, planar goal validity."""
    for p in ("scripts/v54", "scripts/v52", "scripts/v51", "scripts/v5"):
        sys.path.insert(0, p)
    import scene54  # noqa: F401  (installs the rail layout before mpc52)
    import mpc52 as M52
    from opportunistic_play.objects import ObjectModel
    from opportunistic_play.envs.robot_controller import WORKSPACE
    split = json.loads(Path("docs/cross_object_2_8b/SPLIT_V3.json").read_text()); bx = [dict(center=[0.09, 0.02, 0.005], half=[0.15, 0.005, 0.005], yaw=float(np.pi / 2))]; rows = []
    for f in sorted(glob.glob(f"{root}/*/reorient/*/root_200.json")):
        r = json.loads(Path(f).read_text()); s57 = r.get("system57") or {}; asset = s57.get("asset", "036_wood_block")
        obj = ObjectModel.from_spec(dict(kind="mesh", asset=asset, name=asset, stable=split["objects"][asset]["poses"], scale=1.0)); V = np.asarray(obj.hull.vertices, float); com_b = np.asarray(obj.hull.center_mass, float)
        q = r["start"]["q"]; R0 = R.from_quat([q[1], q[2], q[3], q[0]]); com0 = np.asarray(r["start"]["p"], float) + R0.apply(com_b); e = np.sort(np.ptp(V, 0)); h0 = float(np.ptp(R0.apply(V)[:, 2]))
        row = dict(combo=Path(f).parts[-4], asset=asset, thin=round(float(e[0] / e[2]), 3), start_face=M52.face_of(R0.as_matrix()), start_com=com0.round(3).tolist(), start_h=round(h0, 4))
        for full in (False, True):
            gs = [M52.draw_goal(np.random.default_rng(k), com0, R0, obj, bx, -0.22, full) for k in range(n if full else 1)]; ok = [g for g in gs if g is not None]
            if not ok:
                row["full" if full else "tilt"] = dict(n_none=len(gs)); continue
            hg = [float(np.ptp(g["Rg"].apply(V)[:, 2])) for g in ok]; xy = np.array([np.asarray(g["xy"], float) for g in ok])
            rel = xy - np.array([RAIL["cx"], RAIL["cy"]]); on_rail = np.abs(rel[:, 0]) <= RAIL["half_w"] + 0.5 * float(e[0])
            row["full" if full else "tilt"] = dict(n=len(ok), n_none=len(gs) - len(ok), goal_face=sorted(set(M52.face_of(g["Rg"].as_matrix()) for g in ok)), height_ratio=round(float(np.max(hg)) / h0, 3), thin_rule_violation=bool(e[0] / e[2] < 0.4 and np.max(hg) / h0 >= 1.8),
                                                   tilt_dir=np.round(ok[0]["tilt_dir"], 2).tolist(), goal_xy_first=xy[0].round(3).tolist(), shift_from_start_m=round(float(np.linalg.norm(xy[0] - com0[:2])), 3), goal_x_range=[round(float(xy[:, 0].min()), 3), round(float(xy[:, 0].max()), 3)],
                                                   frac_goal_com_within_half_thickness_of_rail=round(float(on_rail.mean()), 2))
        rows.append(row); print(json.dumps(row), flush=True)
    if out:
        t = Path(out).with_name(Path(out).name + ".tmp"); t.write_text(json.dumps(rows, indent=1)); os.replace(t, out)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["repro", "smoke", "facegoal"]); ap.add_argument("paths", nargs="+"); ap.add_argument("--out", default=None); a = ap.parse_args()
    repro(*a.paths) if a.mode == "repro" else (smoke(a.paths[0], a.out) if a.mode == "smoke" else facegoal(a.paths[0], a.out))
