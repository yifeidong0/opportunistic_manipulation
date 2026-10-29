"""Batched SO(3) helpers in torch (rotation matrices)."""
from __future__ import annotations

import torch


def hat(w):
    x, y, z = w[..., 0], w[..., 1], w[..., 2]; o = torch.zeros_like(x)
    return torch.stack([torch.stack([o, -z, y], -1), torch.stack([z, o, -x], -1), torch.stack([-y, x, o], -1)], -2)


def exp(w):
    """Rodrigues: rotvec (..., 3) -> rotation matrix (..., 3, 3)."""
    th = w.norm(dim=-1, keepdim=True).clamp_min(1e-9)
    k = w / th; K = hat(k); th = th[..., None]
    I = torch.eye(3, dtype=w.dtype, device=w.device).expand(K.shape)
    return I + torch.sin(th) * K + (1 - torch.cos(th)) * (K @ K)


def log(Rm):
    """Rotation matrix (..., 3, 3) -> rotvec (..., 3), stable near 0 and pi."""
    tr = Rm[..., 0, 0] + Rm[..., 1, 1] + Rm[..., 2, 2]
    cos = ((tr - 1) / 2).clamp(-1 + 1e-7, 1 - 1e-7); th = torch.acos(cos)
    v = torch.stack([Rm[..., 2, 1] - Rm[..., 1, 2], Rm[..., 0, 2] - Rm[..., 2, 0], Rm[..., 1, 0] - Rm[..., 0, 1]], -1)
    small = th < 1e-4
    scale = torch.where(small, 0.5 + th ** 2 / 12, th / (2 * torch.sin(th)))
    out = v * scale[..., None]
    # near pi: use the symmetric part
    big = th > 3.0
    if big.any():
        A = (Rm + Rm.transpose(-1, -2)) / 2 - torch.eye(3, dtype=Rm.dtype, device=Rm.device)
        diag = torch.diagonal(A, dim1=-2, dim2=-1); ax = (diag / 2 + 0.5).clamp_min(0).sqrt()
        sgn = torch.sign(v); sgn = torch.where(sgn == 0, torch.ones_like(sgn), sgn)
        ax = ax * sgn; ax = ax / ax.norm(dim=-1, keepdim=True).clamp_min(1e-9)
        out = torch.where(big[..., None], ax * th[..., None], out)
    return out


def geodesic(Ra, Rb):
    """Angle (rad) between rotations (..., 3, 3)."""
    M = Ra.transpose(-1, -2) @ Rb
    tr = M[..., 0, 0] + M[..., 1, 1] + M[..., 2, 2]
    return torch.acos(((tr - 1) / 2).clamp(-1 + 1e-7, 1 - 1e-7))


def mean_rotation(Rs, dim=0):
    """Chordal mean of rotations along `dim` projected to SO(3) (SVD)."""
    M = Rs.mean(dim)
    U, _, Vh = torch.linalg.svd(M)
    d = torch.det(U @ Vh); S = torch.ones_like(d)[..., None].repeat_interleave(3, -1); S[..., 2] = torch.sign(d)
    return U @ torch.diag_embed(S) @ Vh


def rot6d(Rm):
    return torch.cat([Rm[..., :, 0], Rm[..., :, 1]], -1)
