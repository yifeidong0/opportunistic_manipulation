"""Phase 3.11 G1 coverage heatmaps (artifact 1): one panel per smoke pair, rows = start (support face x yaw bin), columns = goal support
face, two blocks (old pool | repaired/new pool); colour = verified covered (dark), claimed but not verified (amber), searched and not covered
(light), invalid start or thin-upright removed (grey hatch), trivial (white). Output results/phase_3_11/analysis/figs/cover311_<set>_<pools>.png.
  PYTHONPATH=src python scripts/v311/covfig311.py --set SMOKE311 --pools old new"""
import argparse, json, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COL = dict(covered="#1f5f8b", claimed="#e0a526", searched="#dbe7f0", invalid="#9a9a9a", trivial="#ffffff", missing="#f4f4f4", removed="#c9c9c9")


def status(r):
    if r is None:
        return "missing"
    if r["status"] == "invalid_start":
        return "invalid"
    if r["status"] == "trivial":
        return "trivial"
    return "covered" if r["covered"] else ("claimed" if r["claimed"] else "searched")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="SMOKE311"); ap.add_argument("--manifest", default="docs/cross_effector_wm_3_11/SMOKE311_manifest.json"); ap.add_argument("--pools", nargs=2, default=["old", "new"]); ap.add_argument("--root", default="results/phase_3_11/coverage"); a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text()); P = man["pairs"]; n = len(P); fig, axes = plt.subplots(2, (n + 1) // 2, figsize=(3.3 * ((n + 1) // 2), 9.5), squeeze=False)
    for k, p in enumerate(P):
        ax = axes[k // ((n + 1) // 2)][k % ((n + 1) // 2)]; faces = [f["name"] for f in p["faces"]]; rows = [(f, y) for f in faces for y in (0, 90, 180, 270)]; nf = len(faces)
        img = np.ones((len(rows), 2 * nf + 1, 3)); cells = {(c["start_face"], c["yaw_bin"], c["goal_face"]): c for c in p["cells"]}
        for i, (fs, yb) in enumerate(rows):
            for b, pool in enumerate(a.pools):
                for j, fg in enumerate(faces):
                    c = cells.get((fs, yb, fg)); st = "removed" if c is None else status(json.loads(f.read_text()) if (f := Path(a.root) / a.set / pool / f"{c['id']}.json").exists() else None)
                    img[i, b * (nf + 1) + j] = matplotlib.colors.to_rgb(COL[st])
        ax.imshow(img, aspect="auto", interpolation="nearest"); ax.set_title(f"{p['asset'][:22]}\nheld: {p['tool'][4:][:18]}", fontsize=8)
        ax.set_xticks(list(range(nf)) + list(range(nf + 1, 2 * nf + 1))); ax.set_xticklabels([x.replace("_down", "") for x in faces] * 2, fontsize=6); ax.set_yticks(range(len(rows))); ax.set_yticklabels([f"{x.replace('_down', '')} {y}°" for x, y in rows], fontsize=5.5)
        ax.set_xlabel(f"goal face:  {a.pools[0]} pool  |  {a.pools[1]} pool", fontsize=7)
    for k in range(n, 2 * ((n + 1) // 2)):
        axes[k // ((n + 1) // 2)][k % ((n + 1) // 2)].axis("off")
    hs = [matplotlib.patches.Patch(color=COL[s], label=l) for s, l in (("covered", "covered (verified)"), ("claimed", "claimed, not verified"), ("searched", "searched, not covered"), ("invalid", "invalid start"), ("removed", "removed (thin-upright)"), ("trivial", "trivial"), ("missing", "not yet run"))]
    fig.legend(handles=hs, loc="lower center", ncol=7, fontsize=7, frameon=False); fig.suptitle(f"Support-face coverage under the privileged sequence search: {a.pools[0]} vs {a.pools[1]} pool (rows: start face x yaw; columns: goal face)", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97)); out = Path("results/phase_3_11/analysis/figs") / f"cover311_{a.set}_{a.pools[0]}_{a.pools[1]}.png"; out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=150); print(out)


if __name__ == "__main__":
    main()
