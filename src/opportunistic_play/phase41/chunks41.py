"""Phase 4.1 dense contact chunks (PLAN_41 §3): the Phase 3.12 chunk machinery (chunks312: context state, 4-step history, approach, action
anchors, future anchors, grasp, fixture, all in the interaction frame F of the context state; geometry through the frozen L1 feature builder)
with
  * a FIXED horizon of H41 = 40 ticks from the pre-contact tick t0 (phase ACQ: the TCP at the primitive's pre-contact pose), represented by
    N41 = 20 action and 20 future tokens at ticks 2, 4, ..., 40 (pre-registered stride-2 representation; records shorter than 40 ticks hold
    their last state with the `ended` flag, as in 3.12). n_anch = 8 with the natural horizon reproduces the 3.12 chunk (variant A0);
  * factorized per-tick contact-mode labels z_t = (r_t, k_t, e_t) for every one of the 40 ticks, derived from the recorded contact tokens
    (per-pair active flags), the object twist and the record endpoint (PLAN_41 §3.1):
      r_t  multi-label: free (no active pair), tool contact (robot pair), table support (table pair), fixture support (step pair);
      k_t  none (no contact) | stick | slide (COM speed > 3 cm/s or recorded tangential relative speed at an active contact > 3 cm/s) | pivot
           (angular speed > 0.5 rad/s), thresholds = contacts.extract.MODE_THRESH;
      e_t  ongoing | released (after the last tool-contact tick of a record that had tool contact) | lost (at and after the end of a lost record).
    Token k carries the labels of ticks 2k-1 and 2k (2 x 11 = 22 targets) so transition timing stays at 1-tick resolution;
  * optional local contact-patch tokens computed ONLY from the context state and the supplied action (PLAN_41 §3.3): the nominal TCP path of
    the action is swept, the tick / tool point / object point of the anticipated first contact is the closest approach (first tick under 1.5 cm,
    else the global minimum); tokens = 8 tool-patch points, 8 object-patch points, 4 support-patch points (lowest object points) as point
    sets in F, plus one scalar token (anticipated tick, distance, approach velocity, normal alignment, tangential speed);
  * a scene-level TEST split (sha256('test41|ctx|scene') % 8 == 0 over the training AND validation lineages of a scene): never sampled for
    training or validation; Gate C only;
  * data admission by SMOKE41 tool / target categories through symlinked root directories (scripts/v41/data41.py) and the Phase 4.1
    matched-sibling play (results/phase_4_1/play/M, source id 2).
"""
from __future__ import annotations

import numpy as np
import torch

from opportunistic_play.models import so3
from opportunistic_play.phase312 import chunks312 as C
from opportunistic_play.phase312.chunks312 import DIMS, SETS, SET_N, FUT, ACT, h16, scale_tok, rot6d_to_R, decode_future, decode_tcp, decode_action
from opportunistic_play.envs.robot_controller import POS_STEP, REALIZE, ROT_STEP, ROT_SIGN

H41 = 40; N41 = 20; N_HIST = C.N_HIST; HIST_STEP = C.HIST_STEP
REL = ("free", "tool", "table", "fixture"); KIN = ("none", "stick", "slide", "pivot"); EVT = ("ongoing", "released", "lost"); N_LAB = 11; N_MODE = 2 * N_LAB
FLAT9 = ("free", "tool", "table", "fixture", "stick", "slide", "pivot", "release", "loss")
SLIDE_V = 0.03; PIVOT_W = 0.5
LOCAL_SETS = dict(tpatch=8, opatch=8, spatch=8); LOCAL_SET_N = dict(tpatch=8, opatch=8, spatch=4); DIM_PSCAL = 12
SPLITS41 = ("train", "val", "ctx_holdout", "test")


class Data41(C.Data312):
    """Data312 plus: source id 2 for Phase 4.1 matched-sibling play (context names ending in _s<seed>), the scene-level test split, per-tick
    mode labels, the transition-cell sampler and fixed-horizon chunk specs."""

    def __init__(self, roots, feat=None, frac=1.0, seed=0, verbose=True, max_ctx=None, cell_balance=False):
        super().__init__(roots, feat=feat, frac=frac, seed=seed, verbose=verbose, max_ctx=max_ctx)
        ctx = self.e["ctx"]; isM = np.array([bool(len(c) > 3 and c[-3:-1] == "_s" and c[-1].isdigit()) for c in ctx]); self.e["src"] = np.where(isM, 2, self.e["src"])
        base = np.array([c.split("__", 1)[1] if "__" in c else c for c in ctx]); hold = (self.e["src"] == 0) & np.isin(base, C.HOLD38); self.e["split"] = np.where(hold, 2, self.e["split"])   # seg38 held-out contexts behind the data41 root prefix
        sp = self.e["split"]; test = (sp <= 1) & np.array([h16(f"test41|{c}|{s}") % 8 == 0 for c, s in zip(ctx, self.e["scene"])]); self.e["split"] = np.where(test, 3, sp)       # whole scenes (train and val lineages) go to test
        self.cell_balance = cell_balance; self.weights = self._weights(); self.labels = self._labels()
        if verbose:
            e = self.e; print(f"data41: splits {dict(zip(SPLITS41, np.bincount(self.e['split'], minlength=4).tolist()))} sources {np.bincount(self.e['src'], minlength=3).tolist()} cell_balance={cell_balance}", flush=True)

    # ---------------------------------------------------------------- sampler weights
    def cells(self):
        c = self.classes(); e = self.e; fx = (e["fix"][:, 0].numpy() > 0).astype(int); fam = np.clip(e["fam"], 0, None)
        return c * 100 + fam * 2 + fx                                                                  # class x family x fixture presence

    def _weights(self):
        if not getattr(self, "cell_balance", False):
            return super()._weights()
        tr = self.e["split"] == 0; w = np.zeros(self.n_ep)
        if tr.sum() == 0:
            return w
        cell = self.cells(); u, inv, cnt = np.unique(cell[tr], return_inverse=True, return_counts=True); w[tr] = 1.0 / np.sqrt(cnt[inv]); return w / w.sum()

    def coverage(self):
        out = {}; e = self.e; c = self.classes()
        for s, name in enumerate(SPLITS41):
            m = e["split"] == s; out[name] = dict(episodes=int(m.sum()), ticks=int(e["T"][m].sum()), by_src={"3.8": int((m & (e["src"] == 0)).sum()), "3.11": int((m & (e["src"] == 1)).sum()), "4.1M": int((m & (e["src"] == 2)).sum())},
                                                  classes={self.CLASS_NAMES[k]: int((m & (c == k)).sum()) for k in range(7)}, families={f: int((m & (e["fam"] == i)).sum()) for i, f in enumerate(C.FAMILIES)},
                                                  endpoints={f: int((m & (e["ep"] == i)).sum()) for i, f in enumerate(C.ENDPOINTS)}, objects=len(set(e["oid"][m].tolist())), tools=len(set(e["tid"][m].tolist())), contexts=len(set(e["ctx"][m].tolist())),
                                                  with_fixture=int((m & (self.e["fix"][:, 0].numpy() > 0)).sum()), with_edge=int((m & ~np.isnan(e["edge"])).sum()), groups=len(set(e["grp"][m].tolist())),
                                                  sibling_groups_ge3=int(sum(1 for g, n in zip(*np.unique(e["grp"][m], return_counts=True)) if n >= 3)), core_ticks_pct=[float(x) for x in np.percentile(e["n_core"][m], [10, 50, 90])] if m.any() else None,
                                                  cells=int(len(np.unique(self.cells()[m]))) if m.any() else 0)
        L = self.labels; tr = e["split"] == 0
        out["mode_labels"] = dict(rel={n: int(L["rel"][:, i].sum()) for i, n in enumerate(REL)}, kin={n: int((L["kin"] == i).sum()) for i, n in enumerate(KIN)}, evt={n: int((L["evt"] == i).sum()) for i, n in enumerate(EVT)}, ticks=int(L["rel"].shape[0]),
                                  transitions=int(L["trans"].sum()), transitions_per_episode=float(L["trans"].sum() / max(1, self.n_ep)))
        out["skipped"] = self.skipped; out["frac"] = self.frac; out["contexts"] = self.n_ctx; return out

    # ---------------------------------------------------------------- per-tick mode labels for every stored tick
    def _labels(self):
        s = self.s; e = self.e; T = int(s["com"].shape[0]); tok = s["tok"]; act = (tok[:, :, 0] > 0.5)                                       # (T, 3) robot / table / step active
        rel = torch.zeros(T, 4, dtype=torch.bool); rel[:, 1:] = act; rel[:, 0] = ~act.any(1)
        v = s["cv"].norm(dim=-1); w = s["cw"].norm(dim=-1); contact = act.any(1); kin = torch.zeros(T, dtype=torch.long)
        vt = (tok[:, :, 15].abs() * act.float()).amax(1)                                                                                      # recorded tangential relative speed at the active contacts (tool, table, fixture)
        slide = (v > SLIDE_V) | (vt > SLIDE_V)
        kin[contact & (w > PIVOT_W)] = 3; kin[contact & (w <= PIVOT_W) & slide] = 2; kin[contact & (w <= PIVOT_W) & ~slide] = 1
        evt = torch.zeros(T, dtype=torch.long); off = e["off"]; Tn = e["T"]; rob = act[:, 0].numpy()
        for i in range(self.n_ep):
            a, b = int(off[i]), int(off[i] + Tn[i]); r = rob[a:b]
            if r.any():
                last = a + int(np.flatnonzero(r)[-1]); evt[last + 1:b] = 1
            if e["lost"][i]:
                evt[b - 1] = 2
        lab = torch.cat([rel.float(), torch.nn.functional.one_hot(kin, 4).float(), torch.nn.functional.one_hot(evt, 3).float()], -1)             # (T, 11)
        prev = torch.cat([lab[:1], lab[:-1]], 0); trans = (lab != prev).any(-1); first = torch.zeros(T, dtype=torch.bool); first[torch.as_tensor(off)] = True; trans[first] = False
        return dict(rel=rel, kin=kin, evt=evt, lab=lab, trans=trans)

    def tick_labels(self, spec, H=H41):
        """(B, H, 11) labels and (B, H) transition flags of ticks t0+1 .. t0+H (held beyond the record end: lost records stay `lost`, others keep their last label)."""
        e = self.e; ep = np.asarray(spec["ep"]); t0 = np.asarray(spec["t0"]); off = e["off"][ep]; T = e["T"][ep]; B = len(ep)
        steps = np.arange(1, H + 1)[None, :] + t0[:, None]; ended = steps >= (T - 1)[:, None]; j = np.where(ended, (off + T - 1)[:, None], off[:, None] + steps)
        lab = self.labels["lab"][torch.as_tensor(j)].clone(); tr = self.labels["trans"][torch.as_tensor(j)].clone(); tr[torch.as_tensor(ended)] = False
        return lab, tr, torch.as_tensor(ended)

    # ---------------------------------------------------------------- fixed-horizon chunk specs
    def sample41(self, n, rng, split=0, mid_frac=0.2):
        """n chunk specs with the fixed 40-tick horizon from the pre-contact tick (mid_frac of them start mid-interaction with the context = start)."""
        if split == 0:
            ep = rng.choice(self.n_ep, n, p=self.weights)
        else:
            pool = np.where((self.e["split"] == split) if split is not None else (self.e["split"] > 0))[0]; ep = rng.choice(pool, n, replace=len(pool) < n)
        T = self.e["T"][ep]; ta = self.e["t_acq"][ep]; mid = rng.random(n) < mid_frac
        t0 = np.where(mid, ta + (rng.random(n) * np.clip(T - 5 - ta, 0, None)).astype(int), ta); td = np.where(mid, t0, 0)
        return dict(ep=ep, td=td, t0=t0, Hc=np.full(n, H41, dtype=int))

    def fixed41(self, ep):
        ep = np.asarray(ep); return dict(ep=ep, td=np.zeros_like(ep), t0=self.e["t_acq"][ep], Hc=np.full(len(ep), H41, dtype=int))

    def fixed_nat(self, ep, cap=H41):
        """The 3.12 natural chunk (horizon = record end) capped at `cap` ticks: the A0 reference evaluated on the same window."""
        ep = np.asarray(ep); T = self.e["T"][ep]; ta = self.e["t_acq"][ep]; return dict(ep=ep, td=np.zeros_like(ep), t0=ta, Hc=np.clip(T - 1 - ta, 1, cap).astype(int))

    # ---------------------------------------------------------------- tokens
    def build41(self, spec, dev, n_anch=N41, local=False, with_future=True):
        """As Data312.build with n_anch anchors (tau_k = ceil(k Hc / n_anch)); adds `mode` (B, n_anch, 22) label targets of ticks tau_k - 1 and
        tau_k (n_anch = 20, Hc = 40: ticks 2k-1, 2k), `trans` (B, n_anch) and, with local=True, the local patch tokens."""
        F = self.feat; s = self.s; e = self.e; ep = np.asarray(spec["ep"]); B = len(ep); td = np.asarray(spec["td"]); t0 = np.asarray(spec["t0"]); Hc = np.asarray(spec["Hc"])
        off = e["off"][ep]; T = e["T"][ep]; i_d = off + td; i_0 = off + t0; last = off + T - 1
        tt = lambda x: torch.as_tensor(np.asarray(x), device=dev); g = lambda k, i: s[k][torch.as_tensor(i)].to(dev)
        st, A = self.state_actions(spec, dev); tp0 = st["tp"]
        hi = np.stack([i_d - HIST_STEP * k for k in range(1, N_HIST + 1)], 1); hok = np.stack([(td - HIST_STEP * k) >= 0 for k in range(1, N_HIST + 1)], 1); hi = np.where(hok, hi, i_d[:, None])
        hraw = dict(com=g("com", hi), cR=g("cR", hi), cv=g("cv", hi), cw=g("cw", hi), tok=g("tok", hi), ok=tt(hok.astype(np.float32)), dt=tt(np.tile(-HIST_STEP * np.arange(1, N_HIST + 1), (B, 1)).astype(np.float32)))
        out = build_tokens41(F, st, A, Hc, hraw, e["edge"][ep], dev, n_anch=n_anch, local=local); meta = out["meta"]; tau = meta["tau"]
        if with_future:
            RF = meta["RF"]; RFt = RF.transpose(1, 2); W = lambda v: (v[..., None, :] @ (RF if v.dim() == 2 else RF[:, None]))[..., 0, :]; inF = lambda M: (RFt @ M @ RF) if M.dim() == 3 else (RFt[:, None] @ M @ RF[:, None])
            ab = t0[:, None] + tau; ended = ab >= (T - 1)[:, None]; j = np.where(ended, last[:, None], off[:, None] + ab); ta_ = tt(tau).float()
            comk = g("com", j); Rk = g("cR", j); tpk = g("tp", j); tRk = g("tR", j); lost = tt(e["lost"][ep].astype(np.float32))[:, None] * tt(ended.astype(np.float32))
            out["fut"] = torch.cat([W(comk - st["com"][:, None]) / 0.1, so3.rot6d(inF(Rk @ st["cR"][:, None].transpose(-1, -2))), W(g("cv", j)) / 0.1, W(g("cw", j)), W(tpk - tp0[:, None]) / 0.1, so3.rot6d(inF(tRk @ st["tR"][:, None].transpose(-1, -2))),
                                    scale_tok(g("tok", j)).reshape(B, n_anch, 51), -Rk[..., 2, :], 2 * tt(ended.astype(np.float32))[..., None] - 1, 2 * lost[..., None] - 1, (ta_ / 40.0)[..., None]], -1)
            # mode targets: labels of ticks tau_k - 1 and tau_k (held beyond the record end)
            H = int(Hc.max()); lab, tr, _ = self.tick_labels(spec, H=H); k1 = np.clip(tau - 2, 0, H - 1); k2 = np.clip(tau - 1, 0, H - 1); bi = np.arange(B)[:, None]
            out["mode"] = torch.cat([lab[bi, k1], lab[bi, k2]], -1).to(dev); out["trans"] = (tr[bi, k1] | tr[bi, k2]).to(dev); out["ended_tok"] = tt(ended)
        else:
            out["fut"] = None; out["mode"] = None; out["trans"] = None
        meta.update(ep=ep, td=td, t0=t0, oid=e["oid"][ep], split=e["split"][ep], face=e["face"][ep], fam=e["fam"][ep], grp=e["grp"][ep], lost=e["lost"][ep], ctx=e["ctx"][ep], scene=e["scene"][ep], traj=e["traj"][ep], src=e["src"][ep], theta=e["theta"][ep])
        return out


def build_tokens41(F, st, A, Hc, hraw, edge, dev, n_anch=N41, local=False):
    """chunks312.build_tokens with n_anch anchors and optional local patch tokens (see module docstring). Shared by training and the planner."""
    B = st["com"].shape[0]; Hc = np.asarray(Hc); tt = lambda x: torch.as_tensor(np.asarray(x), device=dev); com_d = st["com"]; R_d = st["cR"]; tp0 = st["tp"]; tR0 = st["tR"]; fx = st["fix"]
    with torch.no_grad():
        RF, scal, sets, aux = F.prep(st, A[:, 0]); Pt, Nt, Ct = F.tool_in_tcp(st); body = F.Tt["body"][st["tid"]]
        sets = dict(sets); sets["toolshape"] = torch.cat([Pt / 0.1, Nt, Ct[..., None] * 5, body[..., None]], -1); sets["fixset"] = sets.pop("fix")
        RFt = RF.transpose(1, 2); W = lambda v: (v[..., None, :] @ (RF if v.dim() == 2 else RF[:, None]))[..., 0, :]; inF = lambda M: (RFt @ M @ RF) if M.dim() == 3 else (RFt[:, None] @ M @ RF[:, None])
        edge = np.asarray(edge, float); has = ~np.isnan(edge); n_e = W(tt(np.tile(np.array([0, -1.0, 0], np.float32), (B, 1)))); dist = (com_d[:, 1] - tt(np.where(has, edge, 0.0).astype(np.float32))) / 0.1; hv = tt(has.astype(np.float32))
        ctx = torch.cat([scal, hv[:, None], n_e[:, :2] * hv[:, None], (dist * hv).clamp(-3, 3)[:, None], tt(Hc / 40.0)[:, None].float()], -1)
        hist = torch.zeros(B, N_HIST, DIMS["hist"], device=dev); hok = torch.zeros(B, N_HIST, device=dev)
        if hraw is not None:
            okt = hraw["ok"].float(); hok = okt
            h = torch.cat([W(hraw["com"] - com_d[:, None]) / 0.1, so3.rot6d(inF(hraw["cR"] @ R_d[:, None].transpose(-1, -2))), W(hraw["cv"]) / 0.1, W(hraw["cw"]), scale_tok(hraw["tok"]).reshape(B, N_HIST, 51), (2 * okt - 1)[..., None], (hraw["dt"] / 40.0)[..., None]], -1)
            hist = h * okt[..., None]
        appr = torch.cat([W(tp0 - com_d) / 0.1, so3.rot6d(RFt @ tR0)], -1)
        Hmax = A.shape[1]; tau = np.ceil(np.arange(1, n_anch + 1)[None, :] * Hc[:, None] / n_anch).astype(int); tau = np.minimum(tau, Hmax)
        p = tp0.clone(); Rr = tR0.clone(); P_n = torch.zeros(B, Hmax + 1, 3, device=dev); R_n = torch.zeros(B, Hmax + 1, 3, 3, device=dev); P_n[:, 0] = p; R_n[:, 0] = Rr
        for h in range(Hmax):
            a = A[:, h]; p = p + a[:, :3].clamp(-1, 1) * (POS_STEP * REALIZE); Rr = so3.exp(a[:, 3:6].clamp(-1, 1) * (ROT_STEP * ROT_SIGN * REALIZE)) @ Rr; P_n[:, h + 1] = p; R_n[:, h + 1] = Rr
        bi = torch.arange(B, device=dev)[:, None]; ta_ = tt(tau); csum = torch.cat([torch.zeros(B, 1, 7, device=dev), A.cumsum(1)], 1); prev = torch.cat([torch.zeros(B, 1, dtype=torch.long, device=dev), ta_[:, :-1]], 1)
        a_mean = (csum[bi, ta_] - csum[bi, prev]) / (ta_ - prev).clamp_min(1)[..., None].float()
        act = torch.cat([W(P_n[bi, ta_] - tp0[:, None]) / 0.1, so3.rot6d(inF(R_n[bi, ta_] @ tR0[:, None].transpose(-1, -2))), a_mean, (ta_ / 40.0)[..., None].float()], -1)
        yawF = torch.atan2(RF[:, 1, 0], RF[:, 0, 0]); yb = fx[:, 0, 7] - yawF
        grasp = torch.cat([st["gt"] / 0.1, so3.rot6d(st["gR"])], -1)
        fixt = torch.cat([2 * fx[:, 0, :1] - 1, W(fx[:, 0, 1:4] - com_d) / 0.1 * fx[:, 0, :1], fx[:, 0, 4:7] / 0.1, torch.stack([torch.cos(yb), torch.sin(yb)], -1) * fx[:, 0, :1]], -1)
        meta = dict(RF=RF, com_d=com_d, R_d=R_d, tp0=tp0, tR0=tR0, tau=tau, Hc=Hc, n_anch=n_anch)
        out = dict(ctx=ctx, sets=sets, rel=sets["pair"], hist=hist, hist_ok=hok, appr=appr, act=act, grasp=grasp, fix=fixt, meta=meta)
        if local:
            out.update(local_tokens(F, st, Pt, Nt, Ct, body, P_n, R_n, A, Hc, RF, dev))
    return out


def local_tokens(F, st, Pt, Nt, Ct, body, P_n, R_n, A, Hc, RF, dev):
    """Anticipated-contact patch tokens from the context state and the nominal action path only (no measured future). Returns
    lsets {tpatch (B,8,8), opatch (B,8,8), spatch (B,4,8)} and pscal (B, 12)."""
    B = Pt.shape[0]; com_d = st["com"]; R_d = st["cR"]; oid = st["oid"]; O = F.Ot; oP = O["pts"][oid] @ R_d.transpose(1, 2) + com_d[:, None]; oN = O["nor"][oid] @ R_d.transpose(1, 2); oC = O["curv"][oid]   # (B, 96, 3) world
    W = lambda v: (v[..., None, :] @ (RF if v.dim() == 2 else RF[:, None]))[..., 0, :]
    Hmax = P_n.shape[1] - 1; hs = list(range(0, Hmax + 1, 4)) + ([Hmax] if Hmax % 4 else []); best = torch.full((B,), 1e9, device=dev); bh = torch.zeros(B, dtype=torch.long, device=dev); bi_ = torch.zeros(B, dtype=torch.long, device=dev); bj_ = torch.zeros(B, dtype=torch.long, device=dev); found = torch.zeros(B, dtype=torch.bool, device=dev)
    Hc_t = torch.as_tensor(np.asarray(Hc), device=dev)
    for h in hs:
        tp = Pt @ R_n[:, h].transpose(1, 2) + P_n[:, h][:, None]                                                                             # (B, 64, 3) tool points in the world at nominal tick h
        d = torch.cdist(tp, oP); dm, j = d.min(-1); dmin, i = dm.min(-1); jj = j.gather(1, i[:, None])[:, 0]; upd = (~found) & (dmin < best) & (h <= Hc_t)
        best = torch.where(upd, dmin, best); bh = torch.where(upd, torch.full_like(bh, h), bh); bi_ = torch.where(upd, i, bi_); bj_ = torch.where(upd, jj, bj_); found = found | ((dmin < 0.015) & (h <= Hc_t))
    bb = torch.arange(B, device=dev); tp = Pt @ R_n[bb, bh].transpose(1, 2) + P_n[bb, bh][:, None]; tn = Nt @ R_n[bb, bh].transpose(1, 2); c_t = tp[bb, bi_]; c_o = oP[bb, bj_]
    kt = torch.cdist(c_t[:, None], tp)[:, 0].topk(LOCAL_SET_N["tpatch"], largest=False).indices; ko = torch.cdist(c_o[:, None], oP)[:, 0].topk(LOCAL_SET_N["opatch"], largest=False).indices; ks = oP[..., 2].topk(LOCAL_SET_N["spatch"], largest=False).indices
    gat = lambda X, k: X.gather(1, k[..., None].expand(-1, -1, X.shape[-1])) if X.dim() == 3 else X.gather(1, k)
    z0 = oP[..., 2].min(-1).values[:, None]
    tpatch = torch.cat([W(gat(tp, kt) - com_d[:, None]) / 0.1, W(gat(tn, kt)), gat(Ct, kt)[..., None] * 5, gat(body, kt)[..., None]], -1)
    opatch = torch.cat([W(gat(oP, ko) - com_d[:, None]) / 0.1, W(gat(oN, ko)), gat(oC, ko)[..., None] * 5, (gat(oP, ko)[..., 2] - z0) [..., None] / 0.1], -1)
    spatch = torch.cat([W(gat(oP, ks) - com_d[:, None]) / 0.1, W(gat(oN, ks)), gat(oC, ks)[..., None] * 5, (gat(oP, ks)[..., 2] - z0)[..., None] / 0.1], -1)
    h1 = (bh + 1).clamp(max=Hmax); v_t = (P_n[bb, h1] - P_n[bb, bh]) / 0.1 / 0.1; n_o = oN[bb, bj_]; vdir = v_t / v_t.norm(dim=-1, keepdim=True).clamp_min(1e-6)
    pscal = torch.cat([bh[:, None].float() / 40.0, (best / 0.05).clamp(0, 5)[:, None], W(v_t).clamp(-5, 5), (vdir * n_o).sum(-1, keepdim=True), (v_t - (v_t * n_o).sum(-1, keepdim=True) * n_o).norm(dim=-1, keepdim=True).clamp(0, 5), found.float()[:, None], W(c_o - com_d) / 0.1, (c_o[:, 2:3] - z0) / 0.1], -1)   # 12 entries
    return dict(lsets=dict(tpatch=tpatch, opatch=opatch, spatch=spatch), pscal=pscal)


def flat9(mode):
    """Factorized labels (..., 22) -> the flat nine-label targets (..., 18): per tick free, tool, table, fixture, stick, slide, pivot, release, loss."""
    a = mode[..., :N_LAB]; b = mode[..., N_LAB:]; f = lambda m: torch.cat([m[..., :4], m[..., 5:8], m[..., 9:11]], -1); return torch.cat([f(a), f(b)], -1)


def scene_u(D):
    """Nested-subset coordinate of every episode: sha256('x42|ctx|scene') / 2^256 (Phase 4.2 volume levels X_f = {u < f}, strict subsets by construction)."""
    import hashlib
    return np.array([int(hashlib.sha256(f"x42|{c}|{s}".encode()).hexdigest(), 16) / 2.0 ** 256 for c, s in zip(D.e["ctx"], D.e["scene"])])


def subset_mask(D, sub):
    """Training-episode mask (float, 1 = kept) of a Phase 4.2 subset: {scene_frac: f} or {keys: ['ctx|scene|traj', ...]}."""
    if "scene_frac" in sub:
        return (scene_u(D) < float(sub["scene_frac"])).astype(float)
    keys = set(sub["keys"]); return np.array([f"{c}|{s}|{t}" in keys for c, s, t in zip(D.e["ctx"], D.e["scene"], D.e["traj"])]).astype(float)
