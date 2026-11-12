"""Phase 3.8 graph-grid figure: for one play38 context (tool-object-fixture), 100 representative archived configurations rendered from their
stored simulator states, laid out on a 10 x 10 grid so that similar configurations are neighbours, with the executed-primitive edges of the
contact graph drawn as light dashed lines between tiles and every root / reset-target configuration framed in red.
Selection: k-means (k = 100) on a standardised state descriptor (body-frame gravity direction, yaw sin/cos, COM xy and height, hull-fixture gap,
tool position relative to the object, contact / handoff / settled flags, scene fixture height); one medoid per cluster, so the 100 follow the
visited-state distribution; every root entry replaces the nearest medoid of its cluster when the context has <= 100 roots. Layout: 2-D PCA of
the same descriptor, then a Hungarian assignment of the 100 points to the grid cells (minimum total displacement), so neighbours in the
descriptor space sit side by side. Edges: parent -> child archive relations of the selected entries (direct, plus two-hop through unselected
entries, drawn lighter). Nothing is staged: every tile is a restore of a recorded state (same renderer camera for all tiles).
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v38/gridfig38.py --ctx results/phase_3_8/play/E/T9-O9-block-g0 --out results/phase_3_8/figures/grid/E_T9-O9-block-g0.png [--tile 512 384]"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play36 as P36
from play36gr import to_torch
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.planning.eval28 import object_spec

CAT = P36.CAT
CAM_OFF = np.array([0.36, -0.40, 0.26])                                   # camera offset from the scene start position: close enough that the object, tool tip and fixture fill the tile


def load_ctx(d):
    I = json.loads((d / "index.json").read_text()); ents = []; edges = []
    for si, sc in enumerate(I["scenes"]):
        af = d / f"arch_{si:05d}.json"; rf = d / f"rec_{si:05d}.json"
        if not af.exists():
            continue
        A = json.loads(af.read_text()); recs = json.loads(rf.read_text()) if rf.exists() else []; fam_in = {}
        for r in recs:
            if r.get("arch") is not None:
                fam_in[r["arch"]] = (r["family"], r["endpoint"], bool(r.get("face_change")))
                if r.get("parent") is not None:
                    edges.append(((si, r["parent"]), (si, r["arch"]), r["family"], r["endpoint"]))
        for e in A["entries"]:
            ents.append(dict(e, scene=si, fam_in=fam_in.get(e["j"]), height=sc.get("height_m", 0.0), fixtures=sc["fixtures"]))
    return I, ents, edges


def descriptor(ents):
    X = []
    for e in ents:
        n = e["node"]; Rc = wxyz_to_R(e["q"]); g = Rc.inv().apply([0, 0, -1.0]); yaw = Rc.as_euler("zyx")[0]; com = n.get("com", e["p"])
        X.append([*g, np.sin(yaw), np.cos(yaw), com[0] / 0.1, com[1] / 0.1, com[2] / 0.05, min(n.get("gap") or 0.3, 0.3) / 0.1, float(n["touching"]), float(n["handoff"]), float(n["settled"]), float(e["kind"] == "root"), e["height"] / 0.01, e["v"] / 0.2])
    X = np.array(X, float); return (X - X.mean(0)) / np.maximum(X.std(0), 1e-6)


def select(X, ents, k=100, seed=0):
    from scipy.cluster.vq import kmeans2
    rng = np.random.default_rng(seed); n = len(X)
    if n <= k:
        return list(range(n))
    cen, lab = kmeans2(X, k, seed=seed, minit="++"); chosen = []
    for c in range(k):
        ii = np.where(lab == c)[0]
        if not len(ii):
            continue
        chosen.append(int(ii[np.argmin(np.linalg.norm(X[ii] - cen[c], axis=1))]))
    roots = [i for i, e in enumerate(ents) if e["kind"] == "root"]
    for r in roots:
        if r in chosen:
            continue
        c = lab[r]; same = [j for j in chosen if lab[j] == c and ents[j]["kind"] != "root"]
        if same:
            chosen[chosen.index(same[0])] = r
        elif len(chosen) < k:
            chosen.append(r)
    while len(chosen) < k:
        rest = [i for i in range(n) if i not in chosen]
        if not rest:
            break
        chosen.append(int(rng.choice(rest)))
    return chosen[:k]


def layout(X, chosen, side=10):
    from scipy.optimize import linear_sum_assignment
    Z = X[chosen]; Z = Z - Z.mean(0); U, S, Vt = np.linalg.svd(Z, full_matrices=False); P = Z @ Vt[:2].T; P = (P - P.min(0)) / np.maximum(P.max(0) - P.min(0), 1e-9) * (side - 1)
    cells = np.array([(r, c) for r in range(side) for c in range(side)], float); cost = ((P[:, None, :] - cells[None, :, ::-1]) ** 2).sum(-1); ri, ci = linear_sum_assignment(cost); pos = {}
    for a, b in zip(ri, ci):
        pos[chosen[a]] = (int(cells[b][0]), int(cells[b][1]))
    return pos


def render_all(d, I, ents, chosen, tile):
    M = I["manifest"]; tool = M["tool"]; grasp = CAT["grasps"][M["grasp_id"]]; split = json.loads(Path(__import__("os").environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")).read_text()); imgs = {}
    by_scene = {}
    for i in chosen:
        by_scene.setdefault(ents[i]["scene"], []).append(i)
    for si, idx in sorted(by_scene.items()):
        sc = I["scenes"][si]; fx = [dict(name=f"fx{k}", center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0), mu=b.get("mu", 0.6)) for k, b in enumerate(sc["fixtures"])] or None
        env = make_rigid_env(tool, np.asarray(grasp["T_GT"], float), grasp_width=grasp["width"], tool_collision=CAT["tools"][tool]["collision"], object_spec=object_spec(split, M["object_spec"]["asset"]), fixtures=fx, render=True, render_size=tuple(tile), cam=[list(np.array([sc['xy'][0], sc['xy'][1], 0.0]) + CAM_OFF), [sc['xy'][0], sc['xy'][1], 0.03]]); u = env.unwrapped
        try:
            q = sc["q_start_xyzw"]; u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=1); Z = np.load(d / f"arch_{si:05d}.npz"); like = u.get_state_dict()
            for i in idx:
                j = ents[i]["j"]; st = {}
                for k in Z.files:
                    if k.startswith(f"{j}/"):
                        parts = k.split("/")[1:]; cur = st
                        for p_ in parts[:-1]:
                            cur = cur.setdefault(p_, {})
                        cur[parts[-1]] = Z[k]
                u.set_state_dict(to_torch(st, like)); u.agent.controller.reset(); u.scene.update_render() if hasattr(u.scene, "update_render") else None
                fr = env.render(); fr = fr[0] if hasattr(fr, "shape") and fr.ndim == 4 else fr; fr = fr.cpu().numpy() if hasattr(fr, "cpu") else np.asarray(fr); imgs[i] = fr[..., :3].astype(np.uint8)
        finally:
            env.close()
    return imgs


def compose(ents, chosen, pos, imgs, edges, tile, title, out, side=10):
    from PIL import Image, ImageDraw, ImageFont
    W, H = tile; gut = 14; head = 70; pad = 20; width = pad * 2 + side * W + (side - 1) * gut; height = head + pad * 2 + side * H + (side - 1) * gut; im = Image.new("RGB", (width, height), (250, 250, 248)); dr = ImageDraw.Draw(im, "RGBA")
    try:
        f_t = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28); f_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15); f_b = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    except Exception:
        f_t = f_s = f_b = ImageFont.load_default()
    xy = lambda rc: (pad + rc[1] * (W + gut), head + pad + rc[0] * (H + gut)); centre = lambda rc: (xy(rc)[0] + W // 2, xy(rc)[1] + H // 2)
    def dashed(a, b, fill, width, dash=14, gap=10):
        a = np.array(a, float); b = np.array(b, float); L = float(np.linalg.norm(b - a)); d = (b - a) / max(L, 1e-9); s_ = 0.0
        while s_ < L:
            e_ = min(s_ + dash, L); dr.line([tuple(a + d * s_), tuple(a + d * e_)], fill=fill, width=width); s_ = e_ + gap
    for i in chosen:
        im.paste(Image.fromarray(imgs[i]), xy(pos[i]))
    sel = set(chosen); key = {(e["scene"], e["j"]): i for i, e in enumerate(ents)}; parent = {(e["scene"], e["j"]): (e["scene"], e["parent"]) for e in ents if e.get("parent") is not None}; n_e = 0; n_e2 = 0
    direct = {(a, b) for a, b, _, _ in edges}
    for a, b, fam, ep in edges:
        ia, ib = key.get(a), key.get(b)
        if ia in sel and ib in sel:
            dashed(centre(pos[ia]), centre(pos[ib]), (70, 110, 200, 120), 3); n_e += 1
    for b in [k for k in key if key[k] in sel]:                                       # two-hop through an unselected entry
        a = parent.get(b)
        if a is None or key.get(a) in sel:
            continue
        aa = parent.get(a)
        if aa is not None and key.get(aa) in sel and (aa, b) not in direct:
            dashed(centre(pos[key[aa]]), centre(pos[key[b]]), (70, 110, 200, 60), 2, 8, 10); n_e2 += 1
    for i in chosen:
        e = ents[i]; x, y = xy(pos[i]); n = e["node"]
        if e["kind"] == "root" or e["n_reset"] > 0:
            dr.rectangle([x - 4, y - 4, x + W + 3, y + H + 3], outline=(220, 30, 30, 255), width=5)
        lab = f"s{e['scene']}#{e['j']} {e['kind']}" + (f" ← {e['fam_in'][0]}/{e['fam_in'][1][:9]}" if e.get("fam_in") else "") + (" FACE" if e.get("fam_in") and e["fam_in"][2] else "")
        dr.rectangle([x, y + H - 22, x + W, y + H], fill=(255, 255, 255, 170)); dr.text((x + 4, y + H - 20), lab, fill=(20, 20, 20, 255), font=f_s)
        dr.text((x + 4, y + 3), f"{n['cell']} | gap {n['gap_bin']} | {'touch' if n['touching'] else 'free'}{' | handoff' if n['handoff'] else ''}{' | settled' if n['settled'] else ''}", fill=(20, 20, 20, 255), font=f_s)
    dr.text((pad, 14), title, fill=(10, 10, 10, 255), font=f_t); dr.text((pad, 46), f"{len(chosen)} representative archived configurations of {len(ents)} (k-means medoids, roots forced in); red frame = root or reset-target state; dashed-light lines = executed primitive edges between shown states (direct {n_e}, two-hop {n_e2}); neighbours in the grid are neighbours in the state descriptor (PCA + assignment). Every tile is a restored recorded simulator state.", fill=(60, 60, 60, 255), font=f_s)
    out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.png"); im.save(tmp, optimize=True); tmp.replace(out); return dict(n_entries=len(ents), n_selected=len(chosen), edges_direct=n_e, edges_twohop=n_e2, size=[width, height])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctx", required=True); ap.add_argument("--out", required=True); ap.add_argument("--tile", nargs=2, type=int, default=[512, 384]); ap.add_argument("--k", type=int, default=100); x = ap.parse_args()
    d = Path(x.ctx); I, ents, edges = load_ctx(d)
    if not ents:
        print("no archive"); return
    X = descriptor(ents); chosen = select(X, ents, x.k); pos = layout(X, chosen); imgs = render_all(d, I, ents, chosen, x.tile); M = I["manifest"]
    title = f"{M['arm']} play graph — tool {M['tool'][4:]} · object {M['object_spec']['asset'][:40]} · fixture {M['fixture']} ({d.name})"
    info = compose(ents, chosen, pos, imgs, edges, x.tile, title, Path(x.out)); info.update(ctx=d.name, arm=M["arm"], tool=M["tool"], asset=M["object_spec"]["asset"], fixture=M["fixture"]); Path(x.out).with_suffix(".json").write_text(json.dumps(info)); print(json.dumps(info))


if __name__ == "__main__":
    main()
