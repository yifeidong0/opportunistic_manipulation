"""Phase 6.2 state-coverage figures for the data-curation comparison (docs/cross_effector_wm_6_2/EXECUTION_62.md §2.5; paper Table III,
qualitative). Reads the outcome-model shards of two (or more) data sets, optionally restricted to train61-style subsets, and draws:
  coverage_xy.png        planar object position before and after each transition (2D histograms, table edge marked)
  coverage_face_yaw.png  support face x yaw-bin occupancy of the settled states (6 x 8, per data set)
  coverage_outcomes.png  measured outcome classes (face change, settled tilt >= 20 deg, yaw >= 20 deg, refine 5-20 deg, push >= 2 cm, small, none)
  coverage_embed.png     2D PCA of a state descriptor (face one-hot, yaw sin/cos, x, y) of settled states, one colour per data set
  coverage_stats.json    per data set: transitions, occupied state bins (face x yaw x 3x3 position = 432 bins), normalized entropy, classes
  python scripts/v62/cov2d62.py --set "Counterfactual play (ours)=results/phase_6_1/shards[:results/phase_6_2/subsets/ours_L500.json]" \\
                                --set "Coverage-driven play=results/phase_6_2/cov/shards[:results/phase_6_2/subsets/cov_L500.json]" --out results/phase_6_2/figs
"""
import argparse, glob, json, math
from pathlib import Path

import numpy as np
import torch

EDGE_Y = -0.22; WS = dict(x=(-0.28, 0.12), y=(-0.22, 0.20)); CLASSES = ("flip", "tilt", "yaw_large", "refine", "push", "small", "none")


def face_of(Rm):
    v = -np.asarray(Rm)[2, :]; k = int(np.argmax(np.abs(v))); return ("+" if v[k] >= 0 else "-") + str(k)


def yaw_of(Rm, face):
    k = (int(face[-1]) + 1) % 3; v = np.asarray(Rm)[:, k]; return math.atan2(v[1], v[0])


def geod(A, B):
    return math.degrees(math.acos(float(np.clip((np.trace(np.asarray(A) @ np.asarray(B).T) - 1) / 2, -1, 1))))


def outcome_class(y):
    R0, Re = np.asarray(y["R0"]), np.asarray(y["Re"]); rot = geod(Re, R0); dcm = 100 * float(np.linalg.norm(np.asarray(y["ce"])[:2] - np.asarray(y["com0"])[:2]))
    if face_of(Re) != face_of(R0):
        return "flip"
    if rot >= 20:                                                                                       # no face change: yaw if the relative rotation axis is near vertical
        from scipy.spatial.transform import Rotation as Rot
        ax = Rot.from_matrix(Re @ R0.T).as_rotvec(); ax = ax / max(np.linalg.norm(ax), 1e-9)
        return "yaw_large" if abs(ax[2]) > 0.8 else "tilt"
    if rot >= 5:
        return "refine"
    return "push" if dcm >= 2 else ("small" if dcm >= 0.5 else "none")


def load(spec, cap=None):
    sh, _, sub = spec.partition(":"); SS = json.loads(Path(sub).read_text())["cells"] if sub else None; rows = []
    for f in sorted(glob.glob(str(Path(sh) / "*.pt"))):
        c = Path(f).stem
        if SS is not None and c not in SS:
            continue
        S = torch.load(f, weights_only=False); Y = S["Y"]; idx = list(range(len(Y)))
        if SS is not None:
            keep = {(t, int(r)) for t, r in SS[c]["roots"]}; idx = [i for i in idx if (Y[i]["task"], int(Y[i]["root"])) in keep]
            idx = sorted(idx, key=lambda i: (int(Y[i]["root"]), int(Y[i]["d"]), int(Y[i]["j"]), Y[i]["task"]))[:SS[c]["n"]]
        rows += [Y[i] for i in idx]
    if cap and len(rows) > cap:
        rows = [rows[i] for i in np.random.default_rng(0).choice(len(rows), cap, replace=False)]
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", action="append", required=True); ap.add_argument("--out", default="results/phase_6_2/figs"); ap.add_argument("--cap", type=int, default=200000); a = ap.parse_args()
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); sets = []
    for s in a.set:
        name, _, spec = s.partition("="); rows = load(spec, a.cap); sets.append((name, rows)); print(name, len(rows), flush=True)
    stats = {}; n = len(sets)
    fig, ax = plt.subplots(2, n, figsize=(4.2 * n, 7.6), squeeze=False)
    for k, (name, rows) in enumerate(sets):
        for r_, key in enumerate(("com0", "ce")):
            P = np.array([np.asarray(y[key])[:2] for y in rows]); ax[r_][k].hist2d(P[:, 0], P[:, 1], bins=40, range=[WS["x"], WS["y"]], cmap="viridis", cmin=1)
            ax[r_][k].axhline(EDGE_Y, color="r", lw=1); ax[r_][k].set_title(f"{name}\n{'start' if key == 'com0' else 'settled'} COM (x, y)", fontsize=9); ax[r_][k].set_aspect("equal")
    fig.tight_layout(); fig.savefig(out / "coverage_xy.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(1, n, figsize=(4.2 * n, 3.4), squeeze=False); FACES = ["+0", "-0", "+1", "-1", "+2", "-2"]
    for k, (name, rows) in enumerate(sets):
        M = np.zeros((6, 8)); occ = {}; cls = {c: 0 for c in CLASSES}
        for y in rows:
            Re = np.asarray(y["Re"]); f = face_of(Re); yb = int(((yaw_of(Re, f) + math.pi) / (2 * math.pi)) * 8) % 8; M[FACES.index(f), yb] += 1
            ce = np.asarray(y["ce"]); ix = int(np.clip((ce[0] - WS["x"][0]) / (WS["x"][1] - WS["x"][0]) * 3, 0, 2)); iy = int(np.clip((ce[1] - WS["y"][0]) / (WS["y"][1] - WS["y"][0]) * 3, 0, 2))
            occ[(f, yb, ix, iy)] = occ.get((f, yb, ix, iy), 0) + 1; cls[outcome_class(y)] += 1
        p = np.array(list(occ.values()), float) / max(1, len(rows)); H = float(-(p * np.log(p)).sum() / math.log(6 * 8 * 9)) if len(p) else 0.0
        stats[name] = dict(transitions=len(rows), occupied_bins=len(occ), bins_total=6 * 8 * 9, entropy_norm=round(H, 4), classes={c: round(v / max(1, len(rows)), 4) for c, v in cls.items()})
        im = ax[0][k].imshow(M / max(1, M.sum()), cmap="magma", aspect="auto"); ax[0][k].set_yticks(range(6), FACES); ax[0][k].set_xlabel("yaw bin (45 deg)"); ax[0][k].set_ylabel("support face (body axis down)")
        ax[0][k].set_title(f"{name}: settled face x yaw", fontsize=9); fig.colorbar(im, ax=ax[0][k], fraction=0.046)
    fig.tight_layout(); fig.savefig(out / "coverage_face_yaw.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 3.2)); w = 0.8 / n
    for k, name in enumerate(stats):
        ax.bar(np.arange(len(CLASSES)) + k * w, [stats[name]["classes"][c] for c in CLASSES], w, label=name)
    ax.set_xticks(np.arange(len(CLASSES)) + 0.4 - w / 2, CLASSES, rotation=20); ax.set_ylabel("share of transitions"); ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(out / "coverage_outcomes.png", dpi=150); plt.close(fig)
    D = []; lab = []
    for k, (name, rows) in enumerate(sets):
        sub = rows if len(rows) <= 5000 else [rows[i] for i in np.random.default_rng(1).choice(len(rows), 5000, replace=False)]
        for y in sub:
            Re = np.asarray(y["Re"]); f = face_of(Re); oh = np.zeros(6); oh[["+0", "-0", "+1", "-1", "+2", "-2"].index(f)] = 1; a_ = yaw_of(Re, f); ce = np.asarray(y["ce"])
            D.append(np.concatenate([oh, [math.sin(a_), math.cos(a_), ce[0] / 0.1, ce[1] / 0.1]])); lab.append(k)
    D = np.array(D); D = D - D.mean(0); U, S_, Vt = np.linalg.svd(D, full_matrices=False); Z = D @ Vt[:2].T; lab = np.array(lab)
    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    for k, (name, _) in enumerate(sets):
        ax.scatter(Z[lab == k, 0], Z[lab == k, 1], s=2, alpha=0.35, label=name)
    ax.set_title("settled states, PCA of (face, yaw, x, y)", fontsize=9); ax.legend(markerscale=6, fontsize=8); fig.tight_layout(); fig.savefig(out / "coverage_embed.png", dpi=150); plt.close(fig)
    (out / "coverage_stats.json").write_text(json.dumps(stats, indent=1)); print(json.dumps(stats))


if __name__ == "__main__":
    main()
