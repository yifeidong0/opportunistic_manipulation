"""Phase 4.1 inference: a Phase 4.1 DiT variant behind the frozen local-planner interface (phase312/ditwm312.DiTWM: `rollout_core(st, core[K, H, 7],
tp0, tR0)` consumed by MPC36 inside the anchor's hybrid loop; per-tick `observe(m)` keeps the contact history). Differences: tokens of chunks41
(fixed 40-tick window, 20 action / 20 future tokens, optional local patch tokens) and dit41.predict with predicted-mode conditioning. A
candidate horizon H < 40 is padded with zero actions (the object settles, as in training); H > 40 holds the tick-40 state (documented)."""
from __future__ import annotations

import time

import numpy as np
import torch

from opportunistic_play.models import so3
from opportunistic_play.phase312 import chunks312 as C312
from opportunistic_play.phase312.ditwm312 import DiTWM, interp_tracks
from opportunistic_play.phase41 import chunks41 as C, dit41 as M


class DiTWM41(DiTWM):
    def __init__(self, path, dev="cpu", n_samples=8, steps=10, seed=0, edge_y=None, use_hist=True, use_ema=True, cond="pred"):
        from collections import deque
        self.dit = M.load(path, dev, use_ema=use_ema); self.net = self.dit; self.F = C312.feature_builder(); self.F.to(dev); self.dev = dev; self.n_members = int(n_samples); self.steps = int(steps); self.cond = cond
        self.freeze_rel = True; self.gen = torch.Generator(device=dev); self.gen.manual_seed(seed); self.edge_y = edge_y; self.use_hist = use_hist; self.path = str(path)
        self.buf = deque(maxlen=64); self.prev_agg = None; self.n_tick = 0; self.lat = []; self.last = None; self.cfg = self.dit.cfg

    @torch.no_grad()
    def rollout_core(self, st0, core, tp0, tR0):
        t_ = time.time(); K, H, _ = core.shape; dev = self.dev; N = self.n_members; self.net.eval(); v = self.cfg; na = v["n_anch"]
        st = self._expand(st0, K); st["tp"] = torch.as_tensor(np.asarray(tp0, np.float32), device=dev); st["tR"] = torch.as_tensor(np.asarray(tR0, np.float32), device=dev); st["tv"] = torch.zeros_like(st["tp"]); st["tw"] = torch.zeros_like(st["tp"])
        A = torch.as_tensor(np.asarray(core, np.float32), device=dev)
        if na == 8:
            Hc = np.full(K, H)
        else:
            Hc = np.full(K, C.H41); A = torch.cat([A[:, :C.H41], torch.zeros(K, max(0, C.H41 - H), 7, device=dev)], 1)
        tok = C.build_tokens41(self.F, st, A, Hc, self._hist(K), np.full(K, self.edge_y if self.edge_y is not None else np.nan, float), dev, n_anch=na, local=v["local"]); tok = M.prepare41(tok, self.dit, dev)
        flags = M.make_flags41(self.dit, K, tok["hist_ok"], dev); fq = M.make_flags41(self.dit, K, tok["hist_ok"], dev, query=True)
        P = M.predict(self.dit, tok, flags, fq, n=N, steps=self.steps, gen=self.gen, cond=self.cond); S = P["fut"]; meta = tok["meta"]; comA = []; RA = []; tpA = []
        for i in range(N):
            c_, R_ = C.decode_future(S[i], meta); p_, _ = C.decode_tcp(S[i], meta); comA.append(c_); RA.append(R_); tpA.append(p_)
        comA = torch.stack(comA); RA = torch.stack(RA); tpA = torch.stack(tpA); tau = meta["tau"][0]; Hp = int(tau[-1])
        cp, cR = interp_tracks(st["com"], st["cR"], comA, RA, tau, Hp); tpk, _ = interp_tracks(st["tp"], st["tR"], tpA, RA, tau, Hp)
        if H > Hp:                                                                                         # hold the last predicted state beyond the window
            cp = torch.cat([cp, cp[:, :, -1:].expand(N, K, H - Hp, 3)], 2); cR = torch.cat([cR, cR[:, :, -1:].expand(N, K, H - Hp, 3, 3)], 2); tpk = torch.cat([tpk, tpk[:, :, -1:].expand(N, K, H - Hp, 3)], 2)
        elif H < Hp:
            cp = cp[:, :, :H]; cR = cR[:, :, :H]; tpk = tpk[:, :, :H]
        Rm = so3.mean_rotation(cR, 0); dis = so3.geodesic(cR, Rm[None].expand_as(cR)).mean(0)
        k_near = np.clip(np.searchsorted(np.concatenate([[0], tau]), np.arange(1, H + 1), side="left"), 1, len(tau)) - 1
        pc = ((S[..., C.FUT["tok"][0]] + 1) / 2).clamp(0, 1)[:, :, k_near].mean(0); pf = S[..., C.FUT["tok"][0] + 16][:, :, k_near].mean(0); lost = ((S[..., C.FUT["lost"][0]] > 0).float().mean(0)).max(-1).values
        out = dict(cube_R=Rm.cpu().numpy(), cube_p=cp.mean(0).cpu().numpy(), tcp_p=tpk.mean(0).cpu().numpy(), disagreement=dis.cpu().numpy(), contact_prob=pc.cpu().numpy(), force_proxy=pf.cpu().numpy(),
                   cube_R_members=cR.cpu().numpy(), cube_p_members=cp.cpu().numpy(), p_lost=lost.cpu().numpy(), tool_gt=np.tile(st0["gt"].cpu().numpy(), (K, H, 1)), tool_slip=np.zeros((K, H), np.float32))
        self.lat.append(time.time() - t_); self.last = out; return out
