"""Phase 3.10 edge-flip replay videos (render-only, 1.0x: 3 frames per 0.1 s tick at 30 fps; 0.4 s white between episodes): logged robot
joints, object pose and tool pose of scripts/v310/edgeflip310.py records, in the same finite-table scene (edge310.install_edge_scene) with
the edge visible. Right sidebar: method, object, tool, phase, rotation about the edge-parallel axis, overhang and COM margin, simulated
effector force, outcome (face changed / fell / settled), goal rotation error. Nothing is staged or re-simulated.
  OPLAY_OBJ_COLLISION=decomp ... python scripts/v310/edgevid310.py --recs results/phase_3_10/edge/<tag>/*.json --out <mp4>"""
import argparse, json, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v310")
from opportunistic_play.phase310 import edge310
edge310.install_edge_scene()
import eval310 as E
from opportunistic_play.common import wxyz_to_R

PW, PH, SB, FPS, HOLD = 960, 720, 360, 30, 3


def font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--recs", nargs="+", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2 = font(20), font(15); split = json.loads(E.E38.TB.read_text()); n_frames = 0; man = []
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{PW + SB}x{PH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-preset", "medium", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    for fi, rf in enumerate(a.recs):
        r = json.loads(Path(rf).read_text()); L = r["log"]; G = E.CAT["grasps"][r["grasp_id"]]; TL = E.CAT["tools"][r["tool"]]; p0 = np.asarray(L["p"][0], float)
        cam = [[p0[0] + 0.55, edge310.EDGE_Y - 0.55, 0.30], [p0[0], edge310.EDGE_Y + 0.02, 0.0]]
        env = E.make_rigid_env(r["tool"], np.asarray(G["T_GT"], float), grasp_width=G["width"], tool_collision=TL["collision"], object_spec=E.DR.sim_spec(E.object_spec(split, r["asset"]), r.get("phys")), fixtures=None, render=True, render_size=(PW, PH), cam=cam, **E.DR.env_kw(r.get("phys"))); u = env.unwrapped
        try:
            env.reset(seed=1); from mani_skill.utils.structs.pose import Pose
            n = len(L["q"])
            for k in range(n):
                u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["q"][k], np.float32))[None]))
                u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][k], np.float32))[None]))
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
                Rc = wxyz_to_R(L["q"][k]); oh, cm, ext = edge310.overhang(u.obj, Rc, L["p"][k]); R0 = wxyz_to_R(L["q"][0]); rot = float(np.degrees((Rc * R0.inv()).magnitude()))
                can = Image.new("RGB", (PW + SB, PH), (18, 20, 24)); can.paste(sim, (0, 0)); d = ImageDraw.Draw(can); x0 = PW + 12; y = 10
                ph = L["phase"][k - 1] if 0 < k <= len(L["phase"]) else ("START" if k == 0 else "DONE")
                last = k == n - 1; status = ("FELL OFF THE TABLE" if r["fell"] else ("FACE CHANGED, settled" if r["face_changed"] and r["endpoint"] == "released_settled" else ("no face change" if r["endpoint"] else "running"))) if last else "running"
                F = L["F"][k] if k < len(L["F"]) else {}; fr = F.get("robot") if isinstance(F, dict) else None
                lines = [("Edge flip (scripted primitive)", f1, (230, 230, 230)), ("push to the table edge, then push", f2, (180, 180, 180)), ("the overhang up from below", f2, (180, 180, 180)), ("", f2, None),
                         (f"object: {r['asset'][:30]}", f2, (205, 205, 205)), (f"tool: {r['tool'][4:]} grasp {r['grasp_id'].split(':')[-1]}", f2, (205, 205, 205)), (f"table edge y = {edge310.EDGE_Y:.2f} m (real edge)", f2, (120, 220, 150)), ("", f2, None),
                         (f"phase: {ph}", f2, (255, 225, 130)), (f"rotation since start: {rot:.0f}°", f2, (255, 225, 130)), (f"overhang {100 * oh:.1f} cm · COM margin {100 * cm:.1f} cm", f2, (255, 225, 130)),
                         (f"sim. effector force: {fr[0]:.0f} N" if fr else "sim. effector force: 0 N", f2, (255, 160, 60)), ("", f2, None),
                         (f"goal rot. error: {r['eR_start']:.0f}° → {L['eR'][k - 1]:.0f}°" if (k and r.get('eR_start') is not None) else (f"goal rot. error: {r['eR_start']:.0f}°" if r.get('eR_start') is not None else ""), f2, (205, 205, 205)),
                         (status, f1, (90, 220, 120) if "CHANGED" in status else ((240, 110, 90) if "FELL" in status or "no face" in status else (220, 220, 220))), ("", f2, None),
                         (f"{r['id']}", f2, (130, 130, 130)), (f"sim {k / 10:.1f} s · tick {k} · 1.0×", f2, (130, 130, 130))]
                for s, f, col in lines:
                    if s:
                        d.text((x0, y), s, font=f, fill=col)
                    y += 26 if f is f1 else 21
                b = np.asarray(can, np.uint8).tobytes()
                for _ in range(HOLD * (8 if last else 1)):
                    proc.stdin.write(b); n_frames += 1
            wb = np.full((PH, PW + SB, 3), 255, np.uint8).tobytes()
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(wb); n_frames += 1
            man.append(dict(rec=rf, id=r["id"], ticks=n, face_changed=r["face_changed"], fell=r["fell"], endpoint=r["endpoint"]))
        finally:
            env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(episodes=man, frames=n_frames, seconds=n_frames / FPS, speed="1.0x (last frame held 0.8 s)"), indent=1)); print("done", n_frames / FPS)


if __name__ == "__main__":
    main()
