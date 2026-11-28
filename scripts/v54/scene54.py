"""Phase 5.4 layout (CLAUDE_INSTRUCTIONS_54 §2.2): the Phase 5.2 box / tool / grasp / physics / table / start distribution with ONE change —
the fixture cross-section. The 8 mm × 60 mm step is replaced by a slender rail of 10 mm × 10 mm cross-section at the SAME registered planar
centre (0.09, 0.02) m, yaw 90° (long axis along world y) and length 0.30 m; bottom on the tabletop, top 10 mm above it.
Fixture-local half extents [0.15, 0.005, 0.005] m (local x = long axis); world footprint x ∈ [0.085, 0.095], y ∈ [-0.13, 0.17], z ∈ [0, 0.01].
Import this module BEFORE play52 / play53 / mpc52: it rewrites scene52.LAYOUT in place, so scene52.install() (run by play52 at import) installs
the rail everywhere. Coordinate convention: world frame of the ManiSkill scene (z up, table top z = 0, robot base at -x, table edge y = -0.22);
quaternions wxyz in the simulator, fixture yaw = rotation about +z.
  P39_CTX=p54 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v54/scene54.py validate"""
import argparse, hashlib, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5"); sys.path.insert(0, "scripts/v54")
import scene52 as S52
P5 = S52.P5

RAIL = dict(width_m=0.010, height_m=0.010, length_m=0.30)
_fx = dict(center=[0.09, 0.02, RAIL["height_m"] / 2], half=[RAIL["length_m"] / 2, RAIL["width_m"] / 2, RAIL["height_m"] / 2], yaw=float(np.pi / 2), height_m=RAIL["height_m"], mu=float(P5.ASSETS["physics"]["fixture_mu"]))
LAYOUT54 = dict(version="layout54_v1", fixture=_fx, start_xy=list(P5.XY0), jitter=P5.JITTER, edge_y=-0.22, workspace_x_max=0.18,
                clearances_m=dict(start_face_to_fixture=round(0.09 - 0.005 - (P5.XY0[0] + 0.047), 4), fixture_end_to_table_edge=round(0.02 - 0.15 + 0.22, 4), fixture_far_side_to_workspace_limit=round(0.18 - 0.095, 4)),
                rationale="CLAUDE_INSTRUCTIONS_54 §2.2: same planar centre / yaw / length as layout52_v1, slender 10 mm x 10 mm rail instead of the 60 mm x 8 mm step; nothing else changes",
                supersedes="layout52_v1 (step half [0.15, 0.03, 0.004], centre z 0.004)")
LAYOUT54["sha"] = hashlib.sha256(json.dumps({k: v for k, v in LAYOUT54.items() if k != "sha"}, sort_keys=True).encode()).hexdigest()[:16]
S52.LAYOUT.clear(); S52.LAYOUT.update(LAYOUT54)                                                    # scene52.install() now installs the rail
P5.ASSETS["step"] = dict(P5.ASSETS["step"], height_m=RAIL["height_m"], note="Phase 5.4 rail 10 mm x 10 mm x 0.30 m (layout54_v1)")


def install():
    lay = S52.install(); assert lay["version"] == "layout54_v1", lay["version"]; return lay


def validate(out_dir):
    """Top and oblique renders with metric annotations, start-pose collision check, entry / IK check of one proposal family per route, and a
    contact check: a slide toward the rail must produce a box–rail contact before the box can mount the rail."""
    import torch
    from PIL import Image, ImageDraw, ImageFont
    import importlib.util
    install(); P38 = P5.P38; P39 = P5.P39; P311 = P5.P311; out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    _s = importlib.util.spec_from_file_location("video210b", Path("scripts/v210b/video210b.py")); v = importlib.util.module_from_spec(_s); argv = sys.argv; sys.argv = [sys.argv[0]]; _s.loader.exec_module(v); sys.argv = argv
    sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=540, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f["yaw"], mu=f["mu"]) for i, f in enumerate(sc["fixtures"])]
    bx = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]]
    res = dict(layout=LAYOUT54, scene={k: v for k, v in sc.items() if k != "track"}, views=[], routes={}, checks={}); font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    for name, cam in (("top", ([0.0, -0.05, 0.85], [0.0, -0.03, 0.0])), ("oblique", ([0.40, -0.55, 0.32], [0.04, -0.02, 0.01]))):
        env = P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(1000, 760), cam=cam); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            RG = P5.RootGen5(env, u, u.obj, C.entry, bx, C.T_GT, np.random.default_rng(1), pose_i=sysd["start_pose_index"]); rec, snap = RG.sample("ordinary", ns.tool); m = u.measure()
            im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); img = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(img); pr = lambda x: tuple(np.asarray(v.project(np.asarray(x, float), cam, (1000, 760)), float))
            o = np.array([-0.25, -0.18, 0.0])
            for ax, col, lab in ((np.array([0.08, 0, 0]), (220, 60, 60), "+x"), (np.array([0, 0.08, 0]), (60, 180, 60), "+y"), (np.array([0, 0, 0.08]), (60, 100, 240), "+z")):
                d.line([pr(o), pr(o + ax)], fill=col, width=3); d.text(pr(o + ax * 1.15), lab, font=font, fill=col)
            f = LAYOUT54["fixture"]; c = np.array(f["center"]); box = np.asarray(m["p"], float); x_near = c[0] - f["half"][1]
            ann = [(np.array([-0.4, LAYOUT54["edge_y"], 0.001]), np.array([0.3, LAYOUT54["edge_y"], 0.001]), "table edge y = -0.22 m"),
                   (np.array([box[0] + 0.047, box[1], 0.03]), np.array([x_near, box[1], 0.03]), f"box +x face → rail {100 * (x_near - (box[0] + 0.047)):.1f} cm"),
                   (np.array([c[0], c[1] - f["half"][0], 0.012]), np.array([c[0], LAYOUT54["edge_y"], 0.012]), f"rail end → edge {100 * (c[1] - f['half'][0] - LAYOUT54['edge_y']):.0f} cm"),
                   (np.array([c[0] - 0.005, c[1] + 0.10, 0.0]), np.array([c[0] - 0.005, c[1] + 0.10, 0.010]), "rail 10 mm × 10 mm × 300 mm")]
            for a, b, lab in ann:
                d.line([pr(a), pr(b)], fill=(255, 220, 60), width=2); mid = 0.5 * (np.asarray(a) + np.asarray(b)); d.rectangle([pr(mid)[0] - 2, pr(mid)[1] - 2, pr(mid)[0] + d.textlength(lab, font=font) + 2, pr(mid)[1] + 15], fill=(20, 20, 20)); d.text(pr(mid), lab, font=font, fill=(255, 220, 60))
            d.rectangle([0, 0, 1000, 22], fill=(20, 20, 20)); d.text((8, 4), f"Phase 5.4 layout {LAYOUT54['version']} ({LAYOUT54['sha']}): rail centre (0.09, 0.02) m, yaw 90°, 10×10 mm, 0.30 m long, μ {f['mu']}; box start {np.round(box[:2], 3).tolist()} m", font=font, fill=(255, 255, 255))
            img.save(out / f"layout54_{name}.png"); res["views"].append(str(out / f"layout54_{name}.png"))
            res["start"] = dict(p=box.round(4).tolist(), q=np.asarray(m["q"], float).round(4).tolist(), accepted=bool(rec["accepted"]), contacts=rec.get("contacts"))
            if name == "oblique":
                from opportunistic_play.phase311.exec311 import make_prim, run_prim_full
                from opportunistic_play.contacts.extract import PAIR_IDX as PI
                geom = P311.PhysicalToolGeometry(ns.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); rng = np.random.default_rng(3); C._in_c = False
                for route, fam in (("table_pivot", "tpivot"), ("fixture_transport", "seat"), ("fixture_pivot", "hpivot"), ("edge_transport", "to_edge"), ("yaw", "yawarc"), ("translate", "slide")):
                    oks = []
                    for _ in range(8):
                        us = C.one(fam, m, geom, u.obj, bx, rng)
                        if not us:
                            oks.append("no_proposal"); continue
                        pr_ = make_prim(dict(us[0]), geom, u.obj, bx, u); ok, why = pr_.prepare(m); oks.append("ok" if ok else str(why))
                    res["routes"][route] = dict(family=fam, attempts=oks, entry_ok=sum(x == "ok" for x in oks))
                # contact check: execute seat (transport toward the rail) proposals from the start until one reaches rail contact
                saved = u.get_state_dict(); hits = []
                for _ in range(6):
                    us = C.one("seat", m, geom, u.obj, bx, rng)
                    if not us:
                        continue
                    rec2, tr, end = run_prim_full(env, u, geom, u.obj, bx, dict(us[0]), saved=saved, log=True)
                    step_c = bool(tr is not None and (np.asarray(tr["tokens"])[:, PI["step"], 0] > 0.5).any()); m2 = u.measure(); hits.append(dict(endpoint=rec2["endpoint"], rail_contact=step_c, box_xy=np.asarray(m2["p"][:2], float).round(4).tolist(), box_z=round(float(m2["p"][2]), 4)))
                res["checks"]["seat_to_rail"] = hits; res["checks"]["rail_contact_any"] = any(h["rail_contact"] for h in hits)
        finally:
            env.close()
    (out / "layout54.json").write_text(json.dumps(res, indent=1, default=str)); print(json.dumps(dict(start=res["start"], routes={k: v["entry_ok"] for k, v in res["routes"].items()}, checks=res["checks"]), indent=0, default=str)); return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["validate", "print"]); ap.add_argument("--out", default="results/phase_5_4/registry"); a = ap.parse_args()
    if a.mode == "print":
        print(json.dumps(LAYOUT54, indent=1))
    else:
        validate(a.out)
