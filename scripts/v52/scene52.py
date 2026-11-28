"""Phase 5.2 layout (CLAUDE_INSTRUCTIONS_52 §4): the Phase 5 box / tool / grasp / physics / table / 8 mm step geometry with ONE change — the
fixture pose. Registered pose (LAYOUT): the step lies on the interior (+x) side of the canonical start, rotated 90 deg (long axis along y) so
that a fixture-assisted pivot turns the box about a y-parallel axis while a table-edge pivot (edge at y = -0.22) turns it about an
x-parallel axis; 6 cm of free table between the box's +x face and the step at the nominal start, the step's -y end 9 cm inside the table edge,
its far side 6 cm inside the TCP workspace limit (x <= 0.18). `validate` renders a top and an oblique view with axes and measured distances,
checks collision-free placement of the start pose and runs an IK / entry check for one proposal of each route from the canonical start.
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v52/scene52.py validate"""
import argparse, hashlib, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v5"); sys.path.insert(0, "scripts/v51")
import play5 as P5

LAYOUT = dict(version="layout52_v1", fixture=dict(center=[0.09, 0.02, 0.004], half=list(P5.ASSETS["step"]["half"]), yaw=float(np.pi / 2), height_m=P5.ASSETS["step"]["height_m"], mu=float(P5.ASSETS["physics"]["fixture_mu"])),
              start_xy=list(P5.XY0), jitter=P5.JITTER, edge_y=-0.22, workspace_x_max=0.18,
              clearances_m=dict(start_face_to_fixture=0.063, fixture_end_to_table_edge=0.09, fixture_far_side_to_workspace_limit=0.06, fixture_to_start_jitter_min=0.043),
              rationale="interior side (+x) of the start, long axis along y: fixture-pivot axis || y, table-edge-pivot axis || x (edge at y = -0.22); table-pivot anywhere; the three route workspaces are separable and simultaneously reachable (TCP box x <= 0.18)")
LAYOUT["sha"] = hashlib.sha256(json.dumps(LAYOUT, sort_keys=True).encode()).hexdigest()[:16]


def fixtures52():
    f = LAYOUT["fixture"]; return [dict(center=list(f["center"]), half=list(f["half"]), yaw=float(f["yaw"]), mu=float(f["mu"]))]


def install():
    """Make play5's scene builder use the Phase 5.2 fixture pose (process-local)."""
    P5.ASSETS["step"] = dict(P5.ASSETS["step"], half=LAYOUT["fixture"]["half"], yaw=LAYOUT["fixture"]["yaw"], offset_y=LAYOUT["fixture"]["center"][1] - P5.XY0[1], center52=LAYOUT["fixture"]["center"], layout=LAYOUT["version"])
    _scene5 = P5.Collector5.scene5

    def scene52(self, i):
        sc = _scene5(self, i); f = LAYOUT["fixture"]; sc["fixtures"] = [dict(center=list(f["center"]), half=list(f["half"]), yaw=float(f["yaw"]), mu=float(f["mu"]))]; sc["arrangement"] = "phase52_interior_step"; sc["layout52"] = LAYOUT["sha"]; sc["edge_y"] = LAYOUT["edge_y"]; return sc
    P5.Collector5.scene5 = scene52; return LAYOUT


def validate(out_dir):
    import torch
    from PIL import Image, ImageDraw, ImageFont
    import importlib.util
    install(); P41 = P5.P41; P311 = P5.P311; P38 = P5.P38; P39 = P5.P39; out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    _s = importlib.util.spec_from_file_location("video210b", Path("scripts/v210b/video210b.py")); v = importlib.util.module_from_spec(_s); argv = sys.argv; sys.argv = [sys.argv[0]]; _s.loader.exec_module(v); sys.argv = argv
    sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=520, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f["yaw"], mu=f["mu"]) for i, f in enumerate(sc["fixtures"])]
    res = dict(layout=LAYOUT, scene=sc, views=[], routes={}); font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    for name, cam in (("top", ([-0.02, -0.09, 0.95], [-0.02, -0.05, 0.0])), ("oblique", ([0.45, -0.60, 0.50], [0.0, -0.05, 0.02]))):
        env = P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(900, 680), cam=cam); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            RG = P5.RootGen5(env, u, u.obj, C.entry, C.bx if hasattr(C, "bx") else [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]], C.T_GT, np.random.default_rng(1), pose_i=sysd["start_pose_index"]); rec, snap = RG.sample("ordinary", ns.tool); m = u.measure()
            im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); img = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(img); pr = lambda x: tuple(np.asarray(v.project(np.asarray(x, float), cam, (900, 680)), float))
            o = np.array([-0.30, -0.20, 0.0])
            for ax, col, lab in ((np.array([0.1, 0, 0]), (220, 60, 60), "+x"), (np.array([0, 0.1, 0]), (60, 180, 60), "+y"), (np.array([0, 0, 0.1]), (60, 100, 240), "+z")):
                d.line([pr(o), pr(o + ax)], fill=col, width=3); d.text(pr(o + ax * 1.15), lab, font=font, fill=col)
            f = LAYOUT["fixture"]; c = np.array(f["center"]); box = np.asarray(m["p"], float)
            for a, b, lab in ((np.array([-0.5, LAYOUT["edge_y"], 0.001]), np.array([0.5, LAYOUT["edge_y"], 0.001]), "table edge y = -0.22"), (box, np.array([c[0] - f["half"][1], box[1], 0.03]), f"box→fixture {100 * (c[0] - f['half'][1] - (box[0] + 0.047)):.1f} cm"), (np.array([c[0], c[1] - f["half"][0], 0.01]), np.array([c[0], LAYOUT["edge_y"], 0.01]), f"fixture end→edge {100 * (c[1] - f['half'][0] - LAYOUT['edge_y']):.0f} cm"), (box, np.array([box[0], LAYOUT["edge_y"], 0.03]), f"box→edge {100 * (box[1] - 0.105 - LAYOUT['edge_y']):.1f} cm")):
                d.line([pr(a), pr(b)], fill=(255, 220, 60), width=2); mid = 0.5 * (np.asarray(a) + np.asarray(b)); d.rectangle([pr(mid)[0] - 2, pr(mid)[1] - 2, pr(mid)[0] + d.textlength(lab, font=font) + 2, pr(mid)[1] + 15], fill=(20, 20, 20)); d.text(pr(mid), lab, font=font, fill=(255, 220, 60))
            d.text((10, 10), f"Phase 5.2 layout {LAYOUT['version']} ({LAYOUT['sha']}): step centre {f['center'][:2]} m, half {f['half']}, yaw 90°, 8 mm; box start {np.round(np.asarray(m['p'])[:2], 3).tolist()}", font=font, fill=(255, 255, 255)); img.save(out / f"layout52_{name}.png"); res["views"].append(str(out / f"layout52_{name}.png"))
            res["start"] = dict(p=np.asarray(m["p"], float).round(4).tolist(), q=np.asarray(m["q"], float).round(4).tolist(), accepted=bool(rec["accepted"]), contacts=rec.get("contacts"))
            if name == "oblique":                                                      # entry / IK check of one proposal per route from the canonical start
                from opportunistic_play.phase311.exec311 import make_prim
                geom = P311.PhysicalToolGeometry(ns.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); rng = np.random.default_rng(3); bx = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]]; C._in_c = False
                for route, fam in (("table_pivot", "tpivot"), ("fixture_transport", "seat"), ("edge_transport", "to_edge")):
                    oks = []
                    for _ in range(8):
                        us = C.one(fam, m, geom, u.obj, bx, rng)
                        if not us:
                            oks.append("no_proposal"); continue
                        pr_ = make_prim(dict(us[0]), geom, u.obj, bx, u); ok, why = pr_.prepare(m); oks.append("ok" if ok else why)
                    res["routes"][route] = dict(family=fam, attempts=oks, entry_ok=sum(x == "ok" for x in oks))
        finally:
            env.close()
    (out / "layout52.json").write_text(json.dumps(res, indent=1, default=str)); print(json.dumps(dict(start=res["start"], routes=res["routes"]), indent=0)); return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["validate", "print"]); ap.add_argument("--out", default="results/phase_5_2/registry"); a = ap.parse_args()
    if a.mode == "print":
        print(json.dumps(LAYOUT, indent=1))
    else:
        validate(a.out)
