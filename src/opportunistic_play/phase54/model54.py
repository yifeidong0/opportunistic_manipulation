"""Phase 5.4 world models (CLAUDE_INSTRUCTIONS_54 §6–10; PLAN_54 §5). One ensemble family with switchable components so that every ablation
shares data, split, sampler, optimiser and capacity:
  inputs   base = the Phase 5.2 scalar chunk (ctx 32 | hist 4x68 | appr 9 | act 20x17 nominal commands | 20-d route descriptor)
           + A3 primitive / controller tokens PRIM (32): family one-hot (10) | contact point s, approach a, push direction d in the
             interaction frame F (9) | sin / cos roll, preload / 1 cm, speed, arc Phi, length / 10 cm, yaw sign (7) | edge-flip overhang and
             lateral fractions (2) | matched-control flag (1) | executor progress at the context tick, mid-chunk flag (2) | nominal-contract flag (1)
           + A4 local interaction geometry GEOM (20): object contact-patch normal at s (F, 3) | pivot point − COM (F, /10 cm, 3) and pivot axis
             (F, 3) from the push direction (prims38.pivot_geometry; rail-aware for fixture pivots) | planned moment arm / 10 cm, critical tip
             angle / 90° (2) | rail gap, edge margin, overhang of the source (/10 cm, −1 = none; 3) | support direction in F (3) | rail / edge
             proximity flags (2) | constant 1 (1)
           nominal commands can be dropped (A3-primitive) — the act tokens are then zero for every candidate
  outputs  fut (20 x 81) tick-level future tokens (Phase 5 / 5.2 target) and/or
           TERM (A2) settled primitive end relative to the context state in F: COM displacement / 10 cm (3) | rotation 6D (6) | log duration (1) |
             residual speed |v| / 10 cm/s, |w| (2) | loss logit (1) | end contact active robot / table / rail logits (3) | support-face logits (6)
           heads: 'tick' (fut only = Phase 5.2), 'term' (fut + terminal), 'mix' (fut + mode classifier over MODES + one terminal head per mode;
             A5 mixture), 'shared' (fut + mode classifier + ONE terminal decoder fed the predicted mode probabilities; Phase 4.1-style control)
  MODES    physical outcome class of the whole primitive from its start to the settled end: no-motion / translation / yaw / face change / lost
  score    'window' (40-tick window end, Phase 5.2) or 'term' (settled end); the MPC cost is computed from the chosen prediction; for 'mix' the
           expected cost over modes is used (Predictor54 returns per-mode predictions and probabilities)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

from opportunistic_play.models import so3
from opportunistic_play.phase5.chunks5 import DIMS5
from opportunistic_play.phase41.chunks41 import N41, N_HIST, H41
from opportunistic_play.phase52 import chunks52 as C52
from opportunistic_play.phase52.chunks52 import D_DESC

FAMS = ("slide", "poke", "yawarc", "tpivot", "hpivot", "seat", "rand", "recontact", "eflip5", "to_edge")
D_PRIM = 32; D_GEOM = 20; D_TERM = 22; MODES = ("none", "translate", "yaw", "face", "lost"); N_MODES = len(MODES)
D_BASE = DIMS5["ctx"] + N_HIST * DIMS5["hist"] + DIMS5["appr"] + N41 * DIMS5["act"] + D_DESC; D_FUT = N41 * DIMS5["fut"]
TERM_SL = dict(dcom=slice(0, 3), rot6=slice(3, 9), dur=slice(9, 10), spd=slice(10, 12), lost=slice(12, 13), cont=slice(13, 16), face=slice(16, 22))


def face_id(v):
    """6-class support face from the body-frame down vector: 2 * argmax|v| + (component < 0)."""
    k = np.abs(v).argmax(-1); s = (np.take_along_axis(v, k[..., None], -1)[..., 0] < 0).astype(int); return 2 * k + s


# ---------------------------------------------------------------------------- per-episode raw features (body / world frame; F transform at batch time)
def prim_raw(u, progress=0.0, mid=False, nominal=True):
    """(PRIM_RAW 24) body-frame primitive parameters + scalars; the F-frame rotation of s / a / d happens in prim_tokens."""
    v = np.zeros(24, np.float32); fam = u.get("family"); v[FAMS.index(fam) if fam in FAMS else 6] = 1.0 if fam in FAMS else 0.0
    if "s" in u:
        v[10:13] = np.asarray(u["s"], float); v[13:16] = np.asarray(u.get("a", [0, 0, 0]), float); v[16:19] = np.asarray(u.get("d", [0, 0, 0]), float)
    psi = float(u.get("psi", 0.0)); v[19] = np.sin(psi); v[20] = np.cos(psi); v[21] = float(u.get("delta", 0.0)) / 0.01; v[22] = float(u.get("ms", 0.0)); v[23] = float(u.get("Phi", 0.0) or 0.0)
    extra = np.array([float(u.get("L", 0.0) or 0.0) / 0.1, float(u.get("yaw_sign", 0.0)), float(u.get("overhang_frac", 0.0)), float(u.get("y_frac", 0.0)), float(bool(u.get("control"))), float(progress), float(mid), float(nominal)], np.float32)
    return np.concatenate([v, extra])                                                               # 32 raw (s / a / d still body frame)


def geom_raw(u, p, q_wxyz, obj, bx, d_src, com_b):
    """(GEOM_RAW 24) body-frame geometry at the primitive's source state: patch normal at s, pivot point / axis from the push direction, moment arm,
    critical angle, rail gap / edge margin / overhang, down vector, proximity flags."""
    from scipy.spatial.transform import Rotation as R
    from opportunistic_play.phase38.prims38 import pivot_geometry
    g = np.zeros(24, np.float32); Rc = R.from_quat([q_wxyz[1], q_wxyz[2], q_wxyz[3], q_wxyz[0]]); p = np.asarray(p, float)
    if "s" in u:
        s = np.asarray(u["s"], float); i = int(np.argmin(np.linalg.norm(obj.surface_p - s, axis=1))); g[0:3] = obj.surface_n[i]
        dv = Rc.apply(np.asarray(u.get("d", [1, 0, 0]), float)); dv = np.array([dv[0], dv[1], 0.0]); n = np.linalg.norm(dv)
        if n > 1e-6:
            try:
                q_w, u_w, th_c = pivot_geometry(obj, Rc, p, dv / n, bx if u.get("family") == "hpivot" else None); com_w = p + Rc.apply(com_b)
                g[3:6] = Rc.inv().apply(np.asarray(q_w) - com_w) / 0.1; g[6:9] = Rc.inv().apply(np.asarray(u_w)); s_w = Rc.apply(s) + p; g[9] = float(np.linalg.norm(np.cross(s_w - q_w, u_w))) / 0.1; g[10] = float(np.degrees(th_c)) / 90.0 if th_c is not None else 0.0
            except Exception:
                pass
    d_src = d_src or {}
    for j, k in enumerate(("step_gap", "edge_margin", "overhang")):
        x = d_src.get(k); g[11 + j] = -1.0 if x is None else float(np.clip(x / 0.1, -3, 3))
    g[14:17] = -Rc.as_matrix()[2, :]; g[17] = float(d_src.get("step_gap") is not None and d_src["step_gap"] < 0.03); g[18] = float(d_src.get("edge_margin") is not None and d_src["edge_margin"] < 0.03); g[19] = 1.0
    return g


def _toF(v_body, R_d, RF):
    """body-frame vectors (B, 3) -> interaction frame F: RF^T R_d v."""
    return (RF.transpose(1, 2) @ (R_d @ v_body[..., None]))[..., 0]


def prim_tokens(raw, R_d, RF):
    """raw (B, 32) torch -> PRIM (B, 32): s / a / d rotated into F (s / 10 cm)."""
    out = raw.clone(); out[:, 10:13] = _toF(raw[:, 10:13], R_d, RF) / 0.1; out[:, 13:16] = _toF(raw[:, 13:16], R_d, RF); out[:, 16:19] = _toF(raw[:, 16:19], R_d, RF); return out


def geom_tokens(raw, R_d, RF):
    out = torch.zeros(raw.shape[0], D_GEOM, device=raw.device); out[:, 0:3] = _toF(raw[:, 0:3], R_d, RF); out[:, 3:6] = _toF(raw[:, 3:6], R_d, RF); out[:, 6:9] = _toF(raw[:, 6:9], R_d, RF); out[:, 9:14] = raw[:, 9:14]; out[:, 14:17] = _toF(raw[:, 14:17], R_d, RF); out[:, 17:20] = raw[:, 17:20]; return out


# ---------------------------------------------------------------------------- data
class Data54(C52.Data52):
    """Data52 + per-episode primitive raw features (prim), source geometry (geom), terminal labels (term) and the physical mode label."""

    def __init__(self, roots, need_geom=True, **kw):
        super().__init__(roots, **kw); e = self.e; s = self.s; n = self.n_ep
        com_ = s["com"].numpy(); f_ = e["off"]; l_ = e["off"] + e["T"] - 1; edge = np.where(np.isnan(e["edge"]), -1e9, e["edge"])
        self.endpoint_lost = np.asarray(e["lost"]).copy()                                                    # executor endpoint 'lost' = the TOOL lost contact (kept for analysis)
        e["lost"] = (np.abs(com_[l_, 2] - com_[f_, 2]) > 0.12) | (com_[l_, 1] < edge) | (np.linalg.norm(com_[l_, :2], axis=1) > 0.6)   # PHYSICAL object loss (mpc54.LOSS54), registered 13:40
        self.prim = np.zeros((n, 32), np.float32); self.geom = np.zeros((n, 24), np.float32); self.mode = np.zeros(n, np.int64); self.face_end = np.zeros(n, np.int64)
        self.onpol = np.zeros(n, bool); self.b_sel = np.zeros(n, bool); self.b_rand = np.zeros(n, bool); self.b_pert = np.zeros(n, bool); self.b_round = np.full(n, -1, np.int64)   # on-policy branch flags (branch54)
        recs = {}; states = {}; trans = {}; objs = {}
        from opportunistic_play.objects import ObjectModel
        for root in map(Path, roots):
            for f in sorted(root.glob("*/index.json")):
                d = f.parent; ctx = d.name; I = json.loads(f.read_text()); spec = I["manifest"]["object_spec"]
                if "obj" not in objs:
                    objs["obj"] = ObjectModel.from_spec(spec)
                for rf in sorted(d.glob("rec_*.json")):
                    si = int(rf.stem.split("_")[1])
                    for r in json.loads(rf.read_text()):
                        if r.get("traj") is not None:
                            recs[(ctx, si, int(r["traj"]))] = r
                if need_geom:
                    for nm, dst, key in (("state", states, "state_id"), ("transition", trans, "transition_id")):
                        fp = d / "registry" / f"{nm}.jsonl"
                        if fp.exists():
                            for line in fp.read_text().splitlines():
                                if line.strip().endswith("}"):
                                    x = json.loads(line); dst[(ctx, x[key])] = x
        obj = objs.get("obj"); com_b = None
        if obj is not None and len(self.feat.O["com"]):
            com_b = np.asarray(self.feat.O["com"][int(e["oid"][0])], float)
        last = e["off"] + e["T"] - 1; ta = e["t_acq"]; first = e["off"]
        cR = s["cR"].numpy(); com = s["com"].numpy()
        for i in range(n):
            ctx = str(e["ctx"][i]); r = recs.get((ctx, int(e["scene"][i]), int(e["traj"][i])))
            u = (r or {}).get("u") or {}
            br = (r or {}).get("branch")
            if br:
                self.onpol[i] = True; self.b_sel[i] = bool(br.get("selected")); self.b_rand[i] = bool(br.get("random_pick")); self.b_pert[i] = br.get("perturb_of") is not None
            self.prim[i] = prim_raw(u, 0.0, False, True)
            if need_geom and r is not None and obj is not None:
                tr_ = trans.get((ctx, r.get("transition_id"))); src = states.get((ctx, tr_["source_state_id"])) if tr_ else None; d_src = (src or {}).get("phi_raw")
                p0 = r.get("p0"); q0 = r.get("q0")
                if p0 is not None and q0 is not None:
                    self.geom[i] = geom_raw(u, p0, q0, obj, [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in [dict(center=e["fix"][i][1:4].tolist(), half=e["fix"][i][4:7].tolist(), yaw=float(e["fix"][i][7]))]], d_src, com_b)
            Rs = cR[first[i]]; Re = cR[last[i]]; dR = Re @ Rs.T; rot = float(np.degrees(np.arccos(np.clip((np.trace(dR) - 1) / 2, -1, 1)))); dc = float(np.linalg.norm(com[last[i], :2] - com[first[i], :2]))
            fs = face_id(-Rs[2, :]); fe = face_id(-Re[2, :]); self.face_end[i] = fe
            yaw = abs(float(np.degrees(np.arctan2(dR[1, 0], dR[0, 0]))))
            self.mode[i] = 4 if bool(e["lost"][i]) else (3 if fe != fs else (2 if yaw >= 15.0 else (1 if (dc >= 0.01 or rot >= 5.0) else 0)))
        print(f"data54: {n} episodes; physical losses {int(e['lost'].sum())} (endpoint lost {int(self.endpoint_lost.sum())}); modes {dict(zip(MODES, np.bincount(self.mode, minlength=N_MODES).tolist()))}; geom rows {int((np.abs(self.geom).sum(1) > 0).sum())}", flush=True)

    def build54(self, spec, dev, with_future=True):
        out = self.build52(spec, dev, with_future=with_future); meta = out["meta"]; ep = np.asarray(spec["ep"]); e = self.e; s = self.s; B = len(ep)
        R_d = meta["R_d"]; RF = meta["RF"]; T = e["T"][ep]; ta = e["t_acq"][ep]; t0 = np.asarray(spec["t0"]); td = np.asarray(spec["td"])
        raw = torch.as_tensor(self.prim[ep], device=dev).clone(); prog = np.clip((t0 - ta) / np.maximum(T - 1 - ta, 1), 0, 1); raw[:, 29] = torch.as_tensor(prog, device=dev, dtype=torch.float32); raw[:, 30] = torch.as_tensor((td > 0).astype(np.float32), device=dev)
        nominal = self.prim[ep][:, 8] < 0.5; raw[:, 31] = torch.as_tensor(nominal.astype(np.float32), device=dev); out["nominal"] = torch.as_tensor(nominal, device=dev)   # the edge flip has no nominal contract at planning time: its act tokens are dropped in training too
        out["prim"] = prim_tokens(raw, R_d, RF); out["geom"] = geom_tokens(torch.as_tensor(self.geom[ep], device=dev), R_d, RF)
        if with_future:
            last = torch.as_tensor(e["off"][ep] + T - 1); g = lambda k: s[k][last].to(dev); RFt = RF.transpose(1, 2); com_d = meta["com_d"]
            dcom = (RFt @ (g("com") - com_d)[..., None])[..., 0] / 0.1; rot6 = so3.rot6d(RFt @ (g("cR") @ R_d.transpose(1, 2)) @ RF)
            dur = torch.as_tensor(np.log1p(np.maximum(T - 1 - t0, 0)) / np.log(400.0), device=dev, dtype=torch.float32)[:, None]; spd = torch.stack([g("cv").norm(dim=-1) / 0.1, g("cw").norm(dim=-1)], -1)
            lost = torch.as_tensor(e["lost"][ep].astype(np.float32), device=dev)[:, None]; cont = (g("tok")[:, :, 0] > 0.5).float()
            out["term"] = torch.cat([dcom, rot6, dur, spd.clamp(0, 10), lost, cont], -1); out["face_end"] = torch.as_tensor(self.face_end[ep], device=dev); out["pmode"] = torch.as_tensor(self.mode[ep], device=dev)
        return out


# ---------------------------------------------------------------------------- model
class Member54(nn.Module):
    def __init__(self, d_in, h, depth, head):
        super().__init__(); L = [nn.Linear(d_in, h), nn.SiLU()]
        for _ in range(depth - 1):
            L += [nn.Linear(h, h), nn.SiLU()]
        self.trunk = nn.Sequential(*L); self.fut = nn.Linear(h, D_FUT); self.head = head
        if head == "term":
            self.term = nn.Linear(h, D_TERM)
        elif head == "mix":
            self.mode = nn.Linear(h, N_MODES); self.term = nn.Linear(h, N_MODES * D_TERM)
        elif head == "shared":
            self.mode = nn.Linear(h, N_MODES); self.dec = nn.Sequential(nn.Linear(h + N_MODES, h), nn.SiLU(), nn.Linear(h, D_TERM))

    def forward(self, x):
        z = self.trunk(x); out = dict(fut=self.fut(z))
        if self.head == "term":
            out["term"] = self.term(z)
        elif self.head == "mix":
            out["mode"] = self.mode(z); out["term_m"] = self.term(z).reshape(-1, N_MODES, D_TERM)
        elif self.head == "shared":
            out["mode"] = self.mode(z); out["term"] = self.dec(torch.cat([z, out["mode"].softmax(-1)], -1))
        return out


class Ens54(nn.Module):
    def __init__(self, n_members=5, h=512, depth=3, head="term", use_prim=True, use_geom=False, use_nominal=True, use_desc=True, score="term"):
        super().__init__(); self.cfg = dict(kind="ens54", n_members=n_members, h=h, depth=depth, head=head, use_prim=use_prim, use_geom=use_geom, use_nominal=use_nominal, use_desc=use_desc, score=score if head != "tick" else "window")
        d_in = D_BASE + (D_PRIM if use_prim else 0) + (D_GEOM if use_geom else 0); self.members = nn.ModuleList([Member54(d_in, h, depth, head) for _ in range(n_members)])

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    def flat(self, tok):
        B = tok["ctx"].shape[0]; c = self.cfg; desc = tok["desc"] if (c["use_desc"] and tok.get("desc") is not None) else torch.zeros(B, D_DESC, device=tok["ctx"].device)
        act = tok["act"] if c["use_nominal"] else torch.zeros_like(tok["act"])
        if c["use_nominal"] and tok.get("nominal") is not None:
            act = act * tok["nominal"].float()[:, None, None]
        parts = [tok["ctx"], tok["hist"].reshape(B, -1), tok["appr"].reshape(B, -1), act.reshape(B, -1), desc]
        if c["use_prim"]:
            parts.append(tok["prim"])
        if c["use_geom"]:
            parts.append(tok["geom"])
        return torch.cat(parts, -1)

    def forward(self, tok):
        x = self.flat(tok); B = x.shape[0]; outs = [m(x) for m in self.members]; res = dict(fut=torch.stack([o["fut"].reshape(B, N41, DIMS5["fut"]) for o in outs]))
        for k in ("term", "mode", "term_m"):
            if k in outs[0]:
                res[k] = torch.stack([o[k] for o in outs])
        return res

    def loss(self, tok, w_fut_pose=2.0, w_term=1.0, member_weights=None):
        """(M, B) per-member per-chunk loss: pose-weighted fut MSE [+ w_term x terminal loss (pose MSE x pose weight, duration / speed MSE, loss /
        end-contact BCE, 0.5 x support-face CE)] [+ 0.5 x mode CE]; member bootstrap weights (M, B) multiply it; returns the mean and parts."""
        P = self.forward(tok); y = tok["fut"][None]; w = torch.ones(DIMS5["fut"], device=y.device); w[:9] = w_fut_pose; l = (((P["fut"].float() - y) ** 2) * w).mean((2, 3)); parts = dict(fut=float(l.mean()), pose=float(((P["fut"].float() - y)[..., :9] ** 2).mean()), contact=float(((P["fut"].float() - y)[..., 24:75] ** 2).mean()))
        head = self.cfg["head"]
        if head != "tick":
            t = tok["term"].float(); fe = tok["face_end"]; mo = tok["pmode"]
            def term_loss(pt):
                pt = pt.float(); M_ = pt.shape[0]
                se = ((pt[..., :9] - t[None, :, :9]) ** 2).mean(-1) * w_fut_pose + ((pt[..., 9:12] - t[None, :, 9:12]) ** 2).mean(-1)
                bce = Fn.binary_cross_entropy_with_logits(pt[..., 12:16], t[None, :, 12:16].expand(M_, -1, -1), reduction="none").mean(-1)
                ce = Fn.cross_entropy(pt[..., 16:22].reshape(-1, 6), fe.repeat(M_), reduction="none").reshape(M_, -1)
                return se + bce + 0.5 * ce
            if head in ("term", "shared"):
                lt = term_loss(P["term"])
            else:
                M_, B_ = P["term_m"].shape[:2]; lt = term_loss(P["term_m"][torch.arange(M_, device=y.device)[:, None], torch.arange(B_, device=y.device)[None, :], mo[None, :].expand(M_, -1)])
            l = l + w_term * lt; parts["term"] = float(lt.mean())
            if head in ("mix", "shared"):
                M_ = P["mode"].shape[0]; lm = Fn.cross_entropy(P["mode"].float().reshape(-1, N_MODES), mo.repeat(M_), reduction="none").reshape(M_, -1); l = l + 0.5 * lm; parts["mode"] = float(lm.mean())
        if member_weights is not None:
            l = l * member_weights
        return l.mean(), parts


def rot6d_inv(x):
    """6D (first two columns) -> rotation matrix (Gram-Schmidt)."""
    a = x[..., 0:3]; b = x[..., 3:6]; c1 = Fn.normalize(a, dim=-1); b = b - (c1 * b).sum(-1, keepdim=True) * c1; c2 = Fn.normalize(b, dim=-1); c3 = torch.linalg.cross(c1, c2, dim=-1); return torch.stack([c1, c2, c3], -1)


def decode_term(pt, meta):
    """terminal head output (..., B, 22) -> world COM (..., B, 3), rotation (..., B, 3, 3), p_lost, face probs (6), end-contact probs (3), duration ticks."""
    RF = meta["RF"]; com_d = meta["com_d"]; R_d = meta["R_d"]
    dcom = (RF @ (pt[..., 0:3] * 0.1)[..., None])[..., 0] + com_d; Rr = rot6d_inv(pt[..., 3:9].float())
    Rw = RF @ Rr @ RF.transpose(-1, -2) @ R_d
    return dict(com=dcom, R=Rw, p_lost=torch.sigmoid(pt[..., 12]), face=pt[..., 16:22].softmax(-1), cont=torch.sigmoid(pt[..., 13:16]), dur=torch.expm1(pt[..., 9].clamp(-1, 2) * np.log(400.0)))


def save(model, path, extra=None, name="ens.pt"):
    import os
    path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / (name + ".tmp"); torch.save(dict(cfg=model.cfg, net={k: v.cpu() for k, v in model.state_dict().items()}, extra=extra or {}), tmp); os.replace(tmp, path / name)


def load(path, dev="cpu", name="best.pt"):
    p = Path(path); f = p / name if p.is_dir() else p; d = torch.load(f, map_location="cpu", weights_only=False); c = dict(d["cfg"]); c.pop("kind", None)
    m = Ens54(**c); m.load_state_dict(d["net"]); m.to(dev).eval(); m.extra = d.get("extra", {}); return m


# ---------------------------------------------------------------------------- MPC predictor
class Predictor54:
    """Ens54 behind the mpc54 interface: candidates at one decision state -> predicted COM / rotation / p_lost / spread at the model's scoring
    horizon (settled end for score 'term', 40-tick window end for 'window'); for head 'mix' also per-mode predictions and probabilities, and for the
    risk variants the per-member predictions. Candidates without a nominal contract (edge flip) are scored from the primitive tokens alone."""

    def __init__(self, path, dev="cpu", ckpt="best.pt", score=None):
        self.path = str(path); self.ckpt = ckpt; self.dev = dev; self.model = load(path, dev, ckpt); self.lat = []; c = self.model.cfg
        if score is not None:
            c["score"] = score
        self.needs_nominal = bool(c["use_nominal"] and not c["use_prim"]); self.horizon = c["score"]

    @torch.no_grad()
    def __call__(self, ctx):
        import time
        from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5
        t_ = time.time(); st = ctx["st"]; K = st["com"].shape[0]; dev = self.dev
        tok = C5.build_tokens5(st, ctx["A"], np.full(K, H41), ctx["hraw"], np.full(K, ctx["edge_y"], float), dev); tok = M5.prepare5(tok, dev); tok["desc"] = torch.as_tensor(np.asarray(ctx["desc"], np.float32), device=dev)
        for k in ("ctx", "hist", "appr", "act"):
            tok[k] = tok[k].clamp(-8.0, 8.0)
        nom = np.asarray(ctx["nominal"], bool); meta = tok["meta"]
        raw = torch.as_tensor(np.stack([prim_raw(u, 0.0, False, bool(n)) for u, n in zip(ctx["cands"], nom)]), device=dev); tok["prim"] = prim_tokens(raw, meta["R_d"], meta["RF"]).clamp(-8, 8); tok["nominal"] = torch.as_tensor(nom, device=dev)
        if self.model.cfg["use_geom"]:
            g = np.stack([geom_raw(u, ctx["m"]["p"], ctx["m"]["q"], ctx["obj"], ctx["bx"], ctx["dnow"], ctx["com_b"]) for u in ctx["cands"]]); tok["geom"] = geom_tokens(torch.as_tensor(g, device=dev), meta["R_d"], meta["RF"]).clamp(-8, 8)
        P = self.model(tok); c = self.model.cfg; out = {}
        if c["score"] == "window" or c["head"] == "tick":
            S = P["fut"].float(); N = S.shape[0]; com = []; Rm = []
            for i in range(N):
                c_, R_ = C5.decode_future(S[i], meta); com.append(c_[:, -1]); Rm.append(R_[:, -1])
            com = torch.stack(com); Rm = torch.stack(Rm); lost = (S[:, :, -1, 79] > 0).float().mean(0)
        elif c["head"] == "mix":
            pm = P["mode"].float().softmax(-1); dt = decode_term(P["term_m"].float(), dict(RF=meta["RF"][:, None], com_d=meta["com_d"][:, None], R_d=meta["R_d"][:, None]))
            pmm = pm.mean(0); k_star = pmm.argmax(-1); com = dt["com"][:, torch.arange(K), k_star]; Rm = dt["R"][:, torch.arange(K), k_star]; lost = (pm * dt["p_lost"]).sum(-1).mean(0)
            out["modes"] = dict(prob=pmm.cpu().numpy(), com=dt["com"].mean(0).cpu().numpy(), R=so3.mean_rotation(dt["R"], 0).cpu().numpy())
        else:
            dt = decode_term(P["term"].float(), meta); com = dt["com"]; Rm = dt["R"]; lost = dt["p_lost"].mean(0)
            if "mode" in P:
                out["mode_prob"] = P["mode"].float().softmax(-1).mean(0).cpu().numpy()
        if getattr(self, "calib", None) is not None:
            pl_ = lost.clamp(1e-4, 1 - 1e-4); lost = torch.sigmoid(self.calib[0] * torch.log(pl_ / (1 - pl_)) + self.calib[1])
        Rmean = so3.mean_rotation(Rm, 0); self.lat.append(time.time() - t_)
        out.update(com=com.mean(0).cpu().numpy(), R=Rmean.cpu().numpy(), p_lost=lost.cpu().numpy(), spread=torch.rad2deg(so3.geodesic(Rm, Rmean[None].expand_as(Rm))).mean(0).cpu().numpy(), members=dict(com=com.cpu().numpy(), R=Rm.cpu().numpy()))
        return out
