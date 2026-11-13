"""Phase 3.1 world model W31: the Phase 2.8 geometry-conditioned ensemble (wm28.GeomWM) with the held tool as an independent body.
State += the tool's pose in the TCP frame (gR, gt = T_GT). The tool's geometry table is stored in the TOOL BODY frame and transformed by the
current (at training: measured; at rollout: predicted) T_GT into the TCP frame at every step; the finger table is static in the TCP frame.
Output += a 6-vector tool-relative increment (translation in the TCP frame / 2 mm, rotation vector / 0.02 rad) and the composed next T_GT.
`freeze_rel=True` zeroes that increment at inference (the constant-relative-pose baseline: an inference ablation, not a separately trained model).
No contact channels enter the model; drops are not predicted explicitly (the relative-pose increment carries slip)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.models import so3
from opportunistic_play.models.wm28 import GeomWM, GeomNet, N_SCAL, N_OUT, OUT, SCALE, NP_TOOL, _box_surface
from opportunistic_play.envs.effectors import FINGER_LO, FINGER_HI

N_SCAL31 = N_SCAL + 9; OUT31 = dict(OUT, gres=(N_OUT, N_OUT + 6)); N_OUT31 = N_OUT + 6; SCALE_GT, SCALE_GTH = 0.002, 0.02; N_FINGER = 36
BARE_EFFECTOR = "bare"


def bare_tool_tables(np_tool=NP_TOOL):
    """Phase 3.6 bare closed gripper: zero tool-body points (body flag 0 everywhere, so T_GT never moves a point). The last N_FINGER rows are the
    same finger samples as every tool table; the remaining np_tool - N_FINGER rows (the table must have np_tool rows to stack with the tools) are
    further deterministic samples of the finger box FINGER_LO/HI, also static in the TCP frame."""
    rng = np.random.default_rng(0); Pf, Nf = _box_surface(FINGER_LO, FINGER_HI, 6, rng); Pf = np.asarray(Pf)[:N_FINGER]; Nf = np.asarray(Nf)[:N_FINGER]
    n_x = np_tool - N_FINGER; Px, Nx = _box_surface(FINGER_LO, FINGER_HI, max(1, int(np.ceil(n_x / 6))), np.random.default_rng(1)); Px = np.asarray(Px)[:n_x]; Nx = np.asarray(Nx)[:n_x]
    return dict(pts=np.concatenate([Px, Pf]).astype(np.float32), nor=np.concatenate([Nx, Nf]).astype(np.float32), curv=np.zeros(np_tool, np.float32), body=np.zeros(np_tool, np.float32))


def physical_tool_tables(tool_id, np_tool=NP_TOOL, working=(0.0, 0.3)):
    """Tool surface samples (body frame) + finger samples (TCP frame) for a physically held tool. Deterministic (seed 0) and cached under
    results/phase_3_1/tool_tables/ so that an environment without the simulator (GPU training) can build the same tables."""
    if tool_id == BARE_EFFECTOR:
        return bare_tool_tables(np_tool)
    from opportunistic_play.common import REPO
    cf = REPO / "results/phase_3_1/tool_tables" / f"{tool_id.replace(':', '_')}_np{np_tool}_w{working[0]:.2f}-{working[1]:.2f}.npz"
    if cf.exists():
        z = np.load(cf); return dict(pts=z["pts"], nor=z["nor"], curv=z["curv"], body=z["body"])
    from opportunistic_play.envs.physical_tool import tool_assets, PhysicalToolGeometry
    from opportunistic_play.envs.effectors import EFFECTORS, ensure_registered
    ensure_registered(tool_id); A = tool_assets(EFFECTORS[tool_id]["asset"]); g = PhysicalToolGeometry(tool_id, A, np.eye(4), n_surface=96, working=working)
    rng = np.random.default_rng(0); n_t = np_tool - N_FINGER; idx = rng.choice(len(g.P_body), size=n_t, replace=False); P = g.P_body[idx]; N = g.N_body[idx]
    D = np.linalg.norm(P[:, None] - P[None], axis=2); nn_ = np.argsort(D, 1)[:, 1:7]; curv = 1.0 - (N[nn_] * N[:, None]).sum(2).mean(1)
    Pf, Nf = _box_surface(FINGER_LO, FINGER_HI, 6, rng); Pf = np.asarray(Pf)[:N_FINGER]; Nf = np.asarray(Nf)[:N_FINGER]
    out = dict(pts=np.concatenate([P, Pf]).astype(np.float32), nor=np.concatenate([N, Nf]).astype(np.float32), curv=np.concatenate([curv, np.zeros(len(Pf))]).astype(np.float32), body=np.concatenate([np.ones(n_t), np.zeros(N_FINGER)]).astype(np.float32))
    cf.parent.mkdir(parents=True, exist_ok=True); tmp = cf.with_suffix(".tmp.npz"); np.savez(tmp, **out); tmp.rename(cf); return out


class GeomWM31(GeomWM):
    is_wm31 = True

    def __init__(self, n_members=5, width=512, depth=3, pw=64, cfg_extra=None):
        super().__init__(n_members, width, depth, pw, cfg_extra); self.cfg["kind"] = "wm31"; self.cfg["physical_tool"] = True
        from opportunistic_play.models.wm28 import N_PAIR_LOCAL, N_SCAL_LOCAL
        loc = bool(self.cfg.get("local", False))                                 # Phase 3.8: contact-local pair/scalar features (wm28 `local`), off by default
        self.net = GeomNet(n_members, width, depth, pw, 13 + N_PAIR_LOCAL * loc, N_SCAL31 + N_SCAL_LOCAL * loc, N_OUT31, film=bool(self.cfg.get("film", False))); self.T["body"] = []; self.freeze_rel = False

    def add_tool(self, eid):
        if eid in self.tool_ids:
            return self.tool_ids[eid]
        t = physical_tool_tables(eid, working=tuple(self.cfg.get("working", {}).get(eid, (0.0, 0.3)))); self.tool_ids[eid] = len(self.tool_ids)
        for k in self.T:
            self.T[k].append(t[k])
        self._stack(); return self.tool_ids[eid]

    def tool_in_tcp(self, st):
        """Tool-body points mapped by the current T_GT; finger points unchanged. (B,N,3) points and normals in the TCP frame."""
        T = self.Tt; tid = st["tid"]; P = T["pts"][tid]; N = T["nor"][tid]; body = T["body"][tid][..., None]; gR = st["gR"]; gt = st["gt"]
        Pt = P @ gR.transpose(1, 2) + gt[:, None]; Nt = N @ gR.transpose(1, 2)
        return body * Pt + (1 - body) * P, body * Nt + (1 - body) * N, T["curv"][tid]

    def prep(self, st, a):
        RF, scal, sets, aux = self._prep_core(st, a, *self.tool_in_tcp(st))
        W = lambda v: (v[..., None, :] @ RF)[..., 0, :]
        scal = torch.cat([scal, W(st["gt"]) / 0.1, so3.rot6d(st["gR"])], -1)
        return RF, scal, sets, aux

    def compose(self, st, a, y, RF, aux, hard=False):
        out = super().compose(st, a, y, RF, aux, hard=hard); g = y[:, OUT31["gres"][0]:OUT31["gres"][1]]
        if self.freeze_rel:
            g = torch.zeros_like(g)
        dt = g[:, :3].clamp(-3, 3) * SCALE_GT; dth = g[:, 3:6].clamp(-3, 3) * SCALE_GTH
        out["gt"] = st["gt"] + dt; out["gR"] = so3.exp(dth) @ st["gR"]; return out

    def state_from_measure(self, m, step_geom, tid=None, oid=None):
        s = super().state_from_measure(m, step_geom, tid, oid); T = np.asarray(m["T_GT"], np.float32); d = self.dev
        s["gR"] = torch.as_tensor(T[:3, :3], device=d); s["gt"] = torch.as_tensor(T[:3, 3], device=d); return s

    @torch.no_grad()
    def rollout_core(self, st0, core, tp0, tR0):
        """As GeomWM.rollout_core, plus the predicted relative tool pose per step (members' mean translation / rotation)."""
        self.net.eval(); d = self.dev; K, H, _ = core.shape; M = self.n_members; n = M * K
        s = {k: v[None].expand(n, *v.shape).clone() for k, v in st0.items()}
        s["tp"] = torch.as_tensor(np.tile(tp0, (M, 1)), dtype=torch.float32, device=d); s["tR"] = torch.as_tensor(np.tile(tR0, (M, 1, 1)), dtype=torch.float32, device=d)
        s["tv"] = torch.zeros_like(s["tv"]); s["tw"] = torch.zeros_like(s["tw"]); A = torch.as_tensor(core, device=d).repeat(M, 1, 1)
        cR = torch.zeros(M, K, H, 3, 3); cp = torch.zeros(M, K, H, 3); tp = torch.zeros(M, K, H, 3); pc = torch.zeros(M, K, H); pf = torch.zeros(M, K, H); gt = torch.zeros(M, K, H, 3); gR = torch.zeros(M, K, H, 3, 3)
        for h in range(H):
            s, y = self.step_members(s, A[:, h], hard=True)
            cR[:, :, h] = s["cR"].reshape(M, K, 3, 3).cpu(); cp[:, :, h] = s["com"].reshape(M, K, 3).cpu(); tp[:, :, h] = s["tp"].reshape(M, K, 3).cpu(); gt[:, :, h] = s["gt"].reshape(M, K, 3).cpu(); gR[:, :, h] = s["gR"].reshape(M, K, 3, 3).cpu()
            pc[:, :, h] = torch.sigmoid(y[:, OUT["contact"][0]]).reshape(M, K).cpu(); pf[:, :, h] = y[:, OUT["force"][0]].reshape(M, K).cpu()
        Rm = so3.mean_rotation(cR, 0); dis = so3.geodesic(cR, Rm[None].expand_as(cR)).mean(0); gRm = so3.mean_rotation(gR, 0)
        g0 = st0["gt"].cpu()[None, None]; slip = (gt - g0).norm(dim=-1).mean(0)
        return dict(cube_R=Rm.numpy(), cube_p=cp.mean(0).numpy(), tcp_p=tp.mean(0).numpy(), disagreement=dis.numpy(), contact_prob=pc.mean(0).numpy(), force_proxy=pf.mean(0).numpy(), cube_R_members=cR.numpy(), cube_p_members=cp.numpy(), tool_gt=gt.mean(0).numpy(), tool_gR=gRm.numpy(), tool_slip=slip.numpy())

    @classmethod
    def load(cls, path):
        d = torch.load(Path(path) / "ensemble.pt", map_location="cpu", weights_only=False); c = d["cfg"]
        wm = cls(c["n_members"], c["width"], c["depth"], c["pw"], {k: c[k] for k in ("film", "working", "local") if k in c}); wm.cfg = c; wm.net.load_state_dict(d["net"]); wm.O, wm.T, wm.obj_ids, wm.tool_ids = d["O"], d["T"], d["obj_ids"], d["tool_ids"]; wm.train_log = d.get("train_log", []); wm._stack(); return wm
