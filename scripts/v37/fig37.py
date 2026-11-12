"""Phase 3.7 prediction-evidence figure: predicted vs measured settled rotation magnitude of held-out macro segments for the tick model unrolled
over the recorded actions (L1), the macro ensemble MLP and the diffusion macro model (same rows; face-change segments highlighted), plus
per-group ranking examples. -> results/phase_3_7/figures/gateB_scatter.png (+ .json with the plotted numbers). CPU: L1 on a 600-row sample.
  OPLAY_DEVICE=cpu PYTHONPATH=src python scripts/v37/fig37.py"""
import json, os, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "scripts/v37"); import macro37 as M

OUT = Path("results/phase_3_7/figures"); OUT.mkdir(parents=True, exist_ok=True)


def main():
    D = M.load_seg(); tr, va, ho = M.split_masks(D["meta"]); Y, FL = D["Y"], D["FL"]; rng = np.random.default_rng(0); face = np.flatnonzero(va & (FL[:, 3] > 0.5)); non = np.flatnonzero(va & (FL[:, 3] <= 0.5))
    idx = np.concatenate([rng.choice(face, 300, replace=False), rng.choice(non, 300, replace=False)]); meta = [D["meta"][i] for i in idx]
    P1, dis, done, _ = M.l1_unroll("results/phase_3_6/models/w36_G", D, meta); preds = {"L1 unrolled (W36-G, recorded actions)": P1}
    for name, lab in (("mlp_s1_b", "L2 ensemble MLP (v1)"), ("diff_s1_b", "L2 diffusion (v1, 10 steps)")):
        Mo = M.load_model(name); S, _, _, _ = M.predict(Mo, D["X"][idx], D["oid"][idx], D["tid"][idx], steps=10, n_s=16); preds[lab] = M.point_estimate(S)
    tm = np.degrees(np.linalg.norm(Y[idx, 6:9], axis=1)); isf = FL[idx, 3] > 0.5; fig, ax = plt.subplots(1, 3, figsize=(13, 4.2), sharex=True, sharey=True); num = {}
    for a, (lab, P) in zip(ax, preds.items()):
        pm = np.degrees(np.linalg.norm(P[:, 6:9], axis=1)); ok = done if lab.startswith("L1") else np.ones(len(idx), bool); err = M.rot_err_deg(P[ok, 6:9], Y[idx][ok, 6:9])
        a.scatter(tm[ok & ~isf], pm[ok & ~isf], s=8, alpha=0.5, label="no face change"); a.scatter(tm[ok & isf], pm[ok & isf], s=10, alpha=0.7, color="tab:red", label="face change (measured)")
        a.plot([0, 180], [0, 180], "k--", lw=0.8); a.set_title(f"{lab}\nsettled-rotation error {err.mean():.1f}° (face {err[isf[ok]].mean():.1f}°)", fontsize=9); a.set_xlabel("measured settled rotation (°)"); num[lab] = dict(n=int(ok.sum()), err=float(err.mean()), err_face=float(err[isf[ok]].mean()))
    ax[0].set_ylabel("predicted settled rotation magnitude (°)"); ax[0].legend(fontsize=8); fig.suptitle("Held-out macro segments (300 face-change + 300 other, root-disjoint validation): predicted vs measured rotation after one primitive", fontsize=10); fig.tight_layout()
    fig.savefig(OUT / "gateB_scatter.png", dpi=130); json.dump(num, open(OUT / "gateB_scatter.json", "w"), indent=1); print(num)


if __name__ == "__main__":
    main()
