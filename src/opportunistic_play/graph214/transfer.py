"""Phase 2.14 cold-start transfer (arms Gt / Gts): the advantage predictor and its feature vector. A transferred candidate is a verified edge of a
frozen source graph (another context of the same seed), aligned to the destination object's canonical axes (graph213.graph_store) and instantiated
with the held tool. The predictor estimates P(useful | source edge, pre-action destination state), useful = the executed branch reaches a node
different from its source or makes a settled face change. It is a logistic model fitted on the Phase 2.13 G1 mapped-edge logs (development data,
scripts/v214/transfer_fit214.py) and frozen as JSON; the descriptor baseline ranks by the source context's descriptor distance only."""
import json
import math
from pathlib import Path

import numpy as np

FEATURES = ["src_face_change", "src_env", "src_tip_onset", "src_cell_change", "mode_tip", "mode_fixture", "mode_pivot", "mode_slide", "align_flip", "align_swap", "src_ease", "dst_ease", "d_ease", "dst_touch", "dst_near", "same_gap", "src_dst_ease", "ctx_dist", "log_size_ratio", "log_mass_ratio", "src_force"]


def features(e, node, ctx_dist, size_ratio, mass_ratio, align):
    L = e["labels"]; m = e.get("mode", "none"); src = e["src"]; dst = e["dst"]
    return np.array([float(L.get("face_change", False)), float(L.get("env", False)), float(L.get("tip_onset", False)), float(L.get("cell_change", src["cell"] != dst["cell"])), float(m == "tip"), float(m == "fixture"), float(m == "pivot"), float(m == "slide"),
                     float(align == "flip"), float(align == "swap"), float(src["tip_ease"]), float(node["tip_ease"]), abs(float(src["tip_ease"]) - float(node["tip_ease"])), float(node["gap_bin"] == "touch"), float(node["gap_bin"] == "near"), float(src["gap_bin"] == node["gap_bin"]),
                     float(dst["tip_ease"]), float(ctx_dist), math.log(max(size_ratio, 1e-3)), math.log(max(mass_ratio, 1e-3)), min(float(e.get("force", 0.0)) / 100.0, 5.0)], float)


class Predictor:
    """Frozen logistic predictor; `mode` 'predictor' or 'descriptor' (baseline: usefulness of the source edge in its own graph scaled by exp(-distance))."""

    def __init__(self, path=None, mode="predictor"):
        self.mode = mode; self.M = json.loads(Path(path).read_text()) if path and Path(path).exists() else None
        if mode == "predictor" and self.M is None:
            raise FileNotFoundError(f"predictor file missing: {path}")

    def score(self, f, e=None, ctx_dist=0.0):
        if self.mode == "descriptor":
            useful = float(e["labels"].get("face_change", False) or e["labels"].get("cell_change", e["src"]["cell"] != e["dst"]["cell"])) if e is not None else 0.5
            return useful * math.exp(-float(ctx_dist))                       # same 0..1 usefulness scale as the predictor (fixed 12:53 after the first pilot scene showed the earlier 0.1-0.6 scale never passed the local rate)
        z = float(np.dot(np.asarray(self.M["w"]), (np.asarray(f) - np.asarray(self.M["mean"])) / np.maximum(np.asarray(self.M["std"]), 1e-3)) + self.M["b"]); z = 0.0 if not math.isfinite(z) else max(-30.0, min(30.0, z)); return 1.0 / (1.0 + math.exp(-z))


def fit_logistic(X, y, l2=1.0, iters=500, lr=0.1):
    """Plain-numpy L2-regularised logistic regression (no sklearn in the environment); standardised features. Returns the frozen model dict."""
    X = np.asarray(X, float); y = np.asarray(y, float); mean = X.mean(0); std = np.maximum(X.std(0), 1e-3); Z = (X - mean) / std; w = np.zeros(Z.shape[1]); b = 0.0; n = len(y)   # std floor: a constant feature never divides by zero; w = np.zeros(Z.shape[1]); b = 0.0; n = len(y)
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(Z @ w + b))); g = Z.T @ (p - y) / n + l2 * w / n; gb = float((p - y).mean()); w -= lr * g; b -= lr * gb
    p = 1.0 / (1.0 + np.exp(-(Z @ w + b))); ll = float(np.mean(y * np.log(p + 1e-9) + (1 - y) * np.log(1 - p + 1e-9))); base = float(y.mean())
    ll0 = base * math.log(base + 1e-9) + (1 - base) * math.log(1 - base + 1e-9); auc = _auc(p, y)
    return dict(w=w.round(5).tolist(), b=round(b, 5), mean=mean.round(5).tolist(), std=std.round(5).tolist(), features=FEATURES, n=int(n), base_rate=round(base, 4), loglik=round(ll, 4), loglik_null=round(ll0, 4), auc=round(auc, 4), l2=l2)


def _auc(p, y):
    pos = p[y > 0.5]; neg = p[y < 0.5]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    return float(((pos[:, None] > neg[None, :]).mean() + 0.5 * (pos[:, None] == neg[None, :]).mean()))
