"""Phase 3.11 route / episode renderer (kinematic replay of logged states; nothing staged or re-simulated): logged robot joints, object pose
and tool pose per 0.1 s tick in the same common scene (finite table with its edge, the record's fixture), 1.0x (3 frames per tick at 30 fps),
0.4 s fully white separators between episodes, the final frame held 0.8 s (marked 'hold'). Right sidebar (outside the simulation view): title,
object / tool / grasp, fixture, segment k / n with primitive family and executor phase, current and goal support face with the current yaw,
geodesic rotation error to the goal, simulated tool-object and fixture-object normal forces (N = summed contact impulse x 500 Hz substep rate, as contacts.extract.aggregate_pairs; fixture N/A without a fixture),
overhang beyond the table edge, outcome at the end, record id, simulated time. Native 960x720 + 380 sidebar, x264 CRF 20.
  OPLAY_OBJ_COLLISION=decomp PYTHONPATH=src python scripts/v311/vid311.py --recs results/phase_3_11/videos/routes/SMOKE311B/new2_s2/*.json --title "..." --out <mp4>"""
import argparse, json, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
from opportunistic_play.phase311 import scene311 as S
S.install()
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase310.edge310 import EDGE_Y, overhang

PW, PH, SB, FPS, HOLD = 960, 720, 380, 30, 3


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--recs", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--title", default="Verified coverage route (privileged search)"); ap.add_argument("--sub", default="executed closed-loop in a fresh scene"); ap.add_argument("--ok-label", default="GOAL REACHED (verified)"); ap.add_argument("--fail-label", default="not reached"); ap.add_argument("--no-goal", action="store_true", help="direct primitive demos: show rotation since start and the support-face change instead of the cell goal"); a = ap.parse_args()
    import coverage311 as C
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2, f3 = font(21), font(15), font(13); n_frames = 0; man = []
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{PW + SB}x{PH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-preset", "medium", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    for rf in a.recs:
        r = json.loads(Path(rf).read_text()); L = r["log"]; c = r["cell"]; man_ = json.loads(Path(f"docs/cross_effector_wm_3_11/{r['set']}_manifest.json").read_text()); sc = C.cell_scene(c, man_); p0 = np.asarray(L["p"][0], float)
        cam = [[p0[0] + 0.50, p0[1] - 0.55, 0.32], [p0[0], p0[1] - 0.02, 0.02]]
        env, u, info = S.make(sc, render=True, render_size=(PW, PH), cam=cam, settle_scene=False)
        try:
            from mani_skill.utils.structs.pose import Pose
            obj = u.obj; Rg = R.from_quat(c["q_goal_xyzw"]); fg = obj.pose_bin(Rg)[0]; n = len(L["q"]); nseg = max(L["seg"]) + 1 if L["seg"] else 0; fx = bool(r.get("boxes"))
            for k in range(n):
                u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["q"][k], np.float32))[None]))
                u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][k], np.float32))[None]))
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
                Rc = wxyz_to_R(L["q"][k]); f, yb, tilt = obj.pose_bin(Rc); eR = float(np.degrees((Rc * Rg.inv()).magnitude())); oh, cm, ext = overhang(obj, Rc, L["p"][k]); Jk = L["J"][k]
                can = Image.new("RGB", (PW + SB, PH), (18, 20, 24)); can.paste(sim, (0, 0)); d = ImageDraw.Draw(can); x0 = PW + 12; y = 10; last = k == n - 1
                st = ((a.ok_label if r["end"]["ok"] else a.fail_label) if last else "running")
                lines = [(a.title, f1, (230, 230, 230)), (a.sub, f3, (170, 170, 170)), ("", f2, None), (f"object: {r['asset'][:32]}", f2, (205, 205, 205)), (f"tool: {r['tool'][4:]} · grasp {r['grasp_id'].split(':')[-1]}", f2, (205, 205, 205)),
                         (f"fixture: {'low box ' + str(round(1000 * r['boxes'][0]['center'][2] * 2)) + ' mm' if fx else 'none'} · table edge y = {EDGE_Y:.2f} m", f2, (120, 220, 150)), (f"start region: {c['region']}" + ("" if a.no_goal else f" · cell kind: {c['kind'].replace('_', '-')}"), f3, (170, 170, 170)), ("", f2, None),
                         (f"segment {L['seg'][k] + 1}/{nseg}: {L['family'][k].replace(':old', '').replace(':', ' / ')}", f2, (255, 225, 130)), (f"executor phase: {L['phase'][k]}", f2, (255, 225, 130)), ("", f2, None),
                         *(((f"support face: start f{obj.pose_bin(wxyz_to_R(L['q'][0]))[0]} · now f{f}{' (tilted)' if tilt else ''}", f2, (150, 200, 255)), (f"rotation since start: {np.degrees((Rc * wxyz_to_R(L['q'][0]).inv()).magnitude()):.0f}°", f2, (150, 200, 255))) if a.no_goal else
                           ((f"support face: current f{f}{' (tilted)' if tilt else ''} · goal f{fg}", f2, (150, 200, 255)), (f"rotation error to goal: {eR:.0f}° (tolerance 30°)", f2, (150, 200, 255)))), (f"overhang {100 * oh:.1f} cm · COM {100 * cm:.1f} cm inside edge", f3, (170, 170, 170)), ("", f2, None),
                         (f"sim. force tool–object: {Jk[0]:.1f} N", f2, (255, 160, 60)), (f"sim. force fixture–object: {Jk[2]:.1f} N" if fx else "sim. force fixture–object: N/A (no fixture)", f2, (255, 160, 60)), ("", f2, None),
                         (st, f1, (90, 220, 120) if st == a.ok_label else ((240, 110, 90) if st == a.fail_label else (220, 220, 220))), ("", f2, None), (f"{c['id']} · {r['pool']}", f3, (130, 130, 130)), (f"sim {k / 10:.1f} s · tick {k} · 1.0×{' · hold' if last else ''}", f3, (130, 130, 130))]
                import textwrap
                for s, ft, col in lines:
                    for part in (textwrap.wrap(s, 28 if ft is f1 else (40 if ft is f2 else 46)) if s else [""]):
                        if part:
                            d.text((x0, y), part, font=ft, fill=col)
                        y += 27 if ft is f1 else (21 if ft is f2 else 18)
                b = np.asarray(can, np.uint8).tobytes()
                for _ in range(HOLD * (8 if last else 1)):
                    proc.stdin.write(b); n_frames += 1
            wb = np.full((PH, PW + SB, 3), 255, np.uint8).tobytes()
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(wb); n_frames += 1
            man.append(dict(rec=rf, cell=c["id"], ticks=n, route=r["route"], ok=r["end"]["ok"]))
        finally:
            env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(episodes=man, frames=n_frames, seconds=n_frames / FPS, speed="1.0x (3 frames per 0.1 s tick; final frame held 0.8 s; 0.4 s white separators)"), indent=1)); print("done", round(n_frames / FPS, 1), "s", flush=True)


if __name__ == "__main__":
    main()
