"""Training of the ensemble (one-step + unrolled losses), held-out rollout errors on real physics trajectories, quick refits
during play."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.common import dump_json
from opportunistic_play.contacts.extract import MODES
from opportunistic_play.models import so3
from opportunistic_play.models.dataset import TransitionSet, load_episodes, split_episodes
from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
from opportunistic_play.envs.effectors import EFFECTOR_IDS
from opportunistic_play.models.features import OUT_SLICES, compose, features

LAMBDA = dict(p=1.0, R=2.0, v=0.3, w=0.3, tcp=0.5, gap=0.2, mode=0.5, J=0.1, unroll=1.0, gate=0.5)


def targets(ts: TransitionSet, i):
    """Cube-frame regression targets (B, 19) for transitions i (indices into ts.t_idx)."""
    s0 = ts.gather_state(ts.t_idx[i]); s1 = ts.gather_state(ts.t_idx[i] + 1)
    cRt = s0["cR"].transpose(-1, -2)
    dp = (cRt @ (s1["cp"] - s0["cp"])[..., None])[..., 0]; dth = so3.log(cRt @ s1["cR"])
    v = (cRt @ s1["cv"][..., None])[..., 0]; w = (cRt @ s1["cw"][..., None])[..., 0]
    tdp = (cRt @ (s1["tp"] - s0["tp"])[..., None])[..., 0]; tdth = (cRt @ so3.log(s1["tR"] @ s0["tR"].transpose(-1, -2))[..., None])[..., 0]
    dgap = s1["gap"] - s0["gap"]
    return s0, s1, torch.cat([dp, dth, v, w, tdp, tdth, dgap], -1)


def fit_normalizers(wm: EnsembleWorldModel, ts: TransitionSet, rng, n=4096, groups=None):
    """Input / output normalisers from a sample of transitions; with object groups [(obj, ts, vs), ...] the sample spans all objects."""
    S, Y = [], []
    for obj, ts_g, _ in (groups or [(wm.obj, ts, None)]):
        wm.set_object(obj); i = ts_g.sample(min(n // max(1, len(groups or [0])), len(ts_g.t_idx)), rng, rare_frac=0.3)
        s0, _, y = targets(ts_g, i); scal, _, _ = features(s0, ts_g.action[ts_g.ix(i)], wm.desc[s0["eff"]], wm.obj); S.append(scal); Y.append(y)
    scal = torch.cat(S); y = torch.cat(Y)
    wm.in_mu = scal.mean(0); wm.in_sd = scal.std(0).clamp_min(1e-3)
    from opportunistic_play.models.features import N_OUT
    wm.out_mu = torch.zeros(N_OUT, device=y.device); wm.out_sd = torch.ones(N_OUT, device=y.device)
    wm.out_mu[:19] = y.mean(0); wm.out_sd[:19] = y.std(0).clamp_min(1e-4)


def loss_one_step(wm, ts, i, member=None):
    """i: transition indices; with member=None, i has M*B entries (member-major) and all members are evaluated jointly."""
    s0, s1, y = targets(ts, i)
    j = ts.ix(i); pred, _ = wm.predict_members(s0, ts.action[j]) if member is None else wm.predict_raw(s0, ts.action[j], member)
    yn = (y - wm.out_mu[:19]) / wm.out_sd[:19]; pn = (pred[:, :19] - wm.out_mu[:19]) / wm.out_sd[:19]
    l1 = (pn - yn).abs()
    L = (LAMBDA["p"] * l1[:, 0:3].mean() + LAMBDA["R"] * l1[:, 3:6].mean() + LAMBDA["v"] * l1[:, 6:9].mean() + LAMBDA["w"] * l1[:, 9:12].mean()
         + LAMBDA["tcp"] * l1[:, 12:18].mean() + LAMBDA["gap"] * l1[:, 18:19].mean())
    logits = pred[:, OUT_SLICES["modes"]].reshape(-1, 3, 8)
    ce = torch.nn.functional.cross_entropy(logits.reshape(-1, 8), ts.modes_next[j].reshape(-1), reduction="none").reshape(-1, 3)
    L = L + LAMBDA["mode"] * (ce * ts.conf_next[j].clamp_min(0.2)).mean()
    act = (ts.J_next[j] > 0.3).float()
    L = L + LAMBDA["J"] * ((pred[:, OUT_SLICES["logJ"]] - torch.log1p(ts.J_next[j])).abs() * act).sum() / act.sum().clamp_min(1)
    moved = ((y[:, 3:6].norm(dim=-1) > np.radians(0.5)) | (y[:, 0:3].norm(dim=-1) > 0.001)).float()
    L = L + LAMBDA["gate"] * torch.nn.functional.binary_cross_entropy_with_logits(pred[:, OUT_SLICES["gate"]].squeeze(-1), moved)
    return L, dict(rot_deg=float(torch.rad2deg((pred[:, 3:6] - y[:, 3:6]).norm(dim=-1).mean())), pos_cm=float(100 * (pred[:, 0:3] - y[:, 0:3]).norm(dim=-1).mean()))


def loss_unroll(wm, ts, starts, K, member=None):
    if len(starts) == 0:
        return torch.zeros(()), {}
    st = ts.gather_state(ts.t_idx[starts])
    L = 0.0
    for k in range(K):
        a = ts.action[ts.ix(starts + k)]
        st, _, _ = wm.step_members(st, a, hard_modes=False) if member is None else wm.step(st, a, member, hard_modes=False)
        s_true = ts.gather_state(ts.t_idx[starts + k] + 1)
        L = L + (st["cp"] - s_true["cp"]).abs().sum(-1).mean() / 0.02 + so3.geodesic(st["cR"], s_true["cR"]).mean() / 0.1
    return L / K, {}


def train(dataset_dirs, out_dir, geometry=None, steps=3000, batch=512, unroll_k=5, unroll_every=2, lr=1e-3, seed=0, n_members=5,
          no_contact=False, id_onehot=False, val_frac=0.2, log_every=200, init=None, extra_replay_dirs=(), verbose=True, width=256, depth=3,
          cond_mode="legacy", effector_ids=None, cond_object=False):
    """Train an ensemble on the episodes of `dataset_dirs` (train/val split by episode). extra_replay_dirs: source-effector data
    mixed in with per-condition balancing (transfer). Saves the model, train log and held-out metrics in out_dir.
    cond_object (Phase 2.7): episodes are grouped by manipulated object (dataset manifest object_spec); each training step uses one
    object's transitions with the model's object features and descriptor switched to it (cross-object world model)."""
    t0 = time.time(); rng = np.random.default_rng(seed); torch.manual_seed(seed)
    eps = load_episodes(dataset_dirs); tr, va = split_episodes(eps, val_frac, seed)
    if extra_replay_dirs:
        tr = tr + load_episodes(extra_replay_dirs)
    man = json.loads((Path(dataset_dirs[0]) / "index.json").read_text())["manifest"]
    edge = float(man["cube"]["edge"]); obj_spec = man.get("object_spec") or dict(kind="box", size=[edge] * 3)
    wm = init if init is not None else EnsembleWorldModel(n_members=n_members, no_contact=no_contact, id_onehot=id_onehot, cube_edge=edge, seed=seed, width=width, depth=depth, object_spec=obj_spec,
                                                           cond_mode=cond_mode, effector_ids=effector_ids, cond_object=cond_object)
    eff_map = {e: i for i, e in enumerate(getattr(wm, "effector_ids", []))}
    missing = {e["effector"] for e in tr + va} - set(eff_map)
    assert not missing, f"effectors not in the model's table: {missing}"
    from opportunistic_play.objects import ObjectModel
    groups = []                                                                           # [(ObjectModel, train TransitionSet, val TransitionSet or None)]
    if cond_object:
        keys = sorted({e["object_key"] for e in tr + va})
        for k in keys:
            trk = [e for e in tr if e["object_key"] == k]; vak = [e for e in va if e["object_key"] == k]
            if not trk:
                continue
            groups.append((ObjectModel.from_spec(trk[0]["object_spec"]), TransitionSet(trk, eff_map=eff_map), TransitionSet(vak, eff_map=eff_map) if vak else None))
        ts, vs = groups[0][1], groups[0][2]
        if verbose:
            print(f"cross-object training: {len(groups)} objects, transitions per object {[len(g[1].t_idx) for g in groups]}", flush=True)
    else:
        ts = TransitionSet(tr, eff_map=eff_map); vs = TransitionSet(va, eff_map=eff_map) if va else None
        groups = [(wm.obj, ts, vs)]
    import os
    dev = os.environ.get("OPLAY_DEVICE", "cpu")                                           # GPU training: OPLAY_DEVICE=cuda (checkpoints stay CPU-loadable)
    if dev != "cpu":
        wm.to(dev)
        for _, ts_g, vs_g in groups:
            ts_g.to(dev)
            if vs_g is not None:
                vs_g.to(dev)
        if verbose:
            print(f"training on {dev}: {torch.cuda.get_device_name(0) if dev.startswith('cuda') else dev}", flush=True)
    if init is None:
        fit_normalizers(wm, ts, rng, groups=groups)
    opt = torch.optim.Adam(wm.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    wm.train_mode(True)
    log = []; M = wm.n_members; start_it = 0
    ck = Path(out_dir) / "train_state.json" if out_dir is not None else None
    if ck is not None and ck.exists() and (Path(out_dir) / "ensemble.pt").exists():          # resume after a timeout / interruption
        state = json.loads(ck.read_text())
        if state.get("steps") == steps and state.get("it", 0) < steps - 1:
            wm = EnsembleWorldModel.load(out_dir).to(dev); wm.train_mode(True)
            opt = torch.optim.Adam(wm.parameters(), lr=lr); sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
            opt.load_state_dict(torch.load(Path(out_dir) / "optimizer.pt", weights_only=False)) if (Path(out_dir) / "optimizer.pt").exists() else None
            for _ in range(state["it"] + 1):
                sched.step()
            start_it = state["it"] + 1; log = wm.train_log; rng = np.random.default_rng(seed + start_it)
            if verbose:
                print(f"resumed from step {start_it}", flush=True)
    def val_overall(n=256):
        vals = [rollout_errors(wm.set_object(o), v, horizons=(1, 5), n=n, rng=np.random.default_rng(1))["overall"] for o, _, v in groups if v is not None]
        vals = [v for v in vals if v]
        return {k: dict(mean=float(np.mean([v[k]["mean"] for v in vals])), median=float(np.mean([v[k]["median"] for v in vals]))) for k in vals[0]} if vals else {}
    for it in range(start_it, steps):
        obj_g, ts, vs = groups[it % len(groups)]; wm.set_object(obj_g)                  # one object per step (cycled); single group otherwise
        opt.zero_grad(); info = {}
        i = np.concatenate([ts.sample(batch, rng) for _ in range(M)])                 # independent bootstrap batch per member
        L, info = loss_one_step(wm, ts, i)
        if unroll_k > 0 and it % unroll_every == 0 and it > steps // 10:
            starts = np.concatenate([ts.sample_windows(batch // 4, unroll_k, rng) for _ in range(M)])
            Lu, _ = loss_unroll(wm, ts, starts, unroll_k)
            L = L + LAMBDA["unroll"] * Lu
        L.backward(); tot = float(L)
        torch.nn.utils.clip_grad_norm_(wm.parameters(), 5.0); opt.step(); sched.step()
        if it % log_every == 0 or it == steps - 1:
            rec = dict(it=it, loss=tot, **info, t=time.time() - t0)
            if any(v is not None for _, _, v in groups):
                rec["val"] = val_overall(); wm.set_object(obj_g)
            log.append(rec)
            if verbose:
                print(json.dumps(rec), flush=True)
        if out_dir is not None and it > 0 and it % 500 == 0:                                   # checkpoint (resume above)
            wm.train_log = log; wm.save(out_dir); torch.save(opt.state_dict(), Path(out_dir) / "optimizer.pt")
            dump_json(dict(it=it, steps=steps, seed=seed), Path(out_dir) / "train_state.json")
    wm.train_log = log
    if out_dir is not None:
        out_dir = Path(out_dir); wm.save(out_dir)
        metrics = dict(n_train_eps=len(tr), n_val_eps=len(va), n_train_transitions=int(sum(len(g[1].t_idx) for g in groups)), steps=steps, batch=batch, unroll_k=unroll_k, seed=seed,
                       datasets=[str(d) for d in dataset_dirs], extra_replay=[str(d) for d in extra_replay_dirs], wall_s=time.time() - t0, cfg=wm.cfg, n_objects=len(groups))
        if len(groups) == 1 and groups[0][2] is not None:
            vs = groups[0][2]; wm.set_object(groups[0][0])
            metrics["heldout"] = rollout_errors(wm, vs, horizons=(1, 5, 10, 15), n=512, rng=np.random.default_rng(2))
            metrics["persistence"] = persistence_errors(vs, horizons=(1, 5, 10, 15), n=512, rng=np.random.default_rng(2))
        elif len(groups) > 1:
            metrics["heldout_by_object"] = {}; ov = []
            for o, _, v in groups:
                if v is None:
                    continue
                r = rollout_errors(wm.set_object(o), v, horizons=(1, 5, 10, 15), n=256, rng=np.random.default_rng(2), by_condition=False)
                metrics["heldout_by_object"][getattr(o, "name", "object")] = dict(overall=r["overall"], persistence=persistence_errors(v, horizons=(1, 5, 10, 15), n=256, rng=np.random.default_rng(2))); ov.append(r["overall"])
            if ov:
                metrics["heldout"] = dict(overall={k: dict(mean=float(np.mean([x[k]["mean"] for x in ov])), median=float(np.mean([x[k]["median"] for x in ov]))) for k in ov[0]})
        dump_json(metrics, out_dir / "metrics.json"); dump_json(dict(it=steps - 1, steps=steps, seed=seed, finished=True), out_dir / "train_state.json")
    return wm


@torch.no_grad()
def rollout_errors(wm, ts: TransitionSet, horizons=(1, 5, 10, 15), n=512, rng=None, by_condition=True):
    """Open-loop rollout errors on REAL held-out trajectories: angular error (deg) and position error (cm) at each horizon,
    overall and stratified by effector/fixture and by the robot-contact mode at the window start."""
    rng = rng or np.random.default_rng(0)
    wm.train_mode(False)
    H = max(horizons); starts = ts.sample_windows(n, H, rng)
    if len(starts) == 0:
        return dict(overall={})
    out = dict(overall={}, by_condition={}, by_mode={}, calibration=[])
    M = wm.n_members
    errs_R = np.zeros((M, len(starts), H)); errs_p = np.zeros((M, len(starts), H))
    for mi in range(M):
        st = ts.gather_state(ts.t_idx[starts])
        for k in range(H):
            st, _, _ = wm.step(st, ts.action[ts.ix(starts + k)], mi)
            s_true = ts.gather_state(ts.t_idx[starts + k] + 1)
            errs_R[mi, :, k] = torch.rad2deg(so3.geodesic(st["cR"], s_true["cR"])).cpu().numpy()
            errs_p[mi, :, k] = 100 * (st["cp"] - s_true["cp"]).norm(dim=-1).cpu().numpy()
    eR = errs_R.mean(0); ep = errs_p.mean(0)
    dis = errs_R.std(0)
    cond = ts.cond[starts]; mode0 = ts.state["tok"][ts.ix(ts.t_idx[starts])][:, 0, 7:15].argmax(-1).cpu().numpy()
    for h in horizons:
        out["overall"][f"rot_deg_h{h}"] = dict(mean=float(eR[:, h - 1].mean()), median=float(np.median(eR[:, h - 1])))
        out["overall"][f"pos_cm_h{h}"] = dict(mean=float(ep[:, h - 1].mean()), median=float(np.median(ep[:, h - 1])))
    if by_condition:
        for c in np.unique(cond):
            m = cond == c
            out["by_condition"][c] = {f"rot_deg_h{h}": float(eR[m, h - 1].mean()) for h in horizons} | {f"pos_cm_h{h}": float(ep[m, h - 1].mean()) for h in horizons} | dict(n=int(m.sum()))
        s0 = ts.gather_state(ts.t_idx[starts])
        for mo in np.unique(mode0):
            m = mode0 == mo
            rec = {f"rot_deg_h{h}": float(eR[m, h - 1].mean()) for h in horizons} | dict(n=int(m.sum()))
            for h in horizons:
                s1 = ts.gather_state(ts.t_idx[starts[m]] + h)
                rec[f"persist_rot_deg_h{h}"] = float(torch.rad2deg(so3.geodesic(s0["cR"][m], s1["cR"])).mean())
            out["by_mode"][MODES[int(mo)]] = rec
        # calibration: predicted disagreement vs observed error at horizon 5, binned
        d5 = dis[:, min(5, H) - 1]; e5 = eR[:, min(5, H) - 1]
        qs = np.quantile(d5, [0, 0.25, 0.5, 0.75, 1.0])
        for lo, hi in zip(qs[:-1], qs[1:]):
            m = (d5 >= lo) & (d5 <= hi)
            if m.any():
                out["calibration"].append(dict(disagreement_deg=float(d5[m].mean()), error_deg=float(e5[m].mean()), n=int(m.sum())))
    out["n_windows"] = int(len(starts))
    return out


def persistence_errors(ts: TransitionSet, horizons=(1, 5, 10, 15), n=512, rng=None):
    rng = rng or np.random.default_rng(0); H = max(horizons); starts = ts.sample_windows(n, H, rng)
    if len(starts) == 0:
        return {}
    s0 = ts.gather_state(ts.t_idx[starts]); out = {}
    for h in horizons:
        s1 = ts.gather_state(ts.t_idx[starts] + h)
        out[f"rot_deg_h{h}"] = float(torch.rad2deg(so3.geodesic(s0["cR"], s1["cR"])).mean()); out[f"pos_cm_h{h}"] = float(100 * (s0["cp"] - s1["cp"]).norm(dim=-1).mean())
    return out


def quick_fit(dataset_dir, geometry, steps=300, init=None, seed=0):
    """Small refit during play (uncertainty term). Uses all episodes so far (no held-out), no checkpoint written."""
    idx = json.loads((Path(dataset_dir) / "index.json").read_text()); eff = idx["manifest"]["effector"]
    ids = None if init is not None else (list(EFFECTOR_IDS) if eff in EFFECTOR_IDS else [eff])
    return train([dataset_dir], None, steps=steps, batch=256, unroll_k=0, seed=seed, n_members=3, init=init, val_frac=0.0, verbose=False, width=128, depth=2, effector_ids=ids)
