"""Phase 5.2 coverage animation (CLAUDE_INSTRUCTIONS_52 §11.4): the orientation-centric embedding (frozen viz52 transform; reached = filled dots,
constructed = hollow) and the support-transition count / action-signature histograms filling up as collection proceeds, one panel per collector,
synchronized by charged ticks (default 40,000 ticks in 40 s → 1,000 ticks per second; 10 fps). -> mp4 + json.
  PYTHONPATH=src python scripts/v52/anim52.py --metrics results/phase_5_2/analysis/confirm/metrics.json --embedding results/phase_5_2/analysis/confirm/figs/orient_embedding.npz --seed 0 --out results/phase_5_2/videos/coverage_s0.mp4"""
import argparse, json, subprocess, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "src")
import viz52 as V
import metrics52 as M52

FPS = 10


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--metrics", required=True); ap.add_argument("--embedding", required=True); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--ticks-per-s", type=float, default=1000.0); ap.add_argument("--out", required=True); a = ap.parse_args()
    M, runs = V.load(a.metrics); runs = [r for r in runs if int(r["seed"]) == a.seed]; E = np.load(a.embedding, allow_pickle=True); pos = {str(i): (float(x), float(y)) for i, x, y in zip(E["ids"], E["umap"][:, 0], E["umap"][:, 1])}; budget = M["budget"]
    arms = [x for x in V.ORDER if any(r["arm"] == x for r in runs)]; runs = sorted(runs, key=lambda r: arms.index(r["arm"])); n = len(runs); fig, axes = plt.subplots(2, n, figsize=(4.4 * n, 7.2), gridspec_kw=dict(height_ratios=[3, 1.4])); W, H = fig.canvas.get_width_height(); out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4")
    allx = np.array([v[0] for v in pos.values()]); ally = np.array([v[1] for v in pos.values()]); lim = (allx.min() - 0.5, allx.max() + 0.5, ally.min() - 0.5, ally.max() + 0.5); cmap = plt.get_cmap("tab10")
    for r in runs:
        r["S_sorted"] = sorted(r["S"], key=lambda s: s["tick"]); r["T_sorted"] = sorted(r["T"], key=lambda t: t["tick_at_end"]); r["sid"] = {s["state_id"]: s for s in r["S"]}
    fig.canvas.draw(); W, H = fig.canvas.get_width_height(); proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE); nf = 0
    step = a.ticks_per_s / FPS; t = 0.0
    while t <= budget + 1e-6:
        for j, r in enumerate(runs):
            ax = axes[0, j] if n > 1 else axes[0]; ax.cla(); ax.scatter(allx, ally, s=2, c="#e4e4e4", linewidths=0); S = [s for s in r["S_sorted"] if s["tick"] <= t]
            for s in S:
                p = pos.get(s["state_id"])
                if p is None:
                    continue
                stable = s["phi_raw"].get("stable"); col = cmap(0) if stable else cmap(1); ax.scatter([p[0]], [p[1]], s=14, facecolors=(col if s["origin"] != "constructed_reset" else "none"), edgecolors=col, linewidths=0.8)
            T = [x for x in r["T_sorted"] if x["tick_at_end"] <= t]; fc = sum(1 for x in T if x.get("face_change") and r["sid"].get(x["destination_state_id"], {}).get("phi_raw", {}).get("stable")); oc = len({M52.orient_key(s["phi_raw"], True) for s in S}); sig = len({x["source_action_signature"] for x in T})
            ax.set_xlim(lim[0], lim[1]); ax.set_ylim(lim[2], lim[3]); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(f"{V.LABEL[r['arm']]}\n{int(t)} ticks · {len(S)} states · {oc} orientation cells · {fc} stable face changes", fontsize=8)
            bx = axes[1, j] if n > 1 else axes[1]; bx.cla(); fam = {}
            for x in T:
                k = x["primitive_family"]; fam[k] = fam.get(k, 0) + 1
            keys = sorted(fam); bx.bar(range(len(keys)), [fam[k] for k in keys], color=[cmap(2)] * len(keys)); bx.set_xticks(range(len(keys))); bx.set_xticklabels(keys, rotation=60, fontsize=6); bx.set_title(f"executed primitives by family · {sig} signatures", fontsize=8)
        fig.suptitle(f"Phase 5.2 coverage growth, seed {a.seed}: orientation-centric UMAP (blue = stable, orange = transient; hollow = constructed source; grey = union of all runs)", fontsize=9); fig.tight_layout(); fig.canvas.draw(); buf = np.asarray(fig.canvas.buffer_rgba()); proc.stdin.write(buf.tobytes()); nf += 1; t += step
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(seed=a.seed, ticks_per_s=a.ticks_per_s, frames=nf, seconds=nf / FPS, arms=arms), indent=1)); print("done", out, nf / FPS, "s")


if __name__ == "__main__":
    main()
