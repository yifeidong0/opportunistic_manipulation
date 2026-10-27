"""Teacher references: object pose trajectory, manipulator contacts and wrench, contact modes, from DexCanvas (measured
hand contacts and forces) or from a tracked human video (Newton-Euler wrench). One format for both:
results/gct/teachers/<name>/reference.npz + meta.json.

Retargeting into the student's world: A = (yaw rotation theta about the vertical through the start position, translation
of the start position to the student's start xy); the table is z = 0 in both worlds.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from bdex.gct.motion import R_to_wxyz, kinematics, mode_labels, wrench_about, wxyz_to_R
from bdex.gct.objects import REPO, load_object

TEACHERS = REPO / "results" / "gct" / "teachers"
DEX = Path("/home/yif/datasets/dexcanvas")

# name -> source; the three DexCanvas demonstrations and the human video chosen for this stage
CATALOG = {
    "cube_tumble": dict(source="dexcanvas", shard="00075", row=89, traj="traj_00009611", object="cube2",
                        task="tumble a 5.2 cm cube 90 deg over its edge on the table", trim_deg=10),
    "cyl_lift": dict(source="dexcanvas", shard="00650", row=113, traj="traj_00082452", object="cylinder1",
                     task="pick an upright cylinder up 15 cm, swing it 75 deg and set it down upright 16 cm away"),
    "bowl_tilt": dict(source="dexcanvas", shard="00750", row=49, traj="traj_00094789", object="bowl",
                      task="drag a bowl with fingers inside it and tip it 46 deg up on its rim"),
    "ball_spin": dict(source="video", video="video/inhand-reorient.mp4", object="ball",
                      task="turn a 6.5 cm ball 360 deg in place (human video, palm as support)"),
    "puck_turn": dict(source="video", video="video/inhand-reorient-cylinder.mp4", object="puck", track="puck_video",
                      task="turn a 75 x 45 mm puck about its axis by one full turn (human video from above, palm as support)"),
}


def continuous_quat(q):
    q = np.array(q, float)
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    return q


def _trim(t, pos, quat, pre=0.15, post=0.25, eps_p=0.003, eps_r=np.deg2rad(3)):
    Rs = wxyz_to_R(quat)
    dp = np.linalg.norm(pos - pos[0], axis=1); dr = (Rs * Rs[0].inv()).magnitude()
    dpe = np.linalg.norm(pos - pos[-1], axis=1); dre = (Rs * Rs[-1].inv()).magnitude()
    mv = np.nonzero((dp > eps_p) | (dr > eps_r))[0]; me = np.nonzero((dpe > eps_p) | (dre > eps_r))[0]
    i0 = max(0, (mv[0] if len(mv) else 0) - int(pre / np.median(np.diff(t))))
    i1 = min(len(t) - 1, (me[-1] if len(me) else len(t) - 1) + int(post / np.median(np.diff(t))))
    return slice(i0, i1 + 1)


def from_dexcanvas(name, hz=50.0):
    import pyarrow.parquet as pq
    c = CATALOG[name]
    row = pq.ParquetFile(DEX / "data" / f"train-{c['shard']}.parquet").read_row_group(int(c["row"])).to_pylist()[0]
    assert row["trajectory_id"] == c["traj"], row["trajectory_id"]
    obj = load_object(c["object"])
    o = row["objects"][0]
    t = np.asarray(row["timestamps_s"], float); t = t - t[0]
    pos = np.asarray(o["position_world_m"], float)
    from scipy.spatial.transform import Rotation as R
    quat = continuous_quat(R_to_wxyz(R.from_rotvec(np.asarray(o["rotation_world_rotvec_rad"], float))))
    Rs = wxyz_to_R(quat)
    Wp = np.einsum("tij,mj->tmi", Rs.as_matrix(), obj.hull_pts) + pos[:, None]
    z_table = float(np.percentile(Wp[..., 2].min(1), 5))
    pos[:, 2] -= z_table
    # hand contacts: measured normal forces at points; wrench about the COM
    W = np.zeros((len(t), 6)); manip = np.zeros(len(t), bool); pts_obj = []
    for k, cs in enumerate(row["contacts"]):
        P, F, Po = [], [], []
        for cc in cs:
            for p in cc["points"]:
                f = np.asarray(p["normal_force_world_n"], float)
                if np.linalg.norm(f) < 1e-6:
                    continue
                P.append(np.asarray(p["position_world_m"], float) - [0, 0, z_table]); F.append(f)
                Po.append(np.asarray(p["position_object_m"], float))
        com = Rs[k].apply(obj.com) + pos[k]
        W[k] = wrench_about(P, F, com)
        manip[k] = np.linalg.norm(W[k, :3]) > 0.2
        pts_obj.append(np.asarray(Po).reshape(-1, 3))
    sl = _trim(t, pos, quat, eps_r=np.deg2rad(c.get("trim_deg", 3)))
    t, pos, quat, W, manip = t[sl], pos[sl], quat[sl], W[sl], manip[sl]; pts_obj = pts_obj[sl]
    t_offset = float(t[0]); t = t - t[0]
    # resample to hz (nearest frame for contacts)
    ti = np.arange(0, t[-1] + 1e-9, 1.0 / hz); idx = np.searchsorted(t, ti).clip(0, len(t) - 1)
    ref = dict(t=ti, pos=pos[idx], quat=continuous_quat(quat[idx]), W=W[idx], manip=manip[idx],
               contact_obj=[pts_obj[i] for i in idx])
    ref["modes"] = mode_labels(ref["t"], ref["pos"], ref["quat"], obj.hull_pts, ref["manip"])
    meta = dict(name=name, **{k: v for k, v in c.items()}, z_table_dataset=z_table, duration_s=float(ti[-1]),
                t_offset=t_offset, trimmed_frames=[int(sl.start), int(sl.stop)], wrench="measured hand normal forces (DexCanvas)",
                support="table contact from the object mesh (z <= 4 mm)")
    return ref, meta


def from_video(name, hz=50.0):
    """Reads the tracker output (scripts/gct/track_ball.py): the palm is the support (support flag = 1 throughout)."""
    c = CATALOG[name]
    d = TEACHERS / name
    vd = TEACHERS / c.get("track", "ball_video")                    # tracker output directory of this video
    z = np.load(vd / "tracked.npz") if (vd / "tracked.npz").exists() else np.load(vd / "reference.npz")
    obj = load_object(c["object"])
    ok = z["valid"].astype(bool)
    qk = "quat_loopclosed" if "quat_loopclosed" in z.files else "quat"
    t = z["t"][ok] - z["t"][ok][0]; pos = z["pos"][ok]; quat = continuous_quat(z[qk][ok])
    # camera axis (palm normal) -> world up: the palm is mapped to the table. Gravity points differently relative to the
    # palm (along the image) than relative to the table, so the video wrench is the gravity-free Newton-Euler part
    # [m a, I alpha] of the tracked motion; its split over fingers and palm is unobservable.
    v, om, a, al = kinematics(t, pos, quat, win_s=0.5)
    W = np.concatenate([obj.mass * a, (obj.inertia @ al.T).T], 1)
    manip = (z["n_rim_arcs"][ok] > 0) if "n_rim_arcs" in z.files else z["finger_contact"][ok].any(1)
    # fingertip contacts from skin pressing on the rim (scripts/gct/ball_overlay.py): points on the ball's equator (palm normal = z)
    # at the contact's image angle, in the ball frame; MediaPipe fingertips are unreliable on this palm-facing view
    cfile = vd / "contacts.npz"
    r_rim = obj.radius if obj.radius is not None else float(np.max(np.linalg.norm(obj.hull_pts[:, :2], axis=1)))   # sphere / cylinder rim
    if cfile.exists():
        A = np.load(cfile)["finger_angle_world"][: len(z["t"])][ok]
        Rq = wxyz_to_R(continuous_quat(z[qk][ok]))
        co_all = np.full((len(A), A.shape[1], 3), np.nan)
        for i in range(len(A)):
            a = A[i][~np.isnan(A[i])]
            if len(a):
                co_all[i, :len(a)] = Rq[i].inv().apply(np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], 1) * r_rim)
    else:
        co_all = z["contact_obj"][ok]
    sl = _trim(t, pos, quat, eps_p=0.004, eps_r=np.deg2rad(6))
    t_offset = float(t[sl][0] + z["t"][ok][0])
    t, pos, quat, W, manip = t[sl] - t[sl][0], pos[sl], quat[sl], W[sl], manip[sl]
    ti = np.arange(0, t[-1] + 1e-9, 1.0 / hz); idx = np.searchsorted(t, ti).clip(0, len(t) - 1)
    co = co_all[sl]
    ref = dict(t=ti, pos=pos[idx], quat=continuous_quat(quat[idx]), W=W[idx], manip=manip[idx],
               contact_obj=[co[i][~np.isnan(co[i]).any(1)] for i in idx])
    ref["pos"][:, 2] = obj.radius if obj.radius is not None else -float(obj.hull_pts[:, 2].min())   # resting height on the student's table
    ref["modes"] = mode_labels(ref["t"], ref["pos"], ref["quat"], obj.hull_pts, ref["manip"], support=np.ones(len(ti), bool))
    meta = dict(name=name, **c, t_offset=t_offset, duration_s=float(ti[-1]), wrench="Newton-Euler estimate of the tracked motion without gravity, [m a, I alpha] (video)",
                support="palm (treated as support, like the student's table)")
    return ref, meta


def save(name, ref, meta):
    d = TEACHERS / name; d.mkdir(parents=True, exist_ok=True)
    co = ref["contact_obj"]; k = max([len(x) for x in co] + [1])
    pad = np.full((len(co), k, 3), np.nan)
    for i, x in enumerate(co):
        pad[i, :len(x)] = x
    np.savez(d / "reference.npz", t=ref["t"], pos=ref["pos"], quat=ref["quat"], W=ref["W"], manip=ref["manip"],
             modes=ref["modes"], contact_obj=pad)
    (d / "meta.json").write_text(json.dumps(meta, indent=1, default=str))


def load(name) -> tuple[dict, dict]:
    d = TEACHERS / name
    z = np.load(d / "reference.npz")
    ref = {k: z[k] for k in z.files}
    return ref, json.loads((d / "meta.json").read_text())


def retarget(ref: dict, theta: float, start_xy, obj=None):
    """Teacher reference in the student's world: rotate about the vertical through the start position by theta, then
    translate the start position to start_xy. Wrenches and contact points rotate with it."""
    from scipy.spatial.transform import Rotation as R
    Rz = R.from_euler("z", theta)
    p0 = ref["pos"][0].copy()
    pos = Rz.apply(ref["pos"] - [p0[0], p0[1], 0]) + [start_xy[0], start_xy[1], 0]
    quat = continuous_quat(R_to_wxyz(Rz * wxyz_to_R(ref["quat"])))
    W = np.concatenate([Rz.apply(ref["W"][:, :3]), Rz.apply(ref["W"][:, 3:])], 1)
    out = dict(ref); out.update(pos=pos, quat=quat, W=W, theta=theta, start_xy=np.asarray(start_xy, float))
    v, om, a, al = kinematics(out["t"], pos, quat)
    out.update(v=v, w=om, a=a, alpha=al)
    return out
