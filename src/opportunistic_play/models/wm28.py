"""Phase 2.8 geometry-conditioned, cross-object / cross-tool world model (W28).

State (world, no contact tokens): object centre of mass, rotation, twist; TCP pose, twist; plus indices into static geometry tables (tool, object)
and the fixture box. No simulator contact impulses or modes enter the model: contacts are predicted outputs, geometry-derived distances are inputs.

Interaction frame F: origin at the object's centre of mass, z = world up, x = horizontal direction from the centre of mass to the tool point nearest the
object. Every input and output is expressed in F, so the model is invariant to world yaw and to the arbitrary mesh frame; object identity never enters.
Inputs: scalar block + five point sets (object surface, tool surface incl. fingers, nearest tool-object pairs, lowest object points = support, nearest
object-fixture pairs). Outputs: rigid increment of the object, next twist, motion gate, contact activations, force proxy, TCP residual.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

from opportunistic_play.envs.effectors import FINGER_LO, FINGER_HI, EffectorGeometry, _box_surface
from opportunistic_play.envs.robot_controller import POS_STEP, REALIZE, ROT_SIGN, ROT_STEP
from opportunistic_play.models import so3
from opportunistic_play.models.ensemble_world_model import BLinear

DT = 0.1
import os
NP_OBJ, NP_TOOL, N_PLANES = int(os.environ.get("OPLAY_NP_OBJ", 96)), int(os.environ.get("OPLAY_NP_TOOL", 64)), 96           # finer geometry sets for a resolution test; the default is the frozen model's
K_CONTACT, K_SUPPORT, K_FIX = int(os.environ.get("OPLAY_K_CONTACT", 16)), 12, 8
N_SCAL = 40
OUT = dict(dp=(0, 3), dth=(3, 6), v=(6, 9), w=(9, 12), tres=(12, 15), gate=(15, 16), contact=(16, 19), force=(19, 20))
N_OUT = 20
N_PAIR_LOCAL, N_SCAL_LOCAL = 11, 10                                       # contact-local inputs (config flag `local`)
N_EVENT = 18                                                              # impact, sticking, sliding, pivoting, rolling, release for robot, table, fixture pairs (config flag `events`)
EV210 = ("slide", "pivot", "tip_soon", "impact", "settle", "rest")         # Phase 2.10 generic object events from kinematics (config flag `ev210`, models/train28.py ev210_labels); auxiliary outputs after the others
SCALE = dict(dp=0.01, dth=0.04, v=0.15, w=1.5, tres=0.004)
PEN_CAP = 0.004


def _fib(n):
    i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)


def object_tables(obj, np_obj=NP_OBJ, n_planes=N_PLANES):
    """Static geometry of an ObjectModel, centre-of-mass relative, body frame: surface points, normals, curvature proxy, half-space planes, mass, com."""
    import trimesh
    hull = obj.hull; com = np.asarray(hull.center_mass, float)
    pts, fi = trimesh.sample.sample_surface_even(hull, np_obj * 3, seed=0)
    pts = np.asarray(pts); nor = hull.face_normals[fi]
    if len(pts) < np_obj:
        extra, fe = trimesh.sample.sample_surface(hull, np_obj - len(pts), seed=1); pts = np.concatenate([pts, extra]); nor = np.concatenate([nor, hull.face_normals[fe]])
    sel = [0]; d = np.linalg.norm(pts - pts[0], axis=1)                # farthest-point subset: uniform coverage independent of triangulation
    for _ in range(np_obj - 1):
        j = int(np.argmax(d)); sel.append(j); d = np.minimum(d, np.linalg.norm(pts - pts[j], axis=1))
    pts = pts[sel]; nor = nor[sel]
    D = np.linalg.norm(pts[:, None] - pts[None], axis=2); nn_ = np.argsort(D, 1)[:, 1:7]; curv = 1.0 - (nor[nn_] * nor[:, None]).sum(2).mean(1)
    N0 = np.asarray(getattr(obj, "_plane_n", hull.face_normals), float); B0 = np.asarray(getattr(obj, "_plane_d", (hull.face_normals * hull.triangles[:, 0]).sum(1)), float) - N0 @ com
    V = np.asarray(hull.vertices, float) - com; n_fib = n_planes // 2; Nf = _fib(n_fib); Bf = (V @ Nf.T).max(0)
    k = n_planes - n_fib; A = np.concatenate([N0[:k], Nf]); B = np.concatenate([B0[:k], Bf])
    if len(A) < n_planes:
        A = np.concatenate([A, np.repeat(A[:1], n_planes - len(A), 0)]); B = np.concatenate([B, np.repeat(B[:1], n_planes - len(B))])
    return dict(pts=(pts - com).astype(np.float32), nor=nor.astype(np.float32), curv=curv.astype(np.float32), A=A[:n_planes].astype(np.float32), B=B[:n_planes].astype(np.float32),
                com=com.astype(np.float32), mass=float(obj.mass), half=(0.5 * np.ptp(V, 0)).astype(np.float32), V=V[np.linspace(0, len(V) - 1, min(len(V), 160)).astype(int)].astype(np.float32))


def tool_tables(eid, np_tool=NP_TOOL):
    g = EffectorGeometry(eid); d = g.descriptor(); c = g.curvature(); idx = np.linspace(0, len(d) - 1, np_tool - 36).astype(int)
    rng = np.random.default_rng(0); P, N = _box_surface(FINGER_LO, FINGER_HI, 6, rng); P = np.asarray(P)[:36]; N = np.asarray(N)[:36]
    return dict(pts=np.concatenate([d[idx, :3], P]).astype(np.float32), nor=np.concatenate([d[idx, 3:6], N]).astype(np.float32), curv=np.concatenate([c[idx], np.zeros(len(P))]).astype(np.float32))


class PointEnc(nn.Module):
    def __init__(self, M, d_in, w):
        super().__init__()
        self.l1 = BLinear(M, d_in, w); self.l2 = BLinear(M, w, w)

    def forward(self, x, idx=None):
        m, B, N, D = x.shape
        z = Fn.silu(self.l1(x.reshape(m, B * N, D), idx)); z = Fn.silu(self.l2(z, idx)).reshape(m, B, N, -1)
        return torch.cat([z.max(2).values, z.mean(2)], -1)


class GeomNet(nn.Module):
    def __init__(self, M=7, width=768, depth=3, pw=64, n_pair=13, n_scal=N_SCAL, n_out=N_OUT, film=False):
        super().__init__()
        self.M = M; self.film = film
        self.obj = PointEnc(M, 8, pw); self.tool = PointEnc(M, 8, pw); self.pair = PointEnc(M, n_pair, pw); self.sup = PointEnc(M, 7, pw); self.fix = PointEnc(M, 10, pw)
        dims = [n_scal + 10 * pw] + [width] * depth + [n_out]
        self.layers = nn.ModuleList([BLinear(M, a, b) for a, b in zip(dims[:-1], dims[1:])])
        if film:                                                              # shape and tool codes scale and shift the hidden layers
            self.fm = nn.ModuleList([BLinear(M, 4 * pw, 2 * width) for _ in range(depth)])

    def forward(self, scal, sets, idx=None):
        zo = self.obj(sets["obj"], idx); zt = self.tool(sets["tool"], idx); x = torch.cat([scal, zo, zt, self.pair(sets["pair"], idx), self.sup(sets["sup"], idx), self.fix(sets["fix"], idx)], -1)
        m, B, D = x.shape; x = x.reshape(m, B, D); z = torch.cat([zo, zt], -1)
        for i, l in enumerate(self.layers):
            x = l(x, idx)
            if i < len(self.layers) - 1:
                if self.film:
                    g, b = self.fm[i](z, idx).chunk(2, -1); x = x * (1 + 0.5 * torch.tanh(g)) + b
                x = Fn.silu(x)
        return x


def rot_z(cs):
    """(B,2) cos/sin -> (B,3,3) rotation about z."""
    c, s = cs[:, 0], cs[:, 1]; O = torch.zeros_like(c); I = torch.ones_like(c)
    return torch.stack([c, -s, O, s, c, O, O, O, I], -1).reshape(-1, 3, 3)


class GeomWM:
    """Same planner-facing API as EnsembleWorldModel where needed: n_members, net, ensure_effector, set_object, to, save, load, plus rollout_core."""
    is_wm28 = True

    def __init__(self, n_members=7, width=768, depth=3, pw=64, cfg_extra=None):
        self.cfg = dict(kind="wm28", n_members=n_members, width=width, depth=depth, pw=pw, **(cfg_extra or {})); loc = bool(self.cfg.get("local", False)); ev = bool(self.cfg.get("events", False))
        self.n_members = n_members; self.net = GeomNet(n_members, width, depth, pw, 13 + N_PAIR_LOCAL * loc, N_SCAL + N_SCAL_LOCAL * loc, N_OUT + N_EVENT * ev + len(EV210) * bool(self.cfg.get("ev210", False)), film=bool(self.cfg.get("film", False))); self.dev = "cpu"
        self.obj_ids = {}; self.tool_ids = {}; self.O = {k: [] for k in ("pts", "nor", "curv", "A", "B", "com", "mass", "half")}; self.T = {k: [] for k in ("pts", "nor", "curv")}
        self.Ot = None; self.Tt = None; self.cur_obj = 0; self.cur_tool = 0; self.tcp_mode = "projected"; self.train_log = []

    # ---------------------------------------------------------------- geometry tables
    def _stack(self):
        d = self.dev; self.Ot = {k: torch.as_tensor(np.stack(v), dtype=torch.float32, device=d) for k, v in self.O.items()} if self.O["pts"] else None
        self.Tt = {k: torch.as_tensor(np.stack(v), dtype=torch.float32, device=d) for k, v in self.T.items()} if self.T["pts"] else None

    def add_object(self, key, obj):
        if key in self.obj_ids:
            return self.obj_ids[key]
        t = object_tables(obj); self.obj_ids[key] = len(self.obj_ids)
        for k in self.O:
            self.O[k].append(t[k])
        self._stack(); return self.obj_ids[key]

    def add_tool(self, eid):
        if eid in self.tool_ids:
            return self.tool_ids[eid]
        t = tool_tables(eid); self.tool_ids[eid] = len(self.tool_ids)
        for k in self.T:
            self.T[k].append(t[k])
        self._stack(); return self.tool_ids[eid]

    def set_object(self, obj):
        self.cur_obj = self.add_object(getattr(obj, "name", "object"), obj); return self

    def ensure_effector(self, eid):
        self.cur_tool = self.add_tool(eid); return self.cur_tool

    def to(self, device):
        self.dev = device; self.net.to(device); self._stack(); return self

    def parameters(self):
        return list(self.net.parameters())

    # ---------------------------------------------------------------- features
    def sdf(self, oid, P):
        """(B,N,3) points relative to the COM in the body frame -> signed distance, nearest plane index."""
        A = self.Ot["A"][oid]; b = self.Ot["B"][oid]; d = P @ A.transpose(1, 2) - b[:, None]
        v, i = d.max(-1); return v, i

    def prep(self, st, a):
        """st: com, cR, cv, cw, tp, tR, tv, tw (B,...), oid, tid, fix (B,7): present, centre, half. a: (B,7)."""
        T = self.Tt; tid = st["tid"]; return self._prep_core(st, a, T["pts"][tid], T["nor"][tid], T["curv"][tid])

    def _prep_core(self, st, a, tP_b, tN_b, tC):
        """Feature construction given the tool's points / normals / curvature in the TCP frame (static here; per-sample for a physically held tool, wm31)."""
        B = a.shape[0]; O, T = self.Ot, self.Tt; oid, tid = st["oid"], st["tid"]; cR, com = st["cR"], st["com"]; cRt = cR.transpose(1, 2)
        tP_w = tP_b @ st["tR"].transpose(1, 2) + st["tp"][:, None]; tN_w = tN_b @ st["tR"].transpose(1, 2)
        tP_c = (tP_w - com[:, None]) @ cR                                                                  # object body frame, COM origin
        sd, pl = self.sdf(oid, tP_c); K = K_CONTACT; near = sd.topk(K, 1, largest=False).indices; n0 = torch.gather(tP_w, 1, near[:, :1, None].expand(-1, -1, 3))[:, 0]
        hd = (n0 - com)[:, :2]; hn = hd.norm(dim=1, keepdim=True); cs = torch.where(hn > 1e-3, hd / hn.clamp_min(1e-3), torch.tensor([1.0, 0.0], device=hd.device, dtype=hd.dtype)); RF = rot_z(cs)
        W = lambda v: (v[..., None, :] @ RF)[..., 0, :] if v.dim() == 2 else v @ RF                       # world vector(s) -> F: row-vector form of RF^T v
        oP_b = O["pts"][oid]; oN_b = O["nor"][oid]; oC = O["curv"][oid]; oP_w = oP_b @ cRt; oN_w = oN_b @ cRt; oz = oP_w[..., 2] + com[:, None, 2]
        oP_F = W(oP_w); oN_F = W(oN_w); h = com[:, 2:3]
        s_obj = torch.cat([oP_F / 0.1, oN_F, oC[..., None] * 5, oz[..., None] / 0.1], -1)
        tP_F = W(tP_w - com[:, None]); tN_F = W(tN_w); s_tool = torch.cat([tP_F / 0.1, tN_F, tC[..., None] * 5, sd[..., None].clamp(-0.05, 0.2) / 0.05], -1)
        idx3 = near[..., None].expand(-1, -1, 3); pP = torch.gather(tP_c, 1, idx3); pN_w = torch.gather(tN_w, 1, idx3); pd = torch.gather(sd, 1, near); ppl = torch.gather(pl, 1, near)
        A = O["A"][oid]; on_b = torch.gather(A, 1, ppl[..., None].expand(-1, -1, 3)); surf_b = pP - pd[..., None] * on_b                   # nearest surface point and object normal
        off_w = (pP - surf_b) @ cRt; on_w = on_b @ cRt; surf_w = surf_b @ cRt; s_pair = torch.cat([W(surf_w) / 0.1, W(off_w) / 0.02, W(pN_w), W(on_w), pd[..., None].clamp(-0.05, 0.1) / 0.02], -1)
        sup = (-oz).topk(K_SUPPORT, 1).indices; i3 = sup[..., None].expand(-1, -1, 3); s_sup = torch.cat([torch.gather(oP_F, 1, i3) / 0.1, torch.gather(oN_F, 1, i3), torch.gather(oz, 1, sup)[..., None] / 0.02], -1)
        loc = bool(self.cfg.get("local", False))
        if loc:                                                                                            # what each near pair does next: command along and across the contact normal, relative velocity, lever arms about the centre of mass and the support
            tdp = a[:, :3].clamp(-1, 1) * (POS_STEP * REALIZE); pc_ = tdp[:, None].expand_as(on_w); vn = (pc_ * on_w).sum(-1, keepdim=True); vt = (pc_ - vn * on_w).norm(dim=-1, keepdim=True)
            v_o = st["cv"][:, None] + torch.linalg.cross(st["cw"][:, None].expand_as(surf_w), surf_w, dim=-1); s_c = torch.gather(oP_w, 1, i3).mean(1, keepdim=True)
            s_pair = torch.cat([s_pair, vn / 0.02, vt / 0.02, W(st["tv"][:, None] - v_o) / 0.2, W(torch.linalg.cross(surf_w, on_w, dim=-1)) / 0.1, W(torch.linalg.cross(surf_w - s_c, on_w, dim=-1)) / 0.1], -1)
            sw = [self.sdf(oid, ((tP_w + k * tdp[:, None]) - com[:, None]) @ cR)[0].min(1, keepdim=True).values.clamp(-0.05, 0.2) / 0.05 for k in (1, 3, 6)]; lo = torch.gather(oz, 1, sup); nl = (lo < lo[:, :1] + 0.004).float().mean(1, keepdim=True); cos_ = (tdp[:, None] * on_w[:, :1]).sum(-1) / tdp.norm(dim=1, keepdim=True).clamp_min(1e-5)
            x_loc = torch.cat([*sw, (-W(s_c[:, 0]))[:, :2] / 0.05, nl, lo[:, :1] / 0.01, st["cv"].norm(dim=1, keepdim=True) / 0.1, st["cw"].norm(dim=1, keepdim=True), cos_], -1)
        fx = st["fix"]; fx = fx[:, None] if fx.dim() == 2 else fx; Pw = oP_w + com[:, None]; pr_ = fx[..., 0]; c_ = fx[..., 1:4]; h_ = fx[..., 4:7]         # (B,F,7 or 8): any number of boxes, optional yaw; each object point keeps its nearest fixture point
        if fx.shape[-1] > 7:
            cy, sy = torch.cos(fx[..., 7])[:, :, None], torch.sin(fx[..., 7])[:, :, None]; L_ = Pw[:, None] - c_[:, :, None]; lx = cy * L_[..., 0] + sy * L_[..., 1]; ly = -sy * L_[..., 0] + cy * L_[..., 1]; Q_ = torch.maximum(torch.minimum(torch.stack([lx, ly, L_[..., 2]], -1), h_[:, :, None]), -h_[:, :, None]); q_ = torch.stack([cy * Q_[..., 0] - sy * Q_[..., 1], sy * Q_[..., 0] + cy * Q_[..., 1], Q_[..., 2]], -1) + c_[:, :, None]
        else:
            q_ = torch.maximum(torch.minimum(Pw[:, None], (c_ + h_)[:, :, None]), (c_ - h_)[:, :, None])
        dv_ = q_ - Pw[:, None]; d_ = dv_.norm(dim=-1) + 1e3 * (1 - pr_)[..., None]; dist, bi = d_.min(1); dv = torch.gather(dv_, 1, bi[:, None, :, None].expand(-1, 1, -1, 3))[:, 0]; near_b = dist.argmin(1); bb = torch.gather(bi, 1, near_b[:, None])[:, 0]; ar = torch.arange(len(bb), device=bb.device); c = c_[ar, bb]; hb = h_[ar, bb]; present = pr_.max(1, keepdim=True).values; dist = dist.clamp_max(1e2)
        ifx = (-dist).topk(K_FIX, 1).indices; i3 = ifx[..., None].expand(-1, -1, 3)
        s_fix = torch.cat([torch.gather(oP_F, 1, i3) / 0.1, torch.gather(oN_F, 1, i3), W(torch.gather(dv, 1, i3)) / 0.05, torch.gather(dist, 1, ifx)[..., None].clamp_max(0.15) / 0.05], -1) * present[:, None]
        top = (c[:, 2:3] + hb[:, 2:3]); gapf = dist.min(1, keepdim=True).values.clamp_max(0.15)
        scal = torch.cat([h / 0.1, W(st["cv"]) / 0.1, W(st["cw"]), W(st["tp"] - com) / 0.1, so3.rot6d((st["tR"].transpose(1, 2) @ RF).transpose(1, 2)), W(st["tv"]) / 0.2, W(st["tw"]), W(a[:, :3]), W(a[:, 3:6]),
                          sd.min(1, keepdim=True).values.clamp(-0.05, 0.2) / 0.05, (sd < 0.01).float().mean(1, keepdim=True), W(n0 - com) / 0.1, O["mass"][oid][:, None] / 0.2, torch.log(O["half"][oid] / 0.05),
                          present, top / 0.02 * present, gapf / 0.05 * present], -1)
        if loc:
            scal = torch.cat([scal, x_loc], -1)
        return RF, scal, dict(obj=s_obj, tool=s_tool, pair=s_pair, sup=s_sup, fix=s_fix), dict(tP_b=tP_b, oP_b=oP_b, tN_w=tN_w)

    def predict(self, st, a):
        """st: flat batch of size M*B, member-major. Returns raw output (M*B, N_OUT) and RF."""
        M = self.n_members; RF, scal, sets, aux = self.prep(st, a); MB = scal.shape[0]; B = MB // M
        y = self.net(scal.reshape(M, B, -1), {k: v.reshape(M, B, *v.shape[1:]) for k, v in sets.items()})
        return y.reshape(MB, -1), RF, aux

    def compose(self, st, a, y, RF, aux, hard=False):
        g = lambda k: y[:, OUT[k][0]:OUT[k][1]]
        gate = torch.sigmoid(g("gate")); gate = (gate > 0.5).to(y.dtype) if hard else gate
        dp = g("dp").clamp(-3, 3) * SCALE["dp"] * gate; dth = g("dth").clamp(-3, 3) * SCALE["dth"] * gate
        rf = RF; toW = lambda v: (rf @ v[..., None])[..., 0]
        com2 = st["com"] + toW(dp); cR2 = so3.exp(toW(dth)) @ st["cR"]
        cv2 = toW(g("v").clamp(-5, 5) * SCALE["v"] * gate); cw2 = toW(g("w").clamp(-5, 5) * SCALE["w"] * gate)
        tdp = a[:, :3].clamp(-1, 1) * (POS_STEP * REALIZE); tdth = a[:, 3:6].clamp(-1, 1) * (ROT_STEP * ROT_SIGN * REALIZE); pc = torch.sigmoid(g("contact")[:, :1])
        tp2 = st["tp"] + tdp + toW(g("tres").clamp(-3, 3) * SCALE["tres"]) * pc; tR2 = so3.exp(tdth) @ st["tR"]
        # table: the lowest object point does not sink below the table plane
        oz = (aux["oP_b"] @ cR2.transpose(1, 2))[..., 2] + com2[:, None, 2]; com2 = com2 + torch.stack([0 * com2[:, 0], 0 * com2[:, 0], (-oz.min(1).values).clamp_min(0.0)], 1)
        if self.tcp_mode == "projected":                                                                    # the tool stays outside the predicted object beyond a small compliance
            tP_c = ((aux["tP_b"] @ tR2.transpose(1, 2) + tp2[:, None]) - com2[:, None]) @ cR2; sd, pl = self.sdf(st["oid"], tP_c); j = sd.argmin(1); d = sd[torch.arange(len(j), device=j.device), j]
            nb = self.Ot["A"][st["oid"], pl[torch.arange(len(j), device=j.device), j]]; nw = (cR2 @ nb[..., None])[..., 0]; tp2 = tp2 + nw * (PEN_CAP - d).clamp_min(0.0)[:, None] * (d < -PEN_CAP)[:, None]
        return dict(st, com=com2, cR=cR2, cv=cv2, cw=cw2, tp=tp2, tR=tR2, tv=(tp2 - st["tp"]) / DT, tw=tdth / DT)

    def step_members(self, st, a, hard=True):
        y, RF, aux = self.predict(st, a)
        return self.compose(st, a, y, RF, aux, hard=hard and not self.cfg.get("soft_gate", False)), y

    # ---------------------------------------------------------------- planning
    def state_from_measure(self, m, step_geom, tid=None, oid=None):
        from opportunistic_play.common import wxyz_to_R
        oid = self.cur_obj if oid is None else oid; tid = self.cur_tool if tid is None else tid; d = self.dev
        Rm = wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"]) + Rm @ self.O["com"][oid]; f = np.zeros(7, np.float32)
        if isinstance(step_geom, (list, tuple)):                                                            # a fixture set
            f = np.zeros((max(1, len(step_geom)), 8), np.float32)
            for i_, b_ in enumerate(step_geom):
                f[i_, 0] = 1.0; f[i_, 1:4] = b_["center"]; f[i_, 4:7] = b_["half"]; f[i_, 7] = b_.get("yaw", 0.0)
        elif step_geom is not None:
            f[0] = 1.0; f[1:4] = step_geom["center"]; f[4:7] = step_geom["half"]
        tt = lambda x: torch.as_tensor(np.asarray(x, np.float32), device=d)
        return dict(com=tt(com), cR=tt(Rm), cv=tt(m["v"]), cw=tt(m["w"]), tp=tt(m["tcp_p"]), tR=tt(wxyz_to_R(m["tcp_q"]).as_matrix()), tv=tt(m["tcp_v"]), tw=tt(m["tcp_w"]), oid=torch.tensor(oid, device=d), tid=torch.tensor(tid, device=d), fix=tt(f))

    @torch.no_grad()
    def rollout_core(self, st0, core, tp0, tR0):
        """K action sequences of length H, each from its own TCP pose, object state shared; ensemble mean and members."""
        self.net.eval(); d = self.dev; K, H, _ = core.shape; M = self.n_members; n = M * K
        s = {k: v[None].expand(n, *v.shape).clone() for k, v in st0.items()}
        s["tp"] = torch.as_tensor(np.tile(tp0, (M, 1)), dtype=torch.float32, device=d); s["tR"] = torch.as_tensor(np.tile(tR0, (M, 1, 1)), dtype=torch.float32, device=d)
        s["tv"] = torch.zeros_like(s["tv"]); s["tw"] = torch.zeros_like(s["tw"]); A = torch.as_tensor(core, device=d).repeat(M, 1, 1)
        cR = torch.zeros(M, K, H, 3, 3); cp = torch.zeros(M, K, H, 3); tp = torch.zeros(M, K, H, 3); pc = torch.zeros(M, K, H); pf = torch.zeros(M, K, H)
        for h in range(H):
            s, y = self.step_members(s, A[:, h], hard=True)
            cR[:, :, h] = s["cR"].reshape(M, K, 3, 3).cpu(); cp[:, :, h] = s["com"].reshape(M, K, 3).cpu(); tp[:, :, h] = s["tp"].reshape(M, K, 3).cpu()
            pc[:, :, h] = torch.sigmoid(y[:, OUT["contact"][0]]).reshape(M, K).cpu(); pf[:, :, h] = y[:, OUT["force"][0]].reshape(M, K).cpu()
        Rm = so3.mean_rotation(cR, 0); dis = so3.geodesic(cR, Rm[None].expand_as(cR)).mean(0)
        return dict(cube_R=Rm.numpy(), cube_p=cp.mean(0).numpy(), tcp_p=tp.mean(0).numpy(), disagreement=dis.numpy(), contact_prob=pc.mean(0).numpy(), force_proxy=pf.mean(0).numpy(), cube_R_members=cR.numpy(), cube_p_members=cp.numpy())

    # ---------------------------------------------------------------- persistence
    def save(self, path):
        path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / "ensemble.pt.tmp"
        torch.save(dict(cfg=self.cfg, net={k: v.cpu() for k, v in self.net.state_dict().items()}, O=self.O, T=self.T, obj_ids=self.obj_ids, tool_ids=self.tool_ids, train_log=self.train_log), tmp); tmp.replace(path / "ensemble.pt")
        (path / "config.json").write_text(json.dumps(self.cfg, indent=1))

    @classmethod
    def load(cls, path):
        d = torch.load(Path(path) / "ensemble.pt", map_location="cpu", weights_only=False); c = d["cfg"]
        wm = cls(c["n_members"], c["width"], c["depth"], c["pw"], {k: c[k] for k in ("local", "events", "film", "ev210") if k in c}); wm.cfg = c; wm.net.load_state_dict(d["net"]); wm.O, wm.T, wm.obj_ids, wm.tool_ids = d["O"], d["T"], d["obj_ids"], d["tool_ids"]; wm.train_log = d.get("train_log", []); wm._stack(); return wm


def load_any(path):
    cfg = json.loads((Path(path) / "config.json").read_text())
    if cfg.get("kind") == "wm28":
        return GeomWM.load(path)
    if cfg.get("kind") == "wm31":
        from opportunistic_play.models.wm31 import GeomWM31
        return GeomWM31.load(path)
    from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
    return EnsembleWorldModel.load(path)
