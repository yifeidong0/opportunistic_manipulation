"""Regression tests for the contact-redistribution package (CPU only, no simulator except test_env_success_verifier)."""
import json

import numpy as np
import pytest
import torch

from bdex.contact_redistribution import geometry as G
from bdex.contact_redistribution import phase_inference as PI
from bdex.contact_redistribution import teacher_import as TI
from bdex.contact_redistribution.executor import delta_action, ROT_SIGN
from bdex.contact_redistribution.schemas import ContactPhase, StudentPlan, TeacherRecord
from bdex.geometry import quat_to_mat, yaw_quat


def test_quat_torch_roundtrip():
    rng = np.random.default_rng(0)
    for _ in range(20):
        q = rng.normal(size=4); q /= np.linalg.norm(q)
        R = quat_to_mat(q)
        q2 = G.mat_to_quat_torch(torch.as_tensor(R)[None])[0].numpy()
        assert np.allclose(quat_to_mat(q2), R, atol=1e-6)
        Rt = G.quat_to_mat_torch(torch.as_tensor(q)[None])[0].numpy()
        assert np.allclose(Rt, R, atol=1e-6)


def test_top_down_quat_axes():
    q = G.top_down_quat(0.3)
    R = quat_to_mat(q)
    assert np.allclose(R[:, 2], [0, 0, -1])
    assert np.allclose(R[:, 0], [np.cos(0.3), np.sin(0.3), 0])
    qt = G.top_down_quat_torch(torch.tensor([0.3]))[0].numpy()
    assert np.allclose(np.abs(qt @ q), 1.0, atol=1e-6)


def test_face_points_on_faces():
    dims = (0.12, 0.10, 0.06)
    for f in range(4):
        p = G.face_point_obj(dims, f, 0.5, 0.5)
        n = G.FACE_NORMALS[f]
        assert np.isclose(p @ n, 0.06 if f % 2 == 0 else 0.05)
        assert abs(p[2]) < 1e-9


def test_rotvec_and_delta_action_direction():
    p = torch.zeros(1, 3); q = torch.tensor([[1.0, 0, 0, 0]])
    pg = torch.tensor([[0.1, 0, 0]])
    qg = torch.tensor([[np.cos(0.2), 0, 0, np.sin(0.2)]], dtype=torch.float32)   # +0.4 rad about z
    a = delta_action(p, q, pg, qg, 0.02, 0.08, 1.0)
    assert a[0, 0] == 1.0 and a[0, 1] == 0 and a[0, 6] == 1.0
    assert np.sign(a[0, 5].item()) == np.sign(ROT_SIGN)          # controller sign is folded in
    assert abs(a[0, 5].item()) == 1.0                              # 0.4 rad > rot_step -> saturated


def test_lp_forces_balance_gravity_and_cones():
    pts = [np.array([0, 0, -0.03]), np.array([0, -0.05, 0.0]), np.array([0, 0.05, 0.0])]
    nrm = [np.array([0, 0, -1.0]), np.array([0, -1.0, 0]), np.array([0, 1.0, 0])]
    mus = [0.6, 0.8, 0.8]
    f_ext = np.array([0, 0, -2.45]); tau = np.zeros(3)
    f, ok = TI.solve_contact_forces(pts, nrm, mus, [True, True, True], f_ext, tau, [0, 1.0, 1.0])
    assert ok
    assert np.allclose(f.sum(0), -f_ext, atol=1e-6)
    tq = sum(np.cross(p, fi) for p, fi in zip(pts, f))
    assert np.allclose(tq, -tau, atol=1e-6)
    for fi, n, mu in zip(f, nrm, mus):
        fn = fi @ (-n)
        assert fn >= -1e-9                                      # unilateral
        ft = np.linalg.norm(fi - fn * (-n))
        assert ft <= mu * fn * (1 + 1e-6) + 1e-9                # inside the cone
    # fingers alone with a narrow cone need a large squeeze: f_n >= W / (2 mu)
    f2, ok2 = TI.solve_contact_forces(pts[1:], nrm[1:], [0.01, 0.01], [True, True], f_ext, tau)
    assert ok2 and min(f2[0] @ -nrm[1], f2[1] @ -nrm[2]) >= 2.45 / (2 * 0.01) * 0.99


def test_synthetic_teacher_consistency_and_phases():
    rec = TI.synthetic_teacher()
    assert rec.source == "synthetic"
    assert all(c["source"] == "synthetic" for c in rec.contacts)
    k = len(rec.t) // 2
    cs = [c for c in rec.contacts if abs(c["t"] - rec.t[k]) < 1e-9 and c["active"]]
    f = sum(np.array(c["f_obj"]) for c in cs)
    assert np.isclose(f[2], rec.mass * 9.81, atol=1e-3)         # airborne: contacts carry the weight
    ph = PI.infer_phases(rec)
    rot = [p for p in ph if p.objective["type"] == "yaw"]
    assert len(rot) == 1 and abs(np.degrees(rot[0].objective["delta_rad"]) - 90) < 5
    fns = {f["function"] for f in rot[0].functions}
    assert "drive_rotation" in fns and "support_weight" in fns
    assert rot[0].internal_force_pairs                            # opposing fingertip squeeze is kept
    d = ContactPhase.from_dict(json.loads(json.dumps(rot[0].to_dict())))
    assert d.phase_id == rot[0].phase_id


def test_schema_roundtrip(tmp_path):
    rec = TI.synthetic_teacher(dt=0.1)
    rec.save(tmp_path / "r.json")
    r2 = TeacherRecord.load(tmp_path / "r.json")
    assert r2.name == rec.name and len(r2.contacts) == len(rec.contacts)
    sp = StudentPlan("p", {}, "jaw", [dict(face=1, s=0.1, h=0.5, delta=0.0, dist=0.05)], "functional")
    sp.save(tmp_path / "p.json")
    assert StudentPlan.load(tmp_path / "p.json").phases[0]["face"] == 1


def test_human_video_importer_marks_unknowns():
    rec = TI.synthetic_teacher(dt=1 / 30)
    from scripts_cr_helpers import annotation_from  # noqa
    ann = annotation_from(rec, "video_test", noise_px=0.0)
    hrec, diag = TI.human_video_record(ann)
    assert hrec.source == "human_video" and hrec.mass is None
    assert all(not c["f_known"] for c in hrec.contacts)
    assert all("f_obj" in c["unknown"] for c in hrec.contacts)
    assert diag["reprojection_face_distance_m"]["mean"] < 0.03
    ph = PI.infer_phases(hrec)
    assert any(p.objective["type"] == "yaw" for p in ph)
    assert all("contact_forces" in p.unobserved for p in ph)


def test_env_success_verifier_cpu():
    """The success predicate is measured state only: a cuboid placed at the goal yaw by the reset (test-only option)
    satisfies goal_now; a tilted one does not."""
    from bdex.envs.cube_contact_transfer import make_env, quat_to_euler_zyx
    env = make_env(1, "physx_cpu", render=False)
    u = env.unwrapped
    env.reset(seed=0)
    obs, r, term, trunc, info = env.step(torch.zeros(1, 7))
    assert not bool(info["goal_now"][0]) and float(info["yaw_err_deg"][0]) > 80
    # rotate the cuboid in place by the goal yaw (test-only teleport, never used in episodes)
    import sapien
    from mani_skill.utils.structs.pose import Pose
    p = u.cube.pose.p.clone(); yaw = u.yaw_goal.clone()
    q = torch.stack([torch.cos(yaw / 2), 0 * yaw, 0 * yaw, torch.sin(yaw / 2)], -1)
    u.cube.set_pose(Pose.create_from_pq(p, q))
    for _ in range(3):
        obs, r, term, trunc, info = env.step(torch.zeros(1, 7))
    assert float(info["yaw_err_deg"][0]) < 1.0 and bool(info["goal_now"][0])
    env.close()
