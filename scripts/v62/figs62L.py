"""Laptop method-figure image library (user 12-02 22:50): transparent-background renders of REAL data only -- render-only replay of
logged evaluation rollouts (root_<N>_log.npz), of the counterfactual-play branch store (results/phase_6_1/data/br), of the asset meshes
placed by the simulator, and the encoder point clouds (results/phase_6_1/geom61.npz). Nothing is re-simulated, posed by hand or generated.
Rendering follows scripts/v62/stills62.py (same env construction, lighting, segmentation-mask alpha); images stay LOCAL (not in git):
  OUT = ~/Documents/KTH/method_figs_62/<part>/...   provenance: OUT/provenance.jsonl (one line per image: source files, tick(s), camera)
Parts (python scripts/v62/figs62L.py <part> [--limit n]):
  assets   1: every object and every tool alone (+ grids: train / test tools, train / test objects; grids are pastes of the single renders)
  flips    2: five face flips from the stills62 flip set with the tool in contact, 10 key frames each (same camera for all frames)
  cf       3: counterfactual play: five decisions of the play data (same tool-object cells as the flips where possible): restored state,
              end state of every sibling candidate, the executed (selected) branch, and an overlay of the candidate end poses
  skills   4: five object-tool pairs x >= 3 contact skills (push, table pivot / flip, fixture flip, table-edge flip), zoomed on the contact
  pcs      5: encoder point clouds of the 5 most frequent training tools (tool + grasp frame) and objects, plus the support fixtures
  scenes   6: 30 more scenes, mostly flips, mixed close-up and wide views
Run under the guard (one process, about 4-5 GB):
  bash scripts/guard/launch.sh p62L_figs 6G --env opman -- env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp \
       OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2 nice -n 15 python scripts/v62/figs62L.py all
Resumable: an image whose PNG exists is skipped."""
import argparse, glob, json, os, sys, time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT); sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v62")
OUT = Path.home() / "Documents/KTH/method_figs_62"; CK = Path("results/phase_6_1/checks"); BR = Path("results/phase_6_1/data/br"); REC = Path("results/phase_6_1/data/rec")
W, H, SS = 3600, 2700, 1.5
CELLS = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]
GRIP = {"xarm_gripper_base_link", "link_tcp", "left_outer_knuckle", "left_finger", "left_inner_knuckle", "right_outer_knuckle", "right_finger", "right_inner_knuckle"}
_X = None


def X():
    global _X
    if _X is None:
        import mpc61
        import stills62
        from opportunistic_play.phase35.env35 import OPlayRigidToolEnv
        OPlayRigidToolEnv._load_lighting = stills62._lighting; mpc61.inject_grasps(); _X = mpc61
    return _X


def prov(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "provenance.jsonl", "a") as f:
        f.write(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), **rec)) + "\n")


def save(im, path, white=False):
    path.parent.mkdir(parents=True, exist_ok=True); t = path.with_name(path.stem + ".tmp.png"); im.save(t); os.replace(t, path)
    if white:
        w = Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im).convert("RGB"); t = path.with_name(path.stem + "_white.tmp.png"); w.save(t); os.replace(t, path.with_name(path.stem + "_white.png"))


class Scene:
    """One simulator scene (object system, tool + grasp, physics variant, fixtures) built exactly as stills62.render does; render-only."""
    def __init__(self, sysid, grasp_id, variant, scene):
        import argparse as ap_
        M7 = X().M7; P5 = X().P5; P38 = X().P38
        split = json.loads(P38.P31.split_file().read_text()); M7.M52.GOAL["pivot_shift_m"] = M7.PIVOT57["base_m"]
        ns = type("A", (), dict(assets="docs/cross_effector_wm_6_1/ASSETS_61.json", system=sysid, grasp=grasp_id))(); self.sysd, self.grasp = M7.load_system57(ns, split)
        args = ap_.Namespace(asset=self.sysd["asset"], tool=self.grasp["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
        C = P5.Collector5(args, split, self.grasp, sysid); X().apply_variant(C, variant); M7.P39._cur["phys"] = C.phys5; self.sc = scene
        fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(scene.get("fixtures") or [])]
        self.env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(W, H),
                                      cam=([0.3, -0.6, 0.4], [0.0, 0.0, 0.0]), human_render_camera_configs=dict(shader_pack="default"), enable_shadow=True)
        u = self.u = self.env.unwrapped; self.env.reset(seed=int(scene.get("seed", 0))); self.edge_y = float(getattr(u, "table_edge_y", X().EDGE_Y))
        from mani_skill.utils.structs.pose import Pose
        self.Pose = Pose; u.nest_actor.set_pose(Pose.create_from_pq(self.T([0.5, 0.5, -3.0]), self.T([1, 0, 0, 0])))
        self.cam = u.scene.human_render_cameras["render_camera"]; self.ext = np.ptp(np.asarray(u.obj.hull.vertices), 0)
        idf = lambda a_: {int(i) for i in np.asarray(a_.per_scene_id).reshape(-1)}
        self.I = dict(cube=idf(u.cube), tool=idf(u.tool), table=idf(u.table), fix=set().union(*[idf(f_) for f_ in u.fixture_actors]) if u.fixture_actors else set(),
                      robot=set().union(*[idf(l) for l in u.agent.robot.get_links()]), grip=set().union(*[idf(l) for l in u.agent.robot.get_links() if l.name in GRIP]),
                      base=set().union(*[idf(l) for l in u.agent.robot.get_links() if l.name in ("link_base", "link1", "link2")]))

    T = staticmethod(lambda x: torch.as_tensor(np.asarray(x, np.float32))[None])

    def state(self, qpos=None, cube=None, tool=None):
        u = self.u
        if qpos is not None:
            u.agent.robot.set_qpos(self.T(qpos))
        if cube is not None:
            u.cube.set_pose(self.Pose.create_from_pq(self.T(cube[0]), self.T(cube[1])))
        if tool is not None:
            u.tool.set_pose(self.Pose.create_from_pq(self.T(tool[0]), self.T(tool[1])))

    def from_log(self, L, i):
        self.state(L["qpos"][i], (L["cube_p"][i], L["cube_q"][i]), (L["tool_p"][i], L["tool_q"][i]))

    def shoot(self, tgt, az, el, dist):
        from mani_skill.utils import sapien_utils
        tgt = np.asarray(tgt, float); eye = tgt + dist * np.array([np.sin(np.radians(az)) * np.cos(np.radians(el)), -np.cos(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(el))])
        self.cam.camera.set_local_pose(sapien_utils.look_at(eye=eye.tolist(), target=tgt.tolist()).sp); self.u.scene.update_render(update_sensors=False, update_human_render_cameras=True); self.cam.capture()
        rgb, pos, seg = self.cam.camera.get_picture(["Color", "Position", "Segmentation"])
        rgb = (rgb[0, ..., :3].clamp(0, 1) * 255).to(torch.uint8).cpu().numpy(); seg = seg[0, ..., 1].cpu().numpy().astype(np.int64)
        Mw = self.cam.camera.get_model_matrix()[0].cpu().numpy(); Pw = pos[0].cpu().numpy()[..., :3] @ Mw[:3, :3].T + Mw[:3, 3]
        return rgb, Pw, seg, dict(eye=[round(float(x), 3) for x in eye], target=[round(float(x), 3) for x in tgt], az=az, el=el, dist=dist)

    def mask(self, seg, Pw, keep, slab=None):
        """alpha mask: segmentation ids of the kept groups, plus a table slab (x0, x1, y0, y1) if given."""
        ids = set().union(*[self.I[k] for k in keep]); a = np.isin(seg, list(ids))
        if slab is not None:
            x0, x1, y0, y1 = slab; a |= np.isin(seg, list(self.I["table"])) & (Pw[..., 0] > x0) & (Pw[..., 0] < x1) & (Pw[..., 1] > max(y0, self.edge_y) - 1e-3) & (Pw[..., 1] < y1) & (Pw[..., 2] > -0.025)
        return a

    def best_az(self, tgt, azs, el, dist, grp="cube"):
        best = None
        for az in azs:
            _, _, seg, _ = self.shoot(tgt, az, el, dist); n = int(np.isin(seg, list(self.I[grp])).sum())
            if best is None or n > best[1]:
                best = (az, n)
        return best[0]

    def close(self):
        self.env.close()


def finish(rgb, alpha, box=None, margin=40):
    if box is None:
        ys, xs = np.where(alpha)
        if len(xs) == 0:
            return None
        box = (max(xs.min() - margin, 0), max(ys.min() - margin, 0), min(xs.max() + margin, W), min(ys.max() + margin, H))
    im = Image.fromarray(np.dstack([rgb, (alpha * 255).astype(np.uint8)])).crop(tuple(int(b) for b in box))
    return im.resize((max(1, round(im.width / SS)), max(1, round(im.height / SS))), Image.LANCZOS)


def zoom_box(alpha_focus, frac=1.35, min_w=900):
    ys, xs = np.where(alpha_focus)
    if len(xs) == 0:
        return None
    cx, cy = 0.5 * (xs.min() + xs.max()), 0.5 * (ys.min() + ys.max()); w = max(frac * (xs.max() - xs.min()), 4 / 3 * frac * (ys.max() - ys.min()), min_w); h = 0.75 * w
    w, h = min(w, W), min(h, H); x0 = int(np.clip(cx - w / 2, 0, W - w)); y0 = int(np.clip(cy - h / 2, 0, H - h)); return (x0, y0, int(x0 + w), int(y0 + h))


def slab_around(p, sc, pad=0.16, edge_y=-0.22):
    P = [np.asarray(p[:2]) - pad, np.asarray(p[:2]) + pad]
    for f_ in sc.get("fixtures") or []:
        c_, h_, yw = np.asarray(f_["center"][:2]), np.asarray(f_["half"][:2]), float(f_.get("yaw", 0.0)); Rz = np.array([[np.cos(yw), -np.sin(yw)], [np.sin(yw), np.cos(yw)]])
        cor = np.array([c_ + Rz @ (h_ * s) for s in ([1, 1], [1, -1], [-1, 1], [-1, -1])])
        if np.linalg.norm(c_ - np.asarray(p[:2])) < 0.4:
            P += [cor.min(0) - 0.03, cor.max(0) + 0.03]
    P = np.array(P); return (P[:, 0].min(), P[:, 0].max(), max(P[:, 1].min(), edge_y), P[:, 1].max())


# ------------------------------------------------------------------ evaluation-log helpers
def eval_roots(pattern="*"):
    out = []
    for f in glob.glob(str(CK / pattern / "*/*/*/W61/root_*_log.npz")) + glob.glob(str(CK / pattern / "*/*/*/*/W61/root_*_log.npz")):
        j = f.replace("_log.npz", ".json")
        if os.path.exists(j):
            out.append(j)
    return sorted(set(out))


def load_eval(j):
    r = json.loads(Path(j).read_text()); L = dict(np.load(Path(j).parent / r["log"], allow_pickle=True)); return r, L


def scene_of_eval(r):
    return Scene(r["system57"]["id"], r["system57"]["grasp_id"], r["phase61"]["variant"], r["scene"])


def decisions_info(r, L):
    """per decision: ticks, family, face change, tool / table / fixture contact fractions (agg_J > 0)."""
    dec = np.asarray(L["decision"]).astype(int); J = np.asarray(L["agg_J"], float); out = []
    for d in sorted(set(dec.tolist())):
        if d < 0:
            continue
        t = np.where(dec == d)[0]
        if len(t) < 5:
            continue
        D = (r.get("decisions") or [])[d] if d < len(r.get("decisions") or []) else {}
        fam = Counter(str(x) for x in np.asarray(L["family"])[t]).most_common(1)[0][0]
        out.append(dict(d=d, t0=int(t[0]), t1=int(t[-1]), family=fam, face=bool(D.get("face_now") and D.get("face_after") and D["face_now"] != D["face_after"]),
                        tool=float((J[t, 0] > 0).mean()), table=float((J[t, 1] > 0).mean()), fix=float((J[t, 2] > 0).mean()), success=bool(r.get("success"))))
    return out


def skill_class(di, sc):
    if di["family"].startswith("eflip") or "edge" in di["family"]:
        return "table_edge_flip"
    if di["face"] and di["fix"] > 0.02:
        return "fixture_flip"
    if di["face"]:
        return "tabletop_flip"
    if di["family"] in ("tpivot", "hpivot", "seat") and di["tool"] > 0.05:
        return "pivot"
    if di["family"] in ("slide", "poke") and di["tool"] > 0.05:
        return "push"
    if di["family"] == "yawarc" and di["tool"] > 0.05:
        return "yaw_rotate"
    return None


def key_tick(L, di):
    """tick of the decision with the largest object rotation rate while the tool touches the object (fallback: middle)."""
    t = np.arange(di["t0"], di["t1"] + 1); J = np.asarray(L["agg_J"], float)[t, 0]; w = np.linalg.norm(np.asarray(L["cube_w"], float)[t], axis=1)
    s = np.where(J > 0, w, -1.0)
    return int(t[int(np.argmax(s))]) if s.max() > 0 else int(t[len(t) // 2])


def render_eval_tick(S, r, L, i, path, style, src, extra=None, az=None, el=None, dist=None, fixed=None):
    """fixed = dict(tgt, slab, box): same camera target, table slab and crop for a frame sequence (key frames)."""
    if path.exists():
        return
    S.from_log(L, i); obj = np.asarray(L["cube_p"][i], float); tl = np.asarray(L["tool_p"][i], float); sc = r["scene"]
    if style == "wide":
        tgt = 0.5 * (obj + np.array([-0.56, 0, 0])) + np.array([0, 0, 0.10]); el = el or 30; dist = dist or 1.5; azs = [az] if az is not None else [55, 65, 75]
        slab = (-0.70, max([obj[0]] + [f_["center"][0] for f_ in sc.get("fixtures") or []]) + 0.24, S.edge_y, 0.22)
    else:
        tgt = 0.65 * obj + 0.35 * tl; tgt[2] = max(float(tgt[2]), 0.02); el = el or 32; dist = dist or (0.55 if style == "close" else 0.42)
        azs = [az] if az is not None else [0, 25, 50, 75, 100]; slab = slab_around(obj, sc, 0.12 if style == "zoom" else 0.16, S.edge_y)
    if fixed:
        tgt, slab = np.asarray(fixed["tgt"], float), fixed["slab"]
    a_ = azs[0] if len(azs) == 1 else S.best_az(tgt, azs, el, dist)
    rgb, Pw, seg, cam = S.shoot(tgt, a_, el, dist)
    if style == "zoom":                                                          # interaction only: object + tool + gripper, crop on object + tool pixels within 12 cm of the object
        alpha = S.mask(seg, Pw, ["cube", "tool", "grip", "fix"], slab); near = np.linalg.norm(Pw - obj, axis=-1) < 0.12
        box = zoom_box(np.isin(seg, list(S.I["cube"])) | (np.isin(seg, list(S.I["tool"])) & near), 1.6, 700)
    elif style == "close":
        alpha = S.mask(seg, Pw, ["robot", "tool", "cube", "fix"], slab); box = zoom_box(np.isin(seg, list(S.I["tool"] | S.I["cube"] | S.I["grip"])), 1.5, 1200)
    else:
        alpha = S.mask(seg, Pw, ["robot", "tool", "cube", "fix"], slab); box = None
    if fixed:
        box = fixed["box"]
    im = finish(rgb, alpha, box)
    if im is None:
        return
    save(im, path, white=True)
    prov(dict(image=str(path.relative_to(OUT)), source=src, tick=int(i), sim_time_s=round(i * 0.1, 1), decision=int(L["decision"][i]), family=str(L["family"][i]), phase=str(L["phase"][i]),
              contact_impulse_tool_table_fixture=[round(float(x), 3) for x in L["agg_J"][i]], object=S.sysd["asset"], system=r["system57"]["id"], tool=S.grasp["tool"], grasp=r["system57"]["grasp_id"],
              fixtures=[f_.get("kind", "") or f"half={f_['half']}" for f_ in r["scene"].get("fixtures") or []], success=bool(r.get("success")), style=style, camera=cam, **(extra or {})))


# ------------------------------------------------------------------ part 1: assets
def part_assets(a):
    T = json.loads(Path("docs/cross_effector_wm_6_2/TEST62.json").read_text())["trials"]
    tr_tools = sorted({t["tool"] for t in T if t["suite"] == "in_domain"}); te_tools = sorted({t["tool"] for t in T if t["suite"] == "ood_tool"})
    tr_obj = sorted({t["system"] for t in T if t["suite"] == "in_domain"}); te_obj = sorted({t["system"] for t in T if t["suite"] == "ood_object"})
    roots = eval_roots(); by_sys, by_tool = {}, {}
    for j in roots:                                                              # one logged evaluation record per object system / per tool (any split)
        r = json.loads(Path(j).read_text()); s = r["system57"]["id"]; tl = r["system57"]["grasp_id"].split(":")[0]
        by_sys.setdefault(s, j); by_tool.setdefault(tl, j)
    D = OUT / "1_assets"; groups = dict(train_objects=tr_obj, test_objects=te_obj, train_tools=tr_tools, test_tools=te_tools)
    for kind, names in (("object", tr_obj + te_obj), ("tool", tr_tools + te_tools)):
        for nm in names[: a.limit or None]:
            j = (by_sys if kind == "object" else by_tool).get(nm)
            if j is None:
                print("no logged record for", kind, nm, flush=True); continue
            r, L = load_eval(j); S = scene_of_eval(r); asset = S.sysd["asset"] if kind == "object" else S.grasp["tool"].split(":")[-1]
            path = D / f"{kind}s" / f"{kind}_{nm}_{asset}.png"
            if path.exists():
                S.close(); continue
            try:
                S.from_log(L, 0); far = (np.array([0.5, 0.5, -3.0]), np.array([1.0, 0, 0, 0]))
                if kind == "object":
                    p = np.array([0.15, -0.02, float(L["cube_p"][0][2])]); S.state(cube=(p, L["cube_q"][0]), tool=far); tgt = p; grp = "cube"; dist = max(0.35, 3.2 * float(S.ext.max()))
                else:
                    p = np.array([0.15, -0.02, 0.20]); best = None
                    for q in ([1, 0, 0, 0], [0.7071, 0.7071, 0, 0], [0.7071, 0, 0.7071, 0], [0.7071, 0, 0, 0.7071]):
                        S.state(tool=(p, np.array(q, float)), cube=far); _, _, seg, _ = S.shoot(p, 60, 30, 0.75); n = int(np.isin(seg, list(S.I["tool"])).sum())
                        if best is None or n > best[1]:
                            best = (q, n)
                    S.state(tool=(p, np.array(best[0], float)), cube=far); tgt = p; grp = "tool"; dist = 0.75
                az = S.best_az(tgt, [30, 60, 90, 120, 150], 30, dist, grp); rgb, Pw, seg, cam = S.shoot(tgt, az, 30, dist)
                im = finish(rgb, S.mask(seg, Pw, [grp]), None, 30)
                if im is not None:
                    save(im, path, white=True); prov(dict(image=str(path.relative_to(OUT)), source=j, what=f"{kind} alone, placed by the simulator (render-only, no physics step)", name=nm, asset=asset, camera=cam,
                                                          split="train" if nm in tr_obj + tr_tools else "test", pose=dict(p=[round(float(x), 3) for x in tgt])))
            finally:
                S.close()
    for g, names in groups.items():                                              # grids of the single renders at a common camera distance scale (tools) / per-object auto scale (objects)
        kind = "object" if "objects" in g else "tool"; ims = [Image.open(p) for nm in names for p in sorted((D / f"{kind}s").glob(f"{kind}_{nm}_*.png")) if not p.name.endswith("_white.png")]
        if not ims:
            continue
        n = len(ims); cols = int(np.ceil(np.sqrt(n * 1.4))); rows = int(np.ceil(n / cols)); cw = max(i.width for i in ims); ch = max(i.height for i in ims)
        grid = Image.new("RGBA", (cols * cw, rows * ch), (0, 0, 0, 0))
        for k, im in enumerate(ims):
            grid.alpha_composite(im, ((k % cols) * cw + (cw - im.width) // 2, (k // cols) * ch + (ch - im.height) // 2))
        path = D / f"grid_{g}.png"; save(grid, path, white=True); prov(dict(image=str(path.relative_to(OUT)), what=f"grid of the single renders ({g}); paste only", members=names))


# ------------------------------------------------------------------ part 2: flip key frames
def flip_candidates():
    import stills62
    out = []
    for k, rel, tick, az, what in stills62.FLIPS:
        j = CK / rel
        if not j.exists():
            continue
        r, L = load_eval(str(j)); d = int(L["decision"][tick]); di = [x for x in decisions_info(r, L) if x["d"] == d]
        if di:
            out.append(dict(k=k, j=str(j), tick=tick, what=what, **di[0]))
    return out


def part_flips(a):
    C = flip_candidates(); C = [c for c in C if c["tool"] > 0.15]
    by_kind = {}
    for c in sorted(C, key=lambda c: -c["tool"]):                                # one per fixture kind / table edge first, ranked by tool-contact share
        by_kind.setdefault(c["what"], c)
    pick = list(by_kind.values())[:5]
    pick += [c for c in sorted(C, key=lambda c: -c["tool"]) if c not in pick][: 5 - len(pick)]
    for n, c in enumerate(pick[: a.limit or 5]):
        r, L = load_eval(c["j"]); S = scene_of_eval(r); J = np.asarray(L["agg_J"], float)
        try:
            t = np.arange(c["t0"], c["t1"] + 1); con = t[J[t, 0] > 0]; s0 = max(c["t0"], int(con[0]) - 6) if len(con) else c["t0"]
            ticks = np.unique(np.linspace(s0, c["t1"], 10).round().astype(int))
            obj = np.asarray(L["cube_p"][c["tick"]], float); tl = np.asarray(L["tool_p"][c["tick"]], float); tgt = 0.65 * obj + 0.35 * tl; tgt[2] = max(float(tgt[2]), 0.02)
            S.from_log(L, c["tick"]); az = S.best_az(tgt, [0, 25, 50, 75, 100], 32, 0.55)
            slab = slab_around(obj, r["scene"], 0.18, S.edge_y); ub = None                 # one camera, slab and crop for all key frames: union of the focus boxes
            for i in ticks:
                S.from_log(L, int(i)); _, _, seg, _ = S.shoot(tgt, az, 32, 0.55); b = zoom_box(np.isin(seg, list(S.I["tool"] | S.I["cube"] | S.I["grip"])), 1.25, 1200)
                ub = b if ub is None else (min(ub[0], b[0]), min(ub[1], b[1]), max(ub[2], b[2]), max(ub[3], b[3]))
            fixed = dict(tgt=tgt, slab=slab, box=ub)
            D = OUT / "2_flip_keyframes" / f"flip{n + 1}_{Path(c['j']).parents[2].name}_{c['what'].split('(')[-1].rstrip(')').replace(' ', '')}"
            for m, i in enumerate(ticks):
                render_eval_tick(S, r, L, int(i), D / f"frame{m + 1:02d}_t{int(i)}.png", "close", c["j"], dict(part="flip keyframes", flip=n + 1, frame=m + 1, of=len(ticks), what=c["what"], tool_contact_share=round(c["tool"], 2), camera_fixed_over_frames=True), az=az, el=32, dist=0.55, fixed=fixed)
        finally:
            S.close()


# ------------------------------------------------------------------ part 3: counterfactual play
def part_cf(a):
    import stills62
    want = [Path(rel).parents[2].name for _, rel, *_ in stills62.FLIPS]; found = []
    cells = [c for c in dict.fromkeys(want) if (BR / c).exists()] + sorted(p.name for p in BR.iterdir() if p.name not in want)
    for c in cells:
        if len(found) >= 5:
            break
        for jd in sorted(glob.glob(str(BR / c / "*/j*")))[:6]:
            I = json.loads((Path(jd) / "index.json").read_text())
            for r_, k in I["roots"].items():
                recs = json.loads((Path(jd) / f"rec_{k:05d}.json").read_text()); by = defaultdict(list)
                for e in recs:
                    if not (e.get("branch") or {}).get("perturb_of"):
                        by[int(e["decision"])].append(e)
                for d, es in by.items():
                    sel = [e for e in es if (e.get("branch") or {}).get("selected")]
                    if sel and sel[0].get("face_change") and len(es) >= 5 and 1 <= sum(bool(e.get("face_change")) for e in es) < len(es) and len({e.get("family") for e in es}) >= 3:
                        found.append((c, jd, int(r_), k, d)); break
                if found and found[-1][0] == c:
                    break
            if found and found[-1][0] == c:
                break
    for n, (c, jd, r_, k, d) in enumerate(found[: a.limit or 5]):
        task = Path(jd).parent.name; rf = REC / c / task / "T61" / f"root_{r_:03d}.json"
        if not rf.exists():
            print("no rec root", rf, flush=True); continue
        Rj = json.loads(rf.read_text()); cd = CELLS[c]; S = Scene(cd["system"], cd["grasp"], Rj["phase61"]["variant"], Rj["scene"])
        recs = json.loads((Path(jd) / f"rec_{k:05d}.json").read_text()); z = np.load(Path(jd) / f"sc_{k:05d}.npz")
        es = [e for e in recs if int(e["decision"]) == d and not (e.get("branch") or {}).get("perturb_of")]
        Dd = OUT / "3_counterfactual" / f"cf{n + 1}_{c}_{task}_root{r_}_dec{d}"; src = dict(branch_store=jd, rec=f"rec_{k:05d}.json", scenes=f"sc_{k:05d}.npz", root_record=str(rf), decision=d)
        try:
            Lf = lambda e: {kk: z[f"{e['traj']}/{kk}"] for kk in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q")}
            e0 = es[0]; L0 = Lf(e0); obj = np.asarray(L0["cube_p"][0], float); tgt = obj.copy(); tgt[2] = max(float(tgt[2]), 0.02); slab = slab_around(obj, Rj["scene"], 0.22, S.edge_y)
            S.state(L0["qpos"][0], (L0["cube_p"][0], L0["cube_q"][0]), (L0["tool_p"][0], L0["tool_q"][0])); az = S.best_az(tgt, [20, 45, 70], 35, 0.75)
            def shot(L_, i, keep, path, info):
                S.state(L_["qpos"][i], (L_["cube_p"][i], L_["cube_q"][i]), (L_["tool_p"][i], L_["tool_q"][i])); rgb, Pw, seg, cam = S.shoot(tgt, az, 35, 0.75)
                al = S.mask(seg, Pw, keep, slab if "fix" in keep else None); return rgb, al, cam
            rgb, al, cam = shot(L0, 0, ["robot", "tool", "cube", "fix"], None, None); box = None
            ys, xs = np.where(al); box = (max(xs.min() - 40, 0), max(ys.min() - 40, 0), min(xs.max() + 40, W), min(ys.max() + 40, H))
            base = finish(rgb, al, box); save(base, Dd / "restored_state.png", True); prov(dict(image=str((Dd / "restored_state.png").relative_to(OUT)), source=src, what="restored decision state (shared by all sibling branches)", camera=cam))
            ov = Image.new("RGBA", base.size, (0, 0, 0, 0)); summary = []
            for b, e in enumerate(es):
                L_ = Lf(e); i = len(L_["qpos"]) - 1; selected = bool((e.get("branch") or {}).get("selected"))
                rgb, al, cam = shot(L_, i, ["robot", "tool", "cube", "fix"], None, None); nm = f"{'EXECUTED_' if selected else ''}cand{b + 1:02d}_{e.get('family')}_{'facechange' if e.get('face_change') else 'noflip'}_end.png"
                save(finish(rgb, al, box), Dd / nm, True)
                rgb, al, _ = shot(L_, i, ["cube"], None, None); obj_im = finish(rgb, al, box); A = np.asarray(obj_im).copy(); A[..., 3] = (A[..., 3] * (1.0 if selected else 0.35)).astype(np.uint8)
                if not selected:
                    ov.alpha_composite(Image.fromarray(A))
                else:
                    sel_im = Image.fromarray(A)
                summary.append(dict(branch=b + 1, family=e.get("family"), selected=selected, face_change=bool(e.get("face_change")), theta_rel_deg=e.get("theta_rel_deg"), transition_id=e.get("transition_id"), image=nm))
                prov(dict(image=str((Dd / nm).relative_to(OUT)), source=src, what="end state of one sibling branch (simulated by the teacher from the restored state)", branch=summary[-1], camera=cam))
            comp = base.copy(); comp.alpha_composite(ov)
            if "sel_im" in dir():
                comp.alpha_composite(sel_im)
            save(comp, Dd / "overlay_candidates_vs_executed.png", True)
            prov(dict(image=str((Dd / "overlay_candidates_vs_executed.png").relative_to(OUT)), source=src, what="composite of real renders: restored scene + candidate end poses (object only, 35 % opacity) + executed end pose (opaque)", branches=summary))
            (Dd / "branches.json").write_text(json.dumps(dict(source=src, cell=c, task=task, branches=summary), indent=1))
        finally:
            S.close()


# ------------------------------------------------------------------ parts 4 and 6: skills and scenes
def catalog(max_roots=3000):
    cat = []
    for j in eval_roots()[:max_roots]:
        try:
            r, L = load_eval(j)
        except Exception:
            continue
        if not r.get("success"):
            continue
        for di in decisions_info(r, L):
            k = skill_class(di, r["scene"])
            if k:
                cat.append(dict(j=j, system=r["system57"]["id"], grasp=r["system57"]["grasp_id"], cls=k, **di))
    return cat


def part_skills(a, cat):
    by = defaultdict(lambda: defaultdict(list))
    for c in cat:
        by[(c["system"], c["grasp"].split(":")[0])][c["cls"]].append(c)
    pairs = sorted(by, key=lambda p: (-len(by[p]), p)); pick = []; used_o, used_t = set(), set()
    for p in pairs:                                                              # 5 pairs with >= 3 skill classes, distinct objects and tools
        if len(by[p]) >= 3 and p[0] not in used_o and p[1] not in used_t:
            pick.append(p); used_o.add(p[0]); used_t.add(p[1])
        if len(pick) == 5:
            break
    for n, p in enumerate(pick[: a.limit or 5]):
        for cls, L_ in sorted(by[p].items()):
            c = max(L_, key=lambda c: c["tool"]); r, L = load_eval(c["j"]); S = scene_of_eval(r)
            try:
                i = key_tick(L, c); render_eval_tick(S, r, L, i, OUT / "4_contact_skills" / f"pair{n + 1}_{p[0]}_{p[1]}" / f"{cls}_{c['family']}_t{i}.png", "zoom", c["j"], dict(part="contact skill", skill_class=cls, tool_contact_share=round(c["tool"], 2)))
            finally:
                S.close()


def part_scenes(a, cat):
    rng = np.random.default_rng(62); want = [("fixture_flip", 8), ("tabletop_flip", 6), ("table_edge_flip", 8), ("pivot", 4), ("push", 4)]; seen = set(); n = 0
    for cls, m in want:
        L_ = [c for c in cat if c["cls"] == cls and c["tool"] > 0.1]; rng.shuffle(L_); k = 0
        for c in L_:
            key = (c["system"], c["grasp"].split(":")[0])
            if key in seen or k >= m:
                continue
            seen.add(key); k += 1; n += 1; style = ["close", "wide", "zoom"][n % 3]
            if a.limit and n > a.limit:
                return
            r, L = load_eval(c["j"]); S = scene_of_eval(r)
            try:
                i = key_tick(L, c); render_eval_tick(S, r, L, i, OUT / "6_scenes" / f"scene{n:02d}_{cls}_{style}_{key[0]}_{key[1]}_t{i}.png", style, c["j"], dict(part="extra scenes", skill_class=cls))
            finally:
                S.close()


# ------------------------------------------------------------------ part 5: encoder point clouds
def part_pcs(a):
    """Two versions per cloud: `enc` = the exact encoder input stored in geom61.npz (256 / 256 / 128 points); `dense` = the SAME sampler
    (scripts/v58/geom58.py object_cloud / box_cloud, PhysicalToolGeometry for tool + fingers, seed 0) re-run with 2048 points, for
    illustration only (the model never sees 2048 points). Small markers, shading from the surface normals."""
    import matplotlib
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    sys.path.insert(0, "scripts/v58"); import geom58 as GM; import geom61 as G61
    G = np.load("results/phase_6_1/geom61.npz", allow_pickle=True); cnt_o, cnt_t = Counter(), Counter()
    for c, v in CELLS.items():
        if v.get("active") and v["splits"]["tool"] == "train" and v["splits"]["object"] == "train":
            cnt_o[v["system"]] += 1; cnt_t[v["grasp"]] += 1
    tools = [g for g, _ in cnt_t.most_common() if g in set(G["grasp_ids"].tolist())]; seen_t, tsel = set(), []
    for g in tools:
        if g.split(":")[0] not in seen_t:
            tsel.append(g); seen_t.add(g.split(":")[0])
        if len(tsel) == 5:
            break
    osel = [s for s, _ in cnt_o.most_common() if s in set(G["obj_ids"].tolist())][:5]
    A = json.loads(Path("docs/cross_effector_wm_6_1/ASSETS_61.json").read_text()); GR = json.loads(Path("docs/cross_effector_wm_6_1/GRASPS_61.json").read_text())

    def dense(kind, nm, n=2048):
        GM.N_OBJ, GM.N_TOOL, GM.N_FIX = n, n, n
        try:
            if kind == "object":
                return GM.object_cloud(A["systems"][nm]["asset"])[0]
            if kind == "tool_grasp":
                g = GR["grasps"][nm]; G61.GM.N_TOOL = n; return G61.tool_cloud61(g["tool"], g["T_GT"])
            return GM.box_cloud(G61.FIXTURES61[nm])
        finally:
            GM.N_OBJ, GM.N_TOOL, GM.N_FIX = 256, 256, 128

    jobs = [("object", s, G["obj"][list(G["obj_ids"]).index(s)]) for s in osel] + [("tool_grasp", g, G["tool"][list(G["grasp_ids"]).index(g)]) for g in tsel] + [("support", f, G["fix"][list(G["fix_ids"]).index(f)]) for f in G["fix_ids"]]
    for kind, nm, Penc in jobs:
        for ver in ("enc", "dense"):
            path = OUT / "5_pointclouds" / f"pc_{kind}_{nm.replace(':', '_')}_{ver}.png"
            if path.exists():
                continue
            P = Penc if ver == "enc" else dense(kind, nm); xyz, nrm = P[:, :3], P[:, 3:6]; L_ = np.array([0.4, -0.5, 0.75]) / np.linalg.norm([0.4, -0.5, 0.75])
            shade = 0.45 + 0.55 * np.clip(np.abs(nrm @ L_), 0, 1) if np.abs(nrm).sum() > 0 else np.ones(len(P))
            col = np.stack([0.30 * shade, 0.66 * shade, 0.26 * shade], 1).clip(0, 1); sz = 7 if ver == "enc" else 2.2
            fig = plt.figure(figsize=(5, 5), dpi=400); ax = fig.add_subplot(projection="3d"); ax.scatter(xyz[:, 0], xyz[:, 1], xyz[:, 2], c=col, s=sz, depthshade=True, linewidths=0)
            r_ = np.ptp(xyz, 0).max() / 2; m = xyz.mean(0); ax.set_xlim(m[0] - r_, m[0] + r_); ax.set_ylim(m[1] - r_, m[1] + r_); ax.set_zlim(m[2] - r_, m[2] + r_); ax.view_init(elev=25, azim=-55); ax.set_axis_off()
            fig.patch.set_alpha(0); ax.patch.set_alpha(0); path.parent.mkdir(parents=True, exist_ok=True); t = path.with_name(path.stem + ".tmp.png"); fig.savefig(t, transparent=True, bbox_inches="tight", pad_inches=0.02); plt.close(fig)
            im = Image.open(t).convert("RGBA"); bb = im.getchannel("A").getbbox(); im = im.crop((max(bb[0] - 20, 0), max(bb[1] - 20, 0), min(bb[2] + 20, im.width), min(bb[3] + 20, im.height))); im.save(t); os.replace(t, path)
            prov(dict(image=str(path.relative_to(OUT)), source="results/phase_6_1/geom61.npz" if ver == "enc" else "geom58 / geom61 samplers re-run with 2048 points, seed 0",
                      what=f"{'encoder input' if ver == 'enc' else 'illustration (denser resampling of the same surface; not a model input)'} point cloud ({kind}: {len(P)} points, xyz + normal)", name=nm,
                      rule="5 most frequent objects / tools (one grasp per tool) over active train-train cells of CELLS_61.json; all support fixtures"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("part", choices=["assets", "flips", "cf", "skills", "pcs", "scenes", "all"]); ap.add_argument("--limit", type=int, default=0); a = ap.parse_args()
    parts = ["pcs", "assets", "flips", "cf", "skills", "scenes"] if a.part == "all" else [a.part]; cat = None
    for p in parts:
        print(time.strftime("%H:%M:%S"), "part", p, flush=True)
        if p in ("skills", "scenes") and cat is None:
            cat = catalog(); print("catalog", len(cat), Counter(c["cls"] for c in cat), flush=True)
        dict(assets=part_assets, flips=part_flips, cf=part_cf, pcs=part_pcs, skills=lambda a: part_skills(a, cat), scenes=lambda a: part_scenes(a, cat))[p](a)
    print(time.strftime("%H:%M:%S"), "FIGS62L_DONE", flush=True)
