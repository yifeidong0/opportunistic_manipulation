"""Phase 5.1 graph-growth video (CLAUDE_INSTRUCTIONS_51 §10): the live simulation of one collector run on the left (kinematic replay of the
recorded shards in the fixed scene at 1.0× simulation speed, every executed transition in registry order; resets shown as a 0.3 s white
flash of the left panel with a 'reset / restore' label, never as an edge) and the common 2D map on the right (the frozen UMAP embedding of
viz51.py). A node appears on the map when its state is accepted (the rollout's end state) and an edge only after the rollout completes; the
canonical-root-reachable set is recoloured as it grows. Sidebar: arm, charged ticks, states / transitions / reachable nodes so far, the
current transition's family and outcome.
  P39_CTX=p51 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v51/vid51.py --run results/phase_5_1/runs/confirm/Ours51_s0 --embedding results/phase_5_1/analysis/confirm/figs/embedding.npz --out results/phase_5_1/videos/growth_Ours51_s0.mp4 [--max-ticks 3000]"""
import argparse, json, subprocess, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
import play51 as P
from opportunistic_play.phase51 import graph51 as GR
from opportunistic_play.phase51.registry51 import Registry

VW, VH, MW, FPS, REP = 640, 480, 520, 30, 3
LABEL = {"U51": "Uniform play", "G0c51": "Local graph continuation", "GR51": "Global graph reset", "M51": "Matched-sibling play", "Cov51": "Coverage only", "Conn51": "Connectivity only", "Ours51": "Coverage + connectivity (ours)", "Ours51-noDedup": "Ours without dedup"}


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


class MapDrawer:
    def __init__(self, emb, S):
        ids = list(emb["ids"]); self.xy = {i: emb["umap"][k] for k, i in enumerate(ids)}; allxy = emb["umap"]; self.lim = (allxy[:, 0].min() - 0.5, allxy[:, 0].max() + 0.5, allxy[:, 1].min() - 0.5, allxy[:, 1].max() + 0.5); self.bg = allxy; self.S = {s["state_id"]: s for s in S}

    def draw(self, shown_states, shown_edges, reach_nodes, node_of, cur_edge=None):
        fig = plt.figure(figsize=(MW / 100, VH / 100), dpi=100); ax = fig.add_axes([0.02, 0.02, 0.96, 0.9]); ax.scatter(self.bg[:, 0], self.bg[:, 1], s=2, c="#e6e6e6", linewidths=0)
        for a_, b_ in shown_edges:
            if a_ in self.xy and b_ in self.xy:
                ax.annotate("", xy=self.xy[b_], xytext=self.xy[a_], arrowprops=dict(arrowstyle="->", color="#4a7fb5" if node_of.get(b_) in reach_nodes else "#aaaaaa", lw=0.7))
        for sid in shown_states:
            if sid not in self.xy:
                continue
            s = self.S[sid]; n = node_of.get(sid); c = "#d35400" if s["origin"] == "canonical_root" else ("#2e8b57" if n in reach_nodes else ("#9b59b6" if s["origin"] == "constructed_reset" else "#7f8c8d")); ax.scatter(*self.xy[sid], s=14, color=c, linewidths=0, zorder=3)
        if cur_edge is not None and cur_edge[0] in self.xy:
            ax.scatter(*self.xy[cur_edge[0]], s=60, facecolors="none", edgecolors="#e74c3c", linewidths=1.2, zorder=5)
        ax.set_xlim(self.lim[0], self.lim[1]); ax.set_ylim(self.lim[2], self.lim[3]); ax.set_xticks([]); ax.set_yticks([]); ax.set_title("common 2D map (UMAP) · orange root · green root-reachable · purple constructed · grey reached only · arrows = executed", fontsize=7)
        fig.canvas.draw(); im = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy(); plt.close(fig); return Image.fromarray(im)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--embedding", required=True); ap.add_argument("--out", required=True); ap.add_argument("--max-ticks", type=int, default=None); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    r = Registry(a.run, Path(a.run).name); S = r.load("state"); T = r.load("transition"); I = json.loads((Path(a.run) / "index.json").read_text()); arm = I["manifest"]["arm"]; emb = np.load(a.embedding, allow_pickle=True); md = MapDrawer(emb, S)
    recs = {}; shards = {}
    for f in sorted(Path(a.run).glob("rec_*.json")):
        i = int(f.stem.split("_")[1]); recs[i] = json.loads(f.read_text()); shards[i] = np.load(Path(a.run) / f"sc_{i:05d}.npz")
    tr_by_id = {t["transition_id"]: t for t in T}; order = []
    for i in sorted(recs):
        for j, rec in enumerate(recs[i]):
            if rec.get("traj") is None or rec.get("transition_id") not in tr_by_id:
                continue
            order.append((rec["transition_id"], i, rec["traj"]))
    sysd = P.P5.ASSETS["systems"]["B"]; grasp = P.P38.CAT["grasps"][P.P5.ASSETS["chosen_grasp"]]; split = json.loads(P.P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P.P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P.P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(sc["fixtures"])]
    cx, cy = P.P5.XY0[0], P.P5.XY0[1] + 0.5 * P.P5.ASSETS["step"]["offset_y"]; cam = ([cx + 0.42, cy - 0.64, 0.50], [cx, cy, 0.02])
    env = P.P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(VW, VH), cam=cam); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); W = VW + MW; f1, f2 = font(15), font(12)
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{VH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    shown_states = []; shown_edges = []; charged = 0; n_frames = 0; prev_src = None; sdict = {s["state_id"]: s for s in S}
    def setp(qpos, p, q, tp, tq):
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None])); u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
        im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
    try:
        for tid, i, j in order:
            t = tr_by_id[tid]
            if a.max_ticks and t["tick_at_end"] > a.max_ticks:
                break
            Z = shards[i]; k_ = lambda nm: Z[f"{j}/{nm}"]; n = len(k_("cube_q")); src = t["source_state_id"]
            if src not in shown_states:
                shown_states.append(src)
            G, node_of, roots, lost = GR.build([sdict[s] for s in shown_states if s in sdict], [tr_by_id[x] for x in [e[2] for e in shown_edges]] if shown_edges else [], res=1); m_, reach = GR.metrics(G, roots)
            map_im = md.draw(shown_states, [(a_, b_) for a_, b_, _ in shown_edges], reach, node_of, cur_edge=(src, None))
            if prev_src is not None and src != prev_src:                                                              # reset / restore: white flash, no edge
                for _ in range(int(0.3 * FPS)):
                    can = Image.new("RGB", (W, VH), (255, 255, 255)); can.paste(map_im, (VW, 0)); ImageDraw.Draw(can).text((20, 20), "reset / restore to an archived state (no edge)", font=f1, fill=(120, 0, 0)); proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
            for k in range(n):
                sim = setp(k_("qpos")[k], k_("cube_p")[k], k_("cube_q")[k], k_("tool_p")[k], k_("tool_q")[k]); can = Image.new("RGB", (W, VH), (18, 20, 24)); can.paste(sim, (0, 0)); can.paste(map_im, (VW, 0)); d = ImageDraw.Draw(can)
                lines = [f"{LABEL.get(arm, arm)} · seed {I['manifest']['args']['seed']}", f"charged ticks {charged + k} · 1.0×", f"states {len(shown_states)} · transitions {len(shown_edges)} · root-reachable nodes {m_['reached_from_root']} / {m_['nodes']}", f"{t['primitive_family']} from {src[-6:]} · bucket {t['bucket']}", f"tick {k} / {n - 1}"]
                y = 8
                for s_ in lines:
                    d.rectangle([6, y - 2, 6 + d.textlength(s_, font=f2) + 6, y + 14], fill=(0, 0, 0)); d.text((9, y), s_, font=f2, fill=(255, 255, 255)); y += 18
                for _ in range(REP):
                    proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
            charged += n; dst = t["destination_state_id"]
            if dst not in shown_states:
                shown_states.append(dst)
            if not (t["object_lost"] or t["safety_abort"]):
                shown_edges.append((src, dst, tid))
            prev_src = dst
            map_im = md.draw(shown_states, [(a_, b_) for a_, b_, _ in shown_edges], reach, node_of); can = Image.new("RGB", (W, VH), (18, 20, 24)); can.paste(sim, (0, 0)); can.paste(map_im, (VW, 0)); d = ImageDraw.Draw(can); s_ = f"transition done: {t['termination_reason']}" + (" · OBJECT LOST" if t["object_lost"] else ""); d.rectangle([6, 6, 6 + d.textlength(s_, font=f1) + 6, 26], fill=(0, 0, 0)); d.text((9, 8), s_, font=f1, fill=(255, 220, 120))
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
    finally:
        env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(run=a.run, transitions=len(shown_edges), states=len(shown_states), frames=n_frames, seconds=n_frames / FPS), indent=1)); print("done", out, f"{n_frames / FPS:.0f} s")


if __name__ == "__main__":
    main()
