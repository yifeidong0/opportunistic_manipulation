"""Overall rollout videos of Phase 2.10: panels of real counted trials (exact kinematic replays of the logged joint and object states; nothing is
re-simulated), concatenated with 0.4 s of white between episodes, and a 3 x 3 mosaic of the panels.
Selection (deterministic, reads only success flags and identities): per panel, trials of one controller in the panel's cells, sorted by trial id;
15 successes then 5 failures, each pick the not yet used trial whose object and tool the panel has used least. A panel short of its quota stays short.
Playback: every second control tick at 10 fps (2x real time); the overlay states method, task, object, held tool, fixtures, episode index and the
measured outcome (success = the benchmark gate, not a judgement from the video).
  python scripts/v210/reel210.py select --ctrl ours --manifest official --layout official   -> <out>/selection.json
  python scripts/v210/reel210.py panel --out DIR --i 3        (one panel; run panels in parallel guarded units)
  python scripts/v210/reel210.py mosaic --out DIR"""
import argparse, json, os, subprocess, sys
from pathlib import Path

import imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "scripts/v210")
from summary import load  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; W, H = 640, 480; FAMS = ("reorientation", "reposition", "repose")
FAM_LABEL = dict(reorientation="Reorientation", reposition="Reposition", repose="Repose")


def layouts(layout, M):
    """Panels as (title, predicate on manifest cell) in row-major 3 x 3 order: rows = task family; columns = generalisation level."""
    if layout == "official":
        cols = [("training objects + tools, in-domain fixtures", lambda c: c["target"] == "train" and c["tool"] == "train" and c["fixtures"] != "ood"),
                ("unseen object or unseen tool", lambda c: (c["target"] == "test") != (c["tool"] == "test") and c["fixtures"] != "ood"),
                ("unseen object + tool + fixture layout", lambda c: c["target"] == "test" and c["tool"] == "test" and c["fixtures"] == "ood")]
    else:                                                                       # development panel: columns by fixture count
        cols = [("no fixture", lambda c: c["fixtures"] == "none"), ("1 fixture", lambda c: c["fixtures"] == "n1"), ("2 fixtures", lambda c: c["fixtures"] == "n2")]
    return [(f"{FAM_LABEL[f]} · {t}", (lambda f_, p_: (lambda c: c["family"] == f_ and p_(c)))(f, p)) for f in FAMS for t, p in cols]


def select(a):
    M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json").read_text()); cell = {t["id"]: c for c in M["cells"].values() for t in c["trials"]}; R_ = load("results/oplay210/eval", a.ctrl, a.manifest, light=True); out = []
    for title, pred in layouts(a.layout, M):
        V = sorted([r for r in R_.values() if not r["invalid_start"] and pred(cell[r["id"]])], key=lambda r: r["id"]); chosen = []
        for want, q in ((True, 15), (False, 5)):
            for _ in range(q):
                S = [r for r in V if r["success"] == want and r not in chosen]
                if not S:
                    break
                cnt = lambda k, v: sum(1 for c in chosen if c[k] == v); chosen.append(min(S, key=lambda r: (2 * cnt("asset", r["asset"]) + cnt("tool", r["tool"]), r["id"])))
        out.append(dict(title=title, ctrl=a.ctrl, manifest=a.manifest, n_pool=len(V), n_success_pool=sum(r["success"] for r in V), clips=[dict(id=r["id"], success=r["success"], rec=f"results/oplay210/eval/{a.ctrl}/{a.manifest}/{r['id']}.json") for r in chosen], short=20 - len(chosen)))
    O = Path(a.out); O.mkdir(parents=True, exist_ok=True); (O / "selection.json").write_text(json.dumps(dict(ctrl=a.ctrl, manifest=a.manifest, layout=a.layout, panels=out), indent=1))
    print([(p["title"], len(p["clips"]), p["n_pool"]) for p in out])


def short(n):
    n = n.replace("ycb:", ""); p = n.split("_"); p = p[1:] if p[0][:3].isdigit() else p; return " ".join(p).lower()[:24]


def panel(a):
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.envs.cube_scene import make_env
    from opportunistic_play.planning.eval28 import object_spec
    from opportunistic_play.reporting.mosaic import Thumb
    from mani_skill.utils.structs.pose import Pose
    sys.path.insert(0, "scripts/v210")
    from render210 import cam_for, disc
    O = Path(a.out); S = json.loads((O / "selection.json").read_text()); P = S["panels"][a.i]; M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{S['manifest']}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}
    split = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); f1 = ImageFont.truetype(FONT, 17); f2 = ImageFont.truetype(FONT, 14); method = a.method or S["ctrl"]; tmp = O / f"panel_{a.i}.tmp.mp4"
    wr = imageio.get_writer(tmp, fps=10, codec="libx264", pixelformat="yuv420p", quality=7, macro_block_size=2); white = np.full((H + 60, W + 170, 3), 255, np.uint8); n = len(P["clips"])
    for k, c in enumerate(P["clips"]):
        r = json.loads(Path(c["rec"]).read_text()); t = T[r["id"]]; L = r["log"]; boxes = t.get("boxes") or None; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None; cam = cam_for(t)
        env = make_env(t["tool"], step=fx is not None, render=True, render_size=(W, H), cam=cam, object_spec=object_spec(split, t["asset"]), fixtures=fx, markers=([dict(xy=r["p_goal"])] if r["p_goal"] else None)); u = env.unwrapped; q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); env.reset(seed=1)
        TH = Thumb(u.obj.hull, 150); gim = TH.draw(wxyz_to_R(r["q_goal"]).as_matrix()) if r["q_goal"] else None; kind = (r.get("rot_kind") or "").replace("yaw90", "turn 90°").replace("yaw180", "turn 180°")
        top = f"{P['title']}"; sub = f"{method} · {FAM_LABEL[r['family']]}{(' (' + kind + ')') if kind else ''} · {short(r['asset'])} · tool: {short(r['tool'])} · fixtures {r['n_fix']}"
        ticks = list(range(0, len(L["q"]), 2)) + [len(L["q"]) - 1]
        for j in ticks:
            u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][j], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][j], np.float32))[None], torch.as_tensor(np.asarray(L["q"][j], np.float32))[None]))
            im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); fr = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(fr)
            can = Image.new("RGB", (W + 170, H + 60), (18, 20, 24)); can.paste(fr, (0, 60)); dc = ImageDraw.Draw(can); done = r["success"] and r["t_success"] is not None and j >= r["t_success"]
            status = ("SUCCESS" if r["success"] else "FAILURE") + (" — goal reached" if done else ""); dc.text((8, 4), top, font=f1, fill=(240, 240, 236)); dc.text((8, 32), sub, font=f2, fill=(205, 205, 200))
            dc.text((W + 8, 66), "goal", font=f2, fill=(220, 220, 220)); y = 86
            if gim is not None:
                can.paste(gim, (W + 10, y)); y += 156
            else:
                dc.text((W + 8, y), "position only", font=f2, fill=(60, 140, 255)); dc.text((W + 8, y + 18), "(blue ring)", font=f2, fill=(60, 140, 255)); y += 42
            dc.text((W + 8, y), "current", font=f2, fill=(220, 220, 220)); can.paste(TH.draw(wxyz_to_R(L["q"][j]).as_matrix()), (W + 10, y + 20)); y += 180
            err = (f"{L['eR'][j]:.0f}°" if r["q_goal"] else "") + (" " if r["q_goal"] and r["p_goal"] else "") + (f"{100 * L['ep'][j]:.1f} cm" if r["p_goal"] else "")
            dc.text((W + 8, y), f"error {err}", font=f2, fill=(220, 220, 220)); dc.text((W + 8, y + 22), f"tick {j}", font=f2, fill=(160, 160, 160)); dc.text((W + 8, y + 44), f"episode {k + 1}/{max(n, 20)}", font=f2, fill=(160, 160, 160)); dc.text((W + 8, H + 30), status, font=f2, fill=(120, 225, 150) if r["success"] else (255, 160, 140))
            wr.append_data(np.asarray(can))
        for _ in range(4):
            wr.append_data(np.asarray(can))
        if k < n - 1:
            for _ in range(4):
                wr.append_data(white)
        env.close()
    wr.close(); os.replace(tmp, O / f"panel_{a.i}.mp4"); print(O / f"panel_{a.i}.mp4", n)


SB = 170                                                                       # sidebar width of the two-view reels


def sidebar(can, dc, gim, TH, qs, labels, x0, font):
    """Right sidebar of a two-view reel: goal orientation (or 'position only'), then the current orientation of the left and of the right view."""
    from opportunistic_play.common import wxyz_to_R
    y = 66; dc.text((x0 + 8, y), "goal", font=font, fill=(220, 220, 220)); y += 20
    if gim is not None:
        can.paste(gim.resize((140, 140)), (x0 + 14, y)); y += 146
    else:
        dc.text((x0 + 8, y), "position only", font=font, fill=(60, 140, 255)); dc.text((x0 + 8, y + 18), "(blue ring)", font=font, fill=(60, 140, 255)); y += 46
    for q, lab in zip(qs, labels):
        dc.text((x0 + 8, y), f"current, {lab}", font=font, fill=(220, 220, 220)); can.paste(TH.draw(wxyz_to_R(q).as_matrix()).resize((140, 140)), (x0 + 14, y + 20)); y += 166


def pairs(a):
    """Same trial, two controllers side by side (exact replays of both counted records), episodes separated by white. Selection by sorted trial id,
    per family in turn: 8 trials where only --ctrl succeeded, 4 where only --ref succeeded, 4 where both did (fewer if the pool is short)."""
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.envs.cube_scene import make_env
    from opportunistic_play.planning.eval28 import object_spec
    from mani_skill.utils.structs.pose import Pose
    from render210 import cam_for, disc
    from opportunistic_play.reporting.mosaic import Thumb
    M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}
    A = load("results/oplay210/eval", a.ctrl, a.manifest, light=True); B = load("results/oplay210/eval", a.ref, a.manifest, light=True); ids = sorted(i for i in A if i in B and not A[i]["invalid_start"] and not B[i]["invalid_start"] and (a.family is None or A[i]["family"] == a.family))
    pick = []
    for want, q in (((1, 0), 8), ((0, 1), 4), ((1, 1), 4)):
        c = [i for i in ids if (int(A[i]["success"]), int(B[i]["success"])) == want]; fams = {}
        for i in c:
            fams.setdefault(A[i]["family"], []).append(i)
        order = [x for grp in zip(*[v for v in fams.values()]) for x in grp] if len(fams) > 1 else c; order += [i for i in c if i not in order]
        pick += order[:q]
    pick = pick[:a.limit] if a.limit else pick
    O = Path(a.out); O.mkdir(parents=True, exist_ok=True); (O / "pairs.json").write_text(json.dumps(dict(ctrl=a.ctrl, ref=a.ref, manifest=a.manifest, trials=[dict(id=i, ctrl_success=A[i]["success"], ref_success=B[i]["success"]) for i in pick]), indent=1))
    split = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); f1 = ImageFont.truetype(FONT, 17); f2 = ImageFont.truetype(FONT, 14); tmp = O / "pairs.tmp.mp4"; wr = imageio.get_writer(tmp, fps=10, codec="libx264", pixelformat="yuv420p", quality=7, macro_block_size=2); white = np.full((H + 60, 2 * W + 10 + SB, 3), 255, np.uint8)
    names = {a.ctrl: a.method or a.ctrl, a.ref: a.ref_name or a.ref}
    for k, i in enumerate(pick):
        t = T[i]; boxes = t.get("boxes") or None; fx = [dict(name=f"fx{j}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for j, b in enumerate(boxes)] if boxes else None; cam = cam_for(t)
        recs = [json.loads((Path("results/oplay210/eval") / c_ / a.manifest / f"{i}.json").read_text()) for c_ in (a.ctrl, a.ref)]
        env = make_env(t["tool"], step=fx is not None, render=True, render_size=(W, H), cam=cam, object_spec=object_spec(split, t["asset"]), fixtures=fx, markers=([dict(xy=recs[0]["p_goal"])] if recs[0]["p_goal"] else None)); u = env.unwrapped; q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); env.reset(seed=1)
        TH = Thumb(u.obj.hull, 140); gim = TH.draw(wxyz_to_R(recs[0]["q_goal"]).as_matrix()) if recs[0]["q_goal"] else None; n = max(len(r["log"]["q"]) for r in recs); kind = (t.get("rot_kind") or "").replace("yaw90", "turn 90°").replace("yaw180", "turn 180°")
        for j in list(range(0, n, 2)) + [n - 1]:
            can = Image.new("RGB", (2 * W + 10 + SB, H + 60), (18, 20, 24)); dc = ImageDraw.Draw(can); sidebar(can, dc, gim, TH, [recs[0]["log"]["q"][min(j, len(recs[0]["log"]["q"]) - 1)], recs[1]["log"]["q"][min(j, len(recs[1]["log"]["q"]) - 1)]], ["left", "right"], 2 * W + 10, f2); dc.text((8, 4), f"Same trial, two controllers · {FAM_LABEL[t['family']]}{(' (' + kind + ')') if kind else ''} · {short(t['asset'])} · tool: {short(t['tool'])} · fixtures {t['n_fix']} · pair {k + 1}/{len(pick)}", font=f1, fill=(240, 240, 236))
            for side, r in enumerate(recs):
                L = r["log"]; jj = min(j, len(L["q"]) - 1); u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][jj], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][jj], np.float32))[None], torch.as_tensor(np.asarray(L["q"][jj], np.float32))[None]))
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); fr = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(fr)
                ok = r["success"]; d.rectangle([0, 0, W, 26], fill=(18, 20, 24)); d.text((6, 4), f"{names[r['ctrl'] if r.get('ctrl') in names else (a.ctrl if side == 0 else a.ref)]}: {'SUCCESS' if ok else 'FAILURE'}" + (" (ended)" if j >= len(L["q"]) - 1 else ""), font=f2, fill=(120, 225, 150) if ok else (255, 160, 140)); can.paste(fr, (side * (W + 10), 60))
            wr.append_data(np.asarray(can))
        for _ in range(4):
            wr.append_data(np.asarray(can))
        if k < len(pick) - 1:
            for _ in range(4):
                wr.append_data(white)
        env.close()
    wr.close(); os.replace(tmp, O / "pairs.mp4"); print(O / "pairs.mp4", len(pick))


def fixpairs(a):
    """RQ5: the same trial and controller with its fixtures (left) and with the boxes removed (right, MANIFEST_<m>_nofix). Rule (fixed 05:55, before
    the paired results existed): sorted trial ids, 6 where only the fixture version succeeded (helped), 6 where only the version without fixtures
    succeeded (obstructed), 4 where both succeeded."""
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.envs.cube_scene import make_env
    from opportunistic_play.planning.eval28 import object_spec
    from mani_skill.utils.structs.pose import Pose
    from render210 import cam_for, disc
    from opportunistic_play.reporting.mosaic import Thumb
    M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}
    A = load("results/oplay210/eval", a.ctrl, a.manifest, light=True); B = load("results/oplay210/eval", a.ctrl, a.manifest + "_nofix", light=True)
    ids = sorted(i for i in A if i + "_nf" in B and not A[i]["invalid_start"] and not B[i + "_nf"]["invalid_start"]); pick = []
    for want, q in (((1, 0), 6), ((0, 1), 6), ((1, 1), 4)):
        pick += [i for i in ids if (int(A[i]["success"]), int(B[i + "_nf"]["success"])) == want][:q]
    pick = pick[:a.limit] if a.limit else pick
    O = Path(a.out); O.mkdir(parents=True, exist_ok=True); (O / "fixpairs.json").write_text(json.dumps(dict(ctrl=a.ctrl, trials=[dict(id=i, with_fixtures=A[i]["success"], without=B[i + "_nf"]["success"]) for i in pick]), indent=1))
    split = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); f1 = ImageFont.truetype(FONT, 17); f2 = ImageFont.truetype(FONT, 14); tmp = O / "fixpairs.tmp.mp4"; wr = imageio.get_writer(tmp, fps=10, codec="libx264", pixelformat="yuv420p", quality=7, macro_block_size=2); white = np.full((H + 60, 2 * W + 10 + SB, 3), 255, np.uint8)
    for k, i in enumerate(pick):
        t = T[i]; recs = [json.loads((Path("results/oplay210/eval") / a.ctrl / m_ / f"{j}.json").read_text()) for m_, j in ((a.manifest, i), (a.manifest + "_nofix", i + "_nf"))]; cam = cam_for(t); envs = []
        for boxes, rr in ((t.get("boxes") or None, recs[0]), (None, recs[1])):
            fx = [dict(name=f"fx{j}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for j, b in enumerate(boxes)] if boxes else None
            env = make_env(t["tool"], step=fx is not None, render=True, render_size=(W, H), cam=cam, object_spec=object_spec(split, t["asset"]), fixtures=fx, markers=([dict(xy=rr["p_goal"])] if rr["p_goal"] else None)); u = env.unwrapped; q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); env.reset(seed=1); envs.append(env)
        TH = Thumb(envs[0].unwrapped.obj.hull, 140); gim = TH.draw(wxyz_to_R(recs[0]["q_goal"]).as_matrix()) if recs[0]["q_goal"] else None
        n = max(len(r["log"]["q"]) for r in recs); kind = (t.get("rot_kind") or "").replace("yaw90", "turn 90°").replace("yaw180", "turn 180°")
        for j in list(range(0, n, 2)) + [n - 1]:
            can = Image.new("RGB", (2 * W + 10 + SB, H + 60), (18, 20, 24)); dc = ImageDraw.Draw(can); sidebar(can, dc, gim, TH, [recs[0]["log"]["q"][min(j, len(recs[0]["log"]["q"]) - 1)], recs[1]["log"]["q"][min(j, len(recs[1]["log"]["q"]) - 1)]], ["left", "right"], 2 * W + 10, f2); dc.text((8, 4), f"Same trial, with and without fixtures · {FAM_LABEL[t['family']]}{(' (' + kind + ')') if kind else ''} · {short(t['asset'])} · tool: {short(t['tool'])} · pair {k + 1}/{len(pick)}", font=f1, fill=(240, 240, 236))
            for side, (r, env) in enumerate(zip(recs, envs)):
                u = env.unwrapped; L = r["log"]; jj = min(j, len(L["q"]) - 1); u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][jj], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][jj], np.float32))[None], torch.as_tensor(np.asarray(L["q"][jj], np.float32))[None]))
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); fr = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(fr)
                ok = r["success"]; d.rectangle([0, 0, W, 26], fill=(18, 20, 24)); d.text((6, 4), f"{'with ' + str(t['n_fix']) + ' fixture(s)' if side == 0 else 'fixtures removed'}: {'SUCCESS' if ok else 'FAILURE'}", font=f2, fill=(120, 225, 150) if ok else (255, 160, 140)); can.paste(fr, (side * (W + 10), 60))
            wr.append_data(np.asarray(can))
        for _ in range(4):
            wr.append_data(np.asarray(can))
        if k < len(pick) - 1:
            for _ in range(4):
                wr.append_data(white)
        for env in envs:
            env.close()
    wr.close(); os.replace(tmp, O / "fixpairs.mp4"); print(O / "fixpairs.mp4", len(pick))


def mosaic(a):
    O = Path(a.out); paths = [O / f"panel_{i}.mp4" for i in range(9)]; ins = sum([["-i", str(p)] for p in paths], [])
    dur = max(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout or 0) for p in paths)
    flt = "".join(f"[{i}:v]tpad=stop=-1:stop_mode=add:color=white[v{i}];" for i in range(9)) + "".join(f"[v{i}]" for i in range(9)) + "xstack=inputs=9:layout=0_0|w0_0|w0+w1_0|0_h0|w0_h0|w0+w1_h0|0_h0+h1|w0_h0+h1|w0+w1_h0+h1,scale=1920:-2[out]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", flt, "-map", "[out]", "-t", f"{dur:.1f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "27", "-preset", "veryfast", str(O / "mosaic.mp4")], check=True); print(O / "mosaic.mp4")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("--ctrl"); ap.add_argument("--manifest", default="official"); ap.add_argument("--layout", default="official"); ap.add_argument("--out", required=True); ap.add_argument("--i", type=int); ap.add_argument("--method", default=None); ap.add_argument("--ref", default="base29"); ap.add_argument("--ref-name", dest="ref_name", default=None); ap.add_argument("--family", default=None); ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(); dict(select=select, panel=panel, mosaic=mosaic, pairs=pairs, fixpairs=fixpairs)[a.mode](a)
