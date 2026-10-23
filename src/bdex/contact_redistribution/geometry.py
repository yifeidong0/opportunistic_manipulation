"""Frame helpers for the contact-transfer task (numpy + torch, wxyz quaternions)."""

from __future__ import annotations

import numpy as np
import sapien
import torch

from bdex.geometry import T, T_pq, inv, mat_to_quat, quat_to_mat  # noqa: F401 (re-exported)

FACE_NORMALS = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]], dtype=np.float64)   # object frame, faces 0..3
FACE_TANGENTS = np.array([[0, 1, 0], [-1, 0, 0], [0, -1, 0], [1, 0, 0]], dtype=np.float64)  # in-plane lateral axis


def face_point_obj(dims, face: int, s: float, h: float) -> np.ndarray:
    """Point on cuboid face `face` (object frame): lateral fraction s in [-1, 1], height fraction h in [0, 1]."""
    L, W, H = dims
    half = np.array([L, W, H]) / 2
    n = FACE_NORMALS[face]
    tang = FACE_TANGENTS[face]
    half_n = half[0] if face in (0, 2) else half[1]
    half_t = half[1] if face in (0, 2) else half[0]
    return n * half_n + tang * (s * half_t) + np.array([0, 0, (h - 0.5) * H])


def top_down_quat(yaw: float) -> np.ndarray:
    """TCP orientation with z pointing down and TCP x = world (cos yaw, sin yaw, 0)."""
    c, s = np.cos(yaw), np.sin(yaw)
    R = np.array([[c, s, 0.0], [s, -c, 0.0], [0.0, 0.0, -1.0]])
    return mat_to_quat(R)


def top_down_quat_torch(yaw: torch.Tensor) -> torch.Tensor:
    """Batched version of top_down_quat (wxyz)."""
    c, s = torch.cos(yaw), torch.sin(yaw)
    z = torch.zeros_like(yaw)
    R = torch.stack([torch.stack([c, s, z], -1), torch.stack([s, -c, z], -1), torch.stack([z, z, -torch.ones_like(yaw)], -1)], -2)
    return mat_to_quat_torch(R)


def mat_to_quat_torch(R: torch.Tensor) -> torch.Tensor:
    """Batched rotation matrix -> wxyz quaternion (robust branch selection)."""
    m00, m01, m02 = R[..., 0, 0], R[..., 0, 1], R[..., 0, 2]
    m10, m11, m12 = R[..., 1, 0], R[..., 1, 1], R[..., 1, 2]
    m20, m21, m22 = R[..., 2, 0], R[..., 2, 1], R[..., 2, 2]
    t = m00 + m11 + m22
    q = torch.zeros(R.shape[:-2] + (4,), device=R.device, dtype=R.dtype)
    c0 = t > 0
    s = torch.sqrt((t.clamp(min=-1) + 1.0)) * 2
    q0 = torch.stack([0.25 * s, (m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s], -1)
    s1 = torch.sqrt((1.0 + m00 - m11 - m22).clamp(min=1e-12)) * 2
    q1 = torch.stack([(m21 - m12) / s1, 0.25 * s1, (m01 + m10) / s1, (m02 + m20) / s1], -1)
    s2 = torch.sqrt((1.0 + m11 - m00 - m22).clamp(min=1e-12)) * 2
    q2 = torch.stack([(m02 - m20) / s2, (m01 + m10) / s2, 0.25 * s2, (m12 + m21) / s2], -1)
    s3 = torch.sqrt((1.0 + m22 - m00 - m11).clamp(min=1e-12)) * 2
    q3 = torch.stack([(m10 - m01) / s3, (m02 + m20) / s3, (m12 + m21) / s3, 0.25 * s3], -1)
    c1 = (m00 > m11) & (m00 > m22)
    c2 = m11 > m22
    q = torch.where(c0[..., None], q0, torch.where(c1[..., None], q1, torch.where(c2[..., None], q2, q3)))
    q = q / torch.linalg.norm(q, dim=-1, keepdim=True)
    return torch.where(q[..., :1] < 0, -q, q)


def quat_to_mat_torch(q: torch.Tensor) -> torch.Tensor:
    w, x, y, z = q.unbind(-1)
    return torch.stack([
        torch.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
        torch.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
        torch.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def quat_mul_torch(a, b):
    w1, x1, y1, z1 = a.unbind(-1)
    w2, x2, y2, z2 = b.unbind(-1)
    return torch.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], -1)


def quat_conj_torch(q):
    return q * torch.tensor([1.0, -1, -1, -1], device=q.device, dtype=q.dtype)


def rotvec_from_quat_torch(q: torch.Tensor) -> torch.Tensor:
    """Axis-angle vector of a wxyz quaternion (batched), shortest arc."""
    q = torch.where(q[..., :1] < 0, -q, q)
    w = q[..., 0].clamp(-1, 1)
    v = q[..., 1:]
    n = torch.linalg.norm(v, dim=-1).clamp(min=1e-9)
    ang = 2 * torch.atan2(n, w)
    return v / n[..., None] * ang[..., None]


def ik_qpos(env, p, q, seed=None, max_iter=300):
    """Pinocchio IK for the TCP (numpy, first env). Returns the full active-joint qpos or None."""
    u = env.unwrapped
    art = u.agent.robot._objs[0]
    pin = art.create_pinocchio_model()
    tcp_obj = u.agent.tcp._objs[0]
    tcp_idx = [l for l in art.links].index(tcp_obj)
    T_root = T(u.agent.robot.pose.p[0].cpu().numpy(), u.agent.robot.pose.q[0].cpu().numpy())
    M = inv(T_root) @ T(np.asarray(p), np.asarray(q))
    pp, qq = T_pq(M)
    q0 = u.agent.robot.get_qpos()[0].cpu().numpy().astype(np.float64) if seed is None else np.asarray(seed, np.float64)
    mask = np.array([1] * 7 + [0] * (len(q0) - 7), dtype=np.int32)
    sol, ok, err = pin.compute_inverse_kinematics(tcp_idx, sapien.Pose(p=pp, q=qq), initial_qpos=q0, active_qmask=mask,
                                                  max_iterations=max_iter)
    if not ok:
        return None
    sol = np.asarray(sol)
    lim = np.array([[-6.28, 6.28], [-2.059, 2.0944], [-6.28, 6.28], [-0.19198, 3.927], [-6.28, 6.28], [-1.69297, 3.1416], [-6.28, 6.28]])
    if np.any(sol[:7] < lim[:, 0]) or np.any(sol[:7] > lim[:, 1]):
        return None
    return sol
