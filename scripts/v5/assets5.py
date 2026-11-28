"""Phase 5 subphase 5.00 — asset verification (PLAN_5 §3.1, §7 A): records the two target assets (long box 036_wood_block; hollow container
Ecoforms_Plant_Container_QP_Turquoise), the screwdriver tool (ycb:043_phillips_screwdriver) with its full rigid grasp bank and the chosen
grasp transform, the fixed low-step fixture, proposed fixed physics (centres of the Phase 3.9 randomisation ranges; mass = density x
convex-decomposition volume, the Phase 3.10 rule), the stable rest poses of the archived manifest with the opening direction of the container
(boundary loop of the textured scan), and sha256 hashes of every geometry file -> docs/cross_effector_wm_5/ASSETS_5.json. Then renders a
contact sheet: simulator views of both start systems (object on the finite Phase 3.11 table next to the 8 mm step, robot holding the
screwdriver in the chosen grasp) plus flat-shaded views of each object's textured scan and collision decomposition ->
results/phase_5/5.00/contact_sheet.png (copied to docs/cross_effector_wm_5/figures/ and interesting_results/5/5.00/).
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v5/assets5.py [--no-render]"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311"); sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v38")
from opportunistic_play.objdecomp import asset_dir, object_parts
from opportunistic_play.phase310.geom310 import decomp_volume
from opportunistic_play.phase39.dr39 import RANGES

D5 = Path("docs/cross_effector_wm_5"); OUT = Path("results/phase_5/5.00"); TOOL = "ycb:043_phillips_screwdriver"; GRASP = "043_phillips_screwdriver:g0"
ASSETS = dict(B=dict(asset="036_wood_block", role="long box (≈ 1:1:2.26), broad-side start"), H=dict(asset="Ecoforms_Plant_Container_QP_Turquoise", role="hollow container, opening-up start"))
STEP = dict(half=[0.15, 0.03, 0.004], height_m=0.008, yaw=0.0, offset_y=-0.09, note="8 mm low step, 30 cm long, centred 9 cm in -y of the object start (≈ 4–5 cm of free table between the near face and the step)")
PHYS = dict(density=float(np.mean(RANGES["density"])), obj_mu=float(np.mean(RANGES["obj_mu"])), table_mu=float(np.mean(RANGES["table_mu"])), tool_mu=float(np.mean(RANGES["tool_mu"])), fixture_mu=float(np.mean(RANGES["fixture_mu"])), scale=1.0, rule="centres of the Phase 3.9 dr39 ranges, fixed (no randomisation) for the Phase 5 fixed systems; mass = density x decomposition volume (geom310)")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def opening_dir(asset):
    """Opening direction of a hollow container (asset frame, unit): along the principal axis of the textured scan, the end whose cross-section
    (convex-hull area of the vertices within 12 % of the extent at that end) is larger is the rim / opening; a plant pot tapers toward its
    base. Returns (direction, area ratio rim / base); ratio ≈ 1 means no taper (use with care). The earlier open-boundary rule failed on this
    scan (it rested the pot rim-down, RUN_LOG 5.00)."""
    import trimesh
    from scipy.spatial import ConvexHull
    m = trimesh.load(asset_dir(asset) / "textured.obj", force="mesh", process=True); V = np.asarray(m.vertices) - m.vertices.mean(0); w, U = np.linalg.eigh(np.cov(V.T)); ax = U[:, 2]; t = V @ ax; lo, hi = t.min(), t.max(); f = 0.12 * (hi - lo)
    def area(sel):
        P = V[sel] - np.outer(V[sel] @ ax, ax); B = U[:, :2]; Q = P @ B; return ConvexHull(Q).volume if len(Q) >= 4 else 0.0
    a_hi = area(t > hi - f); a_lo = area(t < lo + f); d = ax if a_hi >= a_lo else -ax; return (d / np.linalg.norm(d)).tolist(), float(max(a_hi, a_lo) / max(1e-9, min(a_hi, a_lo)))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--no-render", action="store_true"); a = ap.parse_args(); OUT.mkdir(parents=True, exist_ok=True); (D5 / "figures").mkdir(exist_ok=True)
    S = json.loads(Path("docs/cross_object_2_8b/SPLIT_V3.json").read_text()); C = json.loads(Path("docs/cross_effector_wm_3_9/CATALOG_39.json").read_text()); out = dict(kind="assets5", created=time.strftime("%Y-%m-%d %H:%M"), split_v3_sha=sha("docs/cross_object_2_8b/SPLIT_V3.json"), catalog39_sha=C.get("sha256"), tool=TOOL, chosen_grasp=GRASP, physics=PHYS, step=STEP, systems={})
    for key, d in ASSETS.items():
        asset = d["asset"]; o = S["objects"][asset]; ad = asset_dir(asset); parts = object_parts(asset); vol = decomp_volume(asset, 1.0); od, nb = opening_dir(asset)
        if key == "B":
            od = None                                                                            # solid box: no opening
        files = {f.name: sha(f) for f in sorted(ad.iterdir()) if f.suffix in (".obj", ".ply", ".mtl", ".json") and f.stat().st_size < 200e6}; dec = Path(parts["path"]).parent; files.update({f"decomp/{f.name}": sha(f) for f in sorted(dec.iterdir()) if f.is_file()})
        poses = []
        for i, p in enumerate(o["poses"]):
            db = np.asarray(p["down_b"]); up_align = float(-db @ np.asarray(od)) if od else None
            poses.append(dict(index=i, q_xyzw=p["q_xyzw"], down_b=p["down_b"], prob=p["prob"], margin_m=p["margin_m"], com_h=p["com_h"], foot=p.get("foot"), opening_up_alignment=up_align))
        if key == "B":
            start = max(range(len(poses)), key=lambda i: (poses[i]["foot"][0] * poses[i]["foot"][1] if poses[i]["foot"] else 0, poses[i]["prob"]))
        else:
            start = max(range(len(poses)), key=lambda i: (poses[i]["opening_up_alignment"] if poses[i]["opening_up_alignment"] is not None else -2, poses[i]["prob"]))
        out["systems"][key] = dict(asset=asset, role=d["role"], source=o["source"], license=o["license"], extents_m=o["extents"], archived_mass_kg_not_used=o["mass"], decomposition=dict(pieces=parts.get("n_parts", parts.get("pieces") and len(parts["pieces"])), volume_m3=vol, meta={k: v for k, v in parts.items() if k not in ("pieces", "path")}),
                                   mass_kg=round(PHYS["density"] * vol, 5), opening_dir_asset_frame=od, opening_area_ratio=nb, start_pose_index=start, start_pose=poses[start], rest_poses=poses, files=files, asset_dir=str(ad))
        print(key, asset, "extents", np.round(o["extents"], 4).tolist(), "decomp vol %.2e m3 -> mass %.3f kg" % (vol, PHYS["density"] * vol), "opening", od, "area ratio", nb, "start pose", start, "alignment", poses[start]["opening_up_alignment"], flush=True)
    g = {k: v for k, v in C["grasps"].items() if v["tool"] == TOOL}; out["tool_entry"] = C["tools"][TOOL]; out["grasps"] = {k: dict(v, T_GT=v["T_GT"]) for k, v in g.items()}
    out["grasp_choice"] = dict(id=GRASP, rule="the catalogue's reference grasp of the screwdriver: T-handle family, conventional working end exposed (exposed working 1.0), largest tip reach of the bank (0.185 m), width 35.5 mm; one grasp for both tracks and both architectures; physical validity (mount, workspace, insertion) is tested in 5.03 — alternatives h0 / h4 / g1 (A-handle, tip along the gripper axis) are recorded, not used")
    tdir = Path("assets/robots/xarm7_xarm_gripper"); out["tool_files"] = {str(f.relative_to(tdir)): sha(f) for f in sorted(tdir.glob("*043_phillips_screwdriver*")) if f.is_file()}
    for sub in ("phys_043_phillips_screwdriver", "oplay_ycb_043_phillips_screwdriver"):
        out["tool_files"].update({f"{sub}/{f.name}": sha(f) for f in sorted((tdir / sub).iterdir()) if f.is_file() and f.stat().st_size < 200e6})
    t = D5 / "ASSETS_5.json.tmp"; t.write_text(json.dumps(out, indent=1)); os.replace(t, D5 / "ASSETS_5.json"); print("ASSETS_5.json written", flush=True)
    if a.no_render:
        return
    # ---------------------------------------------------------------- contact sheet
    import torch, trimesh
    from PIL import Image, ImageDraw, ImageFont
    from scipy.spatial.transform import Rotation as R
    from opportunistic_play.reporting.mosaic import Thumb, FONT
    import play311 as P311
    P38 = P311.P38; P39 = P311.P39; make_env = P38.make_rigid_env
    from opportunistic_play.planning.eval28 import object_spec
    grasp = C["grasps"][GRASP]; W, H = 640, 480; tiles = []; fn = ImageFont.truetype(FONT, 14); fs = ImageFont.truetype(FONT, 12)
    for key, sysd in out["systems"].items():
        asset = sysd["asset"]; spec = dict(object_spec(S, asset), scale=1.0, name=f"{asset}@s1.0", mass=sysd["mass_kg"], mu=PHYS["obj_mu"]); P39._cur["phys"] = dict(version="phase5_fixed", obj=dict(density=PHYS["density"], mu=PHYS["obj_mu"], scale=1.0, mass=sysd["mass_kg"], name=spec["name"]), table_mu=PHYS["table_mu"], tool_mu=PHYS["tool_mu"], fixture_mu=PHYS["fixture_mu"])
        xy = [-0.05, -0.05]; fx = [dict(name="fx0", center=[xy[0], xy[1] + STEP["offset_y"], STEP["half"][2]], half=STEP["half"], yaw=STEP["yaw"], mu=PHYS["fixture_mu"])]; cam = [[xy[0] + 0.55, xy[1] - 0.55, 0.42], [xy[0], xy[1], 0.03]]
        env = make_env(TOOL, np.asarray(grasp["T_GT"], float), grasp_width=grasp["width"], tool_collision="coacd", object_spec=spec, fixtures=fx, render=True, render_size=(W, H), cam=cam); u = env.unwrapped
        q = sysd["start_pose"]["q_xyzw"]; u.set_start(np.array([*xy, 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=1)
        for _ in range(10):
            env.step(torch.zeros(1, 7))
        m = u.measure(); im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); tile = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d_ = ImageDraw.Draw(tile)
        d_.text((8, 6), f"track {key}: {asset} on the 8 mm step, screwdriver grasp {GRASP}", font=fn, fill=(20, 20, 20)); d_.text((8, 26), f"object z {float(m['p'][2]):.3f} m, settled, mass {sysd['mass_kg']:.3f} kg (density {PHYS['density']:.0f})", font=fs, fill=(20, 20, 20)); tiles.append(tile)
        sysd["render_check"] = dict(object_p=[float(x) for x in m["p"]], object_q_wxyz=[float(x) for x in m["q"]], tcp_p=[float(x) for x in m["tcp_p"]]); env.close()
        mesh = trimesh.load(asset_dir(asset) / "textured.obj", force="mesh"); hull = trimesh.load(Path(object_parts(asset)["path"]), force="mesh"); Rm = R.from_quat(q).as_matrix()
        th = Image.new("RGB", (W, H), (245, 245, 242)); th.paste(Thumb(mesh, 300).draw(Rm), (10, 60)); th.paste(Thumb(hull, 300).draw(Rm), (330, 60)); dd = ImageDraw.Draw(th); dd.text((10, 8), f"{asset}: textured scan (left) and convex decomposition used for collision (right), start orientation", font=fn, fill=(20, 20, 20))
        dd.text((10, 28), f"extents {np.round(sysd['extents_m'], 3).tolist()} m, decomposition volume {sysd['decomposition']['volume_m3']:.2e} m3, opening dir {np.round(sysd['opening_dir_asset_frame'], 2).tolist() if sysd['opening_dir_asset_frame'] else 'none (watertight)'}", font=fs, fill=(20, 20, 20)); tiles.append(th)
    sheet = Image.new("RGB", (2 * W, 2 * H), (255, 255, 255))
    for i, t_ in enumerate(tiles):
        sheet.paste(t_, ((i % 2) * W, (i // 2) * H))
    sheet.save(OUT / "contact_sheet.png"); (D5 / "figures").mkdir(exist_ok=True); sheet.save(D5 / "figures/contact_sheet_5_00.png"); Path("interesting_results/5/5.00").mkdir(parents=True, exist_ok=True); sheet.save("interesting_results/5/5.00/contact_sheet.png")
    t = D5 / "ASSETS_5.json.tmp"; t.write_text(json.dumps(out, indent=1)); os.replace(t, D5 / "ASSETS_5.json"); print("contact sheet written", flush=True)


if __name__ == "__main__":
    main()
