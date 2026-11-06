"""Phase 2.13 videos. Every simulator image is an exact kinematic replay of logged states (joint positions and object pose set tick by tick from
ticks_*.npz and rendered; nothing re-simulated); force arrows are the logged simulated contact forces (N). Graph panes are drawn from the edge
ledger (graph.json) in canonical coordinates (cube-map cell x fixture relation), so motion in the pane means structure, never a layout change.
  hero       --arm G1 --seed 1   : the 27-context curriculum in order; per context a SCENE RESET slate, then real branches replayed at 0.6x with
                                   the context graph (bold) over the persisting library (faded); an edge is drawn only after its logged branch ends.
  microscope --arm G1 --seed 1 --ctx A-1-i : 20 verified edges of one graph (stratified deterministic sample), each: edge pops, its true rollout, result.
  pair       --ctx A-1-i --seed 1 --scene 0 : U / S / G0 / G1 on the identical scene, synchronised by charged tick (every labelled branch), 4x.
  bridge     --seed 1            : the first (curriculum order) G0/G1 chosen continuation that raised the tipping ease by >= 0.5 or reached the
                                   fixture, followed by a tool-induced face change at the next decision; U's branches from the same scene beside it.
  python scripts/v213/video213.py hero --arm G1 --seed 1 --out results/phase_2_13/videos/hero_G1_s1.mp4"""
import argparse, json, os, subprocess, sys
from pathlib import Path

import imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v212")
from opportunistic_play.reporting.mosaic import FONT, Thumb, project, short
from video212 import Track, cam_for, frame_cam, face_of, render as render_grid, VW, VH, SB

D = json.load(open("results/phase_2_13/DESIGN_213.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); ROOT = Path("results/phase_2_13/play")
MCOL = {"tip": (230, 75, 60), "fixture": (40, 190, 90), "pivot": (160, 90, 210), "slide": (70, 130, 230), "none": (150, 150, 150), "no contact": (235, 235, 235)}
NAMES = {"036_wood_block": "wood block (1)", "003_cracker_box": "cracker box (2)", "Wrigley_Orbit_Mint_Variety_18_Count": "flat Wrigley box (3)"}; TOOLN = {"ycb:040_large_marker": "large marker (A)", "ycb:011_banana": "banana (B)", "ycb:004_sugar_box": "sugar box (C)"}
FIXN = {"i": "straight wall (i)", "ii": "low step (ii)", "iii": "turned wall (iii)"}; FPS = 30; PER_TICK = 5                        # 0.6x: a 0.1 s tick shown for 5 frames at 30 fps
W, H = 1280, 720; SIMW, SIMH = 640, 480


def load_ctx(arm, seed, ctx):
    d = ROOT / arm / f"s{seed}" / ctx; I = json.loads((d / "index.json").read_text()); G = json.loads((d / "graph.json").read_text()); E = {e["eid"]: e for e in G["edges"]}
    recs = {}; ticks = {}
    for i in range(len(I["scenes"])):
        rf = d / f"rec_{i:05d}.json"; tf = d / f"ticks_{i:05d}.npz"
        if rf.exists():
            recs[i] = json.loads(rf.read_text())
        if tf.exists():
            ticks[i] = np.load(tf)
    return dict(dir=d, I=I, G=G, E=E, recs=recs, ticks=ticks, ctx=D["contexts"][ctx])


def arr_of(z, k):
    return dict(qpos=z[f"{k}/qpos"], p=z[f"{k}/p"], q=z[f"{k}/q"], F_robot=z[f"{k}/Fr"], F_step=z[f"{k}/Fs"])


# ---------------------------------------------------------------- graph pane in canonical coordinates
FACE_XY = {"-c2": (0.0, 0.0), "+c0": (1.0, 0.0), "-c0": (-1.0, 0.0), "+c1": (0.0, -1.0), "-c1": (0.0, 1.0), "+c2": (2.0, 0.0)}      # unfolded cube: the resting face -c2 in the centre
GAP_OFF = {"touch": -0.3, "near": 0.0, "far": 0.3, "none": 0.0}


def cell_xy(cell):
    parts = [cell[i:i + 3] for i in range(0, len(cell), 3)]; P = np.array([FACE_XY[p] for p in parts]); return P.mean(0)


def node_xy(key):
    cell, gap, yaw = key.split("|"); c = cell_xy(cell); return np.array([c[0] + 0.14 * (int(yaw) - 1.5), c[1] + GAP_OFF.get(gap, 0.0)])


class GraphPane:
    """Draws library edges (faded) and the current graph's edges (bold) up to a charged tick; the executing edge dashed; a new node pops."""

    def __init__(self, Wp, Hp, fonts):
        self.W, self.H, self.f = Wp, Hp, fonts; self.sx = Wp / 4.0; self.cx, self.cy = Wp * 0.38, Hp * 0.47

    def xy(self, key):
        p = node_xy(key); return (self.cx + p[0] * self.sx * 0.95, self.cy + p[1] * self.sx * 0.85)

    def draw(self, lib_edges, cur_edges, t, executing=None, pop=None, title="", legend=True):
        im = Image.new("RGB", (self.W, self.H), (26, 28, 34)); d = ImageDraw.Draw(im); f1, f2 = self.f
        for c, xy in FACE_XY.items():                                             # cell scaffold
            x, y = self.cx + xy[0] * self.sx * 0.95, self.cy + xy[1] * self.sx * 0.85; d.rectangle([x - 0.45 * self.sx, y - 0.4 * self.sx, x + 0.45 * self.sx, y + 0.4 * self.sx], outline=(60, 64, 72)); d.text((x - 0.43 * self.sx + 3, y - 0.4 * self.sx + 2), f"rest {c}", font=f2, fill=(110, 115, 125))
        def arrow(a, b, col, w, dashed=False):
            a, b = np.array(a), np.array(b); v = b - a; n = np.linalg.norm(v)
            if n < 1:
                r = 10; d.arc([a[0] - r, a[1] - r, a[0] + r, a[1] + r], 0, 300, fill=col, width=w); return
            u = v / n; p = np.array([-u[1], u[0]]); m = (a + b) / 2 + 12 * p
            pts = [tuple(a), tuple(m), tuple(b)]
            if dashed:
                for s in np.linspace(0, 1, 9)[:-1:2]:
                    d.line([tuple(a + (m - a) * s), tuple(a + (m - a) * (s + 0.12))], fill=col, width=w); d.line([tuple(m + (b - m) * s), tuple(m + (b - m) * (s + 0.12))], fill=col, width=w)
            else:
                d.line(pts, fill=col, width=w, joint="curve"); tip = b; back = m; uu = (tip - back) / max(np.linalg.norm(tip - back), 1e-6); pp = np.array([-uu[1], uu[0]])
                d.polygon([tuple(tip), tuple(tip - 9 * uu + 5 * pp), tuple(tip - 9 * uu - 5 * pp)], fill=col)
        nodes = {}; agg = {}
        for e in lib_edges:                                                      # the library is drawn aggregated: one faded line per (source node, destination node, mode), width by count
            k = (e["src"]["key"], e["dst"]["key"], e["mode"]); agg[k] = agg.get(k, 0) + 1
            for nd in (e["src"], e["dst"]):
                nodes[nd["key"]] = max(nodes.get(nd["key"], 0), 1)
        for (sk, dk, md), n in sorted(agg.items(), key=lambda kv: kv[1]):
            col = tuple(int(0.45 * c + 0.55 * 34) for c in MCOL.get(md, (120, 120, 120))); arrow(self.xy(sk), self.xy(dk), col, 1 + min(3, int(np.log2(n))))
        for e in cur_edges:
            if e["charged_after"] > t:
                continue
            arrow(self.xy(e["src"]["key"]), self.xy(e["dst"]["key"]), MCOL.get(e["mode"], (120, 120, 120)), 3)
            for nd in (e["src"], e["dst"]):
                nodes[nd["key"]] = 2
        if executing is not None:
            arrow(self.xy(executing["src"]["key"]), self.xy(executing["dst"]["key"]), (255, 255, 255), 2, dashed=True)
        for k, lvl in nodes.items():
            x, y = self.xy(k); r = 5 if lvl == 2 else 3; col = (240, 240, 240) if lvl == 2 else (120, 124, 130); d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        if pop is not None:
            x, y = self.xy(pop); r = 11; d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 230, 90), width=3)
        d.text((10, 8), title, font=f1, fill=(240, 240, 240))
        if legend:
            lx = 10; ly = self.H - 42
            for m in ("tip", "fixture", "pivot", "slide", "none"):
                d.rectangle([lx, ly + 4, lx + 12, ly + 14], fill=MCOL[m]); d.text((lx + 16, ly), m, font=f2, fill=(190, 190, 190)); lx += 24 + int(d.textlength(m, font=f2))
            d.text((10, ly + 20), "faded = library (earlier contexts, aggregated) · bold = this context · dashed = executing · ring = new node", font=f2, fill=(150, 150, 150))
        return im


# ---------------------------------------------------------------- simulator replay panel (one env at a time)
class Sim:
    def __init__(self, size=(SIMW, SIMH)):
        self.env = None; self.size = size; self.key = None

    def open(self, tool, asset, sc, cam):
        from opportunistic_play.envs.cube_scene import make_env
        from opportunistic_play.planning.eval28 import object_spec
        self.close(); fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(sc["fixtures"])] or None; self.cam = cam_for(cam["center"], cam["scale"])
        self.env = make_env(tool, step=fx is not None, render=True, render_size=self.size, cam=self.cam, object_spec=object_spec(TB, asset), fixtures=fx); u = self.u = self.env.unwrapped; q = sc["q_start_xyzw"]
        u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); self.env.reset(seed=1); self.TH = Thumb(u.obj.hull, 110)

    def close(self):
        if self.env is not None:
            self.env.close(); self.env = None

    def frame(self, arr, j, f2):
        from mani_skill.utils.structs.pose import Pose
        u = self.u; u.agent.robot.set_qpos(torch.as_tensor(np.asarray(arr["qpos"][j], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(arr["p"][j], np.float32))[None], torch.as_tensor(np.asarray(arr["q"][j], np.float32))[None]))
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(sim)
        for key, col, nm in (("F_robot", (255, 140, 30), "tool"), ("F_step", (40, 210, 90), "fixture")):
            f = arr[key][j]
            if not np.isnan(f[0]) and f[0] > 0.5:
                x = np.asarray(f[4:7]); v = np.asarray(f[1:4]); v = v / max(np.linalg.norm(v), 1e-9) * min(0.03 + 0.0015 * f[0], 0.12)
                a, b = np.asarray(project(x, self.cam, self.size), float), np.asarray(project(x + v, self.cam, self.size), float); d.line([tuple(a), tuple(b)], fill=(0, 0, 0), width=8); d.line([tuple(a), tuple(b)], fill=col, width=5)
                d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=col, outline=(0, 0, 0)); lab = f"{nm}→object {f[0]:.0f} N"; tx, ty = b + np.array([6, -8]); w_ = d.textlength(lab, font=f2); d.rectangle([tx - 3, ty - 2, tx + w_ + 3, ty + 16], fill=(20, 20, 20)); d.text((tx, ty), lab, font=f2, fill=col)
        d.text((8, self.size[1] - 22), "replay of logged simulator states · simulated contact forces", font=f2, fill=(235, 235, 235), stroke_width=2, stroke_fill=(0, 0, 0))
        return sim


def slate(text_lines, fonts, n=36):
    im = Image.new("RGB", (W, H), (245, 245, 242)); d = ImageDraw.Draw(im); y = 200
    for s, big in text_lines:
        d.text((80, y), s, font=fonts[0] if big else fonts[1], fill=(25, 30, 35) if big else (70, 75, 80)); y += 40 if big else 26
    return [np.asarray(im)] * n


def label_edge(e):
    L = e["labels"]; tags = []
    if L["face_change"] and L["contact"]:
        tags.append("TOOL-INDUCED FACE CHANGE")
    elif L["face_change"]:
        tags.append("passive face change (no tool contact)")
    if L["env"]:
        tags.append("fixture contact")
    if L["tip_onset"] and not L["face_change"]:
        tags.append("tip onset, fell back")
    return tags


def hero(arm, seed, out, short=False):
    f1 = ImageFont.truetype(FONT, 22); f2 = ImageFont.truetype(FONT, 15); f3 = ImageFont.truetype(FONT, 13); GP = GraphPane(W - SIMW - 30, SIMH, (f1, f2)); sim = Sim(); wr = imageio.get_writer(out + ".tmp.mp4", fps=FPS, codec="libx264", pixelformat="yuv420p", quality=7, macro_block_size=2)
    lib = []; cum = dict(ticks=0, edges=0, nodes=set(), tips=0, ftips=0); man = dict(video=os.path.basename(out), arm=arm, seed=seed, contexts=[], fps=FPS, per_tick=PER_TICK, playback="0.6x")
    for k, cid in enumerate(D["curriculum"]):
        d = ROOT / arm / f"s{seed}" / cid
        if not (d / "index.json").exists() or json.loads((d / "index.json").read_text()).get("status") != "COMPLETE":
            man["contexts"].append(dict(ctx=cid, status="omitted (session not complete)")); continue
        X = load_ctx(arm, seed, cid); c = X["ctx"]; E = X["G"]["edges"]; recs0 = X["recs"].get(0, [])
        chosen = [r for r in recs0 if r.get("chosen")]; mapped = [r for r in recs0 if r.get("source") == "gmap"]
        show = (chosen[:4] if short else chosen[:6]) if k == 0 else (([mapped[0]] if mapped else chosen[:1]) if short else ([mapped[0]] if mapped else []) + chosen[:1])
        src = X["I"]["manifest"].get("library", [])
        frames = slate([(f"SCENE RESET · context {k + 1}/27: {cid}", True), (f"held tool: {TOOLN[c['tool']]}   target: {NAMES[c['object']]}   fixture: {FIXN[c['fixture']]}", False),
                        (f"budget {c['budget']:,} charged ticks · seed {seed} · arm {arm}", False), ("source graphs mapped into this context: " + (", ".join(f"{s['ctx']} ({s['edges']} edges, w {s['w']})" for s in src) if src else "none (fresh graph)"), False),
                        ("The physical scene is reset; the graph library persists. Branches below are logged simulator rollouts replayed at 0.6x.", False)], (f1, f2))
        for fr in frames:
            wr.append_data(fr)
        t_ctx = 0; sc = X["I"]["scenes"][0]; cam = frame_cam([p for r in show for p in arr_of(X["ticks"][0], r["tick_key"])["p"]], sc["xy"]); sim.open(c["tool"], c["object"], sc, cam); cur_shown = []
        for r in show:
            e = X["E"][r["eid"]]; arr = arr_of(X["ticks"][0], r["tick_key"]); n = len(arr["qpos"]); t_before = e["charged_before"]
            for j in range(n):
                s_im = sim.frame(arr, j, f2); g_im = GP.draw(lib, cur_shown, 10 ** 9, executing=e, title=f"{cid} graph (bold) over the library ({len(lib)} edges)")
                can = Image.new("RGB", (W, H), (18, 20, 24)); can.paste(s_im, (10, 50)); can.paste(g_im, (SIMW + 20, 50)); dd = ImageDraw.Draw(can)
                dd.text((10, 10), f"{cid} · {TOOLN[c['tool']]} · {NAMES[c['object']]} · {FIXN[c['fixture']]} · decision {r['decision']} · {'continued' if r.get('chosen') else 'counterfactual branch'}" + (f" · mapped from {e['mapped_from']}" if e.get("mapped_from") and r.get("source") == "gmap" else ""), font=f1, fill=(245, 245, 245))
                y = SIMH + 60; dd.text((10, y), f"from node {e['src']['key']} (tipping ease {e['src']['tip_ease']:.2f})  →  executing: {r.get('source')} contact, {e['ticks']} ticks", font=f2, fill=(220, 220, 220))
                dd.text((10, y + 22), f"context charged ticks {t_before + j + 1:,} / {c['budget']:,} · cumulative {cum['ticks'] + t_before + j + 1:,} · library {len(lib)} edges, {len(cum['nodes'])} nodes · tool-induced face changes so far {cum['tips']} (with fixture {cum['ftips']})", font=f2, fill=(180, 180, 180))
                dd.text((10, y + 44), f"original tick {j} of this branch · sim time {0.1 * j:.1f} s · playback 0.6x", font=f3, fill=(150, 150, 150)); can.paste(sim.TH.draw(R.from_quat([arr["q"][j][1], arr["q"][j][2], arr["q"][j][3], arr["q"][j][0]]).as_matrix()), (W - 120, H - 120)); dd.text((W - 120, H - 138), "object now", font=f3, fill=(170, 170, 170))
                for _ in range(PER_TICK):
                    wr.append_data(np.asarray(can))
            cur_shown.append(e); tags = label_edge(e)                                       # the edge is added only after its logged branch ended
            for _ in range(int(0.7 * FPS)):
                g_im = GP.draw(lib, cur_shown, 10 ** 9, pop=e["dst"]["key"], title=f"{cid} graph (bold) over the library ({len(lib)} edges)"); can = Image.new("RGB", (W, H), (18, 20, 24)); can.paste(s_im, (10, 50)); can.paste(g_im, (SIMW + 20, 50)); dd = ImageDraw.Draw(can)
                dd.text((10, 10), f"{cid} · result: {e['mode'].upper()} → node {e['dst']['key']} (tipping ease {e['dst']['tip_ease']:.2f}) · settled tilt {e['tilt_settled']:.0f}° · peak force {e['force']:.0f} N", font=f1, fill=MCOL.get(e["mode"], (245, 245, 245)))
                dd.text((10, SIMH + 60), " · ".join(tags) if tags else "no face change", font=f2, fill=(255, 220, 120) if tags else (170, 170, 170)); wr.append_data(np.asarray(can))
            man["contexts"].append(dict(ctx=cid, eid=e["eid"], decision=r["decision"], chosen=bool(r.get("chosen")), mode=e["mode"], mapped_from=e.get("mapped_from"), ticks=e["ticks"]))
        sim.close(); lib = lib + E; cum["ticks"] += min(X["I"]["ticks"], c["budget"]); cum["tips"] += sum(x["labels"]["face_change"] and x["labels"]["contact"] for x in E); cum["ftips"] += sum(x["labels"]["face_change"] and x["labels"]["contact"] and x["labels"]["env"] for x in E); cum["nodes"] |= {x["dst"]["key"] for x in E} | {x["src"]["key"] for x in E}
    wr.close(); os.replace(out + ".tmp.mp4", out); Path(out + ".json").write_text(json.dumps(man, indent=1)); return man


def microscope(arm, seed, ctx, out, n_edges=20):
    X = load_ctx(arm, seed, ctx); c = X["ctx"]; E = [e for e in X["G"]["edges"] if e["labels"]["contact"] and e["scene"] in X["ticks"]]; rng = np.random.default_rng(213)
    strata = [("tool-induced face change", [e for e in E if e["labels"]["face_change"]], 6), ("fixture", [e for e in E if e["mode"] == "fixture" and not e["labels"]["face_change"]], 5), ("pivot", [e for e in E if e["mode"] == "pivot"], 2), ("slide", [e for e in E if e["mode"] == "slide"], 5), ("none", [e for e in E if e["mode"] == "none"], 2)]
    sel = []
    for name, pool, k in strata:
        pool = [e for e in pool if e not in sel]; idx = rng.permutation(len(pool))[:k]; sel += [pool[i] for i in sorted(idx)]
    rest = [e for e in E if e not in sel]; idx = rng.permutation(len(rest))[:max(0, n_edges - len(sel))]; sel += [rest[i] for i in sorted(idx)]; sel = sel[:n_edges]
    f1 = ImageFont.truetype(FONT, 22); f2 = ImageFont.truetype(FONT, 15); f3 = ImageFont.truetype(FONT, 13); GP = GraphPane(W - SIMW - 30, SIMH, (f1, f2)); sim = Sim(); wr = imageio.get_writer(out + ".tmp.mp4", fps=FPS, codec="libx264", pixelformat="yuv420p", quality=7, macro_block_size=2)
    man = dict(video=os.path.basename(out), arm=arm, seed=seed, ctx=ctx, n_eligible=len(E), n_shown=len(sel), rule="stratified deterministic sample (seed 213): face changes, fixture, pivot, slide, none, then any", edges=[]); allE = X["G"]["edges"]
    for fr in slate([(f"Twenty edges, one graph — {ctx} ({TOOLN[c['tool']]}, {NAMES[c['object']]}, {FIXN[c['fixture']]})", True), (f"{len(allE)} executed edges, {len(X['G']['visits'])} decision nodes, arm {arm}, seed {seed}; {len(sel)} edges shown ({len(E)} eligible with tool contact)", False),
                     ("For each edge: it pops in the graph, its logged rollout replays at 0.6x with simulated forces, then the reached node and realised mode.", False), ("A sampled tour, not a success rate: aggregate counts are in the results tables.", False)], (f1, f2)):
        wr.append_data(fr)
    for k, e in enumerate(sel):
        sc = X["I"]["scenes"][e["scene"]]; arr = arr_of(X["ticks"][e["scene"]], e["tick_key"]); cam = frame_cam(arr["p"], sc["xy"]); sim.open(c["tool"], c["object"], sc, cam); n = len(arr["qpos"])
        head = f"edge {k + 1}/{len(sel)} · {e['eid']} · {e['src']['key']} → {e['dst']['key']} · proposed by {e['family']}" + (f" · mapped from {e['mapped_from']}" if e.get("mapped_from") else "")
        for phase, nf in (("pop", int(0.6 * FPS)), ("roll", n * PER_TICK), ("result", int(1.2 * FPS))):
            for i in range(nf):
                j = min(n - 1, i // PER_TICK) if phase == "roll" else (0 if phase == "pop" else n - 1); s_im = sim.frame(arr, j, f2)
                g_im = GP.draw([x for x in allE if x is not e], [], 10 ** 9, executing=(e if phase != "result" else None), pop=(e["dst"]["key"] if phase == "result" else None), title=f"{len(allE)} verified edges of {ctx} · this one highlighted")
                if phase == "result":
                    g_im2 = GP.draw([x for x in allE if x is not e], [e], 10 ** 9, pop=e["dst"]["key"], title=f"{len(allE)} verified edges of {ctx} · this one highlighted"); g_im = g_im2
                can = Image.new("RGB", (W, H), (18, 20, 24)); can.paste(s_im, (10, 50)); can.paste(g_im, (SIMW + 20, 50)); dd = ImageDraw.Draw(can); dd.text((10, 10), head, font=f1, fill=(245, 245, 245)); y = SIMH + 60
                L = e["labels"]; seq = L["seq"].replace("R", "tool ").replace("T", "table ").replace("F", "fixture ")
                dd.text((10, y), f"contact sequence (R tool, T table, F fixture): {L['seq']}", font=f2, fill=(210, 210, 210)); dd.text((10, y + 22), f"source node: tipping ease {e['src']['tip_ease']:.2f}, gap {e['src']['gap_bin']} · ticks {e['ticks']} · peak force {e['force']:.0f} N (simulated) · high-force ticks {e['hi_force_ticks']}", font=f2, fill=(180, 180, 180))
                res = f"{'→ ' if phase == 'result' else ''}realised: {e['mode'].upper()} · settled tilt {e['tilt_settled']:.0f}° (peak {e['tilt_peak']:.0f}°) · " + (" · ".join(label_edge(e)) or "no face change")
                dd.text((10, y + 44), res if phase == "result" else f"original tick {j} / {n} · playback 0.6x", font=f2, fill=MCOL.get(e["mode"], (235, 235, 235)) if phase == "result" else (150, 150, 150))
                can.paste(sim.TH.draw(R.from_quat([arr["q"][j][1], arr["q"][j][2], arr["q"][j][3], arr["q"][j][0]]).as_matrix()), (W - 120, H - 120)); dd.text((W - 120, H - 138), "object now", font=f3, fill=(170, 170, 170)); wr.append_data(np.asarray(can))
        man["edges"].append(dict(k=k + 1, eid=e["eid"], scene=e["scene"], tick_key=e["tick_key"], src=e["src"]["key"], dst=e["dst"]["key"], mode=e["mode"], labels={k_: v for k_, v in e["labels"].items() if k_ != "seq"}, seq=e["labels"]["seq"], ticks=e["ticks"], force=e["force"]))
        sim.close()
    wr.close(); os.replace(out + ".tmp.mp4", out); Path(out + ".json").write_text(json.dumps(man, indent=1)); return man


class Panel213(Track):
    """2.12 track (same replay, forces and mode timeline) with the 2.13 sidebar: node and tipping ease, the graph's prediction or the mapped source, the realised mode and node, face-change label."""

    def frame(self, k, fonts, W_, H_):
        from mani_skill.utils.structs.pose import Pose
        f1, f2 = fonts; can = Image.new("RGB", (W_, H_), (18, 20, 24)); dc = ImageDraw.Draw(can)
        if not self.segs:
            dc.text((20, H_ // 2 - 30), self.title, font=f1, fill=(230, 230, 230)); return can
        s, j = self.locate(k); arr, info = s["arr"], s["info"]
        if self.cur != s["scene"]:
            self.open(s["scene"])
        u = self.u; u.agent.robot.set_qpos(torch.as_tensor(np.asarray(arr["qpos"][j], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(arr["p"][j], np.float32))[None], torch.as_tensor(np.asarray(arr["q"][j], np.float32))[None]))
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(sim); hi = False
        for key, col, nm in (("F_robot", (255, 140, 30), "tool"), ("F_step", (40, 210, 90), "fixture")):
            f = arr[key][j]
            if not np.isnan(f[0]) and f[0] > 0.5:
                hi = hi or (key == "F_robot" and f[0] > 45); x = np.asarray(f[4:7]); v = np.asarray(f[1:4]); v = v / max(np.linalg.norm(v), 1e-9) * min(0.03 + 0.0015 * f[0], 0.12)
                a, b = np.asarray(project(x, self.cam, (VW, VH)), float), np.asarray(project(x + v, self.cam, (VW, VH)), float); d.line([tuple(a), tuple(b)], fill=(0, 0, 0), width=8); d.line([tuple(a), tuple(b)], fill=col, width=5)
                d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=col, outline=(0, 0, 0)); lab = f"{nm}→object {f[0]:.0f} N"; tx, ty = b + np.array([6, -8]); w_ = d.textlength(lab, font=f2); d.rectangle([tx - 3, ty - 2, tx + w_ + 3, ty + 16], fill=(20, 20, 20)); d.text((tx, ty), lab, font=f2, fill=col)
        d.text((8, VH - 22), "replay of logged states · simulated forces", font=f2, fill=(235, 235, 235), stroke_width=2, stroke_fill=(0, 0, 0)); can.paste(sim, (0, 0)); x0 = VW + 8; y = 6; dc.text((x0, y), self.title, font=f1, fill=(245, 245, 245)); y += 26
        can.paste(self.TH.draw(R.from_quat([arr["q"][j][1], arr["q"][j][2], arr["q"][j][3], arr["q"][j][0]]).as_matrix()), (x0 + SB - 110, y)); dc.text((x0, y + 4), "object now", font=f2, fill=(170, 170, 170)); dc.text((x0, y + 24), f"support face {face_of(arr['q'][j])}", font=f2, fill=(210, 210, 210)); y += 102
        real = info.get("mode"); L = [(f"tool: {short(self.tool)}", (210, 210, 210)), (f"object: {info.get('obj', '')}", (210, 210, 210)), (info.get("fixture", ""), (170, 170, 170)), (info.get("id", ""), (150, 150, 150)), (f"seed {self.seed} · tick {info.get('t0', 0) + j}", (150, 150, 150)),
             (info.get("act", ""), (200, 200, 200)), (info.get("pred", "") or "", (200, 200, 200)), (info.get("rank", ""), (170, 170, 170)),
             ("outcome: " + ("NO CONTACT" if real == "no contact" else str(real).upper()), (240, 110, 90) if real == "no contact" else ((90, 225, 120) if real in ("tip", "fixture", "pivot") else (235, 235, 235))),
             (info.get("note", ""), (210, 210, 210)), (f"peak force {info.get('peak', 0):.0f} N" + ("  · now > 45 N" if hi else ""), (255, 160, 60) if hi else (170, 170, 170)), (info.get("note2", ""), (255, 220, 120))]
        for t, col in L:
            if t:
                dc.text((x0, y), t[:34], font=f2, fill=col); y += 18
        if self.timeline is not None:
            import video212 as v2; y0 = VH + 6; x1, x2 = 10, W_ - 10; sc = (x2 - x1) / v2.BUD; tk = info.get("t0", 0) + j
            for t0, ln, m in self.timeline:
                dc.rectangle([x1 + t0 * sc, y0, x1 + (t0 + ln) * sc, y0 + 14], fill=MCOL.get(m, (120, 120, 120)))
            dc.line([(x1 + tk * sc, y0 - 3), (x1 + tk * sc, y0 + 17)], fill=(255, 255, 255), width=3); dc.text((x1, y0 + 15), f"tick {tk:,} / {v2.BUD:,}", font=f2, fill=(170, 170, 170)); lx = x1 + 150
            for m in ("tip", "fixture", "pivot", "slide", "none", "no contact"):
                dc.rectangle([lx, y0 + 19, lx + 10, y0 + 29], fill=MCOL[m]); dc.text((lx + 13, y0 + 15), m, font=f2, fill=(170, 170, 170)); lx += 22 + int(dc.textlength(m, font=f2))
        return can


ARMN = {"U": "U · uniform play", "S": "S · frozen atlas", "G0": "G0 · graph frontier", "G1": "G1 · graph + sources", "G2n": "G2n · tip-targeted graph", "G2": "G2 · tip-targeted + sources", "GS": "GS · atlas proposals + graph", "G0c": "G0c · graph continuation only", "G0l": "G0l · graph labelled set only"}


def pair(ctx, seed, scene, out, arms=("U", "S", "G0", "G1"), root=None):
    global ROOT
    if root is not None:
        ROOT = Path(root)
    arms = [(a, ARMN.get(a, a)) for a in arms]; tr = []; sel = {}; c = D["contexts"][ctx]
    for arm, name in arms:
        X = load_ctx(arm, seed, ctx); I = X["I"]; segs = []; cum = 0; scenes = {}; tl = []; sc = I["scenes"][scene]; scenes[scene] = dict(boxes=sc["fixtures"], origin=sc["xy"], q_start=sc["q_start_xyzw"]); fx = FIXN[c["fixture"]]
        for r in X["recs"].get(scene, []):
            e = X["E"][r["eid"]]; k = r["tick_key"]; arr = arr_of(X["ticks"][scene], k); pred = r.get("pred213") or {}
            segs.append(dict(arr=arr, info=dict(id=f"dec {r['decision']} · {'continued' if r.get('chosen') else 'branch'} · {e['eid'].split(':')[1]}", obj=NAMES[c["object"]], fixture=f"fixture: {FIXN[c['fixture']]}", t0=cum, act=f"node {e['src']['key']} ease {e['src']['tip_ease']:.2f}", pred=(f"mapped from {e['mapped_from']}" if e.get("mapped_from") else (f"graph: nov {pred.get('nov', 0):.2f} ease {pred.get('ease', 0):.2f}" if pred else None)),
                                                 rank=f"proposed by: {r.get('source')}", mode=e["mode"], peak=e["force"], note=f"tilt {e['tilt_settled']:.0f}° → {e['dst']['key']}", note2=(" · ".join(label_edge(e)))), scene=scene)); tl.append((cum, len(arr["qpos"]), e["mode"])); cum += len(arr["qpos"])
        sel[arm] = dict(branches=len(segs), ticks=cum, tool_tips=sum(1 for r in X["recs"].get(scene, []) if X["E"][r["eid"]]["labels"]["face_change"] and X["E"][r["eid"]]["labels"]["contact"]))
        tr.append(Panel213(asset=c["object"], tool=c["tool"], title=name, segs=segs, scenes=scenes, seed=seed, timeline=tl, n=max(cum, 1)))
    cam = frame_cam([p for t in tr for sg in t.segs for p in sg["arr"]["p"]], tr[0].scenes[scene]["origin"])
    for t in tr:
        t.scenes[scene]["cam"] = cam
    import video212; video212.BUD = max(t.n for t in tr)
    render_grid(tr, out, 2, 2, 20, 1, VH + 34 + 8); man = dict(video=os.path.basename(out), ctx=ctx, seed=seed, scene=scene, arms=sel, root=str(ROOT), playback="4x (2 ticks per frame at 20 fps)", note="identical scene for every arm; every labelled branch replayed in charged order, counterfactual branches included")
    Path(out + ".json").write_text(json.dumps(man, indent=1)); return man


def find_bridge(seed):
    for arm in ("G1", "G0"):
        for cid in D["curriculum"]:
            d = ROOT / arm / f"s{seed}" / cid
            if not (d / "index.json").exists():
                continue
            X = load_ctx(arm, seed, cid)
            for i, recs in sorted(X["recs"].items()):
                ch = {r["decision"]: r for r in recs if r.get("chosen")}
                for dd, r in sorted(ch.items()):
                    e = X["E"][r["eid"]]; raised = e["dst"]["tip_ease"] - e["src"]["tip_ease"] >= 0.5 or (e["src"]["gap_bin"] != "touch" and e["dst"]["gap_bin"] == "touch")
                    if not raised or i not in X["ticks"]:
                        continue
                    nxt = [x for x in recs if x["decision"] == dd + 1 and X["E"][x["eid"]]["labels"]["face_change"] and X["E"][x["eid"]]["labels"]["contact"]]
                    if nxt:
                        return dict(arm=arm, ctx=cid, scene=i, bridge=r, tip=nxt[0], X=X)
    return None


def bridge(seed, out):
    b = find_bridge(seed)
    if b is None:
        Path(out + ".json").write_text(json.dumps(dict(video=None, status="omitted: no chosen continuation that raised tipping ease >= 0.5 / reached the fixture was followed by a tool-induced face change at the next decision", seed=seed))); print("no bridge event"); return None
    X = b["X"]; c = D["contexts"][b["ctx"]]; sc = X["I"]["scenes"][b["scene"]]; f1 = ImageFont.truetype(FONT, 22); f2 = ImageFont.truetype(FONT, 15); f3 = ImageFont.truetype(FONT, 13); sim = Sim(); wr = imageio.get_writer(out + ".tmp.mp4", fps=FPS, codec="libx264", pixelformat="yuv420p", quality=7, macro_block_size=2)
    U = load_ctx("U", seed, b["ctx"]); Ur = [r for r in U["recs"].get(b["scene"], []) if r.get("chosen")][:2]; seqs = [("graph arm " + b["arm"], X, [b["bridge"], b["tip"]]), ("U · uniform play (same scene, same start)", U, Ur)]
    allp = [p for _, Y, rs in seqs for r in rs for p in arr_of(Y["ticks"][b["scene"]], r["tick_key"])["p"]]; cam = frame_cam(allp, sc["xy"]); GP = GraphPane(W - SIMW - 30, SIMH, (f1, f2))
    for fr in slate([(f"Bridge-to-tip: {b['ctx']} · scene {b['scene']} · seed {seed}", True), ("Rule (frozen before outcomes): the first chosen continuation that raised the tipping ease by >= 0.5 or reached the fixture,", False), ("followed by a tool-induced settled face change at the next decision. One event, not a rate: aggregate counts in the tables.", False), (f"{TOOLN[c['tool']]} · {NAMES[c['object']]} · {FIXN[c['fixture']]}", False)], (f1, f2)):
        wr.append_data(fr)
    for title, Y, rs in seqs:
        sim.open(c["tool"], c["object"], sc, cam)
        for r in rs:
            e = Y["E"][r["eid"]]; arr = arr_of(Y["ticks"][b["scene"]], r["tick_key"]); n = len(arr["qpos"])
            for j in list(range(n)) + [n - 1] * int(0.8 * FPS):
                s_im = sim.frame(arr, j, f2); g_im = GP.draw([], [x for x in Y["G"]["edges"] if x["scene"] == b["scene"] and x["charged_after"] <= e["charged_after"]], 10 ** 9, executing=(e if j < n - 1 else None), pop=(e["dst"]["key"] if j == n - 1 else None), title=f"graph of this scene so far ({title})")
                can = Image.new("RGB", (W, H), (18, 20, 24)); can.paste(s_im, (10, 50)); can.paste(g_im, (SIMW + 20, 50)); dd = ImageDraw.Draw(can)
                dd.text((10, 10), f"{title} · decision {r['decision']} · {e['family']} contact" + (f" · mapped from {e['mapped_from']}" if e.get("mapped_from") else ""), font=f1, fill=(245, 245, 245)); y = SIMH + 60
                dd.text((10, y), f"{e['src']['key']} (ease {e['src']['tip_ease']:.2f}, gap {e['src']['gap_bin']}) → {e['dst']['key']} (ease {e['dst']['tip_ease']:.2f}, gap {e['dst']['gap_bin']}) · {e['mode'].upper()} · " + (" · ".join(label_edge(e)) or "no face change"), font=f2, fill=MCOL.get(e["mode"], (220, 220, 220)))
                dd.text((10, y + 22), f"original tick {min(j, n - 1)} / {n} · playback 0.6x · peak force {e['force']:.0f} N (simulated)", font=f3, fill=(150, 150, 150)); can.paste(sim.TH.draw(R.from_quat([arr["q"][j][1], arr["q"][j][2], arr["q"][j][3], arr["q"][j][0]]).as_matrix()), (W - 120, H - 120))
                for _ in range(PER_TICK if j < n - 1 else 1):
                    wr.append_data(np.asarray(can))
        sim.close()
    wr.close(); os.replace(out + ".tmp.mp4", out); man = dict(video=os.path.basename(out), arm=b["arm"], ctx=b["ctx"], scene=b["scene"], seed=seed, bridge=b["bridge"]["eid"], tip=b["tip"]["eid"], U_branches=[r["eid"] for r in Ur]); Path(out + ".json").write_text(json.dumps(man, indent=1)); return man


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["hero", "microscope", "pair", "bridge"]); ap.add_argument("--arm", default="G1"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--ctx", default="A-1-i"); ap.add_argument("--scene", type=int, default=0); ap.add_argument("--out", required=True); ap.add_argument("--short", action="store_true"); ap.add_argument("--arms", nargs="*", default=None); ap.add_argument("--root", default=None); a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if Path(a.out).exists():
        print("exists", a.out); return
    {"hero": lambda: hero(a.arm, a.seed, a.out, short=a.short), "microscope": lambda: microscope(a.arm, a.seed, a.ctx, a.out), "pair": lambda: pair(a.ctx, a.seed, a.scene, a.out, arms=tuple(a.arms) if a.arms else ("U", "S", "G0", "G1"), root=a.root), "bridge": lambda: bridge(a.seed, a.out)}[a.mode]()
    if Path(a.out).exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "3", "-i", a.out, "-frames:v", "1", "-vf", "scale=1100:-2", a.out[:-4] + ".jpg"], check=False); print("wrote", a.out)


if __name__ == "__main__":
    main()
