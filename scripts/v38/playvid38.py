"""Phase 3.8 play documentary clip: the chronological play of ONE context (tool-object-fixture) replayed from the recorded branch shards at 1.0x
simulation speed (10 ticks per second; every recorded tick rendered once and held for three 30-fps frames).
Main view: the full simulation scene; previously visited object configurations (archived states so far, deduplicated) are drawn as
transparent ghosts of the object inside the scene (depth-tested, alpha 0.22, never within 4 cm of the live object); the top-right inset shows the
contact graph so far (G_dyn nodes placed by a fixed PCA of the context's state descriptor, edges = executed branches, red = roots, current
node highlighted); the right sidebar shows the percentage of the charged budget played, the decision / branch, the primitive and its
endpoint, the reset bucket and reason, and the running coverage counts. Every reset is a labelled pause (1.5 s) that names the reset target
and the reason; branches without a recorded shard (contexts collected before 23:05 on 2026-11-12 stored only contact branches) appear as an
explicit "time jump" card with their charged ticks. Nothing is staged or re-simulated.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v38/playvid38.py --ctx results/phase_3_8/play/E/T17-O13-step-g0 --out results/phase_3_8/videos/play/E_T17-O13-step-g0.mp4 [--max-ticks 0]"""
import argparse, json, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play36 as P36
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.planning.eval28 import object_spec

CAT = P36.CAT; VW, VH, SB = 960, 720, 300; FPS = 30; HOLD = 3; N_GHOST = 8; GHOST_CLEAR = 0.06
BUCKET_TEXT = dict(b_root="new root: a fresh validated start state of this scene (synthetic initialisation unless 'ordinary'); no physical edge", b_local="local continuation: the object stays where the chosen branch left it (its end state restored)", b_glob="global archive reset: an older archived state chosen by inverse visits x macro-edge deficit; no physical edge", b_err="model-error bucket: an archived transient / handoff state (uncertain transition); no physical edge", b_cov="global fine-graph reset (inverse visits, GR rule); no physical edge", b_rand="global random archive reset; no physical edge")


def font(sz, bold=False):
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def load_ctx(d):
    I = json.loads((d / "index.json").read_text()); scenes = []
    for si, sc in enumerate(I["scenes"]):
        af = d / f"arch_{si:05d}.json"; rf = d / f"rec_{si:05d}.json"; nf = d / f"sc_{si:05d}.npz"
        if not af.exists() or not rf.exists():
            continue
        A = json.loads(af.read_text()); recs = json.loads(rf.read_text()); Z = np.load(nf) if nf.exists() else None; scenes.append(dict(si=si, sc=sc, A=A, recs=recs, Z=Z))
    return I, scenes


def descriptor(e):
    n = e["node"]; Rc = wxyz_to_R(e["q"]); g = Rc.inv().apply([0, 0, -1.0]); yaw = Rc.as_euler("zyx")[0]; com = n.get("com", e["p"])
    return [*g, np.sin(yaw), np.cos(yaw), com[0] / 0.1, com[1] / 0.1, com[2] / 0.05, min(n.get("gap") or 0.3, 0.3) / 0.1, float(n["touching"]), float(n["handoff"]), float(n["settled"])]


class GraphInset:
    def __init__(self, scenes, w=300, h=220):
        self.w, self.h = w, h; X = []; self.key = {}
        for s in scenes:
            for e in s["A"]["entries"]:
                self.key[(s["si"], e["j"])] = len(X); X.append(descriptor(e))
        X = np.array(X, float) if X else np.zeros((1, 13)); X = (X - X.mean(0)) / np.maximum(X.std(0), 1e-6); U, S, Vt = np.linalg.svd(X - X.mean(0), full_matrices=False); P = (X - X.mean(0)) @ Vt[:2].T
        P = (P - P.min(0)) / np.maximum(P.max(0) - P.min(0), 1e-9); self.pos = {k: (14 + P[i, 0] * (w - 28), 24 + P[i, 1] * (h - 40)) for k, i in self.key.items()}; self.nodes = []; self.edges = []; self.roots = set()

    def add_node(self, k, root=False):
        if k not in self.nodes:
            self.nodes.append(k)
        if root:
            self.roots.add(k)

    def add_edge(self, a, b, face):
        self.edges.append((a, b, face))

    def draw(self, cur, last_edge=None):
        im = Image.new("RGBA", (self.w, self.h), (255, 255, 255, 215)); d = ImageDraw.Draw(im); f = font(12); d.text((6, 4), f"graph so far: {len(self.nodes)} states · {len(self.edges)} edges", font=f, fill=(30, 30, 30, 255))
        for a, b, face in self.edges:
            if a in self.pos and b in self.pos:
                d.line([self.pos[a], self.pos[b]], fill=(60, 110, 200, 150) if not face else (230, 120, 20, 200), width=2 if not face else 3)
        if last_edge and all(k in self.pos for k in last_edge):
            d.line([self.pos[last_edge[0]], self.pos[last_edge[1]]], fill=(20, 20, 20, 255), width=3)
        for k in self.nodes:
            x, y = self.pos.get(k, (0, 0)); r = 4; col = (220, 40, 40, 255) if k in self.roots else (70, 70, 80, 255); d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        if cur in self.pos:
            x, y = self.pos[cur]; d.ellipse([x - 8, y - 8, x + 8, y + 8], outline=(20, 140, 60, 255), width=3)
        d.text((6, self.h - 16), "red root · orange face-change edge · green ring current", font=font(11), fill=(60, 60, 60, 255)); return im


class Clip:
    def __init__(self, d, out, max_ticks=0, ghost_alpha=0.22):
        self.d = d; self.out = Path(out); self.I, self.scenes = load_ctx(d); self.M = self.I["manifest"]; self.total = int(self.I["ticks"]); self.max_ticks = max_ticks; self.alpha = ghost_alpha; self.G = GraphInset(self.scenes); self.f1, self.f2, self.f3 = font(17, True), font(14), font(12)
        self.played = 0; self.counts = dict(face=0, handoffs=0, nodes=0, edges=0, resets=0, roots=0); self.ghosts = []; self.proc = None; self.n_frames = 0

    # ------------------------------------------------------------------ env with ghost actors
    def open(self, sc):
        tool = self.M["tool"]; grasp = CAT["grasps"][self.M["grasp_id"]]; split = json.loads(Path(__import__("os").environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")).read_text()); spec = object_spec(split, self.M["object_spec"]["asset"])
        fx = [dict(name=f"fx{k}", center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0), mu=b.get("mu", 0.6)) for k, b in enumerate(sc["fixtures"])] or None; xy = sc["xy"]
        self.cam = [[xy[0] + 0.55, xy[1] - 0.62, 0.40], [xy[0], xy[1], 0.03]]; self.env = make_rigid_env(tool, np.asarray(grasp["T_GT"], float), grasp_width=grasp["width"], tool_collision=CAT["tools"][tool]["collision"], object_spec=spec, fixtures=fx, render=True, render_size=(VW, VH), cam=self.cam); u = self.env.unwrapped
        q = sc["q_start_xyzw"]; u.set_start(np.array([*xy, 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); self.env.reset(seed=1); self.u = u; self.ghost_actors = self._build_ghosts(u)

    def _build_ghosts(self, u):
        """Ghost = the object's hull feature edges as thin capsules (the Phase 3.6 goal-ghost construction: depth-tested, never hides the live object); one kinematic actor per ghost slot, parked under the table until used."""
        import sapien
        o = u.obj; H = o.hull; ang = np.asarray(H.face_adjacency_angles); E = np.asarray(H.face_adjacency_edges)[ang > np.radians(12.0)]; Vh = np.asarray(H.vertices, float); E = E[np.argsort(-np.linalg.norm(Vh[E[:, 0]] - Vh[E[:, 1]], axis=1))][:90]; acts = []
        mtl = sapien.render.RenderMaterial(base_color=[0.55, 0.72, 1.0, 1.0], emission=[0.25, 0.35, 0.65, 1.0])
        for i in range(N_GHOST):
            b = u.scene.create_actor_builder()
            for a_i, b_i in E:
                a_, b_ = Vh[a_i], Vh[b_i]; d = b_ - a_; L = float(np.linalg.norm(d))
                if L < 1e-4:
                    continue
                rot = R.align_vectors([d / L], [[1.0, 0.0, 0.0]])[0].as_quat(); b.add_capsule_visual(sapien.Pose(p=((a_ + b_) / 2).tolist(), q=[float(rot[3]), float(rot[0]), float(rot[1]), float(rot[2])]), radius=0.0008, half_length=L / 2, material=mtl)
            b.initial_pose = sapien.Pose(p=[2.0 + 0.1 * i, 2.0, -1.0]); acts.append(b.build_kinematic(name=f"ghost_{i}"))
        return acts

    def _place_ghosts(self, cur_p):
        from mani_skill.utils.structs.pose import Pose
        shown = [g for g in self.ghosts if np.linalg.norm(np.asarray(g[0]) - np.asarray(cur_p)) > GHOST_CLEAR][-N_GHOST:]
        for i, a in enumerate(self.ghost_actors):
            if i < len(shown):
                p, q = shown[i]; a.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None]))
            else:
                a.set_pose(Pose.create_from_pq(torch.tensor([[2.0 + 0.1 * i, 2.0, -1.0]]), torch.tensor([[1.0, 0, 0, 0]])))

    def add_ghost(self, p, q):
        for gp, gq in self.ghosts:
            if np.linalg.norm(np.asarray(gp) - np.asarray(p)) < 0.03 and (wxyz_to_R(gq).inv() * wxyz_to_R(q)).magnitude() < np.radians(15):
                return
        self.ghosts.append((list(map(float, p)), list(map(float, q))))

    # ------------------------------------------------------------------ frames
    def _open_writer(self):
        self.out.parent.mkdir(parents=True, exist_ok=True); self.tmp = self.out.with_suffix(".tmp.mp4")
        self.proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW + SB}x{VH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-preset", "fast", str(self.tmp)], stdin=subprocess.PIPE)

    def emit(self, im, n=HOLD):
        if self.proc is None:
            self._open_writer()
        b = np.asarray(im.convert("RGB"), np.uint8).tobytes()
        for _ in range(n):
            self.proc.stdin.write(b); self.n_frames += 1

    def render(self, L, k):
        from mani_skill.utils.structs.pose import Pose
        u = self.u; u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["cube_p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["cube_q"][k], np.float32))[None]))
        u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][k], np.float32))[None])); self._place_ghosts(L["cube_p"][k])
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))

    def compose(self, sim, state, banner=None, cur=None, last_edge=None):
        can = Image.new("RGB", (VW + SB, VH), (18, 20, 24)); can.paste(sim, (0, 0)); ins = self.G.draw(cur, last_edge); can.paste(ins, (VW - ins.width - 10, 10), ins); dc = ImageDraw.Draw(can, "RGBA"); x0 = VW + 10; y = 8; W = SB - 20
        dc.text((x0, y), "Play collection, arm " + self.M["arm"], font=self.f1, fill=(240, 240, 240)); y += 26
        for s in (f"tool {self.M['tool'][4:]}", f"object {self.M['object_spec']['asset'][:30]}", f"fixture {self.M['fixture']} · h {state.get('height_mm', 0):.1f} mm", f"scene {state.get('scene')} · {self.d.name}"):
            dc.text((x0, y), s, font=self.f2, fill=(200, 200, 200)); y += 18
        y += 6; pct = 100.0 * self.played / max(self.total, 1); dc.text((x0, y), f"played {pct:5.1f} % of {self.total:,} charged ticks", font=self.f2, fill=(255, 220, 120)); y += 18; dc.rectangle([x0, y, x0 + W, y + 10], outline=(120, 120, 120)); dc.rectangle([x0, y, x0 + int(W * pct / 100), y + 10], fill=(255, 200, 80)); y += 20
        for s, col in ((f"decision {state.get('decision', '-')} · branch {state.get('branch', '-')}", (200, 200, 200)), (f"primitive: {state.get('family', '-')}", (170, 210, 255)), (state.get("params", ""), (150, 150, 150)), (f"endpoint: {state.get('endpoint', '…')}", (200, 200, 200)), (f"start: {state.get('bucket', '-')}", (255, 170, 120))):
            if s:
                dc.text((x0, y), s, font=self.f2, fill=col); y += 18
        y += 8; c = self.counts
        for s in (f"states archived {c['nodes']} · edges {c['edges']}", f"face changes {c['face']} · handoffs {c['handoffs']}", f"roots {c['roots']} · resets {c['resets']}", f"sim time {state.get('t_sim', 0.0):.1f} s · 1.0×"):
            dc.text((x0, y), s, font=self.f3, fill=(150, 150, 150)); y += 16
        y = VH - 70; dc.text((x0, y), f"blue wireframes = the last {N_GHOST} distinct", font=self.f3, fill=(120, 160, 240)); y += 15; dc.text((x0, y), f"visited configurations ({len(self.ghosts)} archived)", font=self.f3, fill=(120, 160, 240)); y += 15; dc.text((x0, y), "pauses = resets (no physical edge)", font=self.f3, fill=(255, 170, 120))
        if banner:
            import textwrap; lines = [l for para in banner.split("\n") for l in textwrap.wrap(para, 78)]; w = VW - 80; h = 26 * len(lines) + 24; dc.rectangle([40, VH - h - 40, 40 + w, VH - 40], fill=(0, 0, 0, 185)); dc.multiline_text((56, VH - h - 28), "\n".join(lines), font=self.f1, fill=(255, 230, 120), spacing=6)
        return can

    # ------------------------------------------------------------------ chronology
    def run(self):
        t_sim = 0.0; played_cap = self.max_ticks or self.total
        for s in self.scenes:
            si, sc, A, recs, Z = s["si"], s["sc"], s["A"], s["recs"], s["Z"]; self.open(sc); ents = {e["j"]: e for e in A["entries"]}; decs = {x["decision"]: x for x in A.get("decisions", [])}
            root = [e for e in A["entries"] if e["kind"] == "root"]
            try:
                rf = (sc.get("root") or {}).get("family", "ordinary"); prov = (sc.get("root") or {}).get("provenance", "")
                for e in root[:1]:
                    self.G.add_node((si, e["j"]), True); self.counts["roots"] += 1; self.counts["nodes"] += 1; self.add_ghost(e["p"], e["q"])
                last_state = None; by_dec = {}
                for ri, r in enumerate(recs):
                    by_dec.setdefault(r.get("decision", 0), []).append((ri, r))
                for dnum in sorted(by_dec):
                    rs = by_dec[dnum]; e0 = ents.get(rs[0][1].get("parent")); dl = decs.get(dnum, {}); bucket = rs[0][1].get("bucket", "b_local"); kind = e0["kind"] if e0 else "root"
                    reason = BUCKET_TEXT.get(bucket, bucket); why = f"RESET → decision {dnum}: restore archived state s{si}#{rs[0][1].get('parent')} ({kind})\n{reason}" + (f"\nroot family: {rf} ({prov})" if bucket == "b_root" and dnum == 0 else "") + ("" if dl.get("restore", True) in (True, None) else "\nrestore INVALID → fell back to the root")
                    if e0 is not None:
                        self.counts["resets"] += int(dnum > 0)
                    stt = dict(scene=si, height_mm=1000 * sc.get("height_m", 0), decision=dnum, branch="-", family="-", endpoint="…", bucket=bucket[2:], t_sim=t_sim)
                    if last_state is not None:
                        self.emit(self.compose(last_state, stt, why, (si, rs[0][1].get("parent"))), int(1.5 * FPS))
                    K = len(rs)
                    for bi, (ri, r) in enumerate(rs):
                        fam = r["family"]; u = r.get("u", {}); stt = dict(scene=si, height_mm=1000 * sc.get("height_m", 0), decision=dnum, branch=f"{bi + 1}/{K}", family=fam, params=f"d {np.round(u.get('d', [0, 0, 0]), 2).tolist()} ms {u.get('ms', 0):.1f} δ {1000 * u.get('delta', 0):.0f} mm" if u else "", endpoint="…", bucket=bucket[2:], t_sim=t_sim)
                        if r["endpoint"] == "entry_fail":
                            continue
                        j = r.get("traj"); ticks = int(r.get("charged", 0))
                        if j is None or Z is None or f"{j}/cube_p" not in Z.files:
                            if last_state is not None:
                                self.emit(self.compose(last_state, dict(stt, endpoint=r["endpoint"]), f"TIME JUMP: branch {bi + 1}/{K} ({fam}, {ticks} ticks, endpoint {r['endpoint']}) was executed but not recorded as a shard", (si, r.get("parent"))), int(0.8 * FPS))
                            self.played += ticks; t_sim += 0.1 * ticks
                        else:
                            L = {k: Z[f"{j}/{k}"] for k in ("cube_p", "cube_q", "qpos", "tool_p", "tool_q")}; n = len(L["cube_p"])
                            if bi > 0 and last_state is not None:
                                self.emit(self.compose(last_state, stt, f"branch {bi + 1}/{K}: back to the same snapshot s{si}#{r.get('parent')} (labelled branching; no physical edge)", (si, r.get("parent"))), int(0.6 * FPS))
                            for k in range(n):
                                sim = self.render(L, k); last_state = sim; self.played += int(k > 0); t_sim += 0.1 * (k > 0); self.emit(self.compose(sim, dict(stt, t_sim=t_sim, endpoint=(r["endpoint"] if k == n - 1 else "…")), None, (si, r.get("parent"))))
                            self.played += max(0, ticks - (n - 1)); t_sim += 0.1 * max(0, ticks - (n - 1))
                        self.counts["edges"] += 1; self.counts["face"] += int(bool(r.get("face_change"))); self.counts["handoffs"] += int(bool(r.get("handoff")))
                        if r.get("arch") is not None:
                            self.counts["nodes"] += 1; self.G.add_node((si, r["arch"])); self.G.add_edge((si, r.get("parent")), (si, r["arch"]), bool(r.get("face_change"))); e_ = ents.get(r["arch"])
                            if e_ is not None:
                                self.add_ghost(e_["p"], e_["q"])
                        if last_state is not None:
                            self.emit(self.compose(last_state, dict(stt, endpoint=r["endpoint"], t_sim=t_sim), f"branch {bi + 1}/{K} ended: {r['endpoint']} / {r.get('reason')}" + (" · FACE CHANGE" if r.get("face_change") else ""), (si, r.get("arch")), ((si, r.get("parent")), (si, r.get("arch"))) if r.get("arch") is not None else None), int(0.5 * FPS))
                        if self.played >= played_cap:
                            break
                    if self.played >= played_cap:
                        break
            finally:
                self.env.close()
            if self.played >= played_cap:
                break
        if self.proc is not None:
            self.proc.stdin.close(); self.proc.wait(); self.tmp.replace(self.out)
        meta = dict(ctx=self.d.name, arm=self.M["arm"], tool=self.M["tool"], asset=self.M["object_spec"]["asset"], fixture=self.M["fixture"], frames=self.n_frames, seconds=self.n_frames / FPS, played_ticks=self.played, total_ticks=self.total, counts=self.counts, ghosts=len(self.ghosts), fps=FPS, hold=HOLD, speed="1.0x (10 ticks per second)"); self.out.with_suffix(".json").write_text(json.dumps(meta, indent=1)); print(json.dumps(meta))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctx", required=True); ap.add_argument("--out", required=True); ap.add_argument("--max-ticks", type=int, default=0); x = ap.parse_args(); Clip(Path(x.ctx), x.out, x.max_ticks).run()


if __name__ == "__main__":
    main()
