"""Predicted vs actual cube orientation along a REAL logged episode: open-loop rollout of the ensemble from a chosen tick with
the logged actions. Writes a JSON (per-step real / predicted poses, per-member poses) for the website's slider and a PNG."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.common import R_to_wxyz, dump_json
from opportunistic_play.models import so3
from opportunistic_play.models.dataset import episode_states, load_episodes
from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
from scipy.spatial.transform import Rotation as R


@torch.no_grad()
def wm_rollout_episode(checkpoint, dataset, episode, t0, horizon, out: Path, video=False):
    wm = EnsembleWorldModel.load(checkpoint); eps = load_episodes([dataset]); ep = eps[episode]
    S = episode_states(ep); T = len(ep["action"]); t0 = min(t0, T - horizon - 1)
    st0 = {k: v[t0:t0 + 1] for k, v in S.items()}
    rec = dict(episode=ep["meta"]["episode_id"], effector=ep["effector"], fixture=ep["fixture"], t0=t0, horizon=horizon, steps=[])
    members = []
    for mi in range(wm.n_members):
        st = {k: v.clone() for k, v in st0.items()}; traj = []
        for h in range(horizon):
            st, probs, _ = wm.step(st, torch.as_tensor(ep["action"][t0 + h: t0 + h + 1]), mi)
            traj.append(dict(p=st["cp"][0].numpy().tolist(), q=R_to_wxyz(R.from_matrix(st["cR"][0].numpy())).tolist(), tcp_p=st["tp"][0].numpy().tolist(),
                             modes=probs[0].argmax(-1).numpy().tolist()))
        members.append(traj)
    errs = []
    for h in range(horizon):
        real_R = S["cR"][t0 + h + 1].numpy(); real_p = S["cp"][t0 + h + 1].numpy()
        Rm = so3.mean_rotation(torch.stack([torch.as_tensor(R.from_quat(np.roll(members[mi][h]["q"], -1)).as_matrix()) for mi in range(len(members))]), 0).numpy()
        err = float(np.degrees((R.from_matrix(real_R).inv() * R.from_matrix(Rm)).magnitude()))
        errs.append(err)
        rec["steps"].append(dict(h=h + 1, real=dict(p=real_p.tolist(), q=R_to_wxyz(R.from_matrix(real_R)).tolist(), tcp_p=S["tp"][t0 + h + 1].numpy().tolist(),
                                                      modes=ep["modes"][t0 + h + 1].tolist()),
                                 pred=dict(p=np.mean([members[mi][h]["p"] for mi in range(len(members))], 0).tolist(), q=R_to_wxyz(R.from_matrix(Rm)).tolist(),
                                           tcp_p=np.mean([members[mi][h]["tcp_p"] for mi in range(len(members))], 0).tolist(), modes=members[0][h]["modes"]),
                                 members=[dict(q=members[mi][h]["q"], p=members[mi][h]["p"]) for mi in range(len(members))], rot_err_deg=err,
                                 action=ep["action"][t0 + h].tolist()))
    rec["start"] = dict(p=S["cp"][t0].numpy().tolist(), q=R_to_wxyz(R.from_matrix(S["cR"][t0].numpy())).tolist(), tcp_p=S["tp"][t0].numpy().tolist())
    out.mkdir(parents=True, exist_ok=True); dump_json(rec, out / "rollout.json")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(8, 3))
    ax[0].plot(range(1, horizon + 1), errs, "o-", color="#2a6f97"); ax[0].set_xlabel("prediction step (0.1 s)"); ax[0].set_ylabel("rotation error (deg)"); ax[0].set_title("ensemble-mean vs real")
    rv = [np.degrees((R.from_matrix(S["cR"][t0].numpy()).inv() * R.from_matrix(S["cR"][t0 + h + 1].numpy())).magnitude()) for h in range(horizon)]
    pv = [np.degrees((R.from_matrix(S["cR"][t0].numpy()).inv() * R.from_quat(np.roll(s["pred"]["q"], -1))).magnitude()) for s in rec["steps"]]
    ax[1].plot(range(1, horizon + 1), rv, "k-", label="real"); ax[1].plot(range(1, horizon + 1), pv, "--", color="#c0392b", label="predicted")
    ax[1].set_xlabel("prediction step"); ax[1].set_ylabel("rotation from t0 (deg)"); ax[1].legend(); ax[1].set_title(f"{ep['effector']} / {ep['fixture']}")
    fig.tight_layout(); fig.savefig(out / "rollout.png", dpi=130); plt.close(fig)
    print("mean rot err deg", np.mean(errs), "->", out)
    return rec
