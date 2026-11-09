"""Phase 3.4 statistics helpers: Wilson interval, exact McNemar, paired task bootstrap and object-clustered bootstrap, within-task ranking AUC."""
import math

import numpy as np


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (100 * (c - h), 100 * (c + h))


def mcnemar(a, b):
    """Exact two-sided McNemar p for paired binary outcomes a, b (lists of 0/1). Returns (p, n_a_only, n_b_only)."""
    n10 = int(sum(1 for x, y in zip(a, b) if x and not y)); n01 = int(sum(1 for x, y in zip(a, b) if y and not x)); n = n10 + n01
    if n == 0:
        return 1.0, n10, n01
    k = min(n10, n01); p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n; return min(1.0, 2 * p), n10, n01


def boot_diff(a, b, groups=None, B=4000, seed=0):
    """95 % interval of mean(a) - mean(b) in pp; tasks resampled (groups=None) or whole groups (clusters) resampled."""
    a = np.asarray(a, float); b = np.asarray(b, float); rng = np.random.default_rng(seed); d = a - b
    if groups is None:
        idx = rng.integers(0, len(d), (B, len(d))); s = d[idx].mean(1)
    else:
        g = np.asarray(groups); G = sorted(set(groups)); ix = {k: np.where(g == k)[0] for k in G}; s = np.empty(B)
        for i in range(B):
            pick = rng.integers(0, len(G), len(G)); I = np.concatenate([ix[G[j]] for j in pick]); s[i] = d[I].mean()
    return 100 * float(np.percentile(s, 2.5)), 100 * float(np.percentile(s, 97.5))


def boot_stat(fn, n, groups=None, B=4000, seed=0):
    """95 % interval of a statistic fn(index array) over resampled tasks or clusters."""
    rng = np.random.default_rng(seed); s = np.empty(B)
    if groups is None:
        for i in range(B):
            s[i] = fn(rng.integers(0, n, n))
    else:
        g = np.asarray(groups); G = sorted(set(groups)); ix = {k: np.where(g == k)[0] for k in G}
        for i in range(B):
            pick = rng.integers(0, len(G), len(G)); s[i] = fn(np.concatenate([ix[G[j]] for j in pick]))
    return float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))


def auc_within(rows):
    """rows: list of (scores (lower = predicted better), outcomes 0/1) per task. Mean over tasks with both outcomes of P(J_success < J_failure), ties 0.5.
    Returns (mean AUC, number of informative tasks, pair-weighted AUC)."""
    vals, num, den = [], 0.0, 0
    for J, y in rows:
        J = np.asarray(J, float); y = np.asarray(y, int); P = J[y == 1]; N = J[y == 0]
        if len(P) == 0 or len(N) == 0:
            continue
        c = (P[:, None] < N[None]).sum() + 0.5 * (P[:, None] == N[None]).sum(); vals.append(c / (len(P) * len(N))); num += c; den += len(P) * len(N)
    return (float(np.mean(vals)) if vals else float("nan")), len(vals), (num / den if den else float("nan"))
