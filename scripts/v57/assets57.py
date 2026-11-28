"""Phase 5.7 item 4 (other geometries): asset registry for additional fixed tool-object systems on the Phase 5.4 rail layout. Copy of
scripts/v5/assets5.py (unchanged) with
  * --systems id=asset[:start_rule] (start_rule broad | narrow | index:<k> | opening; default broad). broad = the assets5 track-B rule (largest
    rest footprint, tie-break probability), narrow = smallest footprint among the rest poses whose longest body axis is horizontal (a box on a
    long narrow side), index:<k> = SPLIT_V3 rest pose k, opening = the assets5 track-H container rule;
  * --out (atomic write; refuses docs/cross_effector_wm_5/ASSETS_5.json, which this script never touches);
  * --grasps: grasp ids (CATALOG_35 = the runtime catalogue play38.CAT; 'ycb:' prefix accepted) recorded with their tool entry, the CATALOG_39
    equality check and the tool files (glob from the tool id);
  * per system: thin ratio (thinnest / longest hull extent, the scripts/v33/bench01_33.py rule), hull-vs-pieces centre-of-mass difference
    (the runner's com_b = convex-hull centroid; the simulator uses the decomposition pieces), and the nominal start clearance to the rail and the
    table edge (start pose at the registered start xy, before jitter);
  * --reproduce new=old: assert that system `new` equals ASSETS_5 system `old` in every physical field (asset, extents, decomposition volume and
    pieces, mass, rest poses, start pose); file-hash differences are recorded, not asserted;
  * no contact-sheet render (the assets5 render writes into the Phase 5 figure folders).
Physics, the default tool and the chosen grasp are those of ASSETS_5 (mass = density 575 kg/m3 x decomposition volume). Build serially: the
first call of object_parts builds and caches each decomposition (CoACD for Google Scanned Objects) in results/object_decomp/<asset>.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \\
    python scripts/v57/assets57.py --systems B2=036_wood_block:broad,FB=061_foam_brick:broad --grasps 044_flat_screwdriver:g0 \\
    --out docs/cross_effector_wm_5_7/ASSETS_57.json"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.objdecomp import asset_dir, object_parts, parts_mass_properties
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase310.geom310 import decomp_volume
from opportunistic_play.phase39.dr39 import RANGES
from opportunistic_play.planning.eval28 import object_spec

A5_PATH = Path("docs/cross_effector_wm_5/ASSETS_5.json"); A5 = json.loads(A5_PATH.read_text())
TOOL = A5["tool"]; GRASP = A5["chosen_grasp"]; STEP = A5["step"]
PHYS = dict(density=float(np.mean(RANGES["density"])), obj_mu=float(np.mean(RANGES["obj_mu"])), table_mu=float(np.mean(RANGES["table_mu"])), tool_mu=float(np.mean(RANGES["tool_mu"])), fixture_mu=float(np.mean(RANGES["fixture_mu"])), scale=1.0, rule="centres of the Phase 3.9 dr39 ranges, fixed (no randomisation) for the Phase 5 fixed systems; mass = density x decomposition volume (geom310)")
THIN, TALL = 0.4, 1.8                                                                               # scripts/v33/bench01_33.py (user standard 2026-11-09)
LAYOUT = dict(xy0=(-0.05, -0.05), rail_near_x=0.085, edge_y=-0.22, jitter_xy_m=0.02, jitter_yaw_deg=10.0)   # scene54 rail (centre x 0.09, half width 5 mm), play5 start / jitter
PHYS_KEYS = ("asset", "source", "license", "extents_m", "archived_mass_kg_not_used", "mass_kg", "opening_dir_asset_frame", "start_pose_index", "start_pose", "rest_poses", "asset_dir")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def opening_dir(asset):
    """= scripts/v5/assets5.opening_dir (unchanged)."""
    import trimesh
    from scipy.spatial import ConvexHull
    m = trimesh.load(asset_dir(asset) / "textured.obj", force="mesh", process=True); V = np.asarray(m.vertices) - m.vertices.mean(0); w, U = np.linalg.eigh(np.cov(V.T)); ax = U[:, 2]; t = V @ ax; lo, hi = t.min(), t.max(); f = 0.12 * (hi - lo)
    def area(sel):
        P = V[sel] - np.outer(V[sel] @ ax, ax); B = U[:, :2]; Q = P @ B; return ConvexHull(Q).volume if len(Q) >= 4 else 0.0
    a_hi = area(t > hi - f); a_lo = area(t < lo + f); d = ax if a_hi >= a_lo else -ax; return (d / np.linalg.norm(d)).tolist(), float(max(a_hi, a_lo) / max(1e-9, min(a_hi, a_lo)))


def gid_norm(g):
    return g[4:] if g.startswith("ycb:") else g


def tool_files(tool):
    name = tool.split(":", 1)[1]; tdir = Path("assets/robots/xarm7_xarm_gripper"); out = {str(f.relative_to(tdir)): sha(f) for f in sorted(tdir.glob(f"*{name}*")) if f.is_file()}
    for sub in (f"phys_{name}", f"oplay_ycb_{name}"):
        if (tdir / sub).is_dir():
            out.update({f"{sub}/{f.name}": sha(f) for f in sorted((tdir / sub).iterdir()) if f.is_file() and f.stat().st_size < 200e6})
    return out


def start_index(rule, poses, V):
    foot = lambda i: (poses[i]["foot"][0] * poses[i]["foot"][1] if poses[i]["foot"] else 0)
    if rule == "broad":                                                                             # = assets5 track B
        return max(range(len(poses)), key=lambda i: (foot(i), poses[i]["prob"]))
    if rule == "opening":                                                                           # = assets5 track H
        return max(range(len(poses)), key=lambda i: (poses[i]["opening_up_alignment"] if poses[i]["opening_up_alignment"] is not None else -2, poses[i]["prob"]))
    if rule == "narrow":
        k = int(np.argmax(np.ptp(V, 0))); cand = [i for i in range(len(poses)) if abs(float(poses[i]["down_b"][k])) < 0.5]
        assert cand, "no rest pose with the long axis horizontal"
        return min(cand, key=lambda i: (foot(i), -poses[i]["prob"]))
    if rule.startswith("index:"):
        i = int(rule.split(":", 1)[1]); assert 0 <= i < len(poses), (i, len(poses)); return i
    raise ValueError(rule)


def clearance(V, q_xyzw):
    """Nominal (registered xy, no yaw jitter) and worst-case (xy +-2 cm, yaw +-10 deg) gaps of the start footprint to the rail near face (+x) and
    the table edge (-y), metres; plus the rest height."""
    out = {}
    for tag, yaws, dxy in (("nominal", [0.0], 0.0), ("worst_jitter", np.linspace(-LAYOUT["jitter_yaw_deg"], LAYOUT["jitter_yaw_deg"], 21), LAYOUT["jitter_xy_m"])):
        g_r, g_e = np.inf, np.inf
        for y in yaws:
            W = (R.from_euler("z", y, degrees=True) * R.from_quat(q_xyzw)).apply(V); c = 0.5 * (W.max(0) + W.min(0)); W = W - c
            g_r = min(g_r, LAYOUT["rail_near_x"] - (LAYOUT["xy0"][0] + dxy + W[:, 0].max())); g_e = min(g_e, (LAYOUT["xy0"][1] - dxy + W[:, 1].min()) - LAYOUT["edge_y"])
        out[tag] = dict(rail_gap_m=round(float(g_r), 4), edge_gap_m=round(float(g_e), 4))
    out["rest_height_m"] = round(float(np.ptp(R.from_quat(q_xyzw).apply(V)[:, 2])), 4); return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--systems", required=True, help="comma list id=asset[:start_rule]"); ap.add_argument("--grasps", default="", help="comma list of grasp ids to record")
    ap.add_argument("--out", default="docs/cross_effector_wm_5_7/ASSETS_57.json"); ap.add_argument("--reproduce", default="B2=B", help="new=old: assert system new equals ASSETS_5 system old (physical fields)"); a = ap.parse_args()
    out_p = Path(a.out); assert out_p.resolve() != A5_PATH.resolve(), "assets57 never writes ASSETS_5.json"; out_p.parent.mkdir(parents=True, exist_ok=True)
    S = json.loads(Path("docs/cross_object_2_8b/SPLIT_V3.json").read_text()); C39 = json.loads(Path("docs/cross_effector_wm_3_9/CATALOG_39.json").read_text()); C35 = json.loads(Path("docs/cross_effector_wm_3_5/CATALOG_35.json").read_text())
    out = dict(kind="assets57", created=time.strftime("%Y-%m-%d %H:%M"), script_sha=sha(__file__), assets5_sha=sha(A5_PATH), assets5_created=A5.get("created"), split_v3_sha=sha("docs/cross_object_2_8b/SPLIT_V3.json"), catalog39_sha=C39.get("sha256"), catalog35_sha=C35.get("sha256"),
               tool=TOOL, chosen_grasp=GRASP, physics=PHYS, step=STEP, layout_check=LAYOUT, thin_rule=dict(thin=THIN, tall=TALL, source="scripts/v33/bench01_33.py"), systems={}, args=vars(a))
    assert all(abs(PHYS[k] - A5["physics"][k]) < 1e-12 for k in ("density", "obj_mu", "table_mu", "tool_mu", "fixture_mu", "scale")), "physics differs from ASSETS_5"
    for item in [x for x in a.systems.split(",") if x]:
        key, rest = item.split("=", 1); asset, rule = (rest.split(":", 1) + ["broad"])[:2]
        assert asset in S["objects"], f"{asset} is not in SPLIT_V3 (the collector reads its rest poses there)"
        t0 = time.time(); o = S["objects"][asset]; ad = asset_dir(asset); parts = object_parts(asset); vol = decomp_volume(asset, 1.0); od, nb = opening_dir(asset)
        if rule != "opening":
            od = None                                                                                # solid box: no opening (assets5 track B)
        files = {f.name: sha(f) for f in sorted(ad.iterdir()) if f.suffix in (".obj", ".ply", ".mtl", ".json") and f.stat().st_size < 200e6}; dec = Path(parts["path"]).parent; files.update({f"decomp/{f.name}": sha(f) for f in sorted(dec.iterdir()) if f.is_file()})
        poses = []
        for i, p in enumerate(o["poses"]):
            db = np.asarray(p["down_b"]); up_align = float(-db @ np.asarray(od)) if od else None
            poses.append(dict(index=i, q_xyzw=p["q_xyzw"], down_b=p["down_b"], prob=p["prob"], margin_m=p["margin_m"], com_h=p["com_h"], foot=p.get("foot"), opening_up_alignment=up_align))
        spec = dict(object_spec(S, asset), scale=1.0); obj = ObjectModel.from_spec(spec); V = np.asarray(obj.hull.vertices, float); e = np.sort(np.ptp(V, 0))
        start = start_index(rule, poses, V); mass = round(PHYS["density"] * vol, 5)
        com_h = np.asarray(obj.hull.center_mass, float); com_p = np.asarray(parts_mass_properties(parts["path"], 1.0, mass)["com"], float); dcom = 1000.0 * float(np.linalg.norm(com_h - com_p))
        cl = clearance(V, poses[start]["q_xyzw"])
        out["systems"][key] = dict(asset=asset, role=f"box-like target, {rule} start (assets57)", start_rule=rule, source=o["source"], license=o["license"], family=o.get("family"), split=("train" if asset in S["train"] else "test" if asset in S["test"] else "dev_exposed" if asset in S["dev_exposed"] else "none"),
                                   extents_m=o["extents"], archived_mass_kg_not_used=o["mass"], decomposition=dict(pieces=parts.get("n_parts", parts.get("pieces") and len(parts["pieces"])), volume_m3=vol, meta={k: v for k, v in parts.items() if k not in ("pieces", "path")}),
                                   mass_kg=mass, opening_dir_asset_frame=od, opening_area_ratio=nb, start_pose_index=start, start_pose=poses[start], rest_poses=poses, files=files, asset_dir=str(ad),
                                   hull_extents_m=e.round(5).tolist(), thin_ratio=round(float(e[0] / e[2]), 4), thin_rule_applies=bool(e[0] / e[2] < THIN), com_hull_b=com_h.round(6).tolist(), com_pieces_b=com_p.round(6).tolist(), com_diff_mm=round(dcom, 3), start_clearance=cl, build_s=round(time.time() - t0, 1))
        print(key, asset, "rule", rule, "start", start, "extents", np.round(o["extents"], 4).tolist(), "pieces", out["systems"][key]["decomposition"]["pieces"], "vol %.3e -> mass %.4f kg" % (vol, mass), "thin %.3f" % (e[0] / e[2]), "com diff %.2f mm" % dcom, "clearance", cl, flush=True)
    if a.reproduce:
        new, old = a.reproduce.split("=")
        if new in out["systems"]:
            s1, s0 = out["systems"][new], A5["systems"][old]
            for k in PHYS_KEYS:
                assert json.dumps(s1[k], sort_keys=True) == json.dumps(s0[k], sort_keys=True), f"reproduction {new} vs ASSETS_5 {old}: field {k} differs"
            for k in ("pieces", "volume_m3"):
                assert s1["decomposition"][k] == s0["decomposition"][k], f"decomposition {k} differs"
            m1 = {k: v for k, v in s1["decomposition"]["meta"].items() if k != "build_s"}; m0 = {k: v for k, v in s0["decomposition"]["meta"].items() if k != "build_s"}
            assert m1 == m0, "decomposition meta differs"
            out["reproduction"] = dict(new=new, old=old, physical_fields_equal=True, fields=list(PHYS_KEYS) + ["decomposition.pieces", "decomposition.volume_m3", "decomposition.meta (except build_s)"],
                                       file_hash_diff=sorted(k for k in set(s1["files"]) | set(s0["files"]) if s1["files"].get(k) != s0["files"].get(k)))
            print("reproduction", out["reproduction"], flush=True)
    g = {k: v for k, v in C39["grasps"].items() if v["tool"] == TOOL}; out["tool_entry"] = C39["tools"][TOOL]; out["grasps"] = {k: dict(v, T_GT=v["T_GT"]) for k, v in g.items()}
    out["grasp_choice"] = A5.get("grasp_choice"); out["tool_files"] = {TOOL: tool_files(TOOL)}; out["requested_grasps"] = {}
    for gq in [gid_norm(x) for x in a.grasps.split(",") if x]:
        assert gq in C35["grasps"], f"grasp {gq} not in CATALOG_35 (the runtime catalogue)"
        v = C35["grasps"][gq]; tl = v["tool"]; eq = gq in C39["grasps"] and np.allclose(C39["grasps"][gq]["T_GT"], v["T_GT"])
        out["requested_grasps"][gq] = dict(v, catalog="CATALOG_35", catalog39_equal=bool(eq), tool_entry=C35["tools"][tl])
        if tl not in out["tool_files"]:
            out["tool_files"][tl] = tool_files(tl)
        print("grasp", gq, tl, v["family"], "width %.4f reach %.3f" % (v["width"], v["tip_reach_m"]), "catalog39 equal", eq, "tool files", len(out["tool_files"][tl]), flush=True)
    t = out_p.with_name(out_p.name + ".tmp"); t.write_text(json.dumps(out, indent=1)); os.replace(t, out_p); print(out_p, "written", flush=True)


if __name__ == "__main__":
    main()
