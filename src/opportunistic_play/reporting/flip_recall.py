"""Event-level world-model diagnostic (Phase 2.1): does an open-loop rollout with the REAL executed actions predict the flips that
happened? For every held-out window that contains a resting-face change (flip) and for matched contact windows without one, roll
the model out from the window start and compare the predicted down face at the end with the real one.
  python -m opportunistic_play.reporting.flip_recall <wm_dir> <out.json> <dataset_dir> [<dataset_dir> ...] [--tcp kinematic|projected] [--all-episodes]
Reports recall (flips predicted), false-positive rate (flips hallucinated), mean angular error at the window end and per-effector rows."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.common import dump_json
from opportunistic_play.models import so3
from opportunistic_play.models.dataset import TransitionSet, load_episodes, split_episodes
from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel


def windows(eps, pre=4, post=12, max_per_ep=6, rng=None):
    """(episode index, start tick, is_flip) windows: flip windows start `pre` ticks before a down-face change; negatives are contact windows."""
    rng = rng or np.random.default_rng(0); out = []
    for ei, e in enumerate(eps):
        pb = e["pose_bin"]; T = len(e["action"]); flips = []
        last = None
        for t in range(len(pb)):
            if pb[t, 2] == 0:
                if last is not None and pb[t, 0] != last and t - pre >= 0 and t - pre + post + pre <= T:
                    flips.append(t)
                last = pb[t, 0]
        for t in flips[:max_per_ep]:
            out.append((ei, t - pre, True))
        contact = np.flatnonzero((e["tokens"][:T, 0, 0] > 0.5))
        contact = [t for t in contact if t + pre + post <= T and all(abs(t - f) > pre + post for f in flips)]
        for t in rng.choice(contact, min(len(contact), len(flips[:max_per_ep]) or 1), replace=False) if len(contact) else []:
            out.append((ei, int(t), False))
    return out


@torch.no_grad()
def evaluate(wm, eps, H=16, tcp_mode="kinematic", obj=None):
    wm.tcp_mode = tcp_mode; wm.train_mode(False)
    eff_map = {e: i for i, e in enumerate(wm.effector_ids)}
    ts = TransitionSet(eps, per_condition_balance=False, eff_map=eff_map)
    W = windows(eps)
    if not W:
        return dict(n=0)
    starts = np.array([int(np.flatnonzero(ts.t_idx == ts.offsets[ei] + s)[0]) for ei, s, _ in W]); is_flip = np.array([f for _, _, f in W])
    M = wm.n_members; K = len(starts)
    cR = torch.zeros(M, K, 3, 3)
    for mi in range(M):
        st = ts.gather_state(ts.t_idx[starts])
        for k in range(H):
            st, _, _ = wm.step(st, ts.action[np.minimum(starts + k, len(ts.action) - 1)], mi)
        cR[mi] = st["cR"]
    s_true = ts.gather_state(ts.t_idx[starts] + H); Rm = so3.mean_rotation(cR, 0)
    err = torch.rad2deg(so3.geodesic(Rm, s_true["cR"])).numpy()
    obj = obj or wm.obj
    down_pred = np.array([obj.pose_bin(Rm[i].numpy())[0] for i in range(K)]); down_pred_m = np.array([[obj.pose_bin(cR[mi, i].numpy())[0] for i in range(K)] for mi in range(M)])
    down_true = np.array([obj.pose_bin(s_true["cR"][i].numpy())[0] for i in range(K)]); down0 = np.array([obj.pose_bin(ts.gather_state(ts.t_idx[starts])["cR"][i].numpy())[0] for i in range(K)])
    flip_pred = down_pred != down0; flip_true = down_true != down0
    any_member = (down_pred_m != down0[None]).any(0); maj = ((down_pred_m != down0[None]).mean(0) >= 0.5)
    effs = np.array([eps[ei]["effector"] for ei, _, _ in W])
    def block(mask):
        n = int(mask.sum())
        if n == 0:
            return dict(n=0)
        f = mask & flip_true; nf = mask & ~flip_true
        return dict(n=n, n_flip=int(f.sum()), n_noflip=int(nf.sum()),
                    recall_mean=float((flip_pred & f).sum() / max(1, f.sum())), recall_face=float(((down_pred == down_true) & f).sum() / max(1, f.sum())),
                    recall_any_member=float((any_member & f).sum() / max(1, f.sum())), recall_majority=float((maj & f).sum() / max(1, f.sum())),
                    fpr_mean=float((flip_pred & nf).sum() / max(1, nf.sum())), fpr_any_member=float((any_member & nf).sum() / max(1, nf.sum())),
                    err_flip_deg=float(err[f].mean()) if f.any() else None, err_noflip_deg=float(err[nf].mean()) if nf.any() else None,
                    persist_err_flip_deg=float(torch.rad2deg(so3.geodesic(ts.gather_state(ts.t_idx[starts])["cR"], s_true["cR"])).numpy()[f].mean()) if f.any() else None)
    out = dict(H=H, tcp_mode=tcp_mode, overall=block(np.ones(K, bool)), by_effector={e: block(effs == e) for e in sorted(set(effs))})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("wm"); ap.add_argument("out"); ap.add_argument("datasets", nargs="+"); ap.add_argument("--tcp", default="both")
    ap.add_argument("--all-episodes", action="store_true", help="use all episodes (test-only datasets) instead of the validation split"); ap.add_argument("--H", type=int, default=16)
    a = ap.parse_args(argv)
    wm = EnsembleWorldModel.load(a.wm); eps = load_episodes(a.datasets)
    if not a.all_episodes:
        _, eps = split_episodes(eps, 0.2, 0)
    res = dict(wm=a.wm, datasets=a.datasets, n_episodes=len(eps))
    for mode in (["kinematic", "projected"] if a.tcp == "both" else [a.tcp]):
        res[mode] = evaluate(wm, eps, H=a.H, tcp_mode=mode)
        print(mode, json.dumps(res[mode]["overall"]), flush=True)
    dump_json(res, Path(a.out))


if __name__ == "__main__":
    main()
