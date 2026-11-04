"""Exact kinematic replay of a counted Phase 2.10 trial: the scene is rebuilt, and at every logged control tick the robot joints and the object pose are
set to their logged values and rendered; no physics is stepped, so the video shows the evaluated episode itself, not a re-simulation.
Styles: clean (simulation view, goal panel: goal orientation thumbnail and/or target position disc of 5 cm radius on the table, current thumbnail,
status) and force (same frames plus simulated normal-force arrows of robot and fixtures on the object and a force timeline with the 45 N reflex and
80 N stop levels, primitive starts and reflex events). Forces are simulator contact impulses converted to newtons, not a sensor.
  python scripts/v210/render210.py --rec results/oplay210/eval/<ctrl>/<man>/<id>.json --manifest official --style clean --out x.mp4"""
import argparse, json, os
from pathlib import Path

import imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.reporting.mosaic import FONT, Thumb, force_overlay, project, short

FPS = 10


def cam_for(t):
    x, y = t["origin_xy"]; d = t.get("d_goal") or [0.0, 0.0]; cx, cy = x + 0.5 * d[0], y + 0.5 * d[1]; return ([cx + 0.30, cy - 0.50, 0.42], [cx, cy, 0.02])


def disc(d, centre, r, cam, size, col, width=4):
    P = [project([centre[0] + r * np.cos(a), centre[1] + r * np.sin(a), 0.002], cam, size) for a in np.linspace(0, 2 * np.pi, 48)]; d.line([tuple(p) for p in P] + [tuple(P[0])], fill=col, width=width)
    c = project([centre[0], centre[1], 0.002], cam, size); d.line([(c[0] - 8, c[1]), (c[0] + 8, c[1])], fill=col, width=3); d.line([(c[0], c[1] - 8), (c[0], c[1] + 8)], fill=col, width=3)


def timeline(W, H, F, k, dec, reflex, font):
    """Force against time: robot (orange) and fixtures (green), 45 N and 80 N lines, primitive starts (ticks on top), reflex events (red dots)."""
    im = Image.new("RGB", (W, H), (18, 20, 24)); d = ImageDraw.Draw(im); n = len(F); fm = 90.0; x = lambda i: 50 + (W - 70) * i / max(n - 1, 1); y = lambda f: H - 22 - (H - 40) * min(f, fm) / fm
    for lv, lab in ((45, "45 N reflex"), (80, "80 N stop")):
        d.line([(50, y(lv)), (W - 20, y(lv))], fill=(90, 90, 100), width=1); d.text((W - 120, y(lv) - 14), lab, font=font, fill=(150, 150, 160))
    for key, col in (("robot", (255, 120, 30)), ("step", (40, 220, 120))):
        pts = [(x(i), y((F[i] or {}).get(key)[0] if (F[i] or {}).get(key) else 0.0)) for i in range(min(k + 1, n))]
        if len(pts) > 1:
            d.line(pts, fill=col, width=2)
    for dd in dec:
        if dd[0] <= k:
            d.line([(x(dd[0]), 14), (x(dd[0]), 24)], fill=(200, 200, 210), width=2)
    for r_ in reflex:
        if r_ <= k:
            d.ellipse([x(r_) - 3, y(46) - 3, x(r_) + 3, y(46) + 3], fill=(230, 60, 60))
    d.line([(x(k), 10), (x(k), H - 20)], fill=(240, 240, 240), width=1); d.text((6, 4), "N", font=font, fill=(200, 200, 200)); d.text((50, H - 18), "simulated contact force on the object · ticks = primitive starts · red = 45 N reflex", font=font, fill=(160, 160, 170))
    return im


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--rec", required=True); ap.add_argument("--manifest", required=True); ap.add_argument("--style", default="clean", choices=["clean", "force"]); ap.add_argument("--out", required=True); ap.add_argument("--size", type=int, nargs=2, default=[960, 720]); ap.add_argument("--label", default="")
    a = ap.parse_args(); r = json.loads(Path(a.rec).read_text()); M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json").read_text()); t = next(x for c in M["cells"].values() for x in c["trials"] if x["id"] == r["id"])
    assert "qpos" in r["log"], "record has no joint log (made before 17:42); re-run the trial"
    from opportunistic_play.envs.cube_scene import make_env
    from opportunistic_play.planning.eval28 import object_spec
    split = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); boxes = t.get("boxes") or None; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None; cam = cam_for(t)
    env = make_env(t["tool"], step=fx is not None, render=True, render_size=tuple(a.size), cam=cam, object_spec=object_spec(split, t["asset"]), fixtures=fx, markers=([dict(xy=r["p_goal"])] if r["p_goal"] else None)); u = env.unwrapped
    q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); env.reset(seed=1000 + int(t["entry_k"]))
    L = r["log"]; n = len(L["q"]); TH = Thumb(u.obj.hull, 260); g_im = TH.draw(wxyz_to_R(r["q_goal"]).as_matrix()) if r["q_goal"] else None; W, H = a.size; font = ImageFont.truetype(FONT, 22); small = ImageFont.truetype(FONT, 17)
    ok = r["success"]; fam = dict(reorientation="Reorientation", reposition="Reposition", repose="Repose")[r["family"]]; kind = (r.get("rot_kind") or "").replace("yaw90", "turn 90°").replace("yaw180", "turn 180°")
    cap = f"{fam}{(' · ' + kind) if kind else ''} · object: {short(r['asset'])} · held tool: {short(r['tool'])} · fixtures: {r['n_fix']}"; st = f"{a.label} · {'SUCCESS' if ok else 'FAILURE'}" + (f" at tick {r['t_success']}" if ok else "") + f" · trial {r['id']}"
    tmp = str(Path(a.out).with_suffix(".tmp.mp4")); w = imageio.get_writer(tmp, fps=FPS, codec="libx264", pixelformat="yuv420p", quality=8, macro_block_size=2); com_b = np.asarray(u.obj.hull.center_mass, float)
    from mani_skill.utils.structs.pose import Pose
    for k in range(n):
        qp = torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]; u.agent.robot.set_qpos(qp); p = np.asarray(L["p"][k], float); q = np.asarray(L["q"][k], float); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(p, dtype=torch.float32)[None], torch.as_tensor(q, dtype=torch.float32)[None]))
        im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); fr = np.asarray(im)[..., :3].astype(np.uint8)
        if a.style == "force":
            Fk = L["F"][k] or {}; fr = force_overlay(fr, [(Fk.get("robot") or [None])[1:] if Fk.get("robot") else None, (Fk.get("step") or [None])[1:] if Fk.get("step") else None], cam, ImageFont.truetype(FONT, 30), env_label="fixture on object"); fr = np.asarray(Image.fromarray(fr).resize(tuple(a.size)))
        sim = Image.fromarray(fr); d = ImageDraw.Draw(sim)
        pass                                                                    # the goal position is a ring in the scene (make_env markers), occluded by objects like any surface marking
        bar = 64; col = 300; extra = 170 if a.style == "force" else 0; canvas = Image.new("RGB", (W + col, H + bar + extra), (18, 20, 24)); canvas.paste(sim, (0, bar)); dc = ImageDraw.Draw(canvas)
        dc.text((12, 8), cap, font=font, fill=(245, 245, 245)); eR, ep = L["eR"][k], L["ep"][k]; err = (f"orientation error {eR:.0f}°" if r["q_goal"] else "") + ("  ·  " if r["q_goal"] and r["p_goal"] else "") + (f"position error {100 * ep:.1f} cm" if r["p_goal"] else "")
        dc.text((12, 36), f"{st} · tick {k}/{n - 1} · {err}", font=small, fill=(120, 225, 150) if ok else (255, 160, 140)); y = bar + 6
        if g_im is not None:
            dc.text((W + 14, y), "Goal orientation", font=small, fill=(230, 230, 230)); canvas.paste(g_im, (W + 20, y + 22)); y += 290
        dc.text((W + 14, y), "Current", font=small, fill=(230, 230, 230)); canvas.paste(TH.draw(wxyz_to_R(q).as_matrix()), (W + 20, y + 22)); y += 290
        if r["p_goal"]:
            dc.text((W + 14, y), "Blue ring: target (5 cm)", font=small, fill=(90, 170, 255))
        if a.style == "force":
            canvas.paste(timeline(W + col, extra, L["F"], k, L.get("dec", []), L.get("reflex", []), small), (0, H + bar))
        w.append_data(np.asarray(canvas))
    for _ in range(6):
        w.append_data(np.asarray(canvas))
    w.close(); env.close(); os.replace(tmp, a.out); print(a.out, n, "frames")   # atomic: a cut render never looks finished


if __name__ == "__main__":
    main()
