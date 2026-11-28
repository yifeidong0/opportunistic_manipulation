"""Phase 4.1 offline metrics (PLAN_41 §7.2-7.3) on fixed-horizon chunks: physical prediction at ticks 10 / 20 / 40 (window end), support-change
split, landing face, calibration, factorized-mode F1 / transition timing, and same-start ranking. Pure functions over tensors / numpy."""
from __future__ import annotations

import numpy as np
import torch
from collections import defaultdict

from opportunistic_play.models import so3
from opportunistic_play.phase41.chunks41 import N_LAB, REL, KIN, EVT, decode_future


def tick_index(tau, ticks=(10, 20, 40)):
    """Token index (per chunk) whose tick is the last <= the requested tick (B, len(ticks))."""
    tau = np.asarray(tau); out = np.zeros((tau.shape[0], len(ticks)), int)
    for j, t in enumerate(ticks):
        out[:, j] = np.clip((tau <= t).sum(1) - 1, 0, tau.shape[1] - 1)
    return out


def truth(D, spec, ticks=(10, 20, 40)):
    """Recorded object COM / rotation at the window ticks (held at the record end) and at the window end; (B, 3, 3) / (B, 3, 3, 3); plus the end tick."""
    e = D.e; ep = np.asarray(spec["ep"]); t0 = np.asarray(spec["t0"]); Hc = np.asarray(spec["Hc"]); off = e["off"][ep]; T = e["T"][ep]
    tk = np.stack([np.minimum(t0 + t, T - 1) for t in ticks], 1); tk = np.minimum(tk, (t0 + Hc)[:, None]); j = off[:, None] + tk
    return D.s["com"][torch.as_tensor(j)], D.s["cR"][torch.as_tensor(j)], tk


def physical(comS, RS, D, spec, tau, st, lost_p=None, ticks=(10, 20, 40)):
    """comS (N, B, n, 3), RS (N, B, n, 3, 3) sample predictions -> per-chunk rows (numpy) incl. no-motion baselines."""
    ct, Rt, _ = truth(D, spec, ticks); ti = tick_index(tau, ticks); B = comS.shape[1]; bi = torch.arange(B)[:, None]; N = comS.shape[0]
    cs = comS[:, bi, torch.as_tensor(ti)]; Rs = RS[:, bi, torch.as_tensor(ti)]                                                             # (N, B, 3, ...)
    Rm = torch.stack([so3.mean_rotation(Rs[:, :, j], 0) for j in range(len(ticks))], 1); cm = cs.mean(0); R0 = st["cR"]; c0 = st["com"]
    rows = {}
    for j, t in enumerate(ticks):
        rows[f"rot{t}"] = torch.rad2deg(so3.geodesic(Rm[:, j], Rt[:, j])).numpy(); rows[f"pos{t}"] = (100 * (cm[:, j] - ct[:, j]).norm(dim=-1)).numpy()
        rows[f"nm_rot{t}"] = torch.rad2deg(so3.geodesic(R0, Rt[:, j])).numpy(); rows[f"nm_pos{t}"] = (100 * (c0 - ct[:, j]).norm(dim=-1)).numpy()
    RE = Rs[:, :, -1]; RtE = Rt[:, -1]; RmE = Rm[:, -1]
    e_all = torch.rad2deg(so3.geodesic(RE, RtE[None])); rows["best"] = e_all.min(0).values.numpy(); rows["spread"] = torch.rad2deg(so3.geodesic(RE, RmE[None].expand_as(RE))).mean(0).numpy()
    d0 = -R0[:, 2, :]; dt_ = -RtE[:, 2, :]; dk = -RE[..., 2, :]; face_true = (d0 * dt_).sum(-1) < np.cos(np.radians(30)); face_pred = ((d0[None] * dk).sum(-1) < np.cos(np.radians(30))).float().mean(0)
    land_hit = (dk * dt_[None]).sum(-1) > np.cos(np.radians(30)); rows["face_true"] = face_true.float().numpy(); rows["face_pred"] = face_pred.numpy(); rows["land1"] = land_hit.float().mean(0).numpy(); rows["landN"] = land_hit.any(0).float().numpy()
    mag_p = torch.rad2deg(so3.geodesic(RE, R0[None].expand_as(RE))); mu = mag_p.mean(0); sd = mag_p.std(0, unbiased=False).clamp_min(5.0) if N > 1 else torch.full_like(mu, 15.0); mag_t = torch.rad2deg(so3.geodesic(R0, RtE))
    # mag_p: magnitude of the sample-MEAN rotation (chordal mean, shrinks for diffuse sets); mag_p_exp: expected per-sample magnitude (per-sample cost aggregation, PLAN_5 §4.4)
    rows["mag_p"] = torch.rad2deg(so3.geodesic(RmE, R0)).numpy(); rows["mag_p_exp"] = mu.numpy(); rows["mag_t"] = mag_t.numpy(); rows["nll"] = (0.5 * ((mag_t - mu) / sd) ** 2 + torch.log(sd) + 0.5 * np.log(2 * np.pi)).numpy()
    rows["lost_p"] = lost_p.numpy() if lost_p is not None else np.zeros(B); rows["lost_true"] = D.e["lost"][np.asarray(spec["ep"])].astype(float)
    # invalid samples: non-finite or object centre more than 1 m away
    rows["invalid"] = ((~torch.isfinite(cs).all(-1).all(-1)) | ((cs - c0[None, :, None]).norm(dim=-1) > 1.0).any(-1)).float().mean(0).numpy()
    return rows


def mode_rows(logits, target, trans, ended):
    """Factorized-mode quality from logits (B, n, 22) vs labels: per-chunk per-factor accuracy; macro-F1 and transition timing are computed in `mode_summary`."""
    lg = logits.float().reshape(*logits.shape[:-1], 2, N_LAB); tg = target.reshape(*target.shape[:-1], 2, N_LAB); valid = (~ended)[..., None].expand(-1, -1, 2)
    rel_p = (lg[..., :4] > 0).float(); kin_p = lg[..., 4:8].argmax(-1); evt_p = lg[..., 8:11].argmax(-1); kin_t = tg[..., 4:8].argmax(-1); evt_t = tg[..., 8:11].argmax(-1)
    return dict(rel_p=rel_p.cpu().numpy(), rel_t=tg[..., :4].cpu().numpy(), kin_p=kin_p.cpu().numpy(), kin_t=kin_t.cpu().numpy(), evt_p=evt_p.cpu().numpy(), evt_t=evt_t.cpu().numpy(), valid=valid.cpu().numpy())


def macro_f1(p, t, n_cls):
    f = []
    for c in range(n_cls):
        tp = ((p == c) & (t == c)).sum(); fp = ((p == c) & (t != c)).sum(); fn = ((p != c) & (t == c)).sum()
        if tp + fp + fn > 0:
            f.append(2 * tp / max(1, 2 * tp + fp + fn))
    return float(np.mean(f)) if f else None


def mode_summary(M):
    """Concatenated mode rows (lists per batch) -> macro-F1 per factor, transition timing errors (first tool contact, first release, first pivot)."""
    cat = lambda k: np.concatenate(M[k], 0); v = cat("valid"); rel_p = cat("rel_p"); rel_t = cat("rel_t"); kin_p = cat("kin_p"); kin_t = cat("kin_t"); evt_p = cat("evt_p"); evt_t = cat("evt_t")
    out = dict(rel_f1={n: macro_f1(rel_p[..., i][v], rel_t[..., i][v], 2) for i, n in enumerate(REL)}, kin_f1=macro_f1(kin_p[v], kin_t[v], 4), evt_f1=macro_f1(evt_p[v], evt_t[v], 3), kin_f1_per={n: macro_f1((kin_p[v] == i).astype(int), (kin_t[v] == i).astype(int), 2) for i, n in enumerate(KIN)}, evt_f1_per={n: macro_f1((evt_p[v] == i).astype(int), (evt_t[v] == i).astype(int), 2) for i, n in enumerate(EVT)})
    out["rel_macro_f1"] = float(np.mean([x for x in out["rel_f1"].values() if x is not None])); out["mode_f1"] = float(np.mean([out["rel_macro_f1"], out["kin_f1"], out["evt_f1"]]))
    # transition timing: first tick (within the window) where a flag / class first appears, predicted vs true, over chunks where the truth has the event
    B, n, two = kin_p.shape; seq = lambda x: x.reshape(B, n * two)
    def first(x, cond):
        s = cond(seq(x)); has = s.any(1); idx = np.where(has, s.argmax(1), -1); return idx, has
    tim = {}
    for name, (xp, xt, cond) in dict(tool_contact=(rel_p[..., 1], rel_t[..., 1], lambda s: s > 0.5), release=(evt_p, evt_t, lambda s: s == 1), pivot=(kin_p, kin_t, lambda s: s == 3), loss=(evt_p, evt_t, lambda s: s == 2)).items():
        ip, hp = first(xp, cond); it, ht = first(xt, cond); both = hp & ht
        tim[name] = dict(n_true=int(ht.sum()), n_pred=int(hp.sum()), recall=float((hp[ht]).mean()) if ht.any() else None, precision=float((ht[hp]).mean()) if hp.any() else None, timing_mae_ticks=float(np.abs(ip[both] - it[both]).mean()) if both.any() else None, n_both=int(both.sum()))
    out["timing"] = tim; out["edit_distance"] = float(np.mean([(kin_p[b][v[b]] != kin_t[b][v[b]]).mean() for b in range(B) if v[b].any()])) if B else None
    return out


def ranking(rows, grp, src, min_size=3, key="mag_p"):
    """Same-start sibling groups: Spearman rho, top-1 regret (deg of realised rotation magnitude), top-1 / top-3 recall of the measured-best branch.
    key: mag_p (magnitude of the sample-mean rotation) or mag_p_exp (expected per-sample magnitude)."""
    from scipy.stats import spearmanr
    by = defaultdict(list)
    for i, g in enumerate(grp):
        by[g].append(i)
    rk = defaultdict(list)
    for g, idx in by.items():
        if len(idx) < min_size:
            continue
        mt = rows["mag_t"][idx]; mp = rows[key][idx]
        if np.ptp(mt) < 1e-3:
            continue
        rho = spearmanr(mp, mt).correlation; ib = int(np.argmax(mt)); ip = int(np.argmax(mp)); regret = float(mt[ib] - mt[ip]); top3 = ib in set(np.argsort(-mp)[:3].tolist())
        rk[int(src[idx[0]])].append((0.0 if np.isnan(rho) else float(rho), regret, float(ip == ib), float(top3), len(idx))); rk["all"].append(rk[int(src[idx[0]])][-1])
    out = {}
    for k, v in rk.items():
        a = np.array(v); out[str(k)] = dict(groups=len(v), rho=float(a[:, 0].mean()), regret=float(a[:, 1].mean()), top1=float(a[:, 2].mean()), top3=float(a[:, 3].mean()), mean_size=float(a[:, 4].mean()))
    return out


def summarize(rows, src, face, ticks=(10, 20, 40)):
    out = {}; src = np.asarray(src); face = np.asarray(face) > 0.5
    for name, sel in (("all", np.ones(len(src), bool)), ("face", face), ("noface", ~face), ("s38", src == 0), ("s311", src == 1), ("sM", src == 2), ("s311_face", (src == 1) & face), ("sM_face", (src == 2) & face), ("s38_face", (src == 0) & face), ("s311_noface", (src == 1) & ~face), ("sM_noface", (src == 2) & ~face), ("s38_noface", (src == 0) & ~face)):
        if sel.sum() == 0:
            continue
        r = {k: v[sel] for k, v in rows.items()}; d = dict(n=int(sel.sum()))
        for t in ticks:
            d[f"rot{t}"] = float(r[f"rot{t}"].mean()); d[f"rot{t}_med"] = float(np.median(r[f"rot{t}"])); d[f"pos{t}"] = float(r[f"pos{t}"].mean()); d[f"nm_rot{t}"] = float(r[f"nm_rot{t}"].mean()); d[f"nm_pos{t}"] = float(r[f"nm_pos{t}"].mean())
        d.update(best=float(r["best"].mean()), spread=float(r["spread"].mean()), nll=float(r["nll"].mean()), invalid=float(r["invalid"].mean()), face_brier=float(((r["face_pred"] - r["face_true"]) ** 2).mean()),
                 face_recall=float((r["face_pred"][r["face_true"] > 0.5] > 0.5).mean()) if (r["face_true"] > 0.5).any() else None, face_fpr=float((r["face_pred"][r["face_true"] < 0.5] > 0.5).mean()) if (r["face_true"] < 0.5).any() else None,
                 land1=float(r["land1"].mean()), landN=float(r["landN"].mean()), lost_brier=float(((r["lost_p"] - r["lost_true"]) ** 2).mean()))
        out[name] = d
    return out
