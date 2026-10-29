"""World state representation and world-model input features (cube frame). Only CURRENT observations enter: no future
contacts, no goal. The same code builds features from logged data (training) and from predicted states (rollouts)."""
from __future__ import annotations

import numpy as np
import torch

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import MODE_IDX, contact_tokens
from opportunistic_play.envs.cube_scene import cube_vertices_body
from opportunistic_play.models import so3

STATE_KEYS = ("cp", "cR", "cv", "cw", "tp", "tR", "tv", "tw", "gap", "tok", "step", "eff")
N_SCALAR = 108
N_OUT = 47
OUT_SLICES = dict(dp=slice(0, 3), dth=slice(3, 6), v=slice(6, 9), w=slice(9, 12), tdp=slice(12, 15), tdth=slice(15, 18), dgap=slice(18, 19),
                  modes=slice(19, 43), logJ=slice(43, 46), gate=slice(46, 47))   # gate: logit "the cube moves this tick"
REG_DIMS = list(range(0, 19))
DT = 0.1


def state_from_measure(m: dict, agg: dict, modes: np.ndarray, geometry, step_geom: dict | None, eff_index: int = 0) -> dict:
    """World state dict (numpy) from one measurement: the entry point for play scoring and MPC."""
    st = dict(cp=np.asarray(m["p"], np.float32), cR=wxyz_to_R(m["q"]).as_matrix().astype(np.float32), cv=np.asarray(m["v"], np.float32),
              cw=np.asarray(m["w"], np.float32), tp=np.asarray(m["tcp_p"], np.float32), tR=wxyz_to_R(m["tcp_q"]).as_matrix().astype(np.float32),
              tv=np.asarray(m["tcp_v"], np.float32), tw=np.asarray(m["tcp_w"], np.float32), gap=np.array([m["gap"]], np.float32),
              tok=contact_tokens(agg, modes), step=step_vector(step_geom), eff=np.array(eff_index, np.int64))
    return st


def step_vector(step_geom: dict | None) -> np.ndarray:
    if step_geom is None:
        return np.zeros(7, np.float32)
    return np.concatenate([[1.0], step_geom["center"], step_geom["half"]]).astype(np.float32)


def to_torch(st: dict, device="cpu"):
    return {k: torch.as_tensor(np.asarray(v)).to(device) for k, v in st.items()}


def expand(st: dict, K: int):
    """Repeat a single state K times along a new batch dim."""
    return {k: v[None].expand(K, *v.shape).clone() for k, v in st.items()}


def box_sdf(P, h):
    """Signed distance of points P (..., 3) to the cube of half edge h (centered)."""
    q = P.abs() - h
    return q.clamp_min(0).norm(dim=-1) + q.max(dim=-1).values.clamp_max(0)


def features(st: dict, a: torch.Tensor, desc: torch.Tensor, edge: float):
    """Scalar features (B, N_SCALAR) and per-point features (B, N, 7) in the cube frame.
    desc: (B, N, 6) effector surface points + normals in the TCP frame."""
    B = a.shape[0]; h = edge / 2
    cR, cp = st["cR"], st["cp"]; cRt = cR.transpose(-1, -2)
    g_c = (cRt @ torch.tensor([0, 0, -1.0], dtype=cR.dtype, device=cR.device))
    V = torch.as_tensor(cube_vertices_body(edge), dtype=cR.dtype, device=cR.device)             # (8,3)
    vz = (V @ cRt)[..., 2] + cp[:, None, 2]                                                      # (B,8): vertex heights
    cv_c = (cRt @ st["cv"][..., None])[..., 0]; cw_c = (cRt @ st["cw"][..., None])[..., 0]
    tp_c = (cRt @ (st["tp"] - cp)[..., None])[..., 0]; tR_c = cRt @ st["tR"]
    tv_c = (cRt @ st["tv"][..., None])[..., 0]; tw_c = (cRt @ st["tw"][..., None])[..., 0]
    P_c = (desc[..., :3] @ tR_c.transpose(-1, -2)) + tp_c[:, None]                                # (B,N,3)
    N_c = desc[..., 3:] @ tR_c.transpose(-1, -2)
    sdf = box_sdf(P_c, h)                                                                        # (B,N)
    imin = sdf.argmin(-1)
    nearest = P_c[torch.arange(B), imin]                                                         # (B,3)
    prox = torch.stack([sdf.min(-1).values, (sdf < 0.01).float().mean(-1)], -1)
    xw_c = (cRt @ torch.tensor([1.0, 0, 0], dtype=cR.dtype, device=cR.device))
    stp = st["step"]; present = stp[:, :1]
    sc_c = (cRt @ (stp[:, 1:4] - cp)[..., None])[..., 0] * present
    step_top = (stp[:, 3:4] + stp[:, 6:7]) - vz.min(-1, keepdim=True).values
    scal = torch.cat([g_c, cp[:, 2:3], vz, cv_c, cw_c, tp_c, so3.rot6d(tR_c), tv_c, tw_c, st["gap"], prox, nearest, xw_c,
                      present, sc_c, stp[:, 4:7] * present, step_top * present, st["tok"].reshape(B, -1), a], -1)
    pts = torch.cat([P_c, N_c, sdf[..., None]], -1)
    return scal, pts, dict(P_c=P_c, sdf=sdf, vz=vz, g_c=g_c)


def _mode_probs(logits):
    return torch.softmax(logits.reshape(logits.shape[0], 3, 8), -1)


def compose(st: dict, a: torch.Tensor, y: torch.Tensor, desc: torch.Tensor, edge: float, hard_modes: bool = True):
    """Next world state from the model output y (B, N_OUT) in the cube frame of the current state. Contact tokens of the next
    state are derived from PREDICTED geometry and predicted modes (no simulator query)."""
    B = y.shape[0]; h = edge / 2
    cR, cp = st["cR"], st["cp"]
    dp, dth = y[:, OUT_SLICES["dp"]], y[:, OUT_SLICES["dth"]]
    cR2 = cR @ so3.exp(dth); cp2 = cp + (cR @ dp[..., None])[..., 0]
    cv2 = (cR @ y[:, OUT_SLICES["v"], None])[..., 0]; cw2 = (cR @ y[:, OUT_SLICES["w"], None])[..., 0]
    tdp = (cR @ y[:, OUT_SLICES["tdp"], None])[..., 0]; tdth = (cR @ y[:, OUT_SLICES["tdth"], None])[..., 0]
    tp2 = st["tp"] + tdp; tR2 = so3.exp(tdth) @ st["tR"]
    tv2 = tdp / DT; tw2 = tdth / DT
    gap2 = (st["gap"] + y[:, OUT_SLICES["dgap"]]).clamp(0.0, 0.085)
    probs = _mode_probs(y[:, OUT_SLICES["modes"]])                                               # (B,3,8)
    if hard_modes:
        onehot = torch.nn.functional.one_hot(probs.argmax(-1), 8).to(y.dtype)
    else:
        onehot = probs
    inactive = probs[..., MODE_IDX["none"]] + probs[..., MODE_IDX["release"]]
    active = (1 - inactive)
    if hard_modes:
        active = (active > 0.5).to(y.dtype)
    # predicted geometry in the NEW cube frame
    cRt2 = cR2.transpose(-1, -2); tR_c = cRt2 @ tR2; tp_c = (cRt2 @ (tp2 - cp2)[..., None])[..., 0]
    P_c = (desc[..., :3] @ tR_c.transpose(-1, -2)) + tp_c[:, None]
    sdf = box_sdf(P_c, h); imin = sdf.argmin(-1); near = P_c[torch.arange(B), imin]
    # project the nearest effector point onto the cube surface, normal into the cube = -outward face normal
    ax = near.abs().argmax(-1); outward = torch.nn.functional.one_hot(ax, 3).to(y.dtype) * torch.sign(torch.gather(near, 1, ax[:, None]))
    x_robot = near.clamp(-h, h); x_robot = torch.where(torch.nn.functional.one_hot(ax, 3).bool(), outward * h, x_robot)
    n_robot = -outward
    g_c2 = (cRt2 @ torch.tensor([0, 0, -1.0], dtype=y.dtype, device=y.device))
    V = torch.as_tensor(cube_vertices_body(edge), dtype=y.dtype, device=y.device)
    vz = (V @ cRt2)[..., 2]
    x_table = V[vz.argmin(-1)]; n_table = -g_c2
    stp = st["step"]; sc_c = (cRt2 @ (stp[:, 1:4] - cp2)[..., None])[..., 0]
    dv = (V[None] - sc_c[:, None]).abs() - stp[:, None, 4:7]
    dstep = dv.clamp_min(0).norm(dim=-1); x_step = V[dstep.argmin(-1)]
    n_step = x_step - sc_c; n_step = n_step / n_step.norm(dim=-1, keepdim=True).clamp_min(1e-6)
    xs = torch.stack([x_robot, x_table, x_step], 1); ns = torch.stack([n_robot, n_table, n_step], 1)   # (B,3,3)
    # relative tangential speed at the predicted contact (other body: TCP for the robot, static otherwise)
    cv_c2 = (cRt2 @ cv2[..., None])[..., 0]; cw_c2 = (cRt2 @ cw2[..., None])[..., 0]
    vpt = cv_c2[:, None] + torch.cross(cw_c2[:, None].expand(-1, 3, -1), xs, dim=-1)
    tv_c2 = (cRt2 @ tv2[..., None])[..., 0]
    vother = torch.stack([tv_c2, torch.zeros_like(tv_c2), torch.zeros_like(tv_c2)], 1)
    vrel = vpt - vother; vt = (vrel - (vrel * ns).sum(-1, keepdim=True) * ns).norm(dim=-1)
    logJ = y[:, OUT_SLICES["logJ"]].clamp_min(0)
    tok = torch.cat([active[..., None], xs * active[..., None], ns * active[..., None], onehot, (vt * active)[..., None], (logJ * active)[..., None]], -1)
    return dict(cp=cp2, cR=cR2, cv=cv2, cw=cw2, tp=tp2, tR=tR2, tv=tv2, tw=tw2, gap=gap2, tok=tok, step=stp, eff=st["eff"]), probs
