"""Result video for one CRT student plan: the MANO teacher (left, time-scaled to the student's duration) next to the student
rollout (right, re-simulated in CPU PhysX with rendering), with measured forces: blue = robot / tool on the object, green =
table and fixtures. The header gives the plan's action sequence and its held-out success; the footer the current contact
roles of teacher and student.
  python scripts/crt/render_student.py results/crt/runs/<task>/<student>/<arm>_s<seed> [--start k]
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

from bdex.crt.modes import sig_str
from bdex.crt.student import ROLE_KEYS, role_signatures, tag_fixtures
from bdex.crt.tasks import TASKS, evaluate, start_pose
from bdex.gct.motion import wxyz_to_R
from bdex.gct.objects import REPO, load_object


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


GR = _load(REPO / "scripts/gct/render_result.py", "gct_render")
PW, PH = 800, 600
W_, H_ = 2 * PW + 12, PH + 120
BLUE, GREEN, ORANGE = (40, 110, 210), (30, 160, 80), (232, 110, 40)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--start", type=int, default=-1); ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    run = Path(a.run); best = json.loads((run / "best.json").read_text()); ho = json.loads((run / "heldout.json").read_text())
    z = np.load(run / "best_trace.npz"); task = best["task"]; T = TASKS[task]; obj = load_object(T["object"])
    fx = tag_fixtures(best["fixtures"]); st = best["student"]
    ref = dict(t=z["ref_t"], pos=z["ref_pos"], quat=z["ref_quat"])
    hs = ho.get("rollouts", [])[a.start] if 0 <= a.start < len(ho.get("rollouts", [])) else {}       # v2 logs the start it used
    start = start_pose(task, obj) if a.start < 0 else ((np.asarray(hs["start_p"]), np.asarray(hs["start_q"])) if "start_p" in hs else start_pose(task, obj, noise=1.0, seed=10 ** 6 + a.start))
    c0 = np.asarray(start[0])
    eyes = [c0 + np.array([-0.05, -0.62, 0.40]), c0 + np.array([0.55, -0.40, 0.38]), c0 + np.array([-0.10, -0.38, 0.66])]   # all from the backdrop side
    tgt = c0 + np.array([0.06, 0.0, 0.02])
    import gymnasium as gym
    import bdex.gct.env  # noqa: F401
    from bdex.gct.controller import run_episode
    from bdex.gct.effectors import Effector
    from bdex.gct.students import env_effector, episode_steps
    env = gym.make("GCT-v0", obj=T["object"], fixtures=fx, effector=env_effector(st["effector"]), num_envs=1, obs_mode="state",
                   control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_backend="sapien_cpu", render_mode="rgb_array",
                   render_size=(PW, PH), cam=tuple(x for e in eyes for x in (e.tolist(), tgt.tolist())))
    u = env.unwrapped; u.set_start(start[0], start[1], keep_z=True); env.reset(seed=0 if a.start < 0 else 10 ** 6 + a.start)
    frames, steps, cnt = [], [], [0]

    def rec(u_, m, tr):
        cnt[0] += 1
        if (cnt[0] - 1) % a.stride:
            return
        steps.append(cnt[0] - 1); b = io.BytesIO()
        Image.fromarray(env.render()[0].cpu().numpy().astype(np.uint8)).save(b, "JPEG", quality=92); frames.append(b.getvalue())
    tr = run_episode(env, Effector(st["effector"]), obj, ref, best["plan"], fx, max_steps=episode_steps(best["plan"]), record=rec, extra_keys=ROLE_KEYS)
    env.close()
    ev = evaluate(task, tr["p"][-1], tr["q"][-1])
    print("re-simulated:", ev, "fail", tr["fail"])
    sigs = role_signatures(dict(tr, fx_names=np.array([f["name"] for f in fx])), obj)       # per-body contacts, TCP velocity
    # teacher video frames (time-scaled to the student's duration)
    td = REPO / "results" / "crt" / "teachers" / task
    valid = (td / "teacher.json").exists() and json.loads((td / "teacher.json").read_text())["eval"]["success"]
    if valid:
        from bdex.crt.teacher import relabel            # teacher roles by the students' code path (as plan.teacher_info), also for v1 contacts.json
        trd = imageio.get_reader(str(td / "teacher.mp4")); tf = [f for f in trd]; tcts = relabel(np.load(td / "demo.npz"), json.loads((td / "contacts.json").read_text()), obj)
    else:                                   # no valid demonstration: show the task scene instead of a failed teacher
        sc = Image.open(REPO / "results" / "crt" / "fig" / f"scene_{task}.png").convert("RGB"); sc.thumbnail((PW, PH))
        d0 = ImageDraw.Draw(sc); d0.rectangle([0, sc.height - 40, sc.width, sc.height], fill=(255, 255, 255))
        d0.text((8, sc.height - 34), "no valid teacher demonstration for this task (goal-only planning)", fill=(150, 40, 40), font=GR.font(16, True))
        tf = [np.asarray(sc)]; tcts = [[]]
        tz_dummy = None
    from bdex.crt.modes import signature
    tsig = [signature(c) for c in tcts]
    projs = [GR.projector(e, tgt, PW, PH, 0.9) for e in eyes]

    def progress(P_, Q_):                        # normalised cumulative object motion (1 cm or 0.3 rad = one unit)
        Rq = wxyz_to_R(np.asarray(Q_, float))
        d = np.linalg.norm(np.diff(np.asarray(P_, float), axis=0), axis=1) / 0.01 + (Rq[1:] * Rq[:-1].inv()).magnitude() / 0.3
        c = np.concatenate([[0], np.cumsum(d)]); return c / max(c[-1], 1e-9)
    prS = progress(tr["p"], tr["q"])
    prT = progress(*(lambda z_: (z_["p"], z_["q"]))(np.load(td / "demo.npz"))) if valid else np.linspace(0, 1, 2)
    out = Path(a.out) if a.out else REPO / "results" / "crt" / "media" / f"{task}__{run.parts[-2]}__{run.name}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    w = imageio.get_writer(str(out), fps=20, codec="libx264", quality=7, macro_block_size=1)
    s = ho["summary"]; n_steps = len(tr["p"])
    head = "%s  ->  %s   [%s]" % (T["desc"], st["label"], {"goal": "goal only", "roles": "goal + teacher contact roles", "subgoals": "goal + teacher subgoals",
                                                             "traj": "goal + teacher trajectory (soft)", "all": "goal + roles + subgoals + trajectory"}[best["arm"]])
    ho_s = ("held-out success %d/%d (goal reached %d)" % (s["n_success"], s["n"], s["n_goal_success"]) if "n_goal_success" in s     # v2: no unsafe force
            else "held-out goal success %d/%d" % (s["n_success"], s["n"]))
    sub = "plan: %s   |   %s   |   shown: %s" % (best["sequence"], ho_s, "nominal start" if a.start < 0 else "held-out start %d" % a.start)
    cur, streak = 0, 0
    Ptrail = []
    for j, k in enumerate(steps):
        k = min(k, n_steps - 1)
        views = Image.open(io.BytesIO(frames[j])).convert("RGB"); views = [views.crop((i * PW, 0, (i + 1) * PW, PH)) for i in range(views.width // PW)]
        RS = wxyz_to_R(tr["q"][k]); vis = [GR.visible(v, projs[i], RS, tr["p"][k], obj) for i, v in enumerate(views)]
        bi = int(np.argmax(vis))
        if j == 0:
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
        # teacher frame at the same fraction of the motion
        # teacher frame at the same fraction of the object's motion (both still before / after it: same fraction of time)
        if 0.001 < prS[k] < 0.999:
            it = int(np.searchsorted(prT, prS[k]))
        else:
            mT = np.nonzero((prT > 0.001) & (prT < 0.999))[0]; mS = np.nonzero((prS > 0.001) & (prS < 0.999))[0]
            if prS[k] <= 0.001:
                it = int(round(k / max(1, mS[0] if len(mS) else 1) * (mT[0] if len(mT) else 0)))
            else:
                k1 = mS[-1] if len(mS) else 0; i1 = mT[-1] if len(mT) else 0
                it = int(round(i1 + (k - k1) / max(1, n_steps - 1 - k1) * (len(tf) - 1 - i1)))
        it = int(np.clip(it, 0, len(tf) - 1))
        timg = Image.fromarray(tf[it]).convert("RGB").resize((PW, int(PW * tf[it].shape[0] / tf[it].shape[1])))
        im = Image.new("RGB", (W_, H_), (250, 250, 248)); dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W_, 60], fill=(29, 28, 25))
        dr.text((12, 6), head, fill=(255, 255, 255), font=GR.font(20, True)); dr.text((12, 34), sub, fill=(215, 215, 215), font=GR.font(15))
        im.paste(timg.crop((0, 0, PW, min(PH, timg.height))), (4, 64)); im.paste(sp, (PW + 8, 64))
        if valid:
            dr.text((12, 64 + PH + 8), "teacher roles: " + sig_str(tsig[min(it, len(tsig) - 1)]), fill=(70, 70, 70), font=GR.font(16))
        dr.text((PW + 16, 64 + PH + 8), "student roles: " + sig_str(sigs[k]), fill=(30, 70, 150), font=GR.font(16))
        dr.text((PW + 16, 64 + PH + 34), "blue: robot force on the object   green: table / fixture force   blue trail: object path", fill=(90, 90, 90), font=GR.font(14))
        if valid:
            dr.text((12, 64 + PH + 34), "simulated MANO hand, aligned by object-motion progress", fill=(90, 90, 90), font=GR.font(14))
        w.append_data(np.asarray(im))
    w.close()
    (out.with_suffix(".json")).write_text(json.dumps(dict(eval=ev, fail=tr["fail"], start=a.start, fixture_frames=int((np.linalg.norm(tr["W_sfix"][:, :3], axis=1) > 0.3).sum()),     # the student's own fixtures
                                                       task_fixture_frames=int((np.linalg.norm(tr["W_tfix"][:, :3], axis=1) > 0.3).sum())), default=float))
    print("wrote", out)


if __name__ == "__main__":
    main()
