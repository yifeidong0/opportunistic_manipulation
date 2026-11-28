"""Phase 5.2 matched four-collector comparison video (CLAUDE_INSTRUCTIONS_52 §11.2): a 2×2 mosaic of one seed of U52 / G3R52 / Cov51R52 / Ours52
synchronized by executed discovery ticks (every panel shows the frame reached after the same number of executed ticks; verification repeats,
≤ 5 % of the charged budget, are not recorded as frames and are excluded from the timeline), at --speed (default 16×). Each panel: live
simulation with force arrows, and a strip with arm, executed ticks, transition count, orientation cells (15°, symmetry-reduced) and stable
face changes so far, the current route / stage / family and outcome. Panels that exhaust their budget early freeze on their last frame.
White 0.4 s separator at the end. Manifest <out>.json.
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v52/compare52.py --runs results/phase_5_2/runs/confirm/U52_s0 results/phase_5_2/runs/confirm/G3R52_s0 results/phase_5_2/runs/confirm/Cov51R52_s0 results/phase_5_2/runs/confirm/Ours52_s0 --max-ticks 40000 --speed 16 --out results/phase_5_2/videos/compare_s0.mp4"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "src")
import render52 as R52
import metrics52 as M52

PW, PH, STRIP = 480, 360, 96


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", required=True); ap.add_argument("--max-ticks", type=int, default=None); ap.add_argument("--speed", type=float, default=16.0); ap.add_argument("--out", required=True); a = ap.parse_args()
    runs = [R52.Run(r, a.max_ticks) for r in a.runs]; n = len(runs); cols = 2 if n > 1 else 1; rows = (n + cols - 1) // cols; W, H = cols * PW, rows * (PH + STRIP); sc = R52.Scene(size=(PW, PH)); f1, f2 = R52.font(14), R52.font(12)
    tl = []
    for r in runs:
        frames = []; cum = 0; oc = set(); fc = 0; stats = []
        for ti, t in enumerate(r.T):
            tr = r.traj(t); m = len(tr["q"]); dst = r.S.get(t["destination_state_id"], {}); an = r.A.get(t["transition_id"], {})
            for k in range(m):
                frames.append((ti, k))
            cum += m
            if dst.get("phi_raw"):
                oc.add(M52.orient_key(dst["phi_raw"], True))
            fc += int(bool(t.get("face_change")) and bool(an.get("stable_after_release")) and bool(dst.get("phi_raw", {}).get("stable"))); stats.append((cum, len(oc), fc))
        tl.append(dict(frames=frames, stats=stats, trajs={}))
    total = max(len(x["frames"]) for x in tl); step = 10.0 * a.speed / R52.FPS; out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); proc = R52.ffmpeg(tmp, W, H); nf = 0; t0 = time.time(); cache = {}
    def traj_of(ri, ti):
        if (ri, ti) not in cache:
            cache[(ri, ti)] = runs[ri].traj(runs[ri].T[ti])
            for key in [k for k in cache if k[0] == ri and k[1] < ti - 1]:
                del cache[key]
        return cache[(ri, ti)]
    try:
        pos = 0.0
        while pos < total:
            k_glob = int(pos); can = Image.new("RGB", (W, H), (18, 20, 24))
            for ri, r in enumerate(runs):
                x = tl[ri]; kk = min(k_glob, len(x["frames"]) - 1); ti, k = x["frames"][kk]; tr = traj_of(ri, ti); t = r.T[ti]; an = r.A.get(t["transition_id"], {}); im = sc.frame(tr["qpos"][k], tr["p"][k], tr["q"][k], tr["tp"][k], tr["tq"][k]); im = sc.forces(im, tr["p"][k], tr["q"][k], tr["tok"][k], tr["J"][k], f2)
                done = sum(1 for s in x["stats"][:ti] ); st = x["stats"][ti - 1] if ti > 0 else (0, 0, 0); frozen = k_glob >= len(x["frames"]); px, py = (ri % cols) * PW, (ri // cols) * (PH + STRIP); can.paste(im, (px, py)); d = ImageDraw.Draw(can)
                d.text((px + 8, py + PH + 4), f"{R52.LABEL.get(r.arm, r.arm)} · seed {r.seed}" + ("  [budget exhausted – frozen]" if frozen else ""), font=f1, fill=(255, 200, 90))
                d.text((px + 8, py + PH + 22), f"executed ticks {min(k_glob, len(x['frames']))} · transition {ti + 1} / {len(r.T)}", font=f2, fill=(220, 220, 220))
                d.text((px + 8, py + PH + 38), f"orientation cells {st[1]} · stable face changes {st[2]}", font=f2, fill=(220, 220, 220))
                d.text((px + 8, py + PH + 54), f"route {an.get('route') or '–'} · stage {an.get('stage') or '–'} · {R52.FAM.get(t['primitive_family'], t['primitive_family'])} · bucket {t['bucket']}"[:62], font=f2, fill=(150, 200, 255))
                d.text((px + 8, py + PH + 70), (f"outcome {t['termination_reason']}" + (" · FACE CHANGE" if t.get("face_change") else "") + (" · LOST" if t["object_lost"] else ""))[:62], font=f2, fill=(90, 220, 120) if t.get("face_change") else ((240, 110, 90) if t["object_lost"] else (200, 200, 200)))
            ImageDraw.Draw(can).text((W - 150, 6), f"{a.speed:g}× · {k_glob} ticks", font=f2, fill=(255, 255, 255)); proc.stdin.write(np.asarray(can, np.uint8).tobytes()); nf += 1; pos += step
            if nf % 600 == 0:
                print(f"[compare52] frame {nf} / {int(total / step)} wall {time.time() - t0:.0f}s", flush=True)
        white = np.full((H, W, 3), 255, np.uint8).tobytes()
        for _ in range(int(0.4 * R52.FPS)):
            proc.stdin.write(white); nf += 1
    finally:
        sc.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(runs=[dict(run=str(r.run), arm=r.arm, seed=r.seed, transitions=len(r.T), executed_ticks=len(x["frames"]), orient_cells=x["stats"][-1][1] if x["stats"] else 0, face_changes=x["stats"][-1][2] if x["stats"] else 0) for r, x in zip(runs, tl)], speed=a.speed, frames=nf, seconds=nf / R52.FPS, sync="executed discovery ticks (verification repeats excluded)"), indent=1)); print("done", out, f"{nf / R52.FPS / 60:.1f} min")


if __name__ == "__main__":
    main()
