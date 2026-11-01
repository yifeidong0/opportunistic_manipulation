"""Learned combiner of model predictions: a small network on per-proposal features (world-model rollout statistics, outcome-model prediction, primitive length, no identities). Fitted on on-policy labels, scored by decision regret with whole objects held out in 5 folds.
  python scripts/v2/fit_combiner.py results/oplay28b/wm/fe_r2_1.npy --out results/oplay28b/wm/combiner.pkl"""
import argparse, pickle
import numpy as np
import torch, torch.nn.functional as Fn
from opportunistic_play.models.combiner import Net
ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--out"); a = ap.parse_args(); D = np.concatenate([np.load(f) for f in a.files]); g = D[:, 0]; ob = D[:, 1]; th0 = D[:, 2]; et = D[:, 3]; X = D[:, 2:].copy(); X = np.delete(X, 1, 1); print(D.shape, len(set(g)), "states", len(set(ob)), "objects")
NAMES = ["th0", "wm_min", "wm_end", "wm_end5", "J", "wm_std", "dis", "contact", "pom_err", "pom_moved", "pom_std", "pom_env", "pom_force", "tilt0", "yaw0", "wm_tilt_end", "wm_yaw_end", "ms", "L", "arc", "rise", "mem"]
def regret(s, idx):
    r = []; hit = can = 0
    for q in np.unique(g[idx]):
        m = idx[g[idx] == q]
        if len(m) < 4:
            continue
        i = m[np.argmin(s[m])]; r.append(et[i] - et[m].min()); hit += et[i] <= 35; can += et[m].min() <= 35
    return float(np.mean(r)), hit, can
def fit(X_, y_, gr, steps=2500, seed=0):
    torch.manual_seed(seed); r = np.random.default_rng(seed); n = Net(X_.shape[1]); n.mu.data = torch.as_tensor(X_.mean(0), dtype=torch.float32); n.sd.data = torch.as_tensor(X_.std(0) + 1e-6, dtype=torch.float32); o = torch.optim.AdamW(n.parameters(), lr=2e-3, weight_decay=1e-3); sc = torch.optim.lr_scheduler.CosineAnnealingLR(o, steps); Xt = torch.as_tensor(X_, dtype=torch.float32); yt = torch.as_tensor(y_, dtype=torch.float32); G = [np.where(gr == q)[0] for q in np.unique(gr)]; G = [q for q in G if len(q) >= 6]
    for it in range(steps):
        bs = [r.choice(G[i], 12, replace=len(G[i]) < 12) for i in r.integers(len(G), size=64)]; b = torch.as_tensor(np.stack(bs)); pr = n(Xt[b]); t = yt[b]; L = 0.02 * Fn.smooth_l1_loss(pr / 10, t / 10) * 50 + -(torch.softmax(-t / 6.0, 1) * torch.log_softmax(-pr / 6.0, 1)).sum(1).mean(); o.zero_grad(); L.backward(); o.step(); sc.step()
    return n.eval()


U = np.unique(ob); rng = np.random.default_rng(0); rng.shuffle(U); P = np.zeros(len(D)); F = np.array_split(U, 5)
for f in F:
    te = np.isin(ob, f); m = fit(X[~te], (et - th0)[~te], g[~te])
    with torch.no_grad():
        P[te] = m(torch.as_tensor(X[te], dtype=torch.float32)).numpy() + th0[te]
all_ = np.arange(len(D)); print("held-out objects:", "combiner", regret(P, all_), "wm cost", regret(D[:, 7], all_), "wm end", regret(D[:, 5], all_), "wm end5", regret(D[:, 6], all_), "pom", regret(D[:, 11], all_), "75/25", regret(0.75 * (D[:, 7] * 30) + 0.25 * D[:, 11], all_), "random mean", float(np.mean([et[g == q].mean() - et[g == q].min() for q in np.unique(g)])))
ti = D[:, 16] > 30
print("tilt states:", "combiner", regret(P, all_[ti]), "wm cost", regret(D[:, 7], all_[ti]), "wm end", regret(D[:, 5], all_[ti]), "pom", regret(D[:, 11], all_[ti]))
print("yaw states:", "combiner", regret(P, all_[~ti]), "wm cost", regret(D[:, 7], all_[~ti]), "wm end", regret(D[:, 5], all_[~ti]), "pom", regret(D[:, 11], all_[~ti]))
if a.out:
    m = fit(X, et - th0, g); torch.save(dict(state=m.state_dict(), n=X.shape[1], names=NAMES), a.out)
