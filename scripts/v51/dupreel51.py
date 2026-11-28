"""Phase 5.1 duplicate-audit reel (CLAUDE_INSTRUCTIONS_51 §10): (1) representative Phase 5 matched-sibling groups flagged by audit51 (>= 4
siblings under the novelty threshold) replayed as a synchronised 2 x 2 grid of four siblings from the same restored state (kinematic replay
of the recorded shards, 1.0x, freeze of early-ending panels, 0.4 s white between groups); (2) for an Ours51 run, title cards listing proposals
skipped by the persistent cache (source cell, family, nearest executed signature distance) next to the executed neighbour, with the
source state rendered. -> <out>.mp4 (+ .json)
  P39_CTX=p51 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v51/dupreel51.py --groups 3 --run results/phase_5_1/runs/confirm/Ours51_s0 --out results/phase_5_1/videos/dupreel.mp4"""
import argparse, json, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
import play51 as P
from play36gr import to_torch
from opportunistic_play.phase51.registry51 import Registry

PW, PH, FPS, REP = 480, 360, 30, 3


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--groups", type=int, default=3); ap.add_argument("--run", required=True); ap.add_argument("--out", required=True); ap.add_argument("--skips", type=int, default=6); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    A = json.loads(Path("results/phase_5_1/registry/audit51_phase5.json").read_text()); groups = [g for g in A["sample"] if g["repeated_family"]][:a.groups]
    sysd = P.P5.ASSETS["systems"]["B"]; grasp = P.P38.CAT["grasps"][P.P5.ASSETS["chosen_grasp"]]; split = json.loads(P.P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P.P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P.P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(sc["fixtures"])]
    cx, cy = P.P5.XY0[0], P.P5.XY0[1] + 0.5 * P.P5.ASSETS["step"]["offset_y"]; cam = ([cx + 0.40, cy - 0.60, 0.46], [cx, cy, 0.02])
    env = P.P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(PW, PH), cam=cam); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    W, H = 2 * PW, 2 * PH; out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2 = font(18), font(13); n_frames = 0; man = dict(groups=[], skips=[])
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    def setp(qpos, p, q, tp, tq):
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None])); u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
        im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
    white = np.full((H, W, 3), 255, np.uint8).tobytes()
    try:
        for g in groups:                                                                                   # part 1: Phase 5 near-duplicate sibling groups
            d = Path(g["root"]); si = g["scene"]; recs = [r for r in json.loads((d / f"rec_{si:05d}.json").read_text()) if r.get("traj") is not None and r.get("decision") == g["decision"] and r["endpoint"] != "entry_fail"][:4]; Z = np.load(d / f"sc_{si:05d}.npz")
            arrs = [{nm: Z[f"{r['traj']}/{nm}"] for nm in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q")} for r in recs]; n = max(len(x["cube_q"]) for x in arrs); man["groups"].append(dict(root=g["root"], scene=si, decision=g["decision"], siblings=[(r["family"], r.get("sib"), r["endpoint"]) for r in recs], nn_dist_mean=g["nn_dist_mean"]))
            for k in range(n):
                can = Image.new("RGB", (W, H), (18, 20, 24)); dr = ImageDraw.Draw(can)
                for q, (r, x) in enumerate(zip(recs, arrs)):
                    kk = min(k, len(x["cube_q"]) - 1); tile = setp(x["qpos"][kk], x["cube_p"][kk], x["cube_q"][kk], x["tool_p"][kk], x["tool_q"][kk]); can.paste(tile, ((q % 2) * PW, (q // 2) * PH)); lab = f"sibling {q + 1}: {r['family']} (sib {r.get('sib')}) · {r['endpoint']}" + (" · frozen" if kk < k else ""); dr.rectangle([(q % 2) * PW + 4, (q // 2) * PH + 4, (q % 2) * PW + 10 + dr.textlength(lab, font=f2), (q // 2) * PH + 22], fill=(0, 0, 0)); dr.text(((q % 2) * PW + 7, (q // 2) * PH + 6), lab, font=f2, fill=(255, 255, 255))
                s_ = f"Phase 5 matched siblings from one restored state ({Path(g['root']).parent.name}/{d.name} scene {si} decision {g['decision']}): {g['under_threshold']} of {g['n']} siblings within the novelty threshold 1.0 (mean NN distance {g['nn_dist_mean']:.2f}) · tick {k} · 1.0×"; dr.rectangle([4, H - 24, 8 + dr.textlength(s_, font=f2), H - 4], fill=(0, 0, 0)); dr.text((7, H - 21), s_, font=f2, fill=(255, 220, 120))
                for _ in range(REP):
                    proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(white); n_frames += 1
        reg = Registry(a.run, Path(a.run).name); S = {s["state_id"]: s for s in reg.load("state")}; Pp = [p for p in reg.load("proposal") if p["status"] == "skipped_as_duplicate" and p.get("source_state_id") in S][:a.skips]; T = reg.load("transition")
        for p in Pp:                                                                                   # part 2: proposals skipped by the cache, on their source state
            s = S[p["source_state_id"]]; near = sorted([t for t in T if t["source_state_id"] == p["source_state_id"] and t["primitive_family"] == p["family"]], key=lambda t: t["tick_at_end"])[:3]
            try:
                st = reg.load_snapshot(s["full_snapshot_ref"]); u.set_state_dict(to_torch(st, u.get_state_dict())); m = u.measure(); tile = setp(m["qpos"], m["p"], m["q"], m["tool_p"], m["tool_q"])
            except Exception:
                continue
            can = Image.new("RGB", (W, H), (18, 20, 24)); can.paste(tile.resize((PW, PH)), (0, PH // 2)); dr = ImageDraw.Draw(can); y = 12; x0 = PW + 16; sig = p["signature"]
            rows = ["Proposal skipped by the persistent cache", f"run {Path(a.run).name} · source state {p['source_state_id']}", f"family {p['family']} · bucket {p['bucket']}", f"nearest executed signature distance {p.get('nearest_prior_distance')} (< 1.0)", "", "executed neighbours at this source state:"] + [f"  {t['transition_id']}: {t['primitive_family']} → {t['termination_reason']} ({t['duration_ticks']} ticks)" for t in near] + ["", "signature (source cell | family | patch | tool | cone | dir | preload | speed | duration | executor):"] + ["  " + sig[i:i + 58] for i in range(0, len(sig), 58)]
            for s_ in rows:
                dr.text((x0, y), s_, font=f1 if y == 12 else f2, fill=(255, 220, 120) if y == 12 else (230, 230, 230)); y += 24 if y == 12 else 18
            man["skips"].append(dict(proposal=p["proposal_id"], family=p["family"], distance=p.get("nearest_prior_distance")))
            for _ in range(int(2.5 * FPS)):
                proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(white); n_frames += 1
    finally:
        env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); man.update(frames=n_frames, seconds=n_frames / FPS); out.with_suffix(".json").write_text(json.dumps(man, indent=1)); print("done", out, f"{n_frames / FPS:.0f} s")


if __name__ == "__main__":
    main()
