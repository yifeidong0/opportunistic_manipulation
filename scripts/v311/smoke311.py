"""Phase 3.11 smoke manifest (GATES_311 G1; CLAUDE_INSTRUCTIONS_311 §7). Outcome-blind, rule-based selection of 8 tool-target pairs from the
Phase 3.11 in-domain library (ONTOLOGY_311 split311: ID tools x ID targets) and the finite coverage grid per pair.

Target strata (geometry of the nominal object model; a = largest hull extent):
  broad_box  hull fill >= 0.85 (decomposition volume / hull volume), second extent >= 0.08 m, a > 0.09 m
  tall       some physically stable rest pose has height / largest footprint extent >= 1.2
  small      a <= 0.09 m
  nonconvex  hull fill < 0.6
Two targets per stratum in this order, each the eligible not-yet-chosen ID target with the smallest sha256(asset + ':smoke311').
Tool classes (CATALOG_35 extents, sorted a >= b >= c): thin c / a < 0.15; rounded c / a > 0.7; asymmetric otherwise. Pair i gets class
[thin, rounded, asymmetric][i % 3]: the ID tool of that class with >= 4 CATALOG_39 grasps and the smallest sha256(tool + target + ':smoke311').
Grasps: 4 per pair, greedy farthest-point over (family, station fraction, roll) starting from the tool's reference grasp.
Cells whose goal stands a thin lying box upright (CLAUDE.md rule) are removed and listed.
Grid: up to 4 stable rest faces (largest support polygons) x yaw bins {0, 90, 180, 270} deg as starts; regions round-robin interior / edge /
fixture; goals = every listed face at a uniformly drawn yaw (seeded). Fixture cells: one low box (2/5/8/10 mm round-robin, 14 x 5 cm) 1 cm
from the object on a seeded side away from the edge. Edge cells: lowest-y vertex 1.5 cm inside the edge.
  PYTHONPATH=src python scripts/v311/smoke311.py [--salt :smoke311] [--out docs/cross_effector_wm_3_11/SMOKE311_manifest.json]"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.phase311 import scene311 as S

D = Path("docs/cross_effector_wm_3_11")


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def target_geom(asset):
    from opportunistic_play.objects import ObjectModel
    from opportunistic_play.planning.eval28 import object_spec
    spec = object_spec(S.split(), asset); obj = ObjectModel.from_spec(spec); V = np.asarray(obj.hull.vertices, float); ext = np.sort(np.ptp(V, 0))[::-1]
    meta = json.loads((Path("results/object_decomp") / asset / "meta.json").read_text()) if (Path("results/object_decomp") / asset / "meta.json").exists() else None
    faces = []
    for name, Rr in obj.rest_rotations().items():
        W = Rr.apply(V); z0 = W[:, 2].min(); Hh = float(np.ptp(W[:, 2])); F = float(max(np.ptp(W[:, 0]), np.ptp(W[:, 1]))); P = W[W[:, 2] < z0 + 0.002][:, :2]
        area = 0.0
        if len(P) >= 3:
            try:
                from scipy.spatial import ConvexHull
                area = float(ConvexHull(P).volume)
            except Exception:
                area = 0.0
        faces.append(dict(name=name, q_xyzw=Rr.as_quat().tolist(), height=Hh, footprint=F, support_area=area))
    return obj, dict(asset=asset, ext=ext.tolist(), hull_fill=(meta or {}).get("hull_fill"), faces=faces, tall=bool(any(f["height"] / max(f["footprint"], 1e-6) >= 1.2 for f in faces)))


def tool_class(T):
    e = np.sort(np.asarray(T["extents_m"], float))[::-1]
    return "thin" if e[2] / e[0] < 0.15 else ("rounded" if e[2] / e[0] > 0.7 else "asymmetric")


def diverse_grasps(C39, tool, k=4):
    gs = sorted([g for g in C39["grasps"].values() if g["tool"] == tool], key=lambda g: (not g.get("reference"), g["id"]))
    if not gs:
        return []
    def dist(a, b):
        dr = abs((a["roll_deg"] - b["roll_deg"] + 180) % 360 - 180) / 180.0
        return (a["family"] != b["family"]) * 1.0 + abs(a["station_frac"] - b["station_frac"]) + dr
    out = [gs[0]]
    while len(out) < min(k, len(gs)):
        out.append(max([g for g in gs if g not in out], key=lambda g: min(dist(g, o) for o in out)))
    return [g["id"] for g in out]


def place(obj, q_xyzw, region, rng, k):
    """Origin xy for the object frame so that the COM / edge clearance follows the region rule; fixture box for 'fixture' cells."""
    Rr = R.from_quat(q_xyzw); V = Rr.apply(np.asarray(obj.hull.vertices, float)); comb = Rr.apply(np.asarray(obj.hull.center_mass, float))
    com = np.array([-0.15 + rng.uniform(-0.01, 0.01), 0.05 + rng.uniform(-0.01, 0.01)]); boxes = None
    if region == "edge":
        com = np.array([-0.15 + rng.uniform(-0.01, 0.01), 0.0]); ymin = float(V[:, 1].min()) - comb[1]; com[1] = S.CFG["scene"]["edge_y_m"] + 0.015 - ymin
    origin = com - comb[:2]
    if region == "fixture":
        hgt = [0.002, 0.005, 0.008, 0.010][k % 4]; phi = float(rng.uniform(-np.pi / 2, np.pi / 2)) + np.pi / 2 * 0.0
        phi = float(rng.uniform(0.0, np.pi))                                                       # side with dir_y >= 0: never between the object and the edge
        d = np.array([np.cos(phi), np.sin(phi)]); r_obj = float(((V[:, :2] - comb[:2]) @ d).max()); c = com + (r_obj + 0.01 + 0.025) * d
        boxes = [dict(center=[float(c[0]), float(c[1]), hgt / 2], half=[0.07, 0.025, hgt / 2], yaw=float(phi + np.pi / 2), mu=0.6, height_m=hgt)]
    return origin.tolist(), boxes


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--salt", default=":smoke311"); ap.add_argument("--out", default=str(D / "SMOKE311_manifest.json")); ap.add_argument("--exclude", default=""); ap.add_argument("--yaw-bins", default="0,90,180,270"); ap.add_argument("--no-yaw-only", action="store_true"); a = ap.parse_args(); YB = [int(x) for x in a.yaw_bins.split(",")]
    ONT = json.loads((D / "ONTOLOGY_311.json").read_text()); C35 = json.loads(Path("docs/cross_effector_wm_3_5/CATALOG_35.json").read_text()); C39 = json.loads(Path("docs/cross_effector_wm_3_9/CATALOG_39.json").read_text())
    excl = set(json.loads(Path(a.exclude).read_text())["pairs_targets"]) if a.exclude else set()
    geo = {}; objs = {}
    for asset in ONT["split311"]["targets"]["id"]:
        objs[asset], geo[asset] = target_geom(asset)
    def strata(g):
        e = g["ext"]; hf = g["hull_fill"] if g["hull_fill"] is not None else 1.0
        return dict(broad_box=hf >= 0.85 and e[1] >= 0.08 and e[0] > 0.09, tall=g["tall"], small=e[0] <= 0.09, nonconvex=hf < 0.6)
    chosen = []
    for st in ("broad_box", "tall", "small", "nonconvex"):
        el = sorted([x for x in geo if strata(geo[x])[st] and x not in [c[0] for c in chosen] and x not in excl], key=lambda x: h(x + a.salt))
        chosen += [(x, st) for x in el[:2]]
    tools = {t: C35["tools"][t] for t in ONT["split311"]["tools"]["id"]}; cls = {t: tool_class(T) for t, T in tools.items()}; n_g = {t: sum(g["tool"] == t for g in C39["grasps"].values()) for t in tools}
    pairs = []; rng = np.random.default_rng(int(h(a.salt)[:8], 16)); thin_up = []
    for i, (asset, st) in enumerate(chosen):
        c = ["thin", "rounded", "asymmetric"][i % 3]; el = sorted([t for t in tools if cls[t] == c and n_g[t] >= 4], key=lambda t: h(t + asset + a.salt)); tool = el[0]
        grasps = diverse_grasps(C39, tool, 4); g = geo[asset]; faces = sorted(g["faces"], key=lambda f: -f["support_area"])[:4]; cells = []; k = 0
        for fi, f in enumerate(faces):
            for yb in YB:
                q_s = (R.from_euler("z", yb, degrees=True) * R.from_quat(f["q_xyzw"])).as_quat().tolist(); region = ("interior", "edge", "fixture")[(fi * 4 + yb // 90) % 3]
                origin, boxes = place(objs[asset], q_s, region, rng, k)
                for gj, gf in enumerate(faces):
                    if a.no_yaw_only and gj == fi:
                        continue
                    yg = float(rng.uniform(0, 360)); q_g = R.from_euler("z", yg, degrees=True) * R.from_quat(gf["q_xyzw"])
                    ang = min(float((q_g * (R.from_euler("z", y, degrees=True) * R.from_quat(f["q_xyzw"])).inv()).magnitude()) for y in np.arange(0, 360, 5)); kind = "yaw_only" if gj == fi else ("single_tip" if np.degrees(ang) <= 120 else "multi_tip")
                    cid = f"s311_{i}_{fi}{yb // 90}_{gj}"; G = C39["grasps"][grasps[k % len(grasps)]]
                    if gj != fi and g["ext"][2] / g["ext"][0] < 0.4 and gf["height"] >= 1.8 * f["height"]:
                        thin_up.append(cid); k += 1; continue
                    cells.append(dict(id=cid, pair=i, asset=asset, stratum=st, tool=tool, tool_class=c, grasp_id=G["id"], start_face=f["name"], yaw_bin=yb, region=region, goal_face=gf["name"], goal_yaw_deg=round(yg, 1), kind=kind, min_rot_deg=round(float(np.degrees(ang)), 1),
                                      origin_xy=origin, q_start_xyzw=q_s, q_goal_xyzw=q_g.as_quat().tolist(), p_goal_xy=None, boxes=boxes, entry_k=k, phys=None, tol_deg=30.0, tol_m=0.03, family="reorientation"))
                    k += 1
        pairs.append(dict(pair=i, asset=asset, stratum=st, tool=tool, tool_class=c, grasps=grasps, faces=faces, target_geom=dict(ext=g["ext"], hull_fill=g["hull_fill"], tall=g["tall"]), n_cells=len(cells), cells=cells))
    man = dict(kind="smoke_manifest", version="3.11", salt=a.salt, created=time.strftime("%Y-%m-%d %H:%M %Z"), rule=__doc__.split("\n\n")[0], outcome_blind=True, pairs_targets=[p["asset"] for p in pairs],
               thin_upright_removed=thin_up, thin_upright_rule="CLAUDE.md user standard 2026-11-09: face-change goal, thinnest / longest hull extent < 0.4 and goal rest pose >= 1.8x as tall as the start rest pose",
               counts=dict(pairs=len(pairs), cells=sum(p["n_cells"] for p in pairs), thin_upright_removed=len(thin_up), by_kind={k_: sum(c["kind"] == k_ for p in pairs for c in p["cells"]) for k_ in ("yaw_only", "single_tip", "multi_tip")}, by_region={r: sum(c["region"] == r for p in pairs for c in p["cells"]) for r in ("interior", "edge", "fixture")}), pairs=pairs)
    man["sha256"] = h(json.dumps(dict(man, sha256=None), sort_keys=True, default=str)); out = Path(a.out); tmp = out.with_name(out.name + ".tmp"); tmp.write_text(json.dumps(man, indent=1, default=float)); os.replace(tmp, out)
    for p in pairs:
        print(p["pair"], p["stratum"], p["asset"], "|", p["tool"], p["tool_class"], "| grasps", p["grasps"], "| faces", len(p["faces"]), "cells", p["n_cells"], "ext", np.round(p["target_geom"]["ext"], 3).tolist(), "fill", p["target_geom"]["hull_fill"] and round(p["target_geom"]["hull_fill"], 2))
    print(man["counts"])


if __name__ == "__main__":
    main()
