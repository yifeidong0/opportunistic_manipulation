"""Phase 5.5 goal-use check for action-chunk policies (PLAN_55 §7.2 step 4). On fixed held-out observation windows: sample the first two
commands (a) twice with different noise (sampling spread), (b) with the goal columns replaced by those of another episode of the same task
(goal-shuffled), (c) with the goal columns zeroed (no goal). Reports mean squared differences; a policy that uses its goal must change its
commands more under (b) / (c) than under (a).
  python scripts/v55/dpgoal55.py --policy results/phase_5_5/models/dp/A_DP_S1/best.pt --data results/phase_5_5/data/dp/D1.npz --out results/phase_5_5/analysis/goaluse_A_DP_S1.json"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55")
from opportunistic_play.phase55 import dp55 as DP
import traindp55 as TD


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--policy", required=True); ap.add_argument("--data", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--n", type=int, default=512); ap.add_argument("--split", default="val"); a = ap.parse_args()
    X, A, EP, POS, eps, meta = TD.load_data(a.data); pol, ck = DP.load_policy(a.policy, "cpu"); gc = meta["goal_cols"]; ep_start = np.array([e["start"] for e in eps])[EP]; ep_end = np.array([e["start"] + e["T"] - 1 for e in eps])[EP]
    idx, chosen = TD.window_index(eps, POS, "all", a.split); rng = np.random.default_rng(0); idx = idx[rng.choice(len(idx), min(a.n, len(idx)), replace=False)]
    O, Ach = TD.make_batch(X, A, ep_start, ep_end, idx, DP.L_HIST, DP.H_PRED); O = torch.as_tensor(O); torch.manual_seed(1)
    task = np.array([eps[EP[i]]["task"] for i in idx]); perm = np.arange(len(idx))
    for t in np.unique(task):                                                                            # shuffle goals within the same task, across different episodes
        w = np.where(task == t)[0]; perm[w] = w[rng.permutation(len(w))]
    Og = O.clone(); Og[..., gc[0]:gc[1]] = O[perm][..., gc[0]:gc[1]]; On = O.clone(); On[..., gc[0]:gc[1]] = 0.0
    g1 = torch.Generator().manual_seed(11); g2 = torch.Generator().manual_seed(12); g3 = torch.Generator().manual_seed(13)
    with torch.no_grad():
        S1 = pol.sample(O, gen=g1)[:, :2]; S2 = pol.sample(O, gen=g2)[:, :2]; Sg = pol.sample(Og, gen=g3)[:, :2]; Sn = pol.sample(On, gen=g3)[:, :2]
    d = lambda x, y: float(((x - y) ** 2).mean())
    same_ep = np.array([EP[idx[i]] == EP[idx[perm[i]]] for i in range(len(idx))])
    res = dict(policy=a.policy, n=int(len(idx)), split=a.split, sampling_spread=d(S1, S2), goal_shuffled=d(S1, Sg), no_goal=d(S1, Sn), teacher_err=d(S1, torch.as_tensor(Ach[:, :2])), frac_shuffle_same_episode=float(same_ep.mean()),
               rule="mean squared difference of the first two sampled commands (6-D, [-1, 1]) on fixed observation windows")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out + ".tmp").write_text(json.dumps(res, indent=1)); os.replace(a.out + ".tmp", a.out); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
