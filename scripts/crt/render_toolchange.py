"""Clip of a toolbox (multi-effector) CRT run: the best plan re-simulated stage by stage (one GCT env per effector, CPU
PhysX with rendering), frames of the stages concatenated with a "tool change" card at each change (the object's measured
rest state at the hand-over; the rack trip itself is not simulated). Overlays as in render_student.py: blue = robot / tool
force on the object, green = table and fixture forces, blue trail = object path; the footer names the current effector and
the student's contact roles.
  python scripts/crt/render_toolchange.py results/crt/runs/<task>/toolbox_<name>/<arm>_s<seed> [--start k] [--out f.mp4]
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw

from bdex.crt import toolchange as TC
from bdex.crt.modes import sig_str
from bdex.crt.student import ROLE_KEYS, role_signatures, tag_fixtures
from bdex.crt.tasks import TASKS, evaluate, start_pose
from bdex.gct.motion import wxyz_to_R
from bdex.gct.objects import REPO, load_object


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


GR = _load(REPO / "scripts/gct/render_result.py", "gct_render")
PW, PH = 960, 720
HEAD = 86
W_, H_ = PW + 8, PH + HEAD + 70
BLUE, GREEN, ORANGE = (40, 110, 210), (30, 160, 80), (232, 110, 40)
CARD_S = 2.0                                      # s of the tool-change card in the clip


def eff_name(k):
    return k.split(":", 1)[1].replace("_", " ") if k.startswith("tool:") else "bare jaw"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--start", type=int, default=-1); ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    run = Path(a.run); best = json.loads((run / "best.json").read_text()); ho = json.loads((run / "heldout.json").read_text())
    z = np.load(run / "best_trace.npz"); task = best["task"]; T = TASKS[task]; obj = load_object(T["object"])
    fx = tag_fixtures(best["fixtures"]); ref = dict(t=z["ref_t"], pos=z["ref_pos"], quat=z["ref_quat"])
    hs = ho.get("rollouts", [])[a.start] if 0 <= a.start < len(ho.get("rollouts", [])) else {}
    start = start_pose(task, obj) if a.start < 0 else (np.asarray(hs["start_p"]), np.asarray(hs["start_q"]))
    seed = 0 if a.start < 0 else 10 ** 6 + a.start
    stages = [(s["effector"], s["plan"], s["actions"]) for s in best["stages"]]
    c0 = np.asarray(start[0])
    eyes = [c0 + np.array([-0.05, -0.62, 0.40]), c0 + np.array([0.55, -0.40, 0.38]), c0 + np.array([-0.10, -0.38, 0.66])]
    tgt = c0 + np.array([0.06, 0.0, 0.02])
    import gymnasium as gym
    import bdex.gct.env  # noqa: F401
    from bdex.gct.effectors import Effector
    from bdex.gct.students import env_effector
    envs = {}

    def get_env(kind):                            # one rendering env per effector, the previous one closed (memory)
        uid = env_effector(kind)
        if uid not in envs:
            for e in envs.values():
                e.close()
            envs.clear()
            envs[uid] = gym.make("GCT-v0", obj=T["object"], fixtures=fx, effector=uid, num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose",
                                 sim_backend="physx_cpu", render_backend="sapien_cpu", render_mode="rgb_array", render_size=(PW, PH),
                                 cam=tuple(x for e in eyes for x in (e.tolist(), tgt.tolist())))
        return envs[uid], Effector(kind)
    frames, steps, cnt, cards = [], [], [0], []

    def rec(u_, m, tr):
        cnt[0] += 1
        if (cnt[0] - 1) % a.stride:
            return
        steps.append(cnt[0] - 1); b = io.BytesIO()
        Image.fromarray(u_.render()[0].cpu().numpy().astype(np.uint8)).save(b, "JPEG", quality=92); frames.append(b.getvalue())
    tr = TC.run_stages(get_env, stages, ref, start, seed, obj, fx, record=rec, on_change=lambda si, info: cards.append((len(frames), info)))
    for e in envs.values():
        e.close()
    ev = evaluate(task, tr["p"][-1], tr["q"][-1])
    print("re-simulated:", ev, "fail", tr["fail"], "changes", tr["changes"])
    sigs = role_signatures(dict(tr, fx_names=np.array([f["name"] for f in fx])), obj)
    projs = [GR.projector(e, tgt, PW, PH, 0.9) for e in eyes]
    out = Path(a.out) if a.out else REPO / "results" / "crt" / "media" / f"{task}__{run.parts[-2]}__{run.name}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    w = imageio.get_writer(str(out), fps=20, codec="libx264", quality=7, macro_block_size=1)
    s = ho["summary"]; n_steps = len(tr["p"])
    head = "%s: %s" % (task, T["desc"])
    sub = "plan: %s" % best["sequence"]
    res = "held-out success %d/%d (goal reached %d), tool changes %d, duration %.0f s incl. %.0f s per change   |   shown: %s" % (
        s["n_success"], s["n"], s["n_goal_success"], s["tool_changes_planned"], s["duration_s"], s["t_change_s"],
        "nominal start" if a.start < 0 else "held-out start %d" % a.start)
    eff_of = {}
    for k, _, acts in stages:
        for j in acts:
            eff_of[j] = k
    Ptrail, cur, streak, last = [], 0, 0, None

    def frame(sp, k, note=None):
        im = Image.new("RGB", (W_, H_), (250, 250, 248)); dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W_, HEAD - 2], fill=(29, 28, 25))
        dr.text((10, 4), head, fill=(255, 255, 255), font=GR.font(17, True)); dr.text((10, 26), best["student"]["label"], fill=(215, 215, 215), font=GR.font(13))
        dr.text((10, 45), sub[:140], fill=(215, 215, 215), font=GR.font(13)); dr.text((10, 64), res, fill=(215, 215, 215), font=GR.font(13))
        im.paste(sp, (4, HEAD))
        st_ = int(tr["stage"][k]); kind = stages[st_][0]
        dr.text((12, HEAD + PH + 6), "stage %d/%d, effector: %s   |   action %d" % (st_ + 1, len(stages), eff_name(kind), int(tr["seg"][k]) + 1), fill=ORANGE, font=GR.font(16, True))
        dr.text((12, HEAD + PH + 28), "student roles: " + sig_str(sigs[k]), fill=(30, 70, 150), font=GR.font(14))
        dr.text((12, HEAD + PH + 48), "blue: robot / tool force on the object   green: table / fixture force   blue trail: object path", fill=(90, 90, 90), font=GR.font(13))
        return im
    ci = 0
    for jf, k in enumerate(steps):
        while ci < len(cards) and cards[ci][0] == jf and last is not None:          # tool-change card before this frame
            info = cards[ci][1]; ci += 1
            base = last.copy(); ov = Image.new("RGB", base.size, (20, 20, 20)); base = Image.blend(base, ov, 0.55); d = ImageDraw.Draw(base)
            x0, y0 = 60, HEAD + 170
            d.rectangle([x0 - 20, y0 - 20, W_ - 40, y0 + 300], fill=(250, 250, 248), outline=ORANGE, width=4)
            lines = [("TOOL CHANGE (tool changer, object at rest)", ORANGE, 24, True),
                     ("%s  ->  %s   after action %d" % (eff_name(info["from_eff"]), eff_name(info["to_eff"]), info["after_action"] + 1), (30, 30, 30), 20, True),
                     ("object at rest once the robot lifted off: |v| = %.1f mm/s, |w| = %.3f rad/s after %.2f s" % (1000 * info["v"], info["w"], info["hold_s"]), (40, 40, 40), 16, False),
                     ("hand-over to the %s robot at the measured resting pose" % eff_name(info["to_eff"]), (40, 40, 40), 16, False),
                     ("object drift before the first touch: %.2f mm, %.2f deg" % (info.get("drift_mm", float("nan")), info.get("drift_deg", float("nan"))), (40, 40, 40), 16, False),
                     ("not simulated: rack trip, tool put-down / pick-up (+%.0f s in the duration)" % TC.T_CHANGE, (120, 60, 30), 16, False)]
            y = y0
            for txt, col, sz, bold in lines:
                d.text((x0, y), txt, fill=col, font=GR.font(sz, bold)); y += sz + 22
            for _ in range(int(CARD_S * 20)):
                w.append_data(np.asarray(base))
        k = min(k, n_steps - 1)
        views = Image.open(io.BytesIO(frames[jf])).convert("RGB"); views = [views.crop((i * PW, 0, (i + 1) * PW, PH)) for i in range(views.width // PW)]
        RS = wxyz_to_R(tr["q"][k]); vis = [GR.visible(v, projs[i], RS, tr["p"][k], obj) for i, v in enumerate(views)]
        bi = int(np.argmax(vis))
        if jf == 0:
            cur = bi
        elif bi != cur and vis[bi] > vis[cur] + 0.2:
            streak += 1
            if streak >= 5:
                cur, streak = bi, 0
        else:
            streak = 0
        sp = views[cur]; pj = projs[cur]; d = ImageDraw.Draw(sp)
        Ptrail.append(tr["p"][k].copy()); GR.polyline(d, pj, np.array(Ptrail)[::2], BLUE, 3)
        GR.force_arrow(d, pj, tr["c_robot"][k], tr["W_robot"][k, :3], BLUE, "robot")
        GR.force_arrow(d, pj, tr["c_fixture"][k], tr["W_fixture"][k, :3], GREEN, "fixture")
        if np.isfinite(tr["c_table"][k]).all() and abs(float(np.linalg.norm(tr["W_table"][k, :3])) - obj.mass * 9.81) > 1.0:
            GR.force_arrow(d, pj, tr["c_table"][k], tr["W_table"][k, :3], GREEN, "table")
        last = frame(sp, k); w.append_data(np.asarray(last))
    w.close()
    (out.with_suffix(".json")).write_text(json.dumps(dict(eval=ev, fail=tr["fail"], start=a.start, changes=tr["changes"], duration_s=tr["duration_s"]), default=float))
    print("wrote", out)


if __name__ == "__main__":
    main()
