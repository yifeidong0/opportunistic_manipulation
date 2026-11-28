"""Phase 5.5b detailed held-out diagnostics for planning-consistent models (scripts/v55b/pc55b.py): per category errors; for face-change
candidates the error given the TRUE landing face (oracle face: separates which-face classification from within-face pose regression),
P(true face), flip detection AUROC (score = 1 - P(landing face = current face)), reliability of the predicted flip probability (5 bins),
errors by primitive family and by nearest-training-neighbour distance (H7; results/phase_5_5b/analysis/val_nn_dist.npy).
  PYTHONPATH=src python scripts/v55b/pcan55b.py --model results/phase_5_5b/models/pc_face --out results/phase_5_5b/analysis/pcan_pc_face"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import pc55b as PC


def auroc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, bool); pos = s[y]; neg = s[~y]
    if len(pos) == 0 or len(neg) == 0:
        return None
    order = np.argsort(np.concatenate([pos, neg])); ranks = np.empty(len(order)); ranks[order] = np.arange(1, len(order) + 1); return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def avg_prec(s, y):
    s = np.asarray(s, float); y = np.asarray(y, bool); o = np.argsort(-s); yy = y[o]; tp = np.cumsum(yy); prec = tp / np.arange(1, len(yy) + 1); return float(prec[yy].sum() / max(1, yy.sum()))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True); ap.add_argument("--out", required=True); ap.add_argument("--cache", default="results/phase_5_5b/data/pc_cache.pt"); ap.add_argument("--prior-ratio", type=float, default=None); a = ap.parse_args()
    C = torch.load(a.cache, weights_only=False); M = torch.load(Path(a.model) / "model.pt", weights_only=False, map_location="cpu"); head = M["head"]; Yv = C["Yv"]; Xv = C["Xv"]
    nets = [PC.Net(M["d_in"], head) for _ in M["nets"]]
    for n, sd in zip(nets, M["nets"]):
        n.load_state_dict(sd); n.eval()
    xv = torch.as_tensor(np.clip((Xv - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32)
    with torch.no_grad():
        P = PC.decode(torch.stack([n(xv) for n in nets]), Yv, head, a.prior_ratio)
    geod = lambda x, y: float(np.degrees((R.from_matrix(x) * R.from_matrix(y).inv()).magnitude())); nn = np.load("results/phase_5_5b/analysis/val_nn_dist.npy")
    rows = []
    for i, y in enumerate(Yv):
        if y["lost"]:
            continue
        f0 = PC.face_of(y["R0"]); ft = PC.face_of(y["Re"]); mv_c = 100 * np.linalg.norm(y["ce"][:2] - y["com0"][:2]); mv_r = geod(y["Re"], y["R0"]); cat = "face" if ft != f0 else ("refine" if (mv_c < 2 and mv_r < 10) else "other")
        r = dict(cat=cat, family=y["family"], rot=geod(P["R"][i], y["Re"]), pos=float(100 * np.linalg.norm(P["com"][i][:2] - y["ce"][:2])), nn=float(nn[i]))
        if P.get("face_prob") is not None:
            fi = PC.FACES.index(ft); i0 = PC.FACES.index(f0); r.update(p_true_face=float(P["face_prob"][i][fi]), p_flip=float(1 - P["face_prob"][i][i0]), oracle_face_rot=geod(P["Rf"][i][fi], y["Re"]), oracle_face_pos=float(100 * np.linalg.norm(P["cf"][i][fi][:2] - y["ce"][:2])), argmax_face_right=bool(int(np.argmax(P["face_prob"][i])) == fi))
        rows.append(r)
    q = lambda v, p: float(np.percentile(v, p)) if len(v) else None; out = dict(model=a.model, head=head, n=len(rows), prior_ratio=a.prior_ratio)
    for c in ("refine", "other", "face"):
        rs = [r for r in rows if r["cat"] == c]; d = dict(n=len(rs), rot_med=q([r["rot"] for r in rs], 50), rot_p90=q([r["rot"] for r in rs], 90), pos_med=q([r["pos"] for r in rs], 50), pos_p90=q([r["pos"] for r in rs], 90))
        if head == "face":
            d.update(oracle_face_rot_med=q([r["oracle_face_rot"] for r in rs], 50), oracle_face_rot_p90=q([r["oracle_face_rot"] for r in rs], 90), oracle_face_pos_med=q([r["oracle_face_pos"] for r in rs], 50), p_true_face_med=q([r["p_true_face"] for r in rs], 50), argmax_face_right=float(np.mean([r["argmax_face_right"] for r in rs])) if rs else None)
        out[c] = d
    if head == "face":
        s = [r["p_flip"] for r in rows]; y = [r["cat"] == "face" for r in rows]; out["flip_auroc"] = auroc(s, y); out["flip_ap"] = avg_prec(s, y); out["flip_base_rate"] = float(np.mean(y)); bins = [0, 0.1, 0.25, 0.5, 0.75, 1.01]
        out["flip_reliability"] = [dict(lo=lo, hi=hi, n=int(sum(lo <= x < hi for x in s)), observed=float(np.mean([yy for x, yy in zip(s, y) if lo <= x < hi])) if any(lo <= x < hi for x in s) else None) for lo, hi in zip(bins[:-1], bins[1:])]
    fams = sorted({r["family"] for r in rows}); out["family"] = {f: dict(n=sum(1 for r in rows if r["family"] == f), rot_med=q([r["rot"] for r in rows if r["family"] == f], 50), n_face=sum(1 for r in rows if r["family"] == f and r["cat"] == "face")) for f in fams}
    qs = np.percentile([r["nn"] for r in rows], [0, 25, 50, 75, 100]); out["by_nn_distance"] = [dict(lo=float(lo), hi=float(hi), rot_med_nonface=q([r["rot"] for r in rows if lo <= r["nn"] <= hi and r["cat"] != "face"], 50), n=sum(1 for r in rows if lo <= r["nn"] <= hi)) for lo, hi in zip(qs[:-1], qs[1:])]
    Path(a.out + ".json.tmp").write_text(json.dumps(out, indent=1)); os.replace(a.out + ".json.tmp", a.out + ".json"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
