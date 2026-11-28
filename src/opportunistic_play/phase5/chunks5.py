"""Phase 5 scalar-only chunks (PLAN_5 §4.1): the Phase 4.1 fixed-horizon chunk (chunks41: pre-contact start t0, 20 action and 20 future
tokens over 40 ticks, 4 history steps, play38 record loader, split rules) WITHOUT any geometry or identity conditioning: no point sets, no
pair-relation tokens, no feature-builder scalars, no grasp token (constant per fixed system), no asset or tool identity. What remains is
observable physical state: object twist, TCP pose and twist relative to the object, the recorded contact tokens (3 pairs x 17: active flag,
contact point and normal in the object frame, inferred mode one-hot, tangential speed, log force), the fixed step's pose relative to the
object (an observable scene quantity) and the table-edge distance, all in the interaction frame F5 of the context state: origin = object COM
at td, z up, x = horizontal direction from the object COM to the TCP at the pre-contact pose (no geometry needed). Future targets are the
chunks41 future tokens (object displacement / rotation / twist, TCP displacement / rotation, contact tokens, support-face vector, ended / lost
flags, time) so the DiT and the ensemble predict the same 81 variables per token; the first comparison scores the object pose / twist part.
Token layout: ctx5 (32) | hist x4 (68) | appr (9) | act x20 (17) | fut x20 (81).
"""
from __future__ import annotations

import numpy as np
import torch

from opportunistic_play.models import so3
from opportunistic_play.phase41 import chunks41 as C41
from opportunistic_play.phase41.chunks41 import H41, N41, N_HIST, HIST_STEP, scale_tok, FUT, ACT
from opportunistic_play.envs.robot_controller import POS_STEP, REALIZE, ROT_STEP, ROT_SIGN

DIMS5 = dict(ctx=32, hist=68, appr=9, act=17, fut=81)


def frame5(com_d, tp0):
    """F5 rotation matrices (B, 3, 3): columns = x toward the TCP (horizontal), y = z × x, z = up."""
    d = tp0 - com_d; d = torch.stack([d[:, 0], d[:, 1], torch.zeros_like(d[:, 0])], -1); n = d.norm(dim=-1, keepdim=True); x = torch.where(n > 1e-6, d / n.clamp_min(1e-6), torch.tensor([1.0, 0.0, 0.0], device=d.device).expand_as(d))
    z = torch.tensor([0.0, 0.0, 1.0], device=d.device).expand_as(x); y = torch.linalg.cross(z, x, dim=-1); return torch.stack([x, y, z], -1)


class Data5(C41.Data41):
    """Data41 with scalar-only token construction (build5). Loader, splits, labels and sampler are inherited."""

    def build5(self, spec, dev, with_future=True):
        s = self.s; e = self.e; ep = np.asarray(spec["ep"]); B = len(ep); td = np.asarray(spec["td"]); t0 = np.asarray(spec["t0"]); Hc = np.asarray(spec["Hc"])
        off = e["off"][ep]; T = e["T"][ep]; i_d = off + td; i_0 = off + t0; last = off + T - 1
        tt = lambda x: torch.as_tensor(np.asarray(x), device=dev); g = lambda k, i: s[k][torch.as_tensor(i)].to(dev)
        st, A = self.state_actions(spec, dev); tp0 = st["tp"]; com_d = st["com"]; R_d = st["cR"]; tR0 = st["tR"]
        hi = np.stack([i_d - HIST_STEP * k for k in range(1, N_HIST + 1)], 1); hok = np.stack([(td - HIST_STEP * k) >= 0 for k in range(1, N_HIST + 1)], 1); hi = np.where(hok, hi, i_d[:, None])
        hraw = dict(com=g("com", hi), cR=g("cR", hi), cv=g("cv", hi), cw=g("cw", hi), tok=g("tok", hi), ok=tt(hok.astype(np.float32)), dt=tt(np.tile(-HIST_STEP * np.arange(1, N_HIST + 1), (B, 1)).astype(np.float32)))
        out = build_tokens5(st, A, Hc, hraw, e["edge"][ep], dev); meta = out["meta"]; tau = meta["tau"]; RF = meta["RF"]; RFt = RF.transpose(1, 2)
        W = lambda v: (v[..., None, :] @ (RF if v.dim() == 2 else RF[:, None]))[..., 0, :]; inF = lambda M: (RFt @ M @ RF) if M.dim() == 3 else (RFt[:, None] @ M @ RF[:, None])
        if with_future:
            ab = t0[:, None] + tau; ended = ab >= (T - 1)[:, None]; j = np.where(ended, last[:, None], off[:, None] + ab); ta_ = tt(tau).float()
            comk = g("com", j); Rk = g("cR", j); tpk = g("tp", j); tRk = g("tR", j); lost = tt(e["lost"][ep].astype(np.float32))[:, None] * tt(ended.astype(np.float32))
            out["fut"] = torch.cat([W(comk - com_d[:, None]) / 0.1, so3.rot6d(inF(Rk @ R_d[:, None].transpose(-1, -2))), W(g("cv", j)) / 0.1, W(g("cw", j)), W(tpk - tp0[:, None]) / 0.1, so3.rot6d(inF(tRk @ tR0[:, None].transpose(-1, -2))),
                                    scale_tok(g("tok", j)).reshape(B, N41, 51), -Rk[..., 2, :], 2 * tt(ended.astype(np.float32))[..., None] - 1, 2 * lost[..., None] - 1, (ta_ / 40.0)[..., None]], -1)
            H = int(Hc.max()); lab, tr, _ = self.tick_labels(spec, H=H); k1 = np.clip(tau - 2, 0, H - 1); k2 = np.clip(tau - 1, 0, H - 1); bi = np.arange(B)[:, None]
            out["mode"] = torch.cat([lab[bi, k1], lab[bi, k2]], -1).to(dev); out["trans"] = (tr[bi, k1] | tr[bi, k2]).to(dev); out["ended_tok"] = tt(ended)
        else:
            out["fut"] = None; out["mode"] = None; out["trans"] = None
        meta.update(ep=ep, td=td, t0=t0, oid=e["oid"][ep], split=e["split"][ep], face=e["face"][ep], fam=e["fam"][ep], grp=e["grp"][ep], lost=e["lost"][ep], ctx=e["ctx"][ep], scene=e["scene"][ep], traj=e["traj"][ep], src=e["src"][ep], theta=e["theta"][ep])
        return out


def build_tokens5(st, A, Hc, hraw, edge, dev):
    """Scalar tokens from the context state (object at td, TCP at the pre-contact pose t0), the tick actions and the raw history. No geometry."""
    B = st["com"].shape[0]; Hc = np.asarray(Hc); tt = lambda x: torch.as_tensor(np.asarray(x), device=dev); com_d = st["com"]; R_d = st["cR"]; tp0 = st["tp"]; tR0 = st["tR"]; fx = st["fix"]
    with torch.no_grad():
        RF = frame5(com_d, tp0); RFt = RF.transpose(1, 2); W = lambda v: (v[..., None, :] @ (RF if v.dim() == 2 else RF[:, None]))[..., 0, :]; inF = lambda M: (RFt @ M @ RF) if M.dim() == 3 else (RFt[:, None] @ M @ RF[:, None])
        edge = np.asarray(edge, float); has = ~np.isnan(edge); n_e = W(tt(np.tile(np.array([0, -1.0, 0], np.float32), (B, 1)))); dist = (com_d[:, 1] - tt(np.where(has, edge, 0.0).astype(np.float32))) / 0.1; hv = tt(has.astype(np.float32))
        yawF = torch.atan2(RF[:, 1, 0], RF[:, 0, 0]); yb = fx[:, 0, 7] - yawF
        fixt = torch.cat([2 * fx[:, 0, :1] - 1, W(fx[:, 0, 1:4] - com_d) / 0.1 * fx[:, 0, :1], fx[:, 0, 4:7] / 0.1, torch.stack([torch.cos(yb), torch.sin(yb)], -1) * fx[:, 0, :1]], -1)                 # 9: present, centre (F), half extents, yaw
        ctx = torch.cat([W(st["cv"]) / 0.1, W(st["cw"]), so3.rot6d(RFt @ R_d), W(tp0 - com_d) / 0.1, (com_d[:, 2:3] / 0.1), fixt, hv[:, None], n_e[:, :2] * hv[:, None], (dist * hv).clamp(-3, 3)[:, None], tt(Hc / 40.0)[:, None].float()], -1)    # 6 + 6 + 3 + 1 + 9 + 1 + 2 + 1 + 1 = 30
        ctx = torch.cat([ctx, torch.zeros(B, DIMS5["ctx"] - ctx.shape[1], device=dev)], -1)
        hist = torch.zeros(B, N_HIST, DIMS5["hist"], device=dev); hok = torch.zeros(B, N_HIST, device=dev)
        if hraw is not None:
            okt = hraw["ok"].float(); hok = okt
            h = torch.cat([W(hraw["com"] - com_d[:, None]) / 0.1, so3.rot6d(inF(hraw["cR"] @ R_d[:, None].transpose(-1, -2))), W(hraw["cv"]) / 0.1, W(hraw["cw"]), scale_tok(hraw["tok"]).reshape(B, N_HIST, 51), (2 * okt - 1)[..., None], (hraw["dt"] / 40.0)[..., None]], -1)
            hist = h * okt[..., None]
        appr = torch.cat([W(tp0 - com_d) / 0.1, so3.rot6d(RFt @ tR0)], -1)
        Hmax = A.shape[1]; tau = np.ceil(np.arange(1, N41 + 1)[None, :] * Hc[:, None] / N41).astype(int); tau = np.minimum(tau, Hmax)
        p = tp0.clone(); Rr = tR0.clone(); P_n = torch.zeros(B, Hmax + 1, 3, device=dev); R_n = torch.zeros(B, Hmax + 1, 3, 3, device=dev); P_n[:, 0] = p; R_n[:, 0] = Rr
        for h in range(Hmax):
            a = A[:, h]; p = p + a[:, :3].clamp(-1, 1) * (POS_STEP * REALIZE); Rr = so3.exp(a[:, 3:6].clamp(-1, 1) * (ROT_STEP * ROT_SIGN * REALIZE)) @ Rr; P_n[:, h + 1] = p; R_n[:, h + 1] = Rr
        bi = torch.arange(B, device=dev)[:, None]; ta_ = tt(tau); csum = torch.cat([torch.zeros(B, 1, 7, device=dev), A.cumsum(1)], 1); prev = torch.cat([torch.zeros(B, 1, dtype=torch.long, device=dev), ta_[:, :-1]], 1)
        a_mean = (csum[bi, ta_] - csum[bi, prev]) / (ta_ - prev).clamp_min(1)[..., None].float()
        act = torch.cat([W(P_n[bi, ta_] - tp0[:, None]) / 0.1, so3.rot6d(inF(R_n[bi, ta_] @ tR0[:, None].transpose(-1, -2))), a_mean, (ta_ / 40.0)[..., None].float()], -1)
    meta = dict(RF=RF, com_d=com_d, R_d=R_d, tp0=tp0, tR0=tR0, tau=tau, Hc=Hc, n_anch=N41)
    return dict(ctx=ctx, hist=hist, hist_ok=hok, appr=appr, act=act, meta=meta)


def decode_future(fut, meta):
    return C41.decode_future(fut, meta)
