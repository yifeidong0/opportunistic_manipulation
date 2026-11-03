"""Phase 2.9 outcome model. Not the world model: one forward pass from the object's geometry at contact, the proposal's parameters and the fixture relation to the settled result of the primitive.
What changes against Phase 2.8 (models/pom28.py): the label is the pose after the tool has left and the object has settled; an outcome is two-sided, because a push either leaves the object on its support or tips it, and a single regression lands between the two. So there are two rotation heads, one for each case, and a tip probability that mixes them. Any number of boxes enters through per-point nearest fixture points, with no slots and no box identity.
Outputs (interaction frame F): rv stay, dp stay, moved, fixture contact, log force, follow, trust, rv tip, dp tip, tip logit, lost logit.
  python -m opportunistic_play.models.om29 --roots results/oplay29/play/f --out results/oplay29/om/o1"""
from __future__ import annotations

import argparse, json, os, time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as Fn
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import dump_json, split_file, wxyz_to_R
from opportunistic_play.envs.fixtures import boxes, nearest_point
from opportunistic_play.models import pom28
from opportunistic_play.models.pom28 import N_PRIM, POM, POMNet, Y_SCALE, decode_rv, features
from opportunistic_play.models.wm28 import K_FIX, object_tables, tool_tables

N_Y = 19
D_FIX = 12
TIP_DEG = 25.0


def fix_set(O_w, N_w, com, Rf, fx):
    """K_FIX object points nearest to any box: point, normal, vector to the box, distance, height of the box point, box top. Zero without a box."""
    sf = np.zeros((K_FIX, D_FIX), np.float32); B = boxes(fx)
    if not B:
        return sf
    P = O_w + com; q, d = nearest_point(P, B); i = np.argsort(d)[:K_FIX]; dv = q - P; top = np.zeros(len(i))
    for b in B:
        c = np.asarray(b["center"], float); h = np.asarray(b["half"], float); m = nearest_point(P[i], b)[1] <= d[i] + 1e-9; top = np.where(m, c[2] + h[2], top)
    sf[:] = np.concatenate([(O_w[i] @ Rf.T) / 0.1, N_w[i] @ Rf.T, (dv[i] @ Rf.T) / 0.05, np.minimum(d[i], 0.15)[:, None] / 0.05, q[i, 2:3] / 0.05, top[:, None] / 0.05], 1)
    return sf


def aabb(b):
    """World-aligned box around a turned box, what the quasi-static input reads."""
    y = float(b.get("yaw", 0.0)); h = np.asarray(b["half"], float); c, s = abs(np.cos(y)), abs(np.sin(y)); return np.asarray(b["center"], float), np.array([c * h[0] + s * h[1], s * h[0] + c * h[1], h[2]])


def features29(To, Tt, Rc, com, th, pre_p, pre_R, fx):
    """Same primitive vector as Phase 2.8; the fixture set replaces the single box. The quasi-static input reads the box nearest to the object."""
    B = boxes(fx); fc = fh = None
    if B:
        P = Rc.apply(To["pts"]) + com; b = min(B, key=lambda x: float(nearest_point(P, x)[1].min())); fc, fh = aabb(b)
    prim, so, st, _, az = features(To, Tt, Rc, com, th, pre_p, pre_R, fc, fh); c, s = np.cos(az), np.sin(az); Rf = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])
    return prim, so, st, fix_set(Rc.apply(To["pts"]), Rc.apply(To["nor"]), com, Rf, B).astype(np.float32), az


def qinput(P, SO, g):
    """Goal-head input: primitive vector, required rotation, and the tipping lever of this contact read from the same tensors. F's x is the push direction, so the support edge the object would tip over is the largest support x. Lever ratio = friction times contact height over that distance; a contact tips the object before it slides when this exceeds 1. Alignment = how far the required rotation's axis agrees with this tip's axis (+y of F). Geometry only."""
    z = SO[..., 7]; lo = z.min(-1, keepdim=True).values; sup = (z < lo + 0.04).float(); w = ((SO[..., 0] * sup - 9.0 * (1 - sup)).max(-1).values * 0.1).clamp_min(0.003); h = ((P[..., 42] + P[..., 24]) * 0.1).clamp_min(0.0); gh = g[..., :2].norm(dim=-1).clamp_min(1e-4); return torch.cat([P, g, torch.stack([(0.6 * h / w).clamp_max(10.0) / 3.0, w / 0.05, h / 0.1, g[..., 1] / gh, gh], -1)], -1)


def mirror29(P, SO, ST, SF, Y):
    P, SO, ST, _, Yb = pom28.mirror(P, SO, ST, SF[..., :10], Y[..., :11]); SF = SF.clone(); SF[..., [1, 4, 7]] *= -1; Y = Y.clone(); Y[..., :11] = Yb; Y[..., [11, 13, 15]] *= -1
    return P, SO, ST, SF, Y


class OM29:
    is_om29 = True

    def __init__(self, M=5, width=768, depth=3, pw=64):
        self.cfg = dict(kind="om29", M=M, width=width, depth=depth, pw=pw); self.net = POMNet(M, width, depth, pw, N_PRIM, N_Y, d_fix=D_FIX); self.Tobj = {}; self.Ttool = {}; self.q = None

    def tables(self, obj, tool):
        k = getattr(obj, "name", "o")
        if k not in self.Tobj:
            self.Tobj[k] = object_tables(obj)
        if tool not in self.Ttool:
            self.Ttool[tool] = tool_tables(tool)
        return self.Tobj[k], self.Ttool[tool]

    @torch.no_grad()
    def predict(self, obj, tool, Rc, com, thetas, pres, fx, R_goal=None):
        """World-frame outcome per member: dict of rv_stay, dp_stay, rv_tip, dp_tip (M,K,3), p_move, p_tip, p_lost (M,K), force (K). With R_goal and a trained goal head also e_q (M,K, deg) and p_reach (M,K)."""
        To, Tt = self.tables(obj, tool); F = [features29(To, Tt, Rc, com, th, p, Rp, fx) for th, (p, Rp) in zip(thetas, pres)]; self.net.eval(); M = self.net.M
        t = lambda i: torch.as_tensor(np.stack([f[i] for f in F]))[None].repeat(M, *([1] * (2 if i == 0 else 3))); Pt = t(0); yt = self.net(Pt, t(1), t(2), t(3)); rv_F = decode_rv(yt[..., :11], Pt).numpy(); y = yt.numpy(); az = np.array([f[4] for f in F]); c, s = np.cos(az), np.sin(az)
        toW = lambda v: np.stack([c * v[..., 0] - s * v[..., 1], s * v[..., 0] + c * v[..., 1], v[..., 2]], -1); sg = lambda x: 1 / (1 + np.exp(-x))
        out = dict(rv_stay=toW(rv_F), dp_stay=toW(y[..., 3:6] * Y_SCALE[3:6]), rv_tip=toW(y[..., 11:14] * 2.0), dp_tip=toW(y[..., 14:17] * 0.1), p_move=sg(y[..., 6]), p_tip=sg(y[..., 17]), p_lost=sg(y[..., 18]), p_env=sg(y[..., 7].mean(0)), force=np.expm1(np.clip(y[..., 8].mean(0), 0, 6)))
        if R_goal is not None and self.q is not None:
            rq = (R_goal * Rc.inv()).as_rotvec(); g = torch.as_tensor(np.stack([c * rq[0] + s * rq[1], -s * rq[0] + c * rq[1], np.full(len(c), rq[2]), np.full(len(c), np.linalg.norm(rq))], 1), dtype=torch.float32)[None].repeat(M, 1, 1); self.q.eval(); yq = self.q(qinput(Pt, t(1), g) if self.cfg.get("q_phys") else torch.cat([Pt, g], -1), t(1), t(2), t(3)).numpy(); out["e_q"] = np.maximum(yq[..., 0], 0.0) * 60.0; out["p_reach"] = sg(yq[..., 1])
        return out

    def save(self, path):
        path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / "om.pt.tmp"; torch.save(dict(cfg=self.cfg, net={k: v.cpu() for k, v in self.net.state_dict().items()}, q=({k: v.cpu() for k, v in self.q.state_dict().items()} if self.q is not None else None)), tmp); tmp.replace(path / "om.pt"); (path / "config.json").write_text(json.dumps(self.cfg))

    @classmethod
    def load(cls, path):
        d = torch.load(Path(path) / "om.pt", map_location="cpu", weights_only=False); c = d["cfg"]; o = cls(c["M"], c["width"], c["depth"], c["pw"]); o.cfg = c; o.net.load_state_dict(d["net"])
        if d.get("q") is not None:
            o.q = POMNet(c["M"], c.get("q_width", c["width"]), c["depth"], c["pw"], N_PRIM + (9 if c.get("q_phys") else 4), 2, d_fix=D_FIX); o.q.load_state_dict(d["q"])
        return o


# ---------------------------------------------------------------------- data
def _dir_features(a):
    """Features of one dataset directory, cached next to the records; refreshed when more records exist. Power loss: the cache is written atomically."""
    from opportunistic_play.objects import ObjectModel
    d, cache_root = a; d = Path(d); idx = json.loads((d / "index.json").read_text()); spec = idx["manifest"]["object_spec"]; obj = ObjectModel.from_spec(spec); To = object_tables(obj); ck = Path(cache_root) / f"{d.parent.parent.parent.name}__{d.parent.parent.name}__{d.parent.name}.npz"; files = sorted(d.glob("rec_*.json")); n_files = len(files)
    if ck.exists():
        z = np.load(ck, allow_pickle=True)
        if int(z["n_files"]) == n_files:
            return str(ck)
    rows = {k: [] for k in ("P", "SO", "ST", "SF", "Y", "G", "AZ", "Q0", "QG", "RS")}; eff = None
    for f in files:
        sc = json.loads((d / "index.json").read_text())["scenes"][int(f.stem.split("_")[1])] if f.stem.split("_")[1].isdigit() else None
        fx = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]] if sc else []
        for r in json.loads(f.read_text()):
            g = r["graph"]; e = r["effect"]; eff = r["eff"]; Tt = tool_tables(eff) if eff not in _TT else _TT[eff]; _TT[eff] = Tt; Rc = wxyz_to_R(g["q0"]); R2 = wxyz_to_R(g["q2"]); com0 = np.asarray(g["p0"]) + Rc.apply(To["com"]); com2 = np.asarray(g["p2"]) + R2.apply(To["com"]); th = {k: (np.asarray(v) if isinstance(v, list) else v) for k, v in r["theta"].items()}
            pr, so, st, sf, az = features29(To, Tt, Rc, com0, th, g["pre_p"], wxyz_to_R(g["pre_q"]), fx); rv = (R2 * Rc.inv()).as_rotvec(); dp = com2 - com0; c, s = np.cos(az), np.sin(az); Rf = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]); tip = float(e["tilt_settled"] > TIP_DEG); mv = float(np.linalg.norm(rv) > np.radians(3) or np.linalg.norm(dp) > 0.005); lost = float(r.get("reason") is not None)
            rows["P"].append(pr); rows["SO"].append(so); rows["ST"].append(st); rows["SF"].append(sf); rows["Y"].append(np.concatenate([Rf @ rv, Rf @ dp, [mv, float(e["env"]), np.log1p(e["force"]), 0.0, 0.0], Rf @ rv, Rf @ dp, [tip, lost]]).astype(np.float32)); rows["G"].append(f"{d}|{r['group']}"); rows["AZ"].append(az); rows["Q0"].append(g["q0"]); rows["QG"].append(g["q_goal"]); rows["RS"].append(g["q2"])
    out = {k: (np.array(v) if k == "G" else np.asarray(v, np.float32)) for k, v in rows.items() if len(v)}
    tmp = str(ck) + ".tmp.npz"; np.savez(tmp, n_files=n_files, obj=d.parent.parent.name, **out); os.replace(tmp, ck); return str(ck)


_TT = {}


def load_all(roots, cache, procs=6, objects=None):
    import multiprocessing as mp
    sp = json.loads(split_file().read_text()); sealed = set(sp["test"]) | set(sp.get("dev_exposed", [])); dirs = sorted(p.parent for r in roots for p in Path(r).glob("*/*/ds/index.json")); dirs = [d for d in dirs if d.parent.parent.name not in sealed and (objects is None or d.parent.parent.name in objects)]
    assert not any(d.parent.parent.name in sealed for d in dirs); Path(cache).mkdir(parents=True, exist_ok=True)
    with mp.get_context("spawn").Pool(procs) as p:
        F = p.map(_dir_features, [(str(d), cache) for d in dirs], chunksize=1)
    Z = [np.load(f, allow_pickle=True) for f in F]; Z = [z for z in Z if "P" in z]; data = {k: np.concatenate([z[k] for z in Z]) for k in ("P", "SO", "ST", "SF", "Y", "AZ", "Q0", "QG", "RS")}; G = np.concatenate([z["G"] for z in Z]); obj = np.concatenate([np.full(len(z["P"]), str(z["obj"])) for z in Z]); print(len(G), "records", len(Z), "datasets", "tips", int(data["Y"][:, 17].sum()), flush=True); return data, G, obj


def group_goals(data, G, rng, n_hind=2):
    """Decision states: proposals simulated from one saved state. Goals: the intention drawn in play, plus settled poses that proposals of this state really reached (hindsight), which is where the tips are. Returns list of (row indices, goal rotvec in each row's frame F, true error rad per row)."""
    from collections import defaultdict
    gr = defaultdict(list)
    for i, g in enumerate(G):
        gr[g].append(i)
    out = []; c = np.cos(data["AZ"]); s = np.sin(data["AZ"]); RS = data["RS"]; Q0 = data["Q0"]; QG = data["QG"]; tip = data["Y"][:, 17] > 0.5
    for g, I in gr.items():
        I = np.asarray(I)
        if len(I) < 4:
            continue
        cand = [QG[I[0]]]; tips = I[tip[I]]
        if len(tips):
            cand += [RS[j] for j in rng.choice(tips, min(n_hind, len(tips)), replace=False)]
        else:
            cand += [RS[int(rng.choice(I))]]
        R0 = R.from_quat(Q0[I[0]][[1, 2, 3, 0]]); R2 = R.from_quat(RS[I][:, [1, 2, 3, 0]])
        for q in cand:
            Rg = R.from_quat(np.asarray(q)[[1, 2, 3, 0]]); rq = (Rg * R0.inv()).as_rotvec(); et = (Rg * R2.inv()).magnitude(); ci, si = c[I], s[I]; out.append((I, np.stack([ci * rq[0] + si * rq[1], -si * rq[0] + ci * rq[1], np.full(len(I), rq[2])], 1).astype(np.float32), et.astype(np.float32)))
    return out


def expected_error(y, Pt, req):
    """Expected remaining rotation of the settled outcome (rad): tip with its rotation; otherwise the stay rotation if it moves, or no change."""
    rs = decode_rv(y[..., :11], Pt); rt = y[..., 11:14] * 2.0; pm = torch.sigmoid(y[..., 6]); pt = torch.sigmoid(y[..., 17]); e0 = req.norm(dim=-1); es = (req - rs).norm(dim=-1); et = (req - rt).norm(dim=-1); return pt * et + (1 - pt) * (pm * es + (1 - pm) * e0)


def train(data, G, obj, out, steps=20000, M=5, width=768, batch=256, lr=1e-3, device="cuda", seed=0, w_rank=0.5, tau=0.2, holdout=(), max_rows=None):
    torch.manual_seed(seed); rng = np.random.default_rng(seed); n = len(G); import hashlib
    h = np.array([int(hashlib.sha256(g.encode()).hexdigest(), 16) % 10 == 0 for g in np.unique(G)]); u_, inv = np.unique(G, return_inverse=True); val = h[inv]; val_o = np.isin(obj, list(holdout)); tr = ~val & ~val_o
    if max_rows is not None:                                                  # matched-count ablation: whole decision states, hashed order
        o_ = np.argsort(np.array([hashlib.sha256((g + "m").encode()).hexdigest() for g in u_])); keep = np.zeros(len(u_), bool); cum = np.cumsum(np.bincount(inv[tr], minlength=len(u_))[o_]); keep[o_[cum <= max_rows]] = True; tr = tr & keep[inv]
    T = {k: torch.as_tensor(data[k], device=device) for k in ("P", "SO", "ST", "SF", "Y")}; om = OM29(M, width); om.net.to(device); opt = torch.optim.Adam(om.net.parameters(), lr=lr, weight_decay=1e-4); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps); ys = torch.as_tensor(Y_SCALE, device=device); idx = np.where(tr)[0]; Y = data["Y"]; tip = Y[:, 17] > 0.5; big = np.linalg.norm(Y[:, :3], axis=1) > 0.35; w = np.ones(n); w[big] = 3.0; w[tip] = 12.0; p = w[idx] / w[idx].sum(); pos = torch.tensor(float(np.clip((1 - tip[idx].mean()) / max(tip[idx].mean(), 1e-4), 1.0, 10.0)), device=device) / max(w[tip].max() / 3.0, 1.0) * 1.0
    goals = group_goals(data, G, rng); gv = [g for g in goals if tr[g[0][0]]]; gval = [g for g in goals if val[g[0][0]]]; print("states", len(gv), "val", len(gval), "rows", len(idx), "tips", int(tip[idx].sum()), flush=True)
    def loss(y, Yt, Pt):
        mv = Yt[..., 6] > 0.5; ti = Yt[..., 17] > 0.5; st = mv & ~ti; rv = decode_rv(y[..., :11], Pt); L = 0.5 * Fn.binary_cross_entropy_with_logits(y[..., 6:8], Yt[..., 6:8]) + 0.05 * Fn.smooth_l1_loss(y[..., 8], Yt[..., 8]) + Fn.binary_cross_entropy_with_logits(y[..., 17], Yt[..., 17]) + 0.3 * Fn.binary_cross_entropy_with_logits(y[..., 18], Yt[..., 18])
        if st.any():
            L = L + Fn.smooth_l1_loss(rv[st] / ys[:3], Yt[..., :3][st] / ys[:3], beta=0.2) + Fn.smooth_l1_loss(y[..., 3:6][st], (Yt[..., 3:6] / ys[3:6])[st], beta=0.2)
        if ti.any():
            L = L + Fn.smooth_l1_loss(y[..., 11:14][ti], Yt[..., 11:14][ti] / 2.0, beta=0.1) * 3 + Fn.smooth_l1_loss(y[..., 14:17][ti], Yt[..., 14:17][ti] / 0.1, beta=0.2)
        return L
    @torch.no_grad()
    def forward_all(I):
        om.net.eval(); O = []
        for b in np.array_split(I, max(1, len(I) // 1024)):
            bt = torch.as_tensor(b, device=device); t = lambda k: T[k][bt][None].repeat(M, *([1] * T[k][bt].dim())); P_ = t("P"); O.append((om.net(P_, t("SO"), t("ST"), t("SF"))).mean(0).cpu())
        return torch.cat(O)
    @torch.no_grad()
    def ev():
        I = np.where(val)[0]
        if not len(I):
            return {}
        y = forward_all(I); Yt = Y[I]; pt = torch.sigmoid(y[:, 17]).numpy(); t_ = Yt[:, 17] > 0.5; ord_ = np.argsort(-pt); k = max(1, int(t_.sum())); prec = float(t_[ord_[:k]].mean()); idxv = {int(i): j for j, i in enumerate(I)}; rg = []; rn = []; rgt = []; rnt = []
        for (A, gq, et) in gval[:6000]:
            J = np.array([idxv[int(a)] for a in A]); Pt = torch.as_tensor(data["P"][A]); e = expected_error(y[J], Pt, torch.as_tensor(gq)).numpy(); pick = int(np.argmin(e)); (rgt if (et[pick] * 0 == 0 and np.degrees(np.linalg.norm(gq[0, :2])) > 25) else rg).append(float(np.degrees(et[pick] - et.min()))); (rnt if np.degrees(np.linalg.norm(gq[0, :2])) > 25 else rn).append(float(np.degrees(et.mean() - et.min())))
        Rp = decode_rv(y[:, :11], torch.as_tensor(data["P"][I])).numpy(); Rt = y[:, 11:14].numpy() * 2.0; bad = t_; e_t = float(np.degrees(np.linalg.norm(Rt[bad] - Yt[bad, 11:14], axis=1)).mean()) if bad.any() else None; base_t = float(np.degrees(np.linalg.norm(Yt[bad, 11:14], axis=1)).mean()) if bad.any() else None
        return dict(n=len(I), tips=int(t_.sum()), tip_prec_at_k=prec, base_rate=float(t_.mean()), regret_yaw=float(np.mean(rg)) if rg else None, random_yaw=float(np.mean(rn)) if rn else None, regret_tilt=float(np.mean(rgt)) if rgt else None, random_tilt=float(np.mean(rnt)) if rnt else None, n_tilt=len(rgt), tip_rot_err=e_t, tip_rot_base=base_t, moved_acc=float(((torch.sigmoid(y[:, 6]).numpy() > 0.5) == (Yt[:, 6] > 0.5)).mean()))
    t0 = time.time(); log = []; gs_tr = [g for g in gv if len(g[0]) >= 6]
    for it in range(steps):
        om.net.train(); b = rng.choice(idx, (M, batch), p=p); bt = torch.as_tensor(b, device=device); Pb, SOb, STb, SFb, Yb = T["P"][bt], T["SO"][bt], T["ST"][bt], T["SF"][bt], T["Y"][bt]
        if it % 2:
            Pb, SOb, STb, SFb, Yb = mirror29(Pb, SOb, STb, SFb, Yb)
        y = om.net(Pb, SOb, STb, SFb); L = loss(y, Yb, Pb)
        if w_rank > 0 and gs_tr:                                              # proposals of one state: expected errors must rank like the true ones
            pick = rng.choice(len(gs_tr), 24); Bx = []; Gq = []; Et = []
            for j in pick:
                A, gq, et = gs_tr[int(j)]; s_ = rng.integers(0, len(A), 8); Bx.append(A[s_]); Gq.append(gq[s_]); Et.append(et[s_])
            bt = torch.as_tensor(np.tile(np.concatenate(Bx), (M, 1)), device=device); Pg = T["P"][bt]; yg = om.net(Pg, T["SO"][bt], T["ST"][bt], T["SF"][bt]); gq = torch.as_tensor(np.concatenate(Gq), device=device)[None].repeat(M, 1, 1); et = torch.as_tensor(np.stack(Et), device=device); eh = expected_error(yg, Pg, gq).reshape(M, 24, 8); L = L + w_rank * -(Fn.softmax(-et[None] / tau, -1) * Fn.log_softmax(-eh / tau, -1)).sum(-1).mean()
        opt.zero_grad(set_to_none=True); L.backward(); torch.nn.utils.clip_grad_norm_(om.net.parameters(), 5.0); opt.step(); sch.step()
        if it % 2000 == 0 or it == steps - 1:
            rec = dict(it=it, loss=float(L), t=round(time.time() - t0), val=ev()); log.append(rec); print(json.dumps(rec), flush=True); om.save(out); dump_json(dict(log=log, n=n, steps=steps, it=it), Path(out) / "metrics.json")
    om.net.cpu(); om.save(out); dump_json(dict(log=log, n=n, steps=steps, finished=True), Path(out) / "metrics.json"); return om


def train_q(data, G, obj, out, steps=20000, M=5, width=768, device="cuda", seed=0, tau=0.2, lr=1e-3, base=None, max_rows=None):
    """Goal head: for a proposal and a required rotation, the settled error and the chance of ending within 30 deg. Hindsight goals (settled poses really reached from the same state, with a small yaw shift) give every state tilt goals; one regression cannot do this, since the outcome of a push is several separate modes and the goal picks one of them."""
    import hashlib
    from opportunistic_play.models import so3
    torch.manual_seed(seed); rng = np.random.default_rng(seed); u_, inv = np.unique(G, return_inverse=True); h = np.array([int(hashlib.sha256(g.encode()).hexdigest(), 16) % 10 == 0 for g in u_]); val = h[inv]
    M_ = {}
    for i, g in enumerate(inv):
        M_.setdefault(int(g), []).append(i)
    Gr = [np.asarray(v) for v in M_.values() if len(v) >= 4]; GT = [g for g in Gr if not val[g[0]]]; GV = [g for g in Gr if val[g[0]]]
    if max_rows is not None:
        o_ = np.argsort([hashlib.sha256(str(int(g[0])).encode()).hexdigest() for g in GT]); c_ = np.cumsum([len(GT[i]) for i in o_]); GT = [GT[i] for i in o_[c_ <= max_rows]]
    print("q states", len(GT), len(GV), flush=True); T = {k: torch.as_tensor(data[k], device=device) for k in ("P", "SO", "ST", "SF")}; R2 = torch.as_tensor(R.from_quat(data["RS"][:, [1, 2, 3, 0]]).as_matrix(), dtype=torch.float32, device=device); R0 = torch.as_tensor(R.from_quat(data["Q0"][:, [1, 2, 3, 0]]).as_matrix(), dtype=torch.float32, device=device); Az = torch.as_tensor(data["AZ"], device=device); RI = torch.as_tensor(R.from_quat(data["QG"][:, [1, 2, 3, 0]]).as_matrix(), dtype=torch.float32, device=device); Tip = data["Y"][:, 17] > 0.5
    q = POMNet(M, width, 3, 64, N_PRIM + 9, 2, d_fix=D_FIX); q.to(device); opt = torch.optim.Adam(q.parameters(), lr=lr, weight_decay=1e-4); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps); NG, NM = 32, 8
    def goal_rows(gs):
        """For each group: NM members and one goal. Returns rows (NG*NM), goal input, true error rad."""
        rows = []; Rg = []
        for g in gs:
            mem = g[rng.integers(0, len(g), NM)]; ti = g[Tip[g]]; u = rng.random(); j = -1
            if u < 0.3 and len(ti):                                           # a tip that really happened from here
                j = int(rng.choice(ti))
            elif u < 0.45:                                                    # any pose reached from here
                j = int(rng.choice(g))
            if j >= 0:
                G_ = R2[j]; d = float(rng.normal(0, 0.35))
            elif u < 0.8:                                                     # far yaw goal: no proposal reaches it, the ranking is about progress
                G_ = R0[int(g[0])]; d = float(rng.choice([-1.0, 1.0]) * rng.uniform(0.5, np.pi))
            else:                                                             # sampling intention, mostly a far tilt
                G_ = RI[int(g[0])]; d = 0.0
            c, s = float(np.cos(d)), float(np.sin(d)); Rz = torch.tensor([[c, -s, 0], [s, c, 0], [0, 0, 1.0]], device=device, dtype=torch.float32); rows.append(mem); Rg.append(Rz @ G_)
            if j >= 0 and j not in mem:
                rows[-1] = rows[-1].copy(); rows[-1][0] = j
        rows = np.concatenate(rows); Rg = torch.stack(Rg).repeat_interleave(NM, 0); bt = torch.as_tensor(rows, device=device); rq = so3.log(Rg @ R0[bt].transpose(1, 2)); c, s = torch.cos(Az[bt]), torch.sin(Az[bt]); gi = torch.stack([c * rq[:, 0] + s * rq[:, 1], -s * rq[:, 0] + c * rq[:, 1], rq[:, 2], rq.norm(dim=-1)], 1); et = so3.geodesic(Rg, R2[bt]); return bt, gi, et
    @torch.no_grad()
    def ev():
        q.eval(); res = dict(yaw=[[], []], tilt=[[], []]); rng2 = np.random.default_rng(1); st = rng.bit_generator.state; rng.bit_generator.state = rng2.bit_generator.state
        for b in np.array_split(np.arange(min(len(GV), 1600)), 20):
            gs = [GV[i] for i in b]
            if not gs:
                continue
            bt, gi, et = goal_rows(gs); Pq = qinput(T["P"][bt], T["SO"][bt], gi)[None].repeat(M, 1, 1); y = q(Pq, T["SO"][bt][None].repeat(M, 1, 1, 1), T["ST"][bt][None].repeat(M, 1, 1, 1), T["SF"][bt][None].repeat(M, 1, 1, 1)).mean(0); e = y[:, 0].reshape(len(gs), NM); et_ = et.reshape(len(gs), NM); pick = e.argmin(1); ar = torch.arange(len(gs), device=device); rg = (et_[ar, pick] - et_.min(1).values); tilt_ = gi[::NM, :2].norm(dim=-1) > 0.45
            for i in range(len(gs)):
                k = "tilt" if bool(tilt_[i]) else "yaw"; res[k][0].append(float(rg[i]))
                if float(et_[i].min()) < 0.5236:
                    res[k][1].append(float(et_[i, pick[i]]) < 0.5236)
        rng.bit_generator.state = st; return {k: dict(n=len(v[0]), regret=round(float(np.degrees(np.mean(v[0]))), 1) if v[0] else None, reach=round(float(np.mean(v[1])), 3) if v[1] else None) for k, v in res.items()}
    t0 = time.time(); log = []
    for it in range(steps):
        q.train(); bts = []; L = 0.0; gs = [GT[int(i)] for i in rng.integers(0, len(GT), NG * M)]; bt, gi, et = goal_rows(gs); B = NG * NM; bt = bt.reshape(M, B); gi = gi.reshape(M, B, 4); et = et.reshape(M, B); Pb = T["P"][bt]; SOb, STb, SFb = T["SO"][bt], T["ST"][bt], T["SF"][bt]
        if it % 2:
            Yd = torch.zeros(M, B, N_Y, device=device); Pb, SOb, STb, SFb, _ = mirror29(Pb, SOb, STb, SFb, Yd); gi = gi.clone(); gi[..., [0, 2]] *= -1
        Pb = qinput(Pb, SOb, gi)
        y = q(Pb, SOb, STb, SFb); e = y[..., 0] * 1.0; tgt = et / np.radians(60.0); L = Fn.smooth_l1_loss(e, tgt, beta=0.25) + 0.5 * Fn.binary_cross_entropy_with_logits(y[..., 1], (et < 0.5236).float()); eh = e.reshape(M, NG, NM); et2 = et.reshape(M, NG, NM); L = L + 0.5 * -(Fn.softmax(-et2 / tau, -1) * Fn.log_softmax(-eh / (tau / 1.05), -1)).sum(-1).mean()
        opt.zero_grad(set_to_none=True); L.backward(); torch.nn.utils.clip_grad_norm_(q.parameters(), 5.0); opt.step(); sch.step()
        if it % 2000 == 0 or it == steps - 1:
            rec = dict(it=it, loss=float(L), t=round(time.time() - t0), val=ev()); log.append(rec); print(json.dumps(rec), flush=True)
    om = base or OM29.load(out); om.q = q.cpu(); om.cfg["q_width"] = width; om.cfg["q_phys"] = True; om.save(out); dump_json(dict(log=log, steps=steps), Path(out) / "q_metrics.json"); return om


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--q-steps", dest="q_steps", type=int, default=20000); ap.add_argument("--q-only", dest="q_only", action="store_true"); ap.add_argument("--steps", type=int, default=20000); ap.add_argument("--width", type=int, default=768); ap.add_argument("--members", type=int, default=5); ap.add_argument("--w-rank", type=float, default=0.5); ap.add_argument("--cache", default="results/oplay29/om/cache"); ap.add_argument("--procs", type=int, default=6); ap.add_argument("--max-rows", type=int, default=None)
    a = ap.parse_args(); data, G, obj = load_all(a.roots, a.cache, a.procs); dv = os.environ.get("OPLAY_DEVICE", "cpu")
    if str(os.environ.get("OPLAY_DEVICE", "cpu")).startswith("cuda") and torch.cuda.is_available():                    # leave GPU memory to the desktop: a full GPU stalls other programs
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("OPLAY_GPU_FRACTION", "0.55")))
    if not a.q_only:
        train(data, G, obj, a.out, a.steps, a.members, a.width, device=dv, w_rank=a.w_rank, max_rows=a.max_rows)
    if a.q_steps > 0:
        train_q(data, G, obj, a.out, a.q_steps, a.members, a.width, device=dv, max_rows=a.max_rows)
    dump_json(dict(finished=True, roots=a.roots), Path(a.out) / "metrics_final.json")
