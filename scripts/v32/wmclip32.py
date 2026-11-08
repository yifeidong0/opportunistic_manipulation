"""Phase 3.2 copy of scripts/v31/wmclip31.py: W32, 3.2 grasp bank and play data, nest parked, 1.0x playback (3 frames per 0.1 s tick at 30 fps,
CLAUDE.md 2026-11-08), at most one window per tool so that the clip spans many tool categories. Original description: W31 prediction against the simulator (Phase 2.9 clips29 'wm' mode for the physical tool). Play episodes are replayed from the logged data
(object and tool at their logged poses, arm posed by IK from the logged TCP pose, fingers nominally closed: finger joints are not logged in play);
on top, outlines of the world model's free-running prediction from the window's first state under the logged actions: predicted object (green),
predicted tool pose (orange, W31's relative tool pose composed with the logged gripper pose) and the constant-relative-pose baseline's tool
(blue). Per-tick errors in the sidebar. Windows: validation episodes of the trainer's own split (same loader, same seed), chosen by a declared
rule (object motion / tool slip / plain contact), written per window atomically and concatenated with 0.4 s white separators at 0.6x playback.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v32/wmclip32.py --wm results/phase_3_2/wm/w32 --out results/phase_3_2/videos/wm_tool_object_prediction.mp4"""
import argparse, json, os, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
import opportunistic_play.models.train28 as T28
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.envs.physical_tool import make_phys_env
from opportunistic_play.models import so3
from opportunistic_play.models.wm28 import load_any
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec
from opportunistic_play.reporting.mosaic import project

W, H, SB = 640, 480, 250; FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; TB = json.loads(Path(os.environ["OPLAY_SPLIT"]).read_text()); BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json"))


def mean_state(s, M):
    cR = so3.mean_rotation(s["cR"].reshape(M, -1, 3, 3), 0)[0]; gR = so3.mean_rotation(s["gR"].reshape(M, -1, 3, 3), 0)[0]
    return cR.cpu().numpy(), s["com"].reshape(M, -1, 3).mean(0)[0].cpu().numpy(), gR.cpu().numpy(), s["gt"].reshape(M, -1, 3).mean(0)[0].cpu().numpy()


def rollout(wm, D, i0, Hn, freeze_rel):
    M = wm.n_members; i = torch.as_tensor(np.full(M, i0), device=D.dev); s = D.state(i); old = wm.freeze_rel; wm.freeze_rel = freeze_rel; out = [mean_state(s, M)]
    with torch.no_grad():
        for k in range(Hn):
            a = D.a[i + k]; y, RF, aux = wm.predict(s, a); s = wm.compose(s, a, y, RF, aux, hard=True); out.append(mean_state(s, M))
    wm.freeze_rel = old; return out


def choose(D, Hn, n_motion, n_slip, n_plain, rng):
    """Window starts: validation, >= Hn ticks left, contact within 5 ticks; motion = object moved > 3 cm or turned > 15 deg over the window;
    slip = relative tool pose changed > 5 mm or > 8 deg; plain = contact without either. One window per episode."""
    ok = D.val & (D.left_np >= Hn) & D.contact; idx = np.where(ok)[0]; com = D.s["com"].cpu().numpy(); cR = D.s["cR"].cpu().numpy(); gt = D.s["gt"].cpu().numpy(); gR = D.s["gR"].cpu().numpy(); left = np.asarray(D.left_np); ep = np.cumsum(np.r_[1, (np.diff(left) > 0).astype(int)])
    mot = np.array([np.linalg.norm(com[i + Hn] - com[i]) > 0.03 or np.degrees(np.linalg.norm(R.from_matrix(cR[i + Hn] @ cR[i].T).as_rotvec())) > 15 for i in idx])
    slp = np.array([np.linalg.norm(gt[i + Hn] - gt[i]) > 0.005 or np.degrees(np.linalg.norm(R.from_matrix(gR[i + Hn] @ gR[i].T).as_rotvec())) > 8 for i in idx])
    pick = []; used = set(); tools = set(); tid = D.tid.cpu().numpy() if torch.is_tensor(D.tid) else np.asarray(D.tid)
    for mask, n in ((mot & ~slp, n_motion), (slp, n_slip), (~mot & ~slp, n_plain)):
        cand = [int(i) for i, m in zip(idx, mask) if m and ep[i] not in used]; rng.shuffle(cand); k = 0
        for i in cand:
            if k < n and int(tid[i]) not in tools:
                pick.append(i); used.add(ep[i]); tools.add(int(tid[i])); k += 1
    return pick


class Scene:
    def __init__(self, tool, asset, cam, collision):
        self.env = make_phys_env(tool, tool_collision=collision, render=True, render_size=(W, H), cam=cam, object_spec=object_spec(TB, asset)); self.u = self.env.unwrapped; self.cam = cam; self.env.reset(seed=1); self.u.park_nest()
        self.obj = ObjectModel.from_spec(object_spec(TB, asset)); self.com_b = np.asarray(self.obj.hull.center_mass, float); self.tool_V = np.asarray(self.u.tool_info["hull"].vertices, float); self.q_prev = None

    def frame(self, tp, tR, com, cR, T_GT):
        from mani_skill.utils.structs.pose import Pose
        u = self.u; T_WG = np.eye(4); T_WG[:3, :3] = tR; T_WG[:3, 3] = tp; q, ok = u.ik_arm(T_WG, self.q_prev); self.q_prev = q if ok else self.q_prev
        qpos = np.r_[np.asarray(q, np.float32)[:7], np.full(6, 0.45, np.float32)]; u.agent.robot.set_qpos(torch.as_tensor(qpos)[None])
        p = com - cR @ self.com_b; u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(p, dtype=torch.float32)[None], torch.as_tensor(R_to_wxyz(R.from_matrix(cR)), dtype=torch.float32)[None]))
        T_WT = T_WG @ T_GT; u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(T_WT[:3, 3], dtype=torch.float32)[None], torch.as_tensor(R_to_wxyz(R.from_matrix(T_WT[:3, :3])), dtype=torch.float32)[None]))
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)), T_WG

    def outline(self, im, V, col, width=3):
        P = np.array([project(x, self.cam, (W, H)) for x in V]); h = ConvexHull(P); d = ImageDraw.Draw(im); L = [tuple(P[i]) for i in h.vertices]; d.line(L + [L[0]], fill=col, width=width)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--wm", required=True); ap.add_argument("--roots", nargs="+", default=["results/phase_3_2/wmdata"]); ap.add_argument("--out", required=True); ap.add_argument("--H", type=int, default=40); ap.add_argument("--n", nargs=3, type=int, default=[6, 5, 3]); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    dev = "cpu"; wm = load_any(a.wm); wm.to(dev); wm.net.eval(); dirs = sorted(p.parent for r in a.roots for p in Path(r).glob("*/*/ds/index.json")); D = T28.Data(wm, dirs, dev, seed=a.seed); wm._stack()
    inv_o = {v: k for k, v in wm.obj_ids.items()}; inv_t = {v: k for k, v in wm.tool_ids.items()}; rng = np.random.default_rng(a.seed); picks = choose(D, a.H, *a.n, rng); print("windows", picks, flush=True)
    out = Path(a.out); parts_d = out.with_suffix(".parts"); parts_d.mkdir(parents=True, exist_ok=True); f1 = ImageFont.truetype(FONT, 17); f2 = ImageFont.truetype(FONT, 13); man = []; parts = []
    for wi, i0 in enumerate(picks):
        part = parts_d / f"w{wi:02d}.mp4"; parts.append(part); oid = int(D.oid[i0]); tid = int(D.tid[i0]); okey = inv_o[oid]; tkey = inv_t[tid]; asset = okey.split(":")[-1] if ":" in okey else okey
        pred = rollout(wm, D, i0, a.H, False); base = rollout(wm, D, i0, a.H, True); gt = [mean_state(D.state(torch.as_tensor(np.full(wm.n_members, i0 + k))), wm.n_members) for k in range(a.H + 1)]
        tp = D.s["tp"][i0:i0 + a.H + 1].cpu().numpy(); tR = D.s["tR"][i0:i0 + a.H + 1].cpu().numpy(); com0 = gt[0][1]; cam = ([com0[0] + 0.26, com0[1] - 0.36, 0.30], [com0[0], com0[1], 0.04])
        rec = dict(window=wi, i0=int(i0), tool=tkey, object=okey, H=a.H, err=[])
        if not part.exists():
            sc = Scene(tkey, asset, cam, BANK["tools"][tkey]["collision"]); frames = []
            for k in range(a.H + 1):
                cR, com, gR, gtv = gt[k]; T_GT = np.eye(4); T_GT[:3, :3] = gR; T_GT[:3, 3] = gtv; im, T_WG = sc.frame(tp[k], tR[k], com, cR, T_GT)
                pcR, pcom, pgR, pgt = pred[k]; bcR, bcom, bgR, bgt = base[k]
                sc.outline(im, (pcR @ np.asarray(sc.obj.hull.vertices, float).T).T + (pcom - pcR @ sc.com_b), (40, 220, 90))
                Tp = np.eye(4); Tp[:3, :3] = pgR; Tp[:3, 3] = pgt; Tw = T_WG @ Tp; sc.outline(im, (Tw[:3, :3] @ sc.tool_V.T).T + Tw[:3, 3], (255, 150, 30))
                Tb = np.eye(4); Tb[:3, :3] = bgR; Tb[:3, 3] = bgt; Tw = T_WG @ Tb; sc.outline(im, (Tw[:3, :3] @ sc.tool_V.T).T + Tw[:3, 3], (90, 160, 255), 2)
                e_rot = np.degrees(np.linalg.norm(R.from_matrix(pcR @ cR.T).as_rotvec())); e_pos = 100 * np.linalg.norm(pcom - com); e_grot = np.degrees(np.linalg.norm(R.from_matrix(pgR @ gR.T).as_rotvec())); e_gpos = 1000 * np.linalg.norm(pgt - gtv)
                b_grot = np.degrees(np.linalg.norm(R.from_matrix(bgR @ gR.T).as_rotvec())); b_gpos = 1000 * np.linalg.norm(bgt - gtv); rec["err"].append([round(float(x), 2) for x in (e_rot, e_pos, e_grot, e_gpos, b_grot, b_gpos)])
                can = Image.new("RGB", (W + SB, H), (18, 20, 24)); can.paste(im, (0, 0)); d = ImageDraw.Draw(can); x0 = W + 8; y = 8
                for s, col, f in [("W32 vs simulator", (235, 235, 235), f1), ("solid = simulator (logged)", (200, 200, 200), f2), ("green = predicted object", (40, 220, 90), f2), ("orange = predicted tool (W32)", (255, 150, 30), f2), ("blue = constant-relative tool", (90, 160, 255), f2), ("", None, f2),
                                  (f"object: {asset.replace('_', ' ')[:22]}", (205, 205, 205), f2), (f"tool: {tkey.split(':')[-1].replace('_', ' ')}", (205, 205, 205), f2), ("play episode (seen grasp)", (160, 160, 160), f2), ("", None, f2), (f"tick {k} / {a.H}", (160, 160, 160), f2), ("", None, f2),
                                  ("object error", (235, 235, 235), f2), (f"  {e_rot:.1f} deg · {e_pos:.1f} cm", (40, 220, 90), f2), ("tool-in-hand error", (235, 235, 235), f2), (f"  W32 {e_grot:.1f} deg · {e_gpos:.1f} mm", (255, 150, 30), f2), (f"  const {b_grot:.1f} deg · {b_gpos:.1f} mm", (90, 160, 255), f2), ("", None, f2), ("1.0x playback", (120, 120, 120), f2)]:
                    if s:
                        d.text((x0, y), s, font=f, fill=col)
                    y += 21 if f is f1 else 17
                frames += [np.asarray(can)] * 3
            frames += [np.full((H, W + SB, 3), 255, np.uint8)] * 12; sc.env.close()
            import imageio; tmp = str(part) + ".tmp.mp4"; imageio.mimwrite(tmp, frames, fps=30, codec="libx264", quality=8, macro_block_size=1); os.replace(tmp, part)
        man.append(rec); print("window", wi, tkey, okey, "final err", rec["err"][-1] if rec["err"] else "(cached)", flush=True)
    lst = parts_d / "list.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts)); tmp = str(out) + ".tmp.mp4"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", tmp], check=True); os.replace(tmp, out)
    Path(str(out) + ".json").write_text(json.dumps(dict(wm=a.wm, H=a.H, rule="validation windows of the trainer's split: 6 object-motion, 5 tool-slip, 3 plain-contact (seed 0), at most one window per episode and per tool; 1.0x playback", windows=man), indent=1)); print(out)


if __name__ == "__main__":
    main()
