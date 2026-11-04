"""Train the H2 reachability ensemble (bench210b/value210b.py) on data_train.npz; evaluate calibration on held-out objects against a geometric
distance baseline (logistic regression on masks, rotation still needed, support-face change and planar distance, same training data).
  bash scripts/v210b/gpu.sh <snap> scripts/v210b/train_v210b.py --data results/oplay210b/value --out results/oplay210b/value/v1"""
import argparse, json, time
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.bench210b.value210b import HS, VNet

GEO = [0, 1, 2, 3, 5]


def roc_auc_score(y, p):
    """Rank-based AUC (Mann-Whitney), ties averaged."""
    from scipy.stats import rankdata
    r = rankdata(p); n1 = float(y.sum()); n0 = float(len(y) - n1); return (r[y > 0.5].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def logreg(X, y, iters=60):
    """Newton logistic regression with an intercept (small L2)."""
    A = np.c_[np.ones(len(X)), X]; w = np.zeros(A.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-A @ w)); g = A.T @ (p - y) + 1e-3 * w; Hm = (A * (p * (1 - p))[:, None]).T @ A + 1e-3 * np.eye(len(w)); w -= np.linalg.solve(Hm, g)
    return lambda Z: 1 / (1 + np.exp(-np.c_[np.ones(len(Z)), Z] @ w))


def metrics(p, y):
    out = {}
    for j, h in enumerate(HS):
        pj, yj = p[:, j], y[:, j]; bins = np.clip((pj * 10).astype(int), 0, 9); rel = [[float(pj[bins == b].mean()), float(yj[bins == b].mean()), int((bins == b).sum())] for b in range(10) if (bins == b).any()]
        ece = sum(abs(a - o) * n for a, o, n in rel) / len(pj)
        out[f"h{h}"] = dict(auc=float(roc_auc_score(yj, pj)) if 0 < yj.mean() < 1 else None, brier=float(((pj - yj) ** 2).mean()), ece=float(ece), pos_rate=float(yj.mean()), reliability=rel)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); ap.add_argument("--out", required=True); ap.add_argument("--members", type=int, default=5); ap.add_argument("--epochs", type=int, default=12)
    a = ap.parse_args(); dev = "cuda" if torch.cuda.is_available() else "cpu"; t0 = time.time()
    if dev == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.5)
    tr = np.load(f"{a.data}/data_train.npz"); ho = np.load(f"{a.data}/data_heldout.npz"); X, Y = tr["X"], tr["Y"]; Xh, Yh, Gh = ho["X"], ho["Y"], ho["G"]
    mu, sd = X.mean(0), X.std(0) + 1e-3; Xn = torch.as_tensor((X - mu) / sd).to(dev); Yt = torch.as_tensor(Y).to(dev); members = []; rng = np.random.default_rng(0)
    for k in range(a.members):
        torch.manual_seed(k); net = VNet.make().to(dev); opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-4); idx = torch.as_tensor(rng.integers(0, len(X), len(X))).to(dev)
        for ep in range(a.epochs):
            perm = idx[torch.randperm(len(idx), device=dev)]
            for i in range(0, len(perm), 2048):
                b = perm[i:i + 2048]; loss = torch.nn.functional.binary_cross_entropy_with_logits(net(Xn[b]), Yt[b]); opt.zero_grad(); loss.backward(); opt.step()
        members.append({kk: v.detach().cpu() for kk, v in net.state_dict().items()}); print("member", k, float(loss), round(time.time() - t0), flush=True)
    Path(a.out).mkdir(parents=True, exist_ok=True); torch.save(dict(members=members, mu=mu, sd=sd, hs=HS), Path(a.out) / "v.pt")
    vn = VNet.load(a.out); P, S = vn.predict(Xh)
    Pg = np.stack([logreg(X[:, GEO].astype(float), Y[:, j].astype(float))(Xh[:, GEO].astype(float)) for j in range(len(HS))], 1)
    sub = dict(all=np.ones(len(Xh), bool), achieved_goals=Gh[:, 0] == 1, distractors=Gh[:, 0] == 0, orientation_only=Gh[:, 1] == 0, position_only=Gh[:, 1] == 1, joint=Gh[:, 1] == 2,
               support_change=Xh[:, 3] > 0.25, with_fixture=Gh[:, 2] == 1)
    rep = dict(n_train=int(len(X)), n_heldout=int(len(Xh)), heldout_objects="pudding box, fish toothbrush holder, wood block, plant container", seconds=round(time.time() - t0),
               value={k: metrics(P[m], Yh[m]) for k, m in sub.items() if m.sum() > 50}, geometric={k: metrics(Pg[m], Yh[m]) for k, m in sub.items() if m.sum() > 50},
               ensemble_std_mean=S.mean(0).tolist())
    (Path(a.out) / "value_eval.json").write_text(json.dumps(rep, indent=1)); print(json.dumps({k: {h: (v[h]["auc"], round(v[h]["brier"], 4), round(v[h]["ece"], 4)) for h in v} for k, v in rep["value"].items()}))
    print("geometric", json.dumps({k: {h: (v[h]["auc"], round(v[h]["brier"], 4)) for h in v} for k, v in rep["geometric"].items()}))


if __name__ == "__main__":
    main()
