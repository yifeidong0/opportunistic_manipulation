"""Phase 3.8 world-model prediction evidence (instructions §11.2): on held-out play segments (validation roots, sha256(ctx|root) % 5 == 0),
the same start state and the same executed primitive are shown as (left) the simulator's recorded rollout, (middle) the tick model L1-38
driving the v38 executor on its own predictions (imagine38; member-mean object pose solid, the five members as thin wireframes; the arm is not
predicted and is shown at rest, the tool at its predicted pose), and (right) the macro model L2-38 endpoint: a KEYFRAME only (the interval is
unmodelled and is labelled so), member-mean settled pose solid and the members as wireframes. All three panels run on the same clock at 1.0x;
the right panel holds its keyframe; sidebars give the measured and predicted settled rotation, the geodesic errors, durations and endpoint types.
Episodes are separated by 0.4 s of white. Nothing is interpolated or staged.
  OPLAY_SPLIT=... PYTHONPATH=src OPLAY_DEVICE=cpu python scripts/v38/wmvid38.py --wm results/phase_3_8/models/l1_full --l2 full_all_s0 --n 12 --out results/phase_3_8/videos/wm38/wm38.mp4"""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play36 as P36
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
from opportunistic_play.models import so3
from opportunistic_play.models.wm28 import load_any
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.phase38.imagine38 import imagine
from opportunistic_play.phase38.macro38 import FeatWM, Macro38
from opportunistic_play.phase38.prims38 import u_vec
from opportunistic_play.planning.eval28 import object_spec
from opportunistic_play.planning.mpc38 import Planner38

CAT = P36.CAT; PW, PH, SB = 560, 420, 230; FPS = 30; HOLD = 3; N_MEM = 5
SPLIT = json.load(open(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")))


def font(sz, bold=False):
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def pick_rows(root, n, seed=0):
    """Held-out (validation-root) segments with shards: face changes first, then others, spread over contexts; returns [(ctx_dir, scene, rec, shard key)]."""
    out = []; rng = np.random.default_rng(seed)
    for d in sorted(Path(root).iterdir()):
        if not (d / "index.json").exists():
            continue
        I = json.loads((d / "index.json").read_text())
        for si in range(len(I["scenes"])):
            rf = d / f"rec_{si:05d}.json"; nf = d / f"sc_{si:05d}.npz"
            if not rf.exists() or not nf.exists():
                continue
            for r in json.loads(rf.read_text()):
                if r.get("traj") is None or r["endpoint"] == "entry_fail" or r["family"] not in ("tpivot", "hpivot", "seat", "poke", "slide"):
                    continue
                root_key = f"{d.name}|{si}:{r.get('root')}"
                if int(hashlib.sha256(root_key.encode()).hexdigest()[:8], 16) % 5 != 0:
                    continue
                out.append((d, si, r))
    face = [x for x in out if x[2].get("face_change")]; rest = [x for x in out if not x[2].get("face_change")]; rng.shuffle(face); rng.shuffle(rest)
    sel = []; seen = set()
    for pool in (face, rest):
        for x in pool:
            if len(sel) >= n:
                break
            k = (x[0].name, x[2]["family"])
            if k in seen and len(pool) > n:
                continue
            seen.add(k); sel.append(x)
    return sel[:n]


class Ghosts:
    def __init__(self, u, n, color):
        import sapien
        o = u.obj; H = o.hull; ang = np.asarray(H.face_adjacency_angles); E = np.asarray(H.face_adjacency_edges)[ang > np.radians(12.0)]; Vh = np.asarray(H.vertices, float); E = E[np.argsort(-np.linalg.norm(Vh[E[:, 0]] - Vh[E[:, 1]], axis=1))][:90]; self.acts = []
        mtl = sapien.render.RenderMaterial(base_color=[*color, 1.0], emission=[c * 0.5 for c in color] + [1.0])
        for i in range(n):
            b = u.scene.create_actor_builder()
            for a_i, b_i in E:
                a_, b_ = Vh[a_i], Vh[b_i]; d = b_ - a_; L = float(np.linalg.norm(d))
                if L < 1e-4:
                    continue
                rot = R.align_vectors([d / L], [[1.0, 0.0, 0.0]])[0].as_quat(); b.add_capsule_visual(sapien.Pose(p=((a_ + b_) / 2).tolist(), q=[float(rot[3]), float(rot[0]), float(rot[1]), float(rot[2])]), radius=0.0009, half_length=L / 2, material=mtl)
            b.initial_pose = sapien.Pose(p=[2.0 + 0.1 * i, 2.0, -1.0]); self.acts.append(b.build_kinematic(name=f"mem_{i}_{len(u.scene.actors)}"))

    def place(self, poses):
        from mani_skill.utils.structs.pose import Pose
        for i, a in enumerate(self.acts):
            if i < len(poses):
                p, q = poses[i]; a.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None]))
            else:
                a.set_pose(Pose.create_from_pq(torch.tensor([[2.0 + 0.1 * i, 2.0, -1.0]]), torch.tensor([[1.0, 0, 0, 0]])))


class Episode:
    def __init__(self, d, si, r, wm, l2, feat):
        self.d, self.si, self.r = d, si, r; self.I = json.loads((d / "index.json").read_text()); self.M = self.I["manifest"]; self.sc = self.I["scenes"][si]; Z = np.load(d / f"sc_{si:05d}.npz"); j = r["traj"]; self.L = {k: Z[f"{j}/{k}"] for k in ("cube_p", "cube_q", "qpos", "tool_p", "tool_q", "tcp_p", "tcp_q", "cube_v", "cube_w", "tcp_v", "tcp_w", "tool_v", "tool_w", "T_GT", "tokens")}
        self.wm, self.l2, self.feat = wm, l2, feat

    def open(self):
        tool = self.M["tool"]; grasp = CAT["grasps"][self.M["grasp_id"]]; spec = object_spec(SPLIT, self.M["object_spec"]["asset"]); sc = self.sc; fx = [dict(name=f"fx{k}", center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0), mu=b.get("mu", 0.6)) for k, b in enumerate(sc["fixtures"])] or None; xy = sc["xy"]
        p0 = self.L["cube_p"][0]; self.cam = [[p0[0] + 0.42, p0[1] - 0.48, 0.30], [p0[0], p0[1], 0.03]]
        self.env = make_rigid_env(tool, np.asarray(grasp["T_GT"], float), grasp_width=grasp["width"], tool_collision=CAT["tools"][tool]["collision"], object_spec=spec, fixtures=fx, render=True, render_size=(PW, PH), cam=self.cam); u = self.env.unwrapped
        q = sc["q_start_xyzw"]; u.set_start(np.array([*xy, 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); self.env.reset(seed=1); self.u = u; self.q_rest = u.agent.robot.get_qpos().clone(); self.gh = Ghosts(u, N_MEM, (0.3, 0.6, 1.0)); self.gh2 = Ghosts(u, N_MEM, (1.0, 0.55, 0.2))
        self.geom = PhysicalToolGeometry(tool, u.tool_info, self.L["T_GT"][0].reshape(4, 4), working=(0.0, 0.3)); self.bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]; self.com_b = np.asarray(u.obj.hull.center_mass, float)
        self.wm.set_object(u.obj); self.wm.ensure_effector(tool); self.wm.freeze_rel = True

    def m0(self):
        L = self.L; k = 0; T = L["T_GT"][k].reshape(4, 4)
        return dict(p=L["cube_p"][k].astype(float), q=L["cube_q"][k].astype(float), v=L["cube_v"][k].astype(float), w=L["cube_w"][k].astype(float), tcp_p=L["tcp_p"][k].astype(float), tcp_q=L["tcp_q"][k].astype(float), tcp_v=L["tcp_v"][k].astype(float), tcp_w=L["tcp_w"][k].astype(float), tool_p=L["tool_p"][k].astype(float), tool_q=L["tool_q"][k].astype(float), qpos=L["qpos"][k].astype(float), T_GT=T, jaw_cmd=1.0, contacts=[], retained=True, tokens=L["tokens"][k])

    def predict(self):
        m0 = self.m0(); u = {k: (np.asarray(v, float) if isinstance(v, list) else v) for k, v in self.r["u"].items()}; sg = self.u.fixture_geometry() if self.bx else None
        ends, info = imagine(self.wm, m0, sg, u, self.geom, self.u.obj, self.bx, H=160); self.l1 = (ends, info)
        if self.l2 is not None:
            pl = Planner38(self.env, self.u, self.geom, self.u.obj, self.bx, None, self.wm, self.l2, self.feat, "ours38"); X = pl._x_row(m0, u)[None]; P = self.l2.predict(X, pl.oid, pl.tid); Rc = wxyz_to_R(m0["q"]); p0 = np.asarray(m0["p"]); self.l2_pred = []
            for k in range(P["mu"].shape[0]):
                mu = P["mu"][k, 0]; R2 = Rc * R.from_rotvec(mu[6:9]); self.l2_pred.append(dict(p=p0 + Rc.apply(mu[9:12]), q=R_to_wxyz(R2), ticks=float(np.expm1(mu[24])), ep=int(np.argmax(P["ep"][k, 0]))))
        else:
            self.l2_pred = None

    def render_sim(self, k):
        from mani_skill.utils.structs.pose import Pose
        u = self.u; L = self.L; k = min(k, len(L["cube_p"]) - 1); u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(L["cube_p"][k])[None], torch.as_tensor(L["cube_q"][k])[None])); u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(L["tool_p"][k])[None], torch.as_tensor(L["tool_q"][k])[None])); self.gh.place([]); self.gh2.place([])
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))

    def render_pred(self, poses_mean, poses_mem, tool_pq, ghost):
        from mani_skill.utils.structs.pose import Pose
        u = self.u; u.agent.robot.set_qpos(self.q_rest); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(poses_mean[0], np.float32))[None], torch.as_tensor(np.asarray(poses_mean[1], np.float32))[None]))
        if tool_pq is not None:
            u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tool_pq[0], np.float32))[None], torch.as_tensor(np.asarray(tool_pq[1], np.float32))[None]))
        else:
            u.tool.set_pose(Pose.create_from_pq(torch.tensor([[2.5, 2.5, -1.0]]), torch.tensor([[1.0, 0, 0, 0]])))
        ghost.place(poses_mem); (self.gh if ghost is self.gh2 else self.gh2).place([])
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))

    def close(self):
        self.env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default="results/phase_3_8/play/E"); ap.add_argument("--wm", required=True); ap.add_argument("--l2", default=None); ap.add_argument("--n", type=int, default=12); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=0); x = ap.parse_args()
    wm = load_any(x.wm); feat = l2 = None
    if x.l2:
        feat = FeatWM("results/phase_3_6/models/w36_G", "cpu"); l2 = Macro38.load(Path("results/phase_3_8/models") / f"l2_{x.l2}", feat, "cpu")
    rows = pick_rows(x.root, x.n, x.seed); out = Path(x.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); W = 3 * PW + SB; H = PH + 40
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-preset", "fast", str(tmp)], stdin=subprocess.PIPE); f1, f2, f3 = font(16, True), font(13), font(12); manifest = []; n_frames = 0
    def emit(im, n=HOLD):
        nonlocal n_frames; b = np.asarray(im.convert("RGB"), np.uint8).tobytes()
        for _ in range(n):
            proc.stdin.write(b); n_frames += 1
    for ei, (d, si, r) in enumerate(rows):
        E = Episode(d, si, r, wm, l2, feat); E.open()
        try:
            E.predict(); ends, info = E.l1; trace = info.get("trace", []) if ends is not None else []; L = E.L; n_sim = len(L["cube_p"]); R0 = wxyz_to_R(L["cube_q"][0]); com_b = E.com_b
            Rt = wxyz_to_R(L["tcp_q"][0]).as_matrix(); T_GT = L["T_GT"][0].reshape(4, 4)
            meas_rv = (R0.inv() * wxyz_to_R(r["graph"]["q2"])).as_rotvec(); meas_deg = float(np.degrees(np.linalg.norm(meas_rv)))
            l1_poses = []; l1_mem_end = []
            for tr in trace:
                cR = tr["cR"]; com = tr["com"]; Rm = so3.mean_rotation(torch.as_tensor(cR), 0).numpy(); cm = com.mean(0); p_mean = cm - Rm @ com_b; q_mean = R_to_wxyz(R.from_matrix(Rm)); mem = [(com[k] - cR[k] @ com_b, R_to_wxyz(R.from_matrix(cR[k]))) for k in range(cR.shape[0])]
                tp = tr["tp"].mean(0); T_WG = np.eye(4); T_WG[:3, :3] = Rt; T_WG[:3, 3] = tp; T_WT = T_WG @ T_GT; l1_poses.append(((p_mean, q_mean), mem, (T_WT[:3, 3], R_to_wxyz(R.from_matrix(T_WT[:3, :3])))))
            l1_end_deg = [float(np.degrees((R0.inv() * wxyz_to_R(e["m"]["q"])).magnitude())) for e in ends if e is not None] if ends else []; l1_err = [float(np.degrees((wxyz_to_R(e["m"]["q"]).inv() * wxyz_to_R(r["graph"]["q2"])).magnitude())) for e in ends if e is not None] if ends else []; l1_eps = [e["endpoint"] for e in ends if e is not None] if ends else []; l1_ticks = [e["t"] for e in ends if e is not None] if ends else []
            if E.l2_pred:
                l2_mem = [(e["p"], e["q"]) for e in E.l2_pred]; Rm2 = so3.mean_rotation(torch.as_tensor(np.stack([wxyz_to_R(q).as_matrix() for _, q in l2_mem])), 0).numpy(); p2m = np.mean([p for p, _ in l2_mem], 0); l2_mean = (p2m, R_to_wxyz(R.from_matrix(Rm2))); l2_deg = float(np.degrees((R0.inv() * R.from_matrix(Rm2)).magnitude())); l2_err = float(np.degrees((R.from_matrix(Rm2).inv() * wxyz_to_R(r["graph"]["q2"])).magnitude())); l2_ticks = float(np.mean([e["ticks"] for e in E.l2_pred])); l2_ep = ("released_settled", "handoff", "lost", "stalled", "aborted", "timeout", "safety", "no_contact")[int(np.bincount([e["ep"] for e in E.l2_pred]).argmax())]
                im_l2 = E.render_pred(l2_mean, l2_mem, None, E.gh2)
            else:
                im_l2 = None
            n_total = max(n_sim, len(l1_poses) + 1)
            for k in range(n_total):
                sim = E.render_sim(min(k, n_sim - 1)); kk = min(k, len(l1_poses) - 1)
                if l1_poses:
                    pm, mem, tpq = l1_poses[kk]; im1 = E.render_pred(pm, mem, tpq, E.gh)
                else:
                    im1 = Image.new("RGB", (PW, PH), (40, 40, 40))
                can = Image.new("RGB", (W, H), (245, 245, 243)); dc = ImageDraw.Draw(can)
                for j, (im, lab) in enumerate(((sim, "simulator (recorded rollout)"), (im1, "L1-38 closed-loop imagination (mean solid, members = blue wireframes; arm not predicted)"), (im_l2 if im_l2 is not None else Image.new("RGB", (PW, PH), (40, 40, 40)), "L2-38 endpoint KEYFRAME (interval unmodelled; members = orange wireframes)"))):
                    can.paste(im, (j * PW, 40)); dc.text((j * PW + 6, 6), lab if dc.textlength(lab, font=f2) < PW - 10 else lab[:70] + "…", font=f2, fill=(20, 20, 20))
                    if j == 2:
                        dc.rectangle([j * PW + 6, 46, j * PW + 150, 64], fill=(255, 255, 255)); dc.text((j * PW + 10, 48), "keyframe (held)", font=f3, fill=(200, 80, 0))
                    if j < 2 and ((j == 0 and k >= n_sim) or (j == 1 and k >= len(l1_poses))):
                        dc.rectangle([j * PW + 6, 46, j * PW + 120, 64], fill=(255, 255, 255)); dc.text((j * PW + 10, 48), "end (held)", font=f3, fill=(80, 80, 80))
                x0 = 3 * PW + 8; y = 44; dc.text((x0, 8), f"episode {ei + 1}/{len(rows)} · {r['family']}", font=f1, fill=(20, 20, 20))
                lines = [f"{E.M['tool'][4:]} · {E.M['object_spec']['asset'][:22]}", f"fixture {E.M['fixture']} · {d.name} s{si}", f"held-out root · t = {k / 10:.1f} s · 1.0×", "", f"measured: settled rot {meas_deg:.0f}° · {r['endpoint']}", f"  ticks {r['ticks']} + settle {r['settle_ticks']}" + (" · FACE CHANGE" if r.get("face_change") else ""), "",
                         f"L1-38: rot {np.mean(l1_end_deg):.0f}° (members {min(l1_end_deg):.0f}–{max(l1_end_deg):.0f}°)" if l1_end_deg else "L1-38: entry failed", f"  error {np.mean(l1_err):.0f}° · ticks {np.mean(l1_ticks):.0f} · {max(set(l1_eps), key=l1_eps.count)}" if l1_err else "", "",
                         (f"L2-38: rot {l2_deg:.0f}° · error {l2_err:.0f}°" if im_l2 is not None else "L2-38: n/a"), (f"  ticks {l2_ticks:.0f} · {l2_ep}" if im_l2 is not None else ""), f"  no-motion error {meas_deg:.0f}°"]
                for s in lines:
                    dc.text((x0, y), s, font=f2, fill=(30, 30, 30)); y += 17
                emit(can)
            emit(Image.new("RGB", (W, H), (255, 255, 255)), int(0.4 * FPS))
            manifest.append(dict(ctx=d.name, scene=si, family=r["family"], face_change=bool(r.get("face_change")), measured_deg=meas_deg, l1_mean_deg=float(np.mean(l1_end_deg)) if l1_end_deg else None, l1_err_deg=float(np.mean(l1_err)) if l1_err else None, l2_err_deg=(l2_err if im_l2 is not None else None), endpoint=r["endpoint"], l1_endpoints=l1_eps, ticks=r["ticks"], l1_ticks=l1_ticks, l2_ticks=(l2_ticks if im_l2 is not None else None)))
            print(json.dumps(manifest[-1]), flush=True)
        finally:
            E.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(episodes=manifest, frames=n_frames, seconds=n_frames / FPS, wm=x.wm, l2=x.l2, speed="1.0x"), indent=1)); print("done", n_frames / FPS, "s")


if __name__ == "__main__":
    main()
