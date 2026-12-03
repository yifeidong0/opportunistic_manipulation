"""Extra method-figure images for ONE flip (user 12-03 14:30): cracker box (grasp 2) pivoting the N09 ink-cartridge box over the 8 mm step,
SEL64_SEL_F62m_s0 root 980039, tick 92 (= method_figs_62/2_flip_keyframes/flip5_003g2_N09_step8/frame07_t92.png). Real data only, render-only
replay (scripts/v62/figs62L.py Scene / renderer), transparent PNGs only, LOCAL output (not in git):
  OUT = ~/Documents/KTH/method_figs_62_crackerbox_N09/<part>/...   provenance: OUT/provenance.jsonl
Parts (python scripts/v62/figs62M.py <part>):
  views   1: the full scene at tick 92 (robot, tool, object, step, the whole table) from 9 camera directions
  cf      2: counterfactual play of the same cell (003g2_N09) from the branch store: restored decision states and the end state of every
             recorded sibling branch (about 50+ images); fixed camera per decision
  skills  3: contact skills of this tool and this object (cracker box, any grasp; object N09) from logged evaluation / selection rollouts:
             push, yaw rotation, table pivot, table-edge pivot / flip, fixture (step) pivot / flip, tabletop flip; several rollouts per skill,
             a contact close-up and a wider view each
  pcs     4: point clouds of the object, the held tool WITH the gripper fingers, and the step fixture alone (no table): red-to-blue gradient
             colours, the shape outline (mesh feature edges) drawn over the points; encoder samples (256 / 256 / 128) and denser
             re-samplings of the same surfaces (illustration only), several views and colour axes
Resumable: an existing PNG is skipped."""
import argparse, glob, json, os, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figs62L as F

OUT = Path.home() / "Documents/KTH/method_figs_62_crackerbox_N09"; F.OUT = OUT
_save = F.save; F.save = lambda im, path, white=False: _save(im, path, False)          # transparent only
CK = F.CK; BR = F.BR; REC = F.REC
J0 = "results/phase_6_1/checks/SEL64_SEL_F62m_s0/s64box@step8/003g2_N09/reorient/W61/root_980039.json"; T0 = 92; CELL = "003g2_N09"


def part_views(a):
    r, L = F.load_eval(J0); S = F.scene_of_eval(r)
    try:
        for nm_, act in S.u.scene.actors.items():                                       # backdrop walls (render-only scenery, not in any image) moved away so far cameras see the table
            if nm_.startswith("backdrop"):
                act.set_pose(S.Pose.create_from_pq(S.T([0.0, 0.0, -20.0]), S.T([1, 0, 0, 0])))
        S.from_log(L, T0); obj = np.asarray(L["cube_p"][T0], float); base = np.asarray(S.u.agent.robot.pose.p[0].cpu().numpy(), float)
        tgt = 0.5 * (obj + base) + np.array([0.0, 0.0, 0.10])
        # the table spans x -1..1, y -0.22..1.0; the three backdrop walls are moved away above
        tcen = np.array([0.0, 0.39, 0.0])
        views = [("scene", "az100_orig", 100, 30, 1.7, tgt), ("scene", "az130_left", 130, 30, 1.7, tgt), ("scene", "az70", 70, 30, 1.7, tgt), ("scene", "az40", 40, 30, 1.8, tgt),
                 ("scene", "az10_front", 10, 30, 1.9, tgt), ("scene", "az330_front_right", 330, 30, 1.9, tgt), ("scene", "az250_behind_robot", 250, 30, 1.7, tgt),
                 ("scene", "az100_top", 100, 70, 1.6, tgt), ("scene", "az120_low", 120, 12, 1.7, tgt),
                 ("fulltable", "az100", 100, 35, 3.3, tcen), ("fulltable", "az135_left", 135, 35, 3.0, tcen), ("fulltable", "az60", 60, 35, 3.3, tcen),
                 ("fulltable", "az20_front", 20, 35, 3.4, tcen), ("fulltable", "az340_front_right", 340, 35, 3.4, tcen), ("fulltable", "az300", 300, 35, 3.3, tcen),
                 ("fulltable", "top", 90, 85, 3.4, tcen)]
        for grp, nm, az, el, dist, tg in views:
            path = OUT / "1_full_scene_views" / grp / f"tick92_{grp}_{nm}.png"
            if path.exists():
                continue
            rgb, Pw, seg, cam = S.shoot(tg, az, el, dist); al = S.mask(seg, Pw, ["robot", "tool", "cube", "fix", "table"])
            im = F.finish(rgb, al, None, 30)
            if im is None:
                continue
            F.save(im, path); F.prov(dict(image=str(path.relative_to(OUT)), source=J0, tick=T0, sim_time_s=T0 * 0.1, decision=int(L["decision"][T0]), family=str(L["family"][T0]),
                                         what="full scene at this tick: robot, held tool, object, step fixture and the whole table (render-only replay of the logged state)", camera=cam))
    finally:
        S.close()


def part_cf(a, want=56):
    """decisions of cell 003g2_N09 with >= 4 recorded siblings; roots whose scene has the 8 mm step first; until >= `want` branch images."""
    jobs = []
    for jd in sorted(glob.glob(str(BR / CELL / "*/j*"))):
        I = json.loads((Path(jd) / "index.json").read_text()); task = Path(jd).parent.name
        for r_, k in I["roots"].items():
            rf = REC / CELL / task / "T61" / f"root_{int(r_):03d}.json"
            if not rf.exists():
                continue
            Rj = json.loads(rf.read_text()); fx = Rj["scene"].get("fixtures") or []; step = any(abs(f_["half"][2] - 0.004) < 1e-4 and abs(f_["half"][1] - 0.03) < 1e-4 for f_ in fx)
            recs = json.loads((Path(jd) / f"rec_{k:05d}.json").read_text()); by = defaultdict(list)
            for e in recs:
                if not (e.get("branch") or {}).get("perturb_of"):
                    by[int(e["decision"])].append(e)
            for d, es in by.items():
                if len(es) >= 4:
                    score = (2 if step else 0) + (1 if 1 <= sum(bool(e.get("face_change")) for e in es) < len(es) else 0) + 0.1 * len({e.get("family") for e in es})
                    jobs.append((score, jd, int(r_), k, d, len(es), rf))
    jobs.sort(key=lambda x: -x[0]); n_img = 0; used_roots = set()
    for score, jd, r_, k, d, ne, rf in jobs:
        if n_img >= want or (jd, r_) in used_roots:
            continue
        used_roots.add((jd, r_)); Rj = json.loads(Path(rf).read_text()); cd = F.CELLS[CELL]; S = F.Scene(cd["system"], cd["grasp"], Rj["phase61"]["variant"], Rj["scene"])
        recs = json.loads((Path(jd) / f"rec_{k:05d}.json").read_text()); z = np.load(Path(jd) / f"sc_{k:05d}.npz"); task = Path(jd).parent.name
        es = [e for e in recs if int(e["decision"]) == d and not (e.get("branch") or {}).get("perturb_of")]
        Dd = OUT / "2_counterfactual_states" / f"{task}_root{r_}_dec{d}"; src = dict(branch_store=jd, rec=f"rec_{k:05d}.json", scenes=f"sc_{k:05d}.npz", root_record=str(rf), decision=d)
        try:
            Lf = lambda e: {kk: z[f"{e['traj']}/{kk}"] for kk in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q")}
            L0 = Lf(es[0]); obj = np.asarray(L0["cube_p"][0], float); tgt = obj.copy(); tgt[2] = max(float(tgt[2]), 0.02); slab = F.slab_around(obj, Rj["scene"], 0.24, S.edge_y)
            S.state(L0["qpos"][0], (L0["cube_p"][0], L0["cube_q"][0]), (L0["tool_p"][0], L0["tool_q"][0])); az = S.best_az(tgt, [20, 45, 70, 95], 35, 0.8)
            shots = [("restored_state", L0, 0, None)] + [(f"{'EXECUTED_' if (e.get('branch') or {}).get('selected') else ''}cand{b + 1:02d}_{e.get('family')}_{'facechange' if e.get('face_change') else 'noflip'}_end", Lf(e), -1, e) for b, e in enumerate(es)]
            box = None
            for nm, L_, i, e in shots:                                                   # common crop: union over the decision's states
                i = len(L_["qpos"]) - 1 if i < 0 else i; S.state(L_["qpos"][i], (L_["cube_p"][i], L_["cube_q"][i]), (L_["tool_p"][i], L_["tool_q"][i])); _, _, seg, _ = S.shoot(tgt, az, 35, 0.8)
                b_ = F.zoom_box(np.isin(seg, list(S.I["tool"] | S.I["cube"] | S.I["grip"])), 1.3, 1400); box = b_ if box is None else (min(box[0], b_[0]), min(box[1], b_[1]), max(box[2], b_[2]), max(box[3], b_[3]))
            for nm, L_, i, e in shots:
                path = Dd / f"{nm}.png"; i = len(L_["qpos"]) - 1 if i < 0 else i
                if not path.exists():
                    S.state(L_["qpos"][i], (L_["cube_p"][i], L_["cube_q"][i]), (L_["tool_p"][i], L_["tool_q"][i])); rgb, Pw, seg, cam = S.shoot(tgt, az, 35, 0.8)
                    F.save(F.finish(rgb, S.mask(seg, Pw, ["robot", "tool", "cube", "fix"], slab), box), path)
                    F.prov(dict(image=str(path.relative_to(OUT)), source=src, what="restored decision state" if e is None else "end state of one sibling branch simulated by the teacher from the restored state",
                                branch=None if e is None else dict(family=e.get("family"), selected=bool((e.get("branch") or {}).get("selected")), face_change=bool(e.get("face_change")), theta_rel_deg=e.get("theta_rel_deg")),
                                fixtures=[f"half={f_['half']}" for f_ in Rj["scene"].get("fixtures") or []], camera=dict(target=[round(float(x), 3) for x in tgt], az=az, el=35, dist=0.8)))
                n_img += e is not None
        finally:
            S.close()
    print("cf branch images", n_img, flush=True)


def classify(di):
    f = di["family"]
    if f.startswith("eflip") or "edge" in f:
        return "edge_pivot_or_flip"
    if di["fix"] > 0.05 and di["tool"] > 0.05:
        return "fixture_pivot_or_flip"
    if di["face"] and di["tool"] > 0.05:
        return "tabletop_flip"
    if f in ("tpivot", "hpivot", "seat") and di["tool"] > 0.05:
        return "table_pivot"
    if f in ("slide", "poke") and di["tool"] > 0.05:
        return "push"
    if f == "yawarc" and di["tool"] > 0.05:
        return "yaw_rotate"
    return None


def part_skills(a, per=4):
    roots = sorted({f.replace("_log.npz", ".json") for f in glob.glob(str(CK / "*/*/003g*_N09/*/W61/root_*_log.npz"))}); cat = defaultdict(list)
    for j in roots:
        if not os.path.exists(j):
            continue
        r, L = F.load_eval(j)
        for di in F.decisions_info(r, L):
            k = classify(di)
            if k:
                cat[k].append(dict(j=j, **di))
    print({k: len(v) for k, v in cat.items()}, flush=True); jobs = defaultdict(list)
    for k, v in cat.items():
        seen = set()
        for c in sorted(v, key=lambda c: (-c["success"], -c["tool"])):
            if c["j"] in seen:
                continue
            seen.add(c["j"]); jobs[c["j"]].append((k, c))
            if len(seen) >= per:
                break
    for j, lst in jobs.items():
        r, L = F.load_eval(j); S = F.scene_of_eval(r)
        try:
            for k, c in lst:
                i = F.key_tick(L, c); tag = f"{Path(j).parents[2].name}_{Path(j).parents[1].name}_{Path(j).stem}"
                for style in ("zoom", "close"):
                    F.render_eval_tick(S, r, L, i, OUT / "3_contact_skills" / k / f"{k}_{c['family']}_{tag}_t{i}_{style}.png", style, j,
                                       dict(part="contact skill of the cracker box and object N09", skill_class=k, tool_contact_share=round(c["tool"], 2), fixture_contact_share=round(c["fix"], 2), face_change=c["face"]))
        finally:
            S.close()


def feature_edges(m, deg=25.0):
    import trimesh
    ang = m.face_adjacency_angles; E = m.face_adjacency_edges[ang > np.radians(deg)]
    if len(E) == 0:
        E = m.edges_unique
    bnd = trimesh.grouping.group_rows(m.edges_sorted, require_count=1)                    # open boundary edges
    return np.concatenate([m.vertices[E], m.vertices[m.edges_sorted[bnd]]], 0) if len(bnd) else m.vertices[E]


def outline(m, deg=20.0):
    """box-like shapes (hull fills >= 85 % of its oriented bounding box): the 12 edges of that box; otherwise hull feature edges."""
    h = m.convex_hull; ob = h.bounding_box_oriented
    return feature_edges(ob, 45.0) if h.volume >= 0.85 * ob.volume else feature_edges(h, deg)


def box_mesh(lo, hi):
    import trimesh
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); b = trimesh.creation.box(extents=hi - lo); b.apply_translation(0.5 * (lo + hi)); return b


def part_pcs(a):
    import matplotlib, trimesh
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    sys.path.insert(0, "scripts/v58"); sys.path.insert(0, "scripts/v61"); import geom58 as GM; import geom61 as G61
    from opportunistic_play.objdecomp import object_parts
    from opportunistic_play.envs.effectors import EFFECTORS, ensure_registered, FINGER_LO, FINGER_HI
    from opportunistic_play.envs.physical_tool import PhysicalToolGeometry, tool_assets
    A = json.loads(Path("docs/cross_effector_wm_6_1/ASSETS_61.json").read_text()); GR = json.loads(Path("docs/cross_effector_wm_6_1/GRASPS_61.json").read_text())
    G = np.load("results/phase_6_1/geom61.npz", allow_pickle=True); sysid, gid, fid = "N09", "003_cracker_box:g61_2", "step8"
    # outline meshes in the same frames as the clouds
    asset = A["systems"][sysid]["asset"]; parts = [p.convex_hull for p in trimesh.load(object_parts(asset)["path"], force="mesh", process=False).split(only_watertight=False) if len(p.vertices) >= 4]
    vol = np.array([p.volume for p in parts]); com = (vol[:, None] * np.stack([p.center_mass for p in parts])).sum(0) / vol.sum()
    obj_edges = outline(trimesh.Trimesh(np.concatenate([p.vertices for p in parts], 0))) - com   # outline = convex hull of the decomposition (inner part boundaries hidden)
    g = GR["grasps"][gid]; ensure_registered(g["tool"]); info = tool_assets(EFFECTORS[g["tool"]]["asset"], "hull"); T = np.asarray(g["T_GT"], float)
    tm = trimesh.Trimesh(np.asarray(info["V_mesh"], float)).convex_hull                     # the tool collides as its convex hull (hull-only assets)
    tm.apply_transform(T); fingers = [box_mesh(FINGER_LO, FINGER_HI)]
    tool_edges = np.concatenate([outline(tm)] + [feature_edges(f_) for f_ in fingers], 0)
    hf = np.asarray(G61.FIXTURES61[fid], float); fix_edges = feature_edges(box_mesh(-hf, hf))

    def dense(kind, n):
        GM.N_OBJ, GM.N_TOOL, GM.N_FIX = n, n, n
        try:
            if kind == "object":
                return GM.object_cloud(asset)[0]
            if kind == "tool_with_gripper":
                P = PhysicalToolGeometry(g["tool"], info, T, n_surface=n, seed=0).descriptor()
                Pf, Nf = [], []                                                          # extra finger-box samples so the gripper part is as dense as the tool
                rng = np.random.default_rng(1); lo, hi = FINGER_LO, FINGER_HI; fb = box_mesh(lo, hi); Q, fi = trimesh.sample.sample_surface(fb, n // 3, seed=1)
                return np.concatenate([P, np.concatenate([Q, fb.face_normals[fi]], 1)], 0)
            return GM.box_cloud(hf)
        finally:
            GM.N_OBJ, GM.N_TOOL, GM.N_FIX = 256, 256, 128

    enc = dict(object=G["obj"][list(G["obj_ids"]).index(sysid)], tool_with_gripper=G["tool"][list(G["grasp_ids"]).index(gid)], fixture_step8=G["fix"][list(G["fix_ids"]).index(fid)])
    edges = dict(object=obj_edges, tool_with_gripper=tool_edges, fixture_step8=fix_edges)
    views = [(25, -55), (20, 30), (35, 120), (10, -150), (60, -90)]; Lgt = np.array([0.4, -0.5, 0.75]) / np.linalg.norm([0.4, -0.5, 0.75])
    for kind in ("object", "tool_with_gripper", "fixture_step8"):
        for ver, n in (("enc", None), ("dense2048", 2048), ("dense4096", 4096)):
            P = np.asarray(enc[kind] if n is None else dense("fixture" if kind.startswith("fixture") else kind, n), float); xyz, nrm = P[:, :3], P[:, 3:6]
            for cmode in ("height", "length", "radial"):
                if cmode == "height":
                    s = xyz[:, 2]
                elif cmode == "length":
                    U = np.linalg.svd(xyz - xyz.mean(0), full_matrices=False)[2]; s = (xyz - xyz.mean(0)) @ U[0]
                else:
                    s = np.linalg.norm(xyz - xyz.mean(0), axis=1)
                s = (s - s.min()) / max(np.ptp(s), 1e-9); col = plt.get_cmap("jet_r")(s)[:, :3]
                shade = 0.55 + 0.45 * np.clip(np.abs(nrm @ Lgt), 0, 1) if np.abs(nrm).sum() > 0 else np.ones(len(P)); col = (col * shade[:, None]).clip(0, 1)
                for vi, (el, az) in enumerate(views):
                    path = OUT / "4_pointclouds" / kind / f"pc_{kind}_{ver}_{cmode}_view{vi + 1}.png"
                    if path.exists():
                        continue
                    fig = plt.figure(figsize=(5, 5), dpi=400); ax = fig.add_subplot(projection="3d")
                    sz = {None: 9, 2048: 2.6, 4096: 1.4}[n]; ax.scatter(xyz[:, 0], xyz[:, 1], xyz[:, 2], c=col, s=sz, depthshade=False, linewidths=0, alpha=0.95)
                    for e in edges[kind]:
                        ax.plot(e[:, 0], e[:, 1], e[:, 2], color=(0.12, 0.12, 0.12), lw=0.7, alpha=0.85)
                    allp = np.concatenate([xyz, edges[kind].reshape(-1, 3)], 0); r_ = np.ptp(allp, 0).max() / 2; m = 0.5 * (allp.min(0) + allp.max(0))
                    ax.set_xlim(m[0] - r_, m[0] + r_); ax.set_ylim(m[1] - r_, m[1] + r_); ax.set_zlim(m[2] - r_, m[2] + r_); ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=el, azim=az); ax.set_axis_off()
                    fig.patch.set_alpha(0); ax.patch.set_alpha(0); path.parent.mkdir(parents=True, exist_ok=True); t = path.with_name(path.stem + ".tmp.png")
                    fig.savefig(t, transparent=True, bbox_inches="tight", pad_inches=0.02); plt.close(fig)
                    im = Image.open(t).convert("RGBA"); bb = im.getchannel("A").getbbox(); im = im.crop((max(bb[0] - 20, 0), max(bb[1] - 20, 0), min(bb[2] + 20, im.width), min(bb[3] + 20, im.height))); im.save(t); os.replace(t, path)
                    F.prov(dict(image=str(path.relative_to(OUT)), what=f"{kind} point cloud ({len(P)} points; {'encoder input from geom61.npz' if n is None else 'same sampler re-run with more points, illustration only'}); "
                                f"colour = jet_r over {cmode} ({'z' if cmode == 'height' else 'first principal axis' if cmode == 'length' else 'distance from the centroid'}), "
                                "shaded by the surface normal; dark lines = mesh feature edges (object: its convex decomposition; tool: hull in the TCP frame + finger box; fixture: box)",
                                name=dict(object=sysid, tool_with_gripper=gid, fixture_step8=fid)[kind], view=dict(elev=el, azim=az)))


def part_pcs_green(a, n_show=650):
    """User 12-03 16:0x: points only (no outline), dark-to-light green, evenly spaced round dots; object N09, cracker box g61_2 with the
    gripper fingers (tool cloud of the model), step8 fixture; 3 views each. Points: the same samplers re-run densely (4096), then farthest-point
    subsampling to an even spacing; colour = surface-normal lighting mixed with height; orthographic projection, far points drawn first."""
    import matplotlib, trimesh
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    sys.path.insert(0, "scripts/v58"); sys.path.insert(0, "scripts/v61"); import geom58 as GM; import geom61 as G61
    from opportunistic_play.envs.effectors import EFFECTORS, ensure_registered, FINGER_LO, FINGER_HI
    from opportunistic_play.envs.physical_tool import PhysicalToolGeometry, tool_assets
    A = json.loads(Path("docs/cross_effector_wm_6_1/ASSETS_61.json").read_text()); GR = json.loads(Path("docs/cross_effector_wm_6_1/GRASPS_61.json").read_text())
    g = GR["grasps"]["003_cracker_box:g61_2"]; ensure_registered(g["tool"]); info = tool_assets(EFFECTORS[g["tool"]]["asset"], "hull")
    GM.N_OBJ, GM.N_TOOL, GM.N_FIX = 4096, 4096, 4096
    try:
        obj = GM.object_cloud(A["systems"]["N09"]["asset"])[0]
        tl = PhysicalToolGeometry(g["tool"], info, np.asarray(g["T_GT"], float), n_surface=4096, seed=0).descriptor()
        fb = box_mesh(FINGER_LO, FINGER_HI); Q, fi = trimesh.sample.sample_surface(fb, 1200, seed=1); tl = np.concatenate([tl, np.concatenate([Q, fb.face_normals[fi]], 1)], 0)
        fx = GM.box_cloud(G61.FIXTURES61["step8"])
    finally:
        GM.N_OBJ, GM.N_TOOL, GM.N_FIX = 256, 256, 128

    def fps(P, k):
        k = min(k, len(P)); idx = [0]; d = np.linalg.norm(P - P[0], axis=1)
        for _ in range(k - 1):
            i = int(np.argmax(d)); idx.append(i); d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
        return np.array(idx)
    dark, light = np.array([0.11, 0.37, 0.13]), np.array([0.70, 0.88, 0.62])
    views = [(25, -55), (30, 35), (15, 140)]
    for kind, P, n in (("object_N09", obj, n_show), ("tool_crackerbox_with_gripper", tl, int(n_show * 1.3)), ("fixture_step8", fx, int(n_show * 0.8))):
        P = np.asarray(P, float); P = P[fps(P[:, :3], n)]; xyz, nrm = P[:, :3] - P[:, :3].mean(0), P[:, 3:6]
        for vi, (el, az) in enumerate(views):
            path = OUT / "4b_pointclouds_green" / f"pc_{kind}_view{vi + 1}.png"
            if path.exists():
                continue
            e, a_ = np.radians(el), np.radians(az); fwd = np.array([np.cos(e) * np.cos(a_), np.cos(e) * np.sin(a_), np.sin(e)])   # camera direction (toward viewer)
            right = np.cross([0, 0, 1.0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
            u2, v2, dep = xyz @ right, xyz @ up, xyz @ fwd
            lit = np.clip(np.abs(nrm @ (0.6 * fwd + 0.4 * up) / np.linalg.norm(0.6 * fwd + 0.4 * up)), 0, 1); hz = (xyz[:, 2] - xyz[:, 2].min()) / max(np.ptp(xyz[:, 2]), 1e-9)
            t = np.clip(0.55 * lit + 0.45 * hz, 0, 1); col = dark[None] * (1 - t[:, None]) + light[None] * t[:, None]
            o = np.argsort(dep); ext = max(np.ptp(u2), np.ptp(v2)); fig = plt.figure(figsize=(4, 4), dpi=400); ax = fig.add_axes([0, 0, 1, 1])
            from scipy.spatial import cKDTree
            nn = float(np.median(cKDTree(xyz).query(xyz, k=2)[0][:, 1])); diam_pt = 0.75 * nn / max(ext, 1e-9) * 4 * 72   # dot diameter = 0.75 x median point spacing
            ax.scatter(u2[o], v2[o], c=col[o], s=diam_pt ** 2, linewidths=0, alpha=0.95)
            ax.set_aspect("equal"); ax.axis("off"); fig.patch.set_alpha(0); path.parent.mkdir(parents=True, exist_ok=True); tp = path.with_name(path.stem + ".tmp.png")
            fig.savefig(tp, transparent=True, bbox_inches="tight", pad_inches=0.05); plt.close(fig)
            im = Image.open(tp).convert("RGBA"); bb = im.getchannel("A").getbbox(); im = im.crop((max(bb[0] - 20, 0), max(bb[1] - 20, 0), min(bb[2] + 20, im.width), min(bb[3] + 20, im.height))); im.save(tp); os.replace(tp, path)
            F.prov(dict(image=str(path.relative_to(OUT)), what=f"{kind} point cloud, points only ({len(P)} points, farthest-point subsample of the model's sampler re-run with 4096 points; illustration, not the encoder input); dark-to-light green by surface lighting + height", view=dict(elev=el, azim=az)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("part", choices=["views", "cf", "skills", "pcs", "pcs_green", "all"]); a = ap.parse_args()
    for p in (["views", "pcs", "skills", "cf"] if a.part == "all" else [a.part]):
        print(time.strftime("%H:%M:%S"), "part", p, flush=True); dict(views=part_views, cf=part_cf, skills=part_skills, pcs=part_pcs, pcs_green=part_pcs_green)[p](a)
    print(time.strftime("%H:%M:%S"), "FIGS62M_DONE", flush=True)
