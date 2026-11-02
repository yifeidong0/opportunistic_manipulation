"""Primitive outcome model (POM): a jumpy, geometry-conditioned world model. One forward pass predicts the object's rigid motion over a whole contact primitive,
from the object's shape and support at the start, the tool's pose at contact, the primitive's parameters and the fixture relation. No rollout, so no compounding.
Everything is in the interaction frame F of the primitive (origin centre of mass, z up, x along the horizontal push direction). Trained on realised play outcomes.
  python -m opportunistic_play.models.pom28 --roots results/oplay28/play/w2 --out results/oplay28/pom/p1 [--holdout a,b,c]"""
from __future__ import annotations

import argparse, json, os, time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import dump_json, split_file, wxyz_to_R
from opportunistic_play.models.ensemble_world_model import BLinear
from opportunistic_play.models.qs28 import simulate
from opportunistic_play.models.wm28 import PointEnc, K_FIX, object_tables, tool_tables

N_PRIM = 62
N_Y = 11                                                                 # rv (3), dp (3), moved logit, fixture-contact logit, log force, follow logit (rotation-following contacts), trust in the quasi-static prediction
LEG = {"none": 0, "continue": 1, "maintain": 2, "recontact": 3}
Y_SCALE = np.array([0.6, 0.6, 0.6, 0.06, 0.06, 0.06], np.float32)


def frame_az(v_w, a_w, s_w):
    for d in (v_w, a_w, s_w):
        if np.linalg.norm(d[:2]) > 0.2:
            return float(np.arctan2(d[1], d[0]))
    return 0.0


def sweep(T_o, T_t, Rc: R, com, th, pre_p, pre_R: R, Rf, n_app=6, n_move=12):
    """Swept contact: the tool follows the primitive's path past a motionless object, the first contact is read off the hull. Tells the model where the tool really lands, which the
    intended contact point alone does not: an early hit on the approach, a miss, the lever arm of the real contact. Returns 18 numbers in the interaction frame."""
    com = np.asarray(com, float); a_w = Rc.apply(np.asarray(th["a"], float)); con = np.asarray(pre_p, float) - com + (0.025 + float(th["delta"])) * a_w; pre = np.asarray(pre_p, float) - com; arc = th.get("arc"); path = [pre + (con - pre) * k / n_app for k in range(1, n_app + 1)]
    if arc:
        q = Rc.apply(np.asarray(arc["q"], float) - T_o["com"]); u = Rc.apply(np.asarray(arc["u"], float)); path += [q + R.from_rotvec(u * float(arc["Phi"]) * k / n_move).apply(con - q) for k in range(1, n_move + 1)]
    else:
        v_w = Rc.apply(np.asarray(th["v"], float)); path += [con + float(th["L"]) * v_w * k / n_move for k in range(1, n_move + 1)]
    path = np.asarray(path); d = pre_R.apply(T_t["pts"]); X = path[:, None] + d[None]; Xb = Rc.inv().apply(X.reshape(-1, 3)); S = Xb @ T_o["A"].T - T_o["B"]; dist = S.max(1).reshape(len(path), len(d)); dj = dist.min(1); hit = dj < 0.003
    j = int(np.argmax(hit)) if hit.any() else int(np.argmin(dj)); k = int(dist[j].argmin()); x = X[j, k]; i_pl = int((Rc.inv().apply(x) @ T_o["A"].T - T_o["B"]).argmax()); n = Rc.apply(T_o["A"][i_pl]); j2 = min(j + 1, len(path) - 1); j1 = j2 - 1; vj = path[j2] - path[j1]; vj = vj / max(np.linalg.norm(vj), 1e-6)
    return np.concatenate([[float(hit.any()), j / (len(path) - 1), float(j < n_app), min(float(max(-dj.min(), 0.0)) / 0.05, 3.0), min(float(max(dj.min(), 0.0)) / 0.05, 3.0), float(n @ vj)], Rf @ x / 0.1, Rf @ n, Rf @ vj, Rf @ np.cross(x, vj) / 0.1])


def features(T_o, T_t, Rc: R, com, th, pre_p, pre_R: R, fix_c, fix_h, table_z=0.0, use_qs=True):
    """One primitive -> (prim vector, object set (96,8), tool set (64,7), fixture set (K,10), azimuth). T_o / T_t: object_tables / tool_tables entries (numpy)."""
    com_b = T_o["com"]; s_w = Rc.apply(np.asarray(th["s"], float) - com_b); a_w = Rc.apply(np.asarray(th["a"], float)); v_w = Rc.apply(np.asarray(th["v"], float)); az = frame_az(v_w, a_w, s_w)
    c, s = np.cos(az), np.sin(az); Rf = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])                        # world -> F
    O_w = Rc.apply(T_o["pts"]); N_w = Rc.apply(T_o["nor"]); O_F = O_w @ Rf.T; N_F = N_w @ Rf.T; z = O_w[:, 2] + com[2] - table_z
    so = np.concatenate([O_F / 0.1, N_F, T_o["curv"][:, None] * 5, z[:, None] / 0.1], 1)
    T_w = pre_R.apply(T_t["pts"]) + np.asarray(pre_p) - com; TN = pre_R.apply(T_t["nor"]); st = np.concatenate([(T_w @ Rf.T) / 0.1, TN @ Rf.T, T_t["curv"][:, None] * 5], 1)
    w_w = Rc.apply(np.asarray(th["w"], float)) * float(th["phi"]); v2 = Rc.apply(np.asarray(th["v2"], float)) if th.get("v2") is not None else np.zeros(3); leg = np.zeros(4); leg[LEG.get(th.get("leg2", "none"), 0)] = 1.0
    qs = np.zeros(10)
    if use_qs:
        rv_q, dx_q, tou, tip, blk, jam = simulate(T_o, T_t, Rc.as_matrix(), com, th, pre_p, pre_R.as_matrix(), (fix_c, fix_h) if fix_c is not None else None); qs = np.concatenate([Rf @ rv_q, Rf @ dx_q / 0.06, [float(tou), float(tip), float(blk), float(jam)]])
    arc = th.get("arc"); q_F = np.zeros(3); u_F = np.zeros(3); Phi = 0.0
    if arc:
        q_F = Rf @ Rc.apply(np.asarray(arc["q"], float) - com_b); u_F = Rf @ Rc.apply(np.asarray(arc["u"], float)); Phi = float(arc["Phi"])
    prim = np.concatenate([Rf @ s_w / 0.1, Rf @ a_w, Rf @ v_w, [th["L"] / 0.1, th["delta"] / 0.02, th["ms"], th["phi"]], Rf @ w_w, leg, [th.get("L2", 0.0) / 0.1], Rf @ v2, [com[2] / 0.1, T_o["mass"] / 0.2], [float(bool(arc))], q_F / 0.1, u_F, [Phi], sweep(T_o, T_t, Rc, com, th, pre_p, pre_R, Rf), qs])
    sf = np.zeros((K_FIX, 10))
    if fix_c is not None:
        P = O_w + com; q = np.clip(P, np.asarray(fix_c) - np.asarray(fix_h), np.asarray(fix_c) + np.asarray(fix_h)); dv = q - P; d = np.linalg.norm(dv, axis=1); i = np.argsort(d)[:K_FIX]
        sf = np.concatenate([O_F[i] / 0.1, N_F[i], (dv[i] @ Rf.T) / 0.05, np.minimum(d[i], 0.15)[:, None] / 0.05], 1)
    return prim.astype(np.float32), so.astype(np.float32), st.astype(np.float32), sf.astype(np.float32), az


def mirror(P, SO, ST, SF, Y):
    """Reflection y -> -y of the interaction frame: a mirrored object and tool obey the same physics. Polar vectors flip y, axial vectors (rotations) flip x and z."""
    P = P.clone(); SO = SO.clone(); ST = ST.clone(); SF = SF.clone(); Y = Y.clone()
    P[..., [1, 4, 7, 22, 28, 41, 44, 47, 56]] *= -1; P[..., [13, 15, 30, 32, 49, 51, 52, 54]] *= -1; SO[..., [1, 4]] *= -1; ST[..., [1, 4]] *= -1; SF[..., [1, 4, 7]] *= -1; Y[..., [0, 2, 4]] *= -1
    return P, SO, ST, SF, Y


def decode_rv(y, prim):
    """Rotation over the primitive (F frame, radians): the follow probability scales the commanded arc, the regression head adds the residual."""
    rv_arc = prim[..., 30:33] * prim[..., 33:34]
    out = y[..., :3] * torch.as_tensor(Y_SCALE[:3], device=y.device) + torch.sigmoid(y[..., 9:10]) * rv_arc
    return out + torch.sigmoid(y[..., 10:11]) * prim[..., 52:55] if y.shape[-1] > 10 else out


class AttnEnc(nn.Module):
    """Points read through H queries that depend on the primitive, so the code describes the geometry that matters for this contact rather than the whole shape. Ensemble form: one query set per member."""
    def __init__(self, M, d_in, d_q, w, H=4):
        super().__init__()
        self.l1 = BLinear(M, d_in, w); self.l2 = BLinear(M, w, w); self.q = BLinear(M, d_q, H * w); self.H = H; self.w = w

    def forward(self, x, q):
        m, B, N, D = x.shape; z = Fn.silu(self.l2(Fn.silu(self.l1(x.reshape(m, B * N, D))))).reshape(m, B, N, -1); Q = self.q(q).reshape(m, B, self.H, self.w); A = torch.softmax(z @ Q.transpose(-1, -2) / self.w ** 0.5, 2)
        return torch.cat([(A.transpose(-1, -2) @ z).reshape(m, B, -1), z.max(2).values], -1)


class POMNet(nn.Module):
    def __init__(self, M=5, width=512, depth=3, pw=64, n_prim=N_PRIM, n_y=N_Y, film=False, attn=False, d_fix=10):
        super().__init__()
        self.M = M; self.n_prim = n_prim; self.film = film; self.attn = attn
        if attn:
            self.obj = AttnEnc(M, 8, n_prim, pw); self.tool = AttnEnc(M, 7, n_prim, pw); self.fix = AttnEnc(M, 10, n_prim, pw); nz = 3 * 5 * pw
        else:
            self.obj = PointEnc(M, 8, pw); self.tool = PointEnc(M, 7, pw); self.fix = PointEnc(M, d_fix, pw); nz = 6 * pw
        dims = [n_prim + nz] + [width] * depth + [n_y]; self.layers = nn.ModuleList([BLinear(M, a, b) for a, b in zip(dims[:-1], dims[1:])])
        if film:                                                              # shape and tool code scale and shift every hidden layer, so different bodies can use different functions of the contact
            self.fm = nn.ModuleList([BLinear(M, nz, 2 * width) for _ in range(depth)])

    def forward(self, prim, so, st, sf):
        p_ = prim[..., :self.n_prim]; z = torch.cat([self.obj(so, p_), self.tool(st, p_), self.fix(sf, p_)], -1) if self.attn else torch.cat([self.obj(so), self.tool(st), self.fix(sf)], -1); x = torch.cat([p_, z], -1)
        for i, l in enumerate(self.layers):
            x = l(x)
            if i < len(self.layers) - 1:
                if self.film:
                    g, b = self.fm[i](z).chunk(2, -1); x = x * (1 + 0.5 * torch.tanh(g)) + b
                x = Fn.silu(x)
        return x


class POM:
    def __init__(self, M=5, width=512, depth=3, pw=64, n_prim=N_PRIM, n_y=N_Y, film=False, attn=False):
        self.cfg = dict(kind="pom28", M=M, width=width, depth=depth, pw=pw, n_prim=n_prim, n_y=n_y, film=film, attn=attn); self.net = POMNet(M, width, depth, pw, n_prim, n_y, film, attn); self.Tobj = {}; self.Ttool = {}

    def tables(self, obj, tool):
        k = getattr(obj, "name", "o")
        if k not in self.Tobj:
            self.Tobj[k] = object_tables(obj)
        if tool not in self.Ttool:
            self.Ttool[tool] = tool_tables(tool)
        return self.Tobj[k], self.Ttool[tool]

    @torch.no_grad()
    def predict(self, obj, tool, Rc: R, com, thetas, pres, fix_c, fix_h):
        """thetas: list of theta dicts; pres: list of (p, R). Returns world rotvec (M,K,3), world dp (M,K,3), p_moved (M,K), p_env (K), force (K), p_follow (M,K)."""
        To, Tt = self.tables(obj, tool); F = [features(To, Tt, Rc, com, th, p, Rp, fix_c, fix_h, use_qs=self.net.n_prim > 52) for th, (p, Rp) in zip(thetas, pres)]; self.net.eval(); M = self.net.M
        t = lambda i: torch.as_tensor(np.stack([f[i] for f in F]))[None].repeat(M, *([1] * (2 if i == 0 else 3))); yt = self.net(t(0), t(1), t(2), t(3)); rv_F = decode_rv(yt, t(0)).numpy(); y = yt.numpy(); az = np.array([f[4] for f in F]); c, s = np.cos(az), np.sin(az)
        def toW(v):
            return np.stack([c * v[..., 0] - s * v[..., 1], s * v[..., 0] + c * v[..., 1], v[..., 2]], -1)
        return toW(rv_F), toW(y[..., 3:6] * Y_SCALE[3:6]), 1 / (1 + np.exp(-y[..., 6])), 1 / (1 + np.exp(-y[..., 7].mean(0))), np.expm1(np.clip(y[..., 8].mean(0), 0, 6)), 1 / (1 + np.exp(-y[..., 9]))

    def save(self, path):
        path = Path(path); path.mkdir(parents=True, exist_ok=True); torch.save(dict(cfg=self.cfg, net={k: v.cpu() for k, v in self.net.state_dict().items()}), path / "pom.pt"); (path / "config.json").write_text(json.dumps(self.cfg))

    @classmethod
    def load(cls, path):
        d = torch.load(Path(path) / "pom.pt", map_location="cpu", weights_only=False); c = d["cfg"]; n_p = d["net"]["layers.0.W"].shape[1] - 6 * c["pw"]; n_y = d["net"][f"layers.{c['depth']}.W"].shape[2]; n_p = c.get("n_prim", n_p) if c.get("attn") else n_p; p = cls(c["M"], c["width"], c["depth"], c["pw"], n_p, n_y, c.get("film", False), c.get("attn", False)); p.net.load_state_dict(d["net"]); return p


def load_records(roots, objects=None, holdout=(), use_qs=True):
    """Own records of every play dataset that has full poses; sealed objects refused. Returns feature arrays."""
    from opportunistic_play.objects import ObjectModel
    sp = json.loads(split_file().read_text()); sealed = set(sp["test"]) | set(sp.get("dev_exposed", [])) | set(json.loads(Path("docs/cross_object_2_8/EXCLUDED.json").read_text())["objects"]); P = []; SO = []; ST = []; SF = []; Y = []; meta = []; To = {}; Tt = {}; seen = set(); n = 0; n_arc = 0; GR = []; grp = {}; AZ = []; Q0 = []; QG = []; GV = []
    for f in sorted(p for r in roots for p in Path(r).glob("*/*/ds/effect_library.json")):
        d = f.parent; a = d.parent.parent.name; e = "ycb:" + d.parent.name
        if a in sealed or (objects and a not in objects):
            continue
        if a not in To:
            idx = json.loads((d / "index.json").read_text()); To[a] = object_tables(ObjectModel.from_spec(idx["manifest"]["object_spec"]))
        if e not in Tt:
            Tt[e] = tool_tables(e)
        L = json.loads(f.read_text()); recs = L["records"] if isinstance(L, dict) else L
        for r in recs:
            g = r.get("graph") or {}
            if r["eff"] != e or "q0" not in g:                                 # primitives that miss the object stay in: ranking needs to know them
                continue
            k = (a, e, g["q0"][0], r["theta"]["L"])
            if k in seen:
                continue
            seen.add(k); Rc = wxyz_to_R(g["q0"]); R1 = wxyz_to_R(g["q1"]); com0 = np.asarray(g["p0"]) + Rc.apply(To[a]["com"]); com1 = np.asarray(g["p1"]) + R1.apply(To[a]["com"]); th = {k2: (np.asarray(v) if isinstance(v, list) else v) for k2, v in r["theta"].items()}
            pr, so, st, sf, az = features(To[a], Tt[e], Rc, com0, th, g["pre_p"], wxyz_to_R(g["pre_q"]), g.get("fix_c"), g.get("fix_h"), use_qs=use_qs)
            rv = (R1 * Rc.inv()).as_rotvec(); dp = com1 - com0; c, s = np.cos(az), np.sin(az); Rf = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]); rvF = Rf @ rv; dpF = Rf @ dp
            mv = float(np.linalg.norm(rv) > np.radians(3) or np.linalg.norm(dp) > 0.005)
            P.append(pr); SO.append(so); ST.append(st); SF.append(sf); Y.append(np.concatenate([rvF, dpF, [mv, float(r["effect"]["env"]), np.log1p(r["effect"]["force"])]]).astype(np.float32)); meta.append((a, e)); n += 1
            n_arc += int(bool(th.get("arc"))); AZ.append(az); Q0.append(g["q0"]); QG.append(g.get("q_goal") or [0, 0, 0, 0]); GR.append(grp.setdefault((a, e, tuple(g["q0"])), len(grp)) if g.get("q_goal") else -1)
            if g.get("q_goal"):
                Rg = wxyz_to_R(g["q_goal"]); GV.append(np.concatenate([Rf @ (Rg * Rc.inv()).as_rotvec(), [(Rg * R1.inv()).magnitude()]]).astype(np.float32))
            else:
                GV.append(np.zeros(4, np.float32))
    print(n, "primitives", n_arc, "rotation-following", len(To), "objects", flush=True)
    return dict(P=np.stack(P), SO=np.stack(SO), ST=np.stack(ST), SF=np.stack(SF), Y=np.stack(Y), GV=np.stack(GV)), [(a_, e_, g_, az_, q_, qg_) for (a_, e_), g_, az_, q_, qg_ in zip(meta, GR, AZ, Q0, QG)]


def train(data, meta, out, holdout=(), steps=6000, M=5, width=512, batch=256, lr=1e-3, device="cuda", seed=0, w_rank=0.5, tau=0.2, n_prim=N_PRIM, n_y=N_Y, film=False, attn=False):
    torch.manual_seed(seed); rng = np.random.default_rng(seed); n = len(meta); obj = np.array([m[0] for m in meta]); gid = np.array([m[2] for m in meta]); val_o = np.isin(obj, list(holdout)); h = rng.random(n) < 0.1
    if (gid >= 0).any():                                                      # whole decision states stay on one side of the validation split
        u_g, inv = np.unique(gid[gid >= 0], return_inverse=True); hg = rng.random(len(u_g)) < 0.1; h[gid >= 0] = hg[inv]
    tr = ~val_o & ~h; va = ~val_o & h
    T = {k: torch.as_tensor(v, device=device) for k, v in data.items()}; pom = POM(M, width, n_prim=n_prim, n_y=n_y, film=film, attn=attn); pom.net.to(device); opt = torch.optim.Adam(pom.net.parameters(), lr=lr, weight_decay=1e-4); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps); ys = torch.as_tensor(Y_SCALE, device=device); idx = np.where(tr)[0]
    big = np.linalg.norm(data["Y"][:, :3], axis=1) > 0.35; w = np.ones(n); w[big] = 3.0; p = w[idx] / w[idx].sum()
    def loss(y, Yt, Pt):
        rv = decode_rv(y, Pt); mv = Yt[..., 6] > 0.5; is_arc = (Pt[..., 26] > 0.5) & mv                  # rigid motion is regressed on primitives that moved the object; whether it moves is a separate classification
        L = 0.5 * Fn.binary_cross_entropy_with_logits(y[..., 6:8], Yt[..., 6:8]) + 0.05 * Fn.smooth_l1_loss(y[..., 8], Yt[..., 8])
        if mv.any():
            L = L + Fn.smooth_l1_loss(rv[mv] / ys[:3], Yt[..., :3][mv] / ys[:3], beta=0.2) + Fn.smooth_l1_loss(y[..., 3:6][mv], (Yt[..., 3:6] / ys[3:6])[mv], beta=0.2)
        if is_arc.any():
            prog = (Yt[..., :3] * Pt[..., 30:33]).sum(-1) / Pt[..., 33].clamp(min=1e-3); L = L + 0.3 * Fn.binary_cross_entropy_with_logits(y[..., 9][is_arc], (prog[is_arc] > 0.5).float())
        return L
    @torch.no_grad()
    def ev(mask):
        i = np.where(mask)[0]
        if len(i) == 0:
            return {}
        pom.net.eval(); ys_ = []
        for b in np.array_split(i, max(1, len(i) // 512)):
            t = lambda k: T[k][b][None].repeat(M, *([1] * T[k][b].dim())); o = pom.net(t("P"), t("SO"), t("ST"), t("SF")); ys_.append(torch.cat([decode_rv(o, t("P")), o[..., 3:6], torch.sigmoid(o[..., 6:7])], -1).mean(0).cpu().numpy())
        Y = np.concatenate(ys_); Yt = data["Y"][i]; pr = Y[:, :3]; pm_ = Y[:, 6]; tr_ = Yt[:, :3]; e = np.degrees(np.linalg.norm(pr - tr_, axis=1)); e0 = np.degrees(np.linalg.norm(tr_, axis=1)); mv = Yt[:, 6] > 0.5; bigm = np.linalg.norm(tr_, axis=1) > 0.35
        acc = float(((pm_ > 0.5) == mv).mean()); rho = np.corrcoef(np.linalg.norm(pr, axis=1), np.linalg.norm(tr_, axis=1))[0, 1]; cosv = (pr * tr_).sum(1) / np.maximum(np.linalg.norm(pr, axis=1) * np.linalg.norm(tr_, axis=1), 1e-6)
        rk = {}
        G_ = gid[i]; ok = G_ >= 0
        if ok.any():                                                          # decision metric: proposals of one state, end error of the predicted best against the true best
            from opportunistic_play.planning.mpc28 import tilt_yaw
            az_ = np.array([m[3] for m in meta])[i]; c_, s_ = np.cos(az_), np.sin(az_); toW = lambda v: np.stack([c_ * v[:, 0] - s_ * v[:, 1], s_ * v[:, 0] + c_ * v[:, 1], v[:, 2]], -1); Rq = R.from_quat(np.array([m[4] for m in meta])[i][:, [1, 2, 3, 0]]); Qg = np.array([m[5] for m in meta])[i][:, [1, 2, 3, 0]]; Qg[~ok] = [0, 0, 0, 1.0]; ep = np.zeros(len(i)); et = np.zeros(len(i))
            for j, rv_ in ((0, toW(pr)), (1, toW(tr_))):
                Rg_ = R.from_quat(Qg); err = np.degrees((Rg_ * (R.from_rotvec(rv_) * Rq).inv()).magnitude())
                if j == 0:
                    ep = err
                else:
                    et = err
            en = np.degrees((Rg_ * Rq.inv()).magnitude()); ep = pm_ * ep + (1 - pm_) * en    # expected error: either the predicted motion happens or the object stays
            rg = []; rn = []; top3 = []
            for g in np.unique(G_[ok]):
                b = np.where(G_ == g)[0]
                if len(b) < 4:
                    continue
                pick = b[np.argmin(ep[b])]; rg.append(et[pick] - et[b].min()); rn.append(et[b].mean() - et[b].min()); top3.append(et[pick] <= np.sort(et[b])[2])
            rk = dict(states=len(rg), regret=float(np.mean(rg)) if rg else None, regret_random=float(np.mean(rn)) if rn else None, top3=float(np.mean(top3)) if top3 else None)
        return dict(n=len(i), **rk, moved_acc=acc, rot_err=float(e.mean()), baseline=float(e0.mean()), rot_err_big=float(e[bigm].mean()) if bigm.any() else None, baseline_big=float(e0[bigm].mean()) if bigm.any() else None, mag_corr=float(rho), dir_cos_big=float(cosv[bigm].mean()) if bigm.any() else None, pos_err_cm=float(100 * np.linalg.norm(Y[:, 3:6] * Y_SCALE[3:6] - Yt[:, 3:6], axis=1).mean()), pos_base_cm=float(100 * np.linalg.norm(Yt[:, 3:6], axis=1).mean()))
    t0 = time.time(); log = []; gt = gid.copy(); gt[~tr] = -1; groups = [np.where(gt == g)[0] for g in np.unique(gt[gt >= 0])]; groups = [g for g in groups if len(g) >= 6]
    for it in range(steps):
        pom.net.train(); b = rng.choice(idx, (M, batch), p=p); bt = torch.as_tensor(b, device=device); Pb, SOb, STb, SFb, Yb = T["P"][bt], T["SO"][bt], T["ST"][bt], T["SF"][bt], T["Y"][bt]
        if it % 2:
            Pb, SOb, STb, SFb, Yb = mirror(Pb, SOb, STb, SFb, Yb)
        y = pom.net(Pb, SOb, STb, SFb); L = loss(y, Yb, Pb)
        if w_rank > 0 and groups:                                             # proposals of one decision state: the expected end errors must rank like the true ones
            gs = rng.choice(len(groups), 24); b = np.stack([rng.choice(groups[g], 12) for g in gs]).reshape(-1); bt = torch.as_tensor(np.tile(b, (M, 1)), device=device); yg = pom.net(T["P"][bt], T["SO"][bt], T["ST"][bt], T["SF"][bt]); rv = decode_rv(yg, T["P"][bt]); pm = torch.sigmoid(yg[..., 6]); gv = T["GV"][bt]; req = gv[..., :3]
            eh = pm * (req - rv).norm(dim=-1) + (1 - pm) * req.norm(dim=-1); et = gv[..., 3]; eh = eh.reshape(M, 24, 12); et = et.reshape(M, 24, 12); L = L + w_rank * -(Fn.softmax(-et / tau, -1) * Fn.log_softmax(-eh / tau, -1)).sum(-1).mean()
        opt.zero_grad(set_to_none=True); L.backward(); opt.step(); sch.step()
        if it % 1000 == 0 or it == steps - 1:
            s_ = np.zeros(n, bool); s_[rng.choice(idx, min(4000, len(idx)), replace=False)] = True; rec = dict(it=it, loss=float(L), t=round(time.time() - t0), val=ev(va), held_objects=ev(val_o), train=ev(s_ & (gid < 0)) if it == steps - 1 else {}); log.append(rec); print(json.dumps(rec), flush=True)
    pom.net.cpu(); pom.save(out); dump_json(dict(log=log, n=n, holdout=list(holdout), steps=steps, width=width), Path(out) / "metrics.json"); return pom


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--holdout", default=""); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--width", type=int, default=512); ap.add_argument("--members", type=int, default=5); ap.add_argument("--w-rank", type=float, default=0.5); ap.add_argument("--no-qs", action="store_true")
    a = ap.parse_args(); hold = [x for x in a.holdout.split(",") if x]; data, meta = load_records(a.roots, use_qs=not a.no_qs); train(data, meta, a.out, hold, a.steps, a.members, a.width, device=os.environ.get("OPLAY_DEVICE", "cpu"), w_rank=a.w_rank, n_prim=52 if a.no_qs else N_PRIM, n_y=10 if a.no_qs else N_Y)
