"""Phase 3.12 interaction chunks: one executed play primitive -> a fixed-capacity sequence of typed continuous tokens (PLAN_312 §4-5).

Chunk = (context state, history, approach pose, 8 action anchors, 8 future anchors, goal, grasp, fixture). Ticks are 0.1 s.
  td   context tick: the decision state (episode start; the robot is wherever the previous primitive left it) or, for mid-contact chunks, = t0.
  t0   core start: the first post-navigation tick (phase ACQ); the TCP is at the primitive's pre-contact pose. The local planner of the
       anchor controller imagines exactly from this situation (object as measured now, TCP teleported to the candidate's pre-contact pose).
  Hc   horizon in ticks; anchors at t0 + ceil(k Hc / 8), k = 1..8, clamped to the record end (held last state, zero actions, `ended` flag).
Every vector quantity is expressed in the Phase 2.8 interaction frame F of the context state (origin = object COM at td, z up, x toward the
nearest tool point of the TCP at the pre-contact pose), so the sequence is invariant to world yaw and to the mesh frame. Geometry enters
only through the frozen L1 feature builder (GeomWM31 tables + _prep_core with contact-local features, as the Phase 3.8 macro model): six
point sets + 59 scalars; no learned object / tool identity. Contact tokens are the recorded (3 pairs x 17) simulator contact tokens.
Held-out = whole root lineages (seg38 / seg311 rules): never trained on by any Phase 3.12 model.
"""
from __future__ import annotations

import hashlib, json, os, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.models import so3
from opportunistic_play.models.wm31 import GeomWM31
from opportunistic_play.envs.robot_controller import POS_STEP, REALIZE, ROT_STEP, ROT_SIGN

ROOTS38 = [f"results/phase_3_8/play/{r}" for r in ("A", "B", "C", "D", "E", "E2", "Ep", "Ep2", "F", "Fd")]
ROOTS311 = [f"results/phase_3_11/play/s0/{a}" for a in ("U", "P", "G1", "G2")]
HOLD38 = ("T12-O6-step-g0", "T14-O16-block-g0", "T5-O7-none-g0", "T23-O7-rail-g0")           # seg38 held-out contexts
FAMILIES = ("tpivot", "hpivot", "seat", "poke", "slide", "recontact", "yawarc", "eflip", "rand", "eflip5")
ENDPOINTS = ("released_settled", "handoff", "lost", "stalled", "aborted", "timeout", "safety", "no_contact")
SPLITS = ("train", "val", "ctx_holdout")
N_ANCH = 8; H_INF = 40; N_HIST = 4; HIST_STEP = 2
# token dimensions (vector tokens) and point-set feature widths
DIMS = dict(ctx=64, rel=24, hist=68, appr=9, act=17, fut=81, goal=12, grasp=9, fix=9)
SETS = dict(obj=8, toolshape=8, tool=8, pair=24, sup=7, fixset=10)
SET_N = dict(obj=96, toolshape=64, tool=64, pair=16, sup=12, fixset=8)
# scalar entries of the frozen feature builder (wm28._prep_core + wm31.prep) that depend on the TCP pose / tool-in-hand / fixture
SCAL_TCP = list(range(7, 33)) + list(range(40, 50)); SCAL_FIX = [37, 38, 39]; SCAL_GT = list(range(50, 59))
FUT = dict(dp=(0, 3), rot=(3, 9), cv=(9, 12), cw=(12, 15), tdp=(15, 18), trot=(18, 24), tok=(24, 75), sup=(75, 78), ended=(78, 79), lost=(79, 80), time=(80, 81))
ACT = dict(dp=(0, 3), rot=(3, 9), a=(9, 16), time=(16, 17))


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def rot6d_to_R(x):
    """(..., 6) -> (..., 3, 3) by Gram-Schmidt on the two encoded columns."""
    a1 = x[..., :3]; a2 = x[..., 3:6]; b1 = a1 / a1.norm(dim=-1, keepdim=True).clamp_min(1e-6)
    a2 = a2 - (b1 * a2).sum(-1, keepdim=True) * b1; b2 = a2 / a2.norm(dim=-1, keepdim=True).clamp_min(1e-6); b3 = torch.linalg.cross(b1, b2, dim=-1)
    return torch.stack([b1, b2, b3], -1)


def scale_tok(tok):
    """Recorded contact tokens (..., 3, 17) -> network scale: point / 0.1, flags and mode one-hot as +-1, tangential speed / 0.1, log force as is."""
    t = tok.clone(); t[..., 1:4] = t[..., 1:4] / 0.1; t[..., 15] = t[..., 15] / 0.1; t[..., 0] = 2 * t[..., 0] - 1; t[..., 7:15] = 2 * t[..., 7:15] - 1
    return t


def feature_builder():
    """A GeomWM31 used only for its tables and feature construction (network tiny, weights never used)."""
    wm = GeomWM31(n_members=1, width=16, depth=1, pw=4, cfg_extra=dict(local=True)); return wm


class Data312:
    """All ticks of the selected play roots in memory (CPU tensors) plus per-episode metadata; chunks are built on demand."""

    def __init__(self, roots, feat=None, frac=1.0, seed=0, verbose=True, max_ctx=None):
        from opportunistic_play.objects import ObjectModel
        t_start = time.time(); self.feat = feat or feature_builder(); F = self.feat; self.frac = frac
        T_ = {k: [] for k in ("com", "cR", "cv", "cw", "tp", "tR", "tv", "tw", "gR", "gt", "tok", "qpos", "act")}
        E = {k: [] for k in ("off", "T", "t_acq", "oid", "tid", "fam", "ep", "face", "lost", "theta", "split", "grp", "src", "fix", "edge", "ctx", "scene", "traj", "n_core")}
        objs = {}; grps = {}; n_skip = dict(no_rec=0, nav_only=0, short=0, frac=0, entry_fail=0); ctx_names = []
        for root in map(Path, roots):
            src = 1 if "phase_3_11" in str(root) else 0
            for f in sorted(root.glob("*/index.json")):
                d = f.parent; ctx = d.name
                if max_ctx is not None and len(ctx_names) >= max_ctx:
                    break
                ctx_names.append(ctx); I = json.loads(f.read_text()); spec = I["manifest"]["object_spec"]; key = spec.get("name") if spec.get("scale") else spec.get("asset", spec.get("name"))
                if key not in objs:
                    objs[key] = ObjectModel.from_spec(spec)
                o = F.add_object(key, objs[key]); com_b = np.asarray(F.O["com"][o], np.float32)
                recs = {}; shard = (None, None)
                for e in I["episodes"]:
                    si = int(e.get("scene", -1)); j = e.get("key")
                    if si not in recs:
                        rf = d / f"rec_{si:05d}.json"; recs[si] = {r["traj"]: r for r in json.loads(rf.read_text()) if r.get("traj") is not None} if rf.exists() else {}
                    r = recs[si].get(j)
                    if r is None:
                        n_skip["no_rec"] += 1; continue
                    if r["endpoint"] == "entry_fail":
                        n_skip["entry_fail"] += 1; continue
                    if frac < 1.0 and int(hashlib.sha256(f"scale312|{d}|{e['file']}|{j}".encode()).hexdigest(), 16) / 2.0 ** 256 >= frac:
                        n_skip["frac"] += 1; continue
                    if shard[0] != d / e["file"]:
                        shard = (d / e["file"], dict(np.load(d / e["file"], allow_pickle=True)))
                    z = lambda n: shard[1][f"{j}/{n}"]
                    ph = z("phase"); nav = np.array([str(p) == "NAV" for p in ph]); T = len(ph)
                    if nav.all():
                        n_skip["nav_only"] += 1; continue
                    t_acq = int(np.argmin(nav))
                    if T - t_acq < 3 or T < 6:
                        n_skip["short"] += 1; continue
                    t = F.add_tool(e["effector_id"]); q = z("cube_q"); Rm = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix().astype(np.float32); Rt = R.from_quat(z("tcp_q")[:, [1, 2, 3, 0]]).as_matrix().astype(np.float32)
                    T_["com"].append((z("cube_p") + Rm @ com_b).astype(np.float32)); T_["cR"].append(Rm); T_["cv"].append(z("cube_v").astype(np.float32)); T_["cw"].append(z("cube_w").astype(np.float32))
                    T_["tp"].append(z("tcp_p").astype(np.float32)); T_["tR"].append(Rt); T_["tv"].append(z("tcp_v").astype(np.float32)); T_["tw"].append(z("tcp_w").astype(np.float32))
                    Tg = np.asarray(z("T_GT"), np.float32).reshape(-1, 4, 4); T_["gR"].append(Tg[:, :3, :3]); T_["gt"].append(Tg[:, :3, 3])
                    T_["tok"].append(z("tokens").astype(np.float32)); qp = z("qpos").astype(np.float32)[:, :13]; T_["qpos"].append(np.pad(qp, ((0, 0), (0, 13 - qp.shape[1]))))
                    a = z("action").astype(np.float32); T_["act"].append(np.concatenate([a, np.zeros((T - len(a), 7), np.float32)]) if len(a) < T else a[:T])
                    fl = e.get("fixtures") or ([e["step_geometry"]] if e.get("step_geometry") else []); fx = np.zeros(8, np.float32)
                    if fl:
                        b = fl[0]; fx[0] = 1.0; fx[1:4] = b["center"]; fx[4:7] = b["half"]; fx[7] = float(b.get("yaw", 0.0))
                    sc = I["scenes"][si] if 0 <= si < len(I["scenes"]) else {}; edge = float(sc["edge_y"]) if sc.get("edge_y") is not None else np.nan
                    root_key = f"{ctx}|{si}:{r.get('root')}"
                    split = 2 if ((ctx in HOLD38) if src == 0 else (h16(ctx) % 8 == 0)) else (1 if h16(root_key) % 5 == 0 else 0)
                    gk = f"{ctx}|{si}|{r.get('decision')}|{r.get('parent')}"; grps.setdefault(gk, len(grps))
                    E["off"].append(sum(E["T"])); E["T"].append(T); E["t_acq"].append(t_acq); E["oid"].append(o); E["tid"].append(t); E["fam"].append(FAMILIES.index(r["family"]) if r["family"] in FAMILIES else -1)
                    E["ep"].append(ENDPOINTS.index(r["endpoint"]) if r["endpoint"] in ENDPOINTS else ENDPOINTS.index("aborted")); E["face"].append(bool(r.get("face_change"))); E["lost"].append(r["endpoint"] == "lost")
                    E["theta"].append(float(r.get("theta_max_deg") or 0.0)); E["split"].append(split); E["grp"].append(grps[gk]); E["src"].append(src); E["fix"].append(fx); E["edge"].append(edge); E["ctx"].append(ctx); E["scene"].append(si); E["traj"].append(j); E["n_core"].append(T - 1 - t_acq)
        F._stack()
        self.s = {k: torch.as_tensor(np.concatenate(v)) for k, v in T_.items()}
        self.e = {k: (np.asarray(v) if k not in ("ctx", "traj") else np.asarray(v, dtype=object)) for k, v in E.items()}; self.e["fix"] = torch.as_tensor(np.stack(E["fix"])) if E["fix"] else torch.zeros(0, 8)
        self.n_ep = len(E["T"]); self.n_ticks = int(self.s["com"].shape[0]); self.objs = objs; self.skipped = n_skip; self.n_ctx = len(ctx_names); self.n_grp = len(grps)
        self.weights = self._weights()
        if verbose:
            print(f"data312: {self.n_ep} episodes, {self.n_ticks} ticks, {self.n_ctx} contexts, {len(objs)} objects, {len(F.tool_ids)} tools, groups {self.n_grp}, skipped {n_skip}, {time.time() - t_start:.0f} s", flush=True)

    # ---------------------------------------------------------------- balancing (training sampler only)
    def classes(self):
        e = self.e; th = e["theta"]; c = np.full(self.n_ep, 5, np.int64)                                     # 5 = ordinary motion
        c[e["ep"] == ENDPOINTS.index("no_contact")] = 0; c[(e["ep"] == ENDPOINTS.index("released_settled")) & (th < 5.0)] = 1   # contact without rotation
        c[(th >= 5.0) & ~e["face"]] = 2; c[e["face"]] = 3; c[e["ep"] == ENDPOINTS.index("handoff")] = 4; c[e["lost"]] = 6
        return c

    CLASS_NAMES = ("no_contact", "contact_no_rotation", "slide_or_pivot", "support_change", "handoff", "other", "lost")
    FLOORS = {0: 0.06, 1: 0.0, 2: 0.0, 3: 0.12, 4: 0.05, 5: 0.0, 6: 0.04}

    def _weights(self):
        c = self.classes(); tr = self.e["split"] == 0; w = np.zeros(self.n_ep)
        if tr.sum() == 0:
            return w
        nat = np.bincount(c[tr], minlength=7) / tr.sum(); share = np.array([max(nat[k], self.FLOORS.get(k, 0.0)) if nat[k] > 0 else 0.0 for k in range(7)]); share = share / share.sum()
        for k in range(7):
            sel = tr & (c == k)
            if sel.any():
                w[sel] = share[k] / sel.sum()
        return w / w.sum()

    def coverage(self):
        """Counts for the data audit (PLAN_312 §7.1)."""
        e = self.e; c = self.classes(); out = {}
        for s, name in enumerate(SPLITS):
            m = e["split"] == s; out[name] = dict(episodes=int(m.sum()), ticks=int(e["T"][m].sum()), by_src={"3.8": int((m & (e["src"] == 0)).sum()), "3.11": int((m & (e["src"] == 1)).sum())},
                                                  classes={self.CLASS_NAMES[k]: int((m & (c == k)).sum()) for k in range(7)}, families={f: int((m & (e["fam"] == i)).sum()) for i, f in enumerate(FAMILIES)},
                                                  endpoints={f: int((m & (e["ep"] == i)).sum()) for i, f in enumerate(ENDPOINTS)}, objects=len(set(e["oid"][m].tolist())), tools=len(set(e["tid"][m].tolist())),
                                                  with_fixture=int((m & (self.e["fix"][:, 0].numpy() > 0)).sum()), with_edge=int((m & ~np.isnan(e["edge"])).sum()), groups=len(set(e["grp"][m].tolist())),
                                                  sibling_groups_ge3=int(sum(1 for g, n in zip(*np.unique(e["grp"][m], return_counts=True)) if n >= 3)), core_ticks_pct=[float(x) for x in np.percentile(e["n_core"][m], [10, 50, 90])] if m.any() else None)
        out["skipped"] = self.skipped; out["frac"] = self.frac; out["contexts"] = self.n_ctx
        return out

    # ---------------------------------------------------------------- chunk sampling
    def sample(self, n, rng, split=0, mid_frac=0.3, nat_frac=0.6, h_inf_frac=0.0):
        """n chunk specs (episode, td, t0, Hc). split: 0 train (balanced), 1 val, 2 ctx_holdout, None any held-out."""
        if split == 0:
            ep = rng.choice(self.n_ep, n, p=self.weights)
        else:
            pool = np.where((self.e["split"] == split) if split is not None else (self.e["split"] > 0))[0]; ep = rng.choice(pool, n, replace=len(pool) < n)
        T = self.e["T"][ep]; ta = self.e["t_acq"][ep]; mid = rng.random(n) < mid_frac
        t0 = np.where(mid, ta + (rng.random(n) * np.clip(T - 5 - ta, 0, None)).astype(int), ta); td = np.where(mid, t0, 0)
        nat = T - 1 - t0; kind = rng.random(n)
        Hc = np.where(kind < nat_frac, nat, np.where(kind < nat_frac + h_inf_frac, H_INF, 8 + (rng.random(n) * np.clip(1.5 * nat + 1, 1, 192)).astype(int)))
        return dict(ep=ep, td=td, t0=t0, Hc=np.clip(Hc, 1, 200).astype(int))

    def fixed(self, ep, t0=None, td=None, Hc=None):
        """Chunk specs for given episodes with the natural definition (decision context, pre-contact start, horizon = record end)."""
        ep = np.asarray(ep); T = self.e["T"][ep]; ta = self.e["t_acq"][ep]; t0 = ta if t0 is None else np.asarray(t0); td = np.zeros_like(ep) if td is None else np.asarray(td)
        return dict(ep=ep, td=td, t0=t0, Hc=np.clip((T - 1 - t0) if Hc is None else np.asarray(Hc), 1, 200).astype(int))

    # ---------------------------------------------------------------- token construction
    def state_actions(self, spec, dev):
        """Context state (object at td, TCP at the pre-contact tick t0, zero TCP twist) and the tick actions from t0 (zeros beyond the record)."""
        s = self.s; e = self.e; ep = np.asarray(spec["ep"]); td = np.asarray(spec["td"]); t0 = np.asarray(spec["t0"]); Hc = np.asarray(spec["Hc"])
        off = e["off"][ep]; T = e["T"][ep]; i_d = off + td; i_0 = off + t0; last = off + T - 1
        tt = lambda x: torch.as_tensor(np.asarray(x), device=dev); g = lambda k, i: s[k][torch.as_tensor(i)].to(dev); tp0 = g("tp", i_0)
        st = dict(com=g("com", i_d), cR=g("cR", i_d), cv=g("cv", i_d), cw=g("cw", i_d), tp=tp0, tR=g("tR", i_0), tv=torch.zeros_like(tp0), tw=torch.zeros_like(tp0), oid=tt(e["oid"][ep]), tid=tt(e["tid"][ep]), fix=e["fix"][ep].to(dev)[:, None], gR=g("gR", i_0), gt=g("gt", i_0))
        Hmax = int(Hc.max()); steps = np.arange(Hmax)[None, :] + t0[:, None]; valid = steps <= (T - 1)[:, None]; idx = np.where(valid, off[:, None] + steps, last[:, None])
        A = g("act", idx) * tt(valid.astype(np.float32))[..., None]
        return st, A

    def build(self, spec, dev, with_future=True):
        """Chunk specs -> token tensors on `dev` (B, ...). Returns dict(ctx, sets{...}, rel, hist, hist_ok, appr, act, fut, goal, grasp, fix, meta)."""
        F = self.feat; s = self.s; e = self.e; ep = np.asarray(spec["ep"]); B = len(ep); td = np.asarray(spec["td"]); t0 = np.asarray(spec["t0"]); Hc = np.asarray(spec["Hc"])
        off = e["off"][ep]; T = e["T"][ep]; i_d = off + td; i_0 = off + t0; last = off + T - 1
        tt = lambda x: torch.as_tensor(np.asarray(x), device=dev); g = lambda k, i: s[k][torch.as_tensor(i)].to(dev)
        st, A = self.state_actions(spec, dev); tp0 = st["tp"]
        hi = np.stack([i_d - HIST_STEP * k for k in range(1, N_HIST + 1)], 1); hok = np.stack([(td - HIST_STEP * k) >= 0 for k in range(1, N_HIST + 1)], 1); hi = np.where(hok, hi, i_d[:, None])
        hraw = dict(com=g("com", hi), cR=g("cR", hi), cv=g("cv", hi), cw=g("cw", hi), tok=g("tok", hi), ok=tt(hok.astype(np.float32)), dt=tt(np.tile(-HIST_STEP * np.arange(1, N_HIST + 1), (B, 1)).astype(np.float32)))
        out = build_tokens(F, st, A, Hc, hraw, e["edge"][ep], dev); meta = out["meta"]; tau = meta["tau"]
        if with_future:
            RF = meta["RF"]; RFt = RF.transpose(1, 2); W = lambda v: (v[..., None, :] @ (RF if v.dim() == 2 else RF[:, None]))[..., 0, :]; inF = lambda M: (RFt @ M @ RF) if M.dim() == 3 else (RFt[:, None] @ M @ RF[:, None])
            ab = t0[:, None] + tau; ended = ab >= (T - 1)[:, None]; j = np.where(ended, last[:, None], off[:, None] + ab); ta_ = tt(tau).float()
            comk = g("com", j); Rk = g("cR", j); tpk = g("tp", j); tRk = g("tR", j); lost = tt(e["lost"][ep].astype(np.float32))[:, None] * tt(ended.astype(np.float32))
            out["fut"] = torch.cat([W(comk - st["com"][:, None]) / 0.1, so3.rot6d(inF(Rk @ st["cR"][:, None].transpose(-1, -2))), W(g("cv", j)) / 0.1, W(g("cw", j)), W(tpk - tp0[:, None]) / 0.1, so3.rot6d(inF(tRk @ st["tR"][:, None].transpose(-1, -2))),
                                    scale_tok(g("tok", j)).reshape(B, N_ANCH, 51), -Rk[..., 2, :], 2 * tt(ended.astype(np.float32))[..., None] - 1, 2 * lost[..., None] - 1, (ta_ / 40.0)[..., None]], -1)
            comE = g("com", last); RE = g("cR", last)
            out["goal"] = torch.cat([W(comE - st["com"]) / 0.1, so3.rot6d(inF(RE @ st["cR"].transpose(1, 2))), torch.ones(B, 3, device=dev)], -1)
        else:
            out["fut"] = None; out["goal"] = None
        meta.update(ep=ep, td=td, t0=t0, oid=e["oid"][ep], split=e["split"][ep], face=e["face"][ep], fam=e["fam"][ep], grp=e["grp"][ep], lost=e["lost"][ep], ctx=e["ctx"][ep], scene=e["scene"][ep], traj=e["traj"][ep])
        return out


def build_tokens(F, st, A, Hc, hraw, edge, dev):
    """Shared by training chunks and planner candidates. st: context object state with the TCP at the pre-contact pose (B, ...); A: (B, Hmax, 7)
    tick actions from the pre-contact pose; Hc: (B,) horizons; hraw: raw history states and recorded contact tokens (B, N_HIST, ...) with ok /
    dt, or None; edge: (B,) table-edge y (nan = no edge). Returns ctx, sets, rel, hist, hist_ok, appr, act, grasp, fix, meta."""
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
        Hmax = A.shape[1]; tau = np.ceil(np.arange(1, N_ANCH + 1)[None, :] * Hc[:, None] / N_ANCH).astype(int); tau = np.minimum(tau, Hmax)
        p = tp0.clone(); Rr = tR0.clone(); P_n = torch.zeros(B, Hmax + 1, 3, device=dev); R_n = torch.zeros(B, Hmax + 1, 3, 3, device=dev); P_n[:, 0] = p; R_n[:, 0] = Rr
        for h in range(Hmax):
            a = A[:, h]; p = p + a[:, :3].clamp(-1, 1) * (POS_STEP * REALIZE); Rr = so3.exp(a[:, 3:6].clamp(-1, 1) * (ROT_STEP * ROT_SIGN * REALIZE)) @ Rr; P_n[:, h + 1] = p; R_n[:, h + 1] = Rr
        bi = torch.arange(B, device=dev)[:, None]; ta_ = tt(tau); csum = torch.cat([torch.zeros(B, 1, 7, device=dev), A.cumsum(1)], 1); prev = torch.cat([torch.zeros(B, 1, dtype=torch.long, device=dev), ta_[:, :-1]], 1)
        a_mean = (csum[bi, ta_] - csum[bi, prev]) / (ta_ - prev).clamp_min(1)[..., None].float()
        act = torch.cat([W(P_n[bi, ta_] - tp0[:, None]) / 0.1, so3.rot6d(inF(R_n[bi, ta_] @ tR0[:, None].transpose(-1, -2))), a_mean, (ta_ / 40.0)[..., None].float()], -1)
        yawF = torch.atan2(RF[:, 1, 0], RF[:, 0, 0]); yb = fx[:, 0, 7] - yawF
        grasp = torch.cat([st["gt"] / 0.1, so3.rot6d(st["gR"])], -1)
        fixt = torch.cat([2 * fx[:, 0, :1] - 1, W(fx[:, 0, 1:4] - com_d) / 0.1 * fx[:, 0, :1], fx[:, 0, 4:7] / 0.1, torch.stack([torch.cos(yb), torch.sin(yb)], -1) * fx[:, 0, :1]], -1)
    meta = dict(RF=RF, com_d=com_d, R_d=R_d, tp0=tp0, tR0=tR0, tau=tau, Hc=Hc)
    return dict(ctx=ctx, sets=sets, rel=sets["pair"], hist=hist, hist_ok=hok, appr=appr, act=act, grasp=grasp, fix=fixt, meta=meta)


def decode_future(fut, meta):
    """Future tokens (B, 8, 81) -> world-frame object COM (B, 8, 3) and rotation (B, 8, 3, 3) of the chunk's context frame."""
    RF = meta["RF"]; com_d = meta["com_d"]; R_d = meta["R_d"]; dp = fut[..., FUT["dp"][0]:FUT["dp"][1]] * 0.1; dR = rot6d_to_R(fut[..., FUT["rot"][0]:FUT["rot"][1]])
    com = com_d[:, None] + (RF[:, None] @ dp[..., None])[..., 0]; Rw = RF[:, None] @ dR @ RF[:, None].transpose(-1, -2) @ R_d[:, None]
    return com, Rw


def decode_tcp(fut, meta):
    RF = meta["RF"]; tp0 = meta["tp0"]; tR0 = meta["tR0"]; dp = fut[..., FUT["tdp"][0]:FUT["tdp"][1]] * 0.1; dR = rot6d_to_R(fut[..., FUT["trot"][0]:FUT["trot"][1]])
    return tp0[:, None] + (RF[:, None] @ dp[..., None])[..., 0], RF[:, None] @ dR @ RF[:, None].transpose(-1, -2) @ tR0[:, None]


def decode_action(appr, act, meta):
    """Approach + action tokens -> world pre-contact TCP pose (B, 3), (B, 3, 3) and anchor TCP poses (B, 8, 3), (B, 8, 3, 3)."""
    RF = meta["RF"]; com_d = meta["com_d"]; pre_p = com_d + (RF @ (appr[:, :3] * 0.1)[..., None])[..., 0]; pre_R = RF @ rot6d_to_R(appr[:, 3:9])
    dp = act[..., ACT["dp"][0]:ACT["dp"][1]] * 0.1; dR = rot6d_to_R(act[..., ACT["rot"][0]:ACT["rot"][1]])
    P = pre_p[:, None] + (RF[:, None] @ dp[..., None])[..., 0]; Rw = RF[:, None] @ dR @ RF[:, None].transpose(-1, -2) @ pre_R[:, None]
    return pre_p, pre_R, P, Rw
