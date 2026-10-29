"""Assemble the standalone project page's data and media from REAL runs:
  metrics.json (aggregate) -> figures -> WM rollout JSONs (slider) -> candidate traces (MPC panel) -> web-sized videos + renders
  -> data/media.json manifest. Nothing here invents numbers; missing items are simply absent from the manifest.
  python -m opportunistic_play.reporting.build_site [--no-video]
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from opportunistic_play.common import RESULTS, SITE, dump_json, git_commit
from opportunistic_play.reporting.aggregate import aggregate
from opportunistic_play.reporting.figures import make_all

VID = SITE / "assets" / "videos"; REN = SITE / "assets" / "renders"; DATA = SITE / "data"


def web_video(src: Path, dst: Path, max_w=640):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", f"scale='min({max_w},iw)':-2", "-c:v", "libx264", "-crf", "30", "-preset", "fast", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", "-an", str(dst)], check=False)
    return dst if dst.exists() else None


def poster(video: Path, dst: Path, t=0.5):
    if dst.exists():
        return dst
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(video), "-frames:v", "1", "-q:v", "5", str(dst)], check=False)
    return dst if dst.exists() else None


def render_panels(ev_dir: Path, max_per_cell: int = 4):
    """PlayPolicy-style panel videos for the trials of an evaluation that have a clip and logged poses (successes first)."""
    try:
        from opportunistic_play.reporting.eval_video import render
    except Exception:
        return
    e = json.loads((ev_dir / "eval.json").read_text()) if (ev_dir / "eval.json").exists() else None
    if not e:
        return
    trials = sorted([t for t in e["trials"] if "video" in t and "q_hist" in t], key=lambda t: (not t["success30"], t["trial"]))[:max_per_cell]
    for t in trials:
        out = ev_dir / "video" / f"trial{t['trial']:02d}_{t['goal_class']}_panel.mp4"
        if not out.exists():
            try:
                render(ev_dir, t["trial"], out)
            except Exception as ex:
                print("panel failed", ev_dir.name, t["trial"], repr(ex)[:120])


def collect_media(M: dict, do_video=True) -> dict:
    media = dict(renders={}, play_videos={}, eval_videos={}, rollouts={}, traces={}, g0={})
    # G0 renders (scene screenshots before learning)
    REN.mkdir(parents=True, exist_ok=True)
    for f in sorted((RESULTS / "g0").glob("*.png")):
        shutil.copy(f, REN / f.name); media["g0"][f.stem] = f"assets/renders/{f.name}"
    if do_video:
        for f in sorted((RESULTS / "g0").glob("g0_*.mp4")):
            d = web_video(f, VID / f.name)
            if d:
                media["g0"][f.stem] = f"assets/videos/{d.name}"
    media["highlights"] = {}
    for name, cap in (("flips_play.mp4", "flip highlights from goal-free play (press-and-drag): jaw, jaw with step, apple; real physics"),
                      ("step_interactions_play.mp4", "cube-step interactions from goal-free play (Stage 3, apple / jaw / box); real physics")):
        src = RESULTS / "progress" / name
        if src.exists() and do_video:
            d = web_video(src, VID / name)
            if d:
                media["highlights"][name.split("_")[0]] = dict(src=f"assets/videos/{d.name}", caption=cap)
    dj = RESULTS / "g0" / "g0_jaw_diagnostic.json"
    if dj.exists():
        media["g0_diagnostic"] = json.loads(dj.read_text())
    for stage in ("s1", "s2", "s3"):
        sd = RESULTS / stage
        if not sd.exists():
            continue
        for ds in sorted(sd.glob("ds_*")):
            cond = f"{stage}/{ds.name[3:]}"
            vids = sorted((ds / "video").glob("*.mp4"))
            if vids and do_video:
                picks = [vids[len(vids) // 3], vids[-1]] if len(vids) > 2 else vids
                out = []
                for v in picks:
                    d = web_video(v, VID / f"play_{stage}_{ds.name[3:]}_{v.stem}.mp4")
                    if d:
                        p = poster(d, d.with_suffix(".jpg")); out.append(dict(src=f"assets/videos/{d.name}", poster=f"assets/videos/{p.name}" if p else None, caption=f"goal-free play, {ds.name[3:].replace('_', ' / ')}, seed 0, episode {v.stem[-4:]} (real physics, 5 fps)"))
                media["play_videos"][cond] = out
        for ev in sorted(sd.glob("eval_*")):
            e = json.loads((ev / "eval.json").read_text()) if (ev / "eval.json").exists() else None
            if not e:
                continue
            cond = f"{stage}/{ev.name[5:]}"
            out = []
            if do_video:
                render_panels(ev)
                tr = {t["trial"]: t for t in e["trials"]}
                succ = [t for t in e["trials"] if t["success30"] and "video" in t]; fail = [t for t in e["trials"] if not t["success30"] and "video" in t]
                for t in (succ[:3] + fail[:2]):
                    v = Path(t["video"]); pan = v.with_name(v.stem.rsplit("_", 1)[0] + "_panel.mp4")
                    if pan.exists():
                        v = pan                                        # prefer the PlayPolicy-style panel clip when rendered
                    if not v.exists():
                        continue
                    d = web_video(v, VID / f"eval_{stage}_{ev.name[5:]}_{v.stem}.mp4", max_w=960)
                    if d:
                        p = poster(d, d.with_suffix(".jpg"))
                        out.append(dict(src=f"assets/videos/{d.name}", poster=f"assets/videos/{p.name}" if p else None, success=t["success30"], goal=t["goal_class"], trial=t["trial"],
                                        th0=t["th0_deg"], th_final=t["th_final_deg"], t_success=t["t_success30"], reason=t["reason"],
                                        caption=f"{'success' if t['success30'] else 'failure'}: {t['goal_class']} with {ev.name[5:].replace('_', ' / ')}, trial {t['trial']} (start {t['start']}, yaw {t['yaw_deg']:.0f} deg), {t['th0_deg']:.0f} -> {t['th_final_deg']:.0f} deg (real physics)"))
            media["eval_videos"][cond] = out
            if (ev / "candidate_traces.json").exists():
                dst = DATA / f"traces_{stage}_{ev.name[5:]}.json"; shutil.copy(ev / "candidate_traces.json", dst); media["traces"][cond] = f"data/{dst.name}"
    # WM rollouts for the slider: one per effector (stage 2 shared model on its own effector data, else stage 1)
    from opportunistic_play.reporting.wm_rollout import wm_rollout_episode
    for eff, wm_dir, ds_dir in (("jaw", RESULTS / "s1/wm_jaw_no_step", RESULTS / "s1/ds_jaw_no_step"), ("box", RESULTS / "s2/wm_shared", RESULTS / "s2/ds_box_no_step"),
                                ("apple", RESULTS / "s2/wm_shared", RESULTS / "s2/ds_apple_no_step"), ("apple_step", RESULTS / "s3/wm_shared6", RESULTS / "s3/ds_apple_step")):
        if (wm_dir / "ensemble.pt").exists() and (ds_dir / "index.json").exists():
            try:
                best = pick_contact_window(ds_dir)
                rec = wm_rollout_episode(wm_dir, ds_dir, best[0], best[1], 15, RESULTS / "rollouts" / eff, video=False)
                dump_json(rec, DATA / f"rollout_{eff}.json"); media["rollouts"][eff] = f"data/rollout_{eff}.json"
            except Exception as ex:
                print("rollout failed", eff, repr(ex)[:200])
    return media


def pick_contact_window(ds_dir: Path, H=15):
    """Episode / start tick with the most cube rotation under robot contact in the next H ticks (held-out-ness is irrelevant for a
    visualisation, it is labelled as a training-distribution clip)."""
    import numpy as np
    idx = json.loads((ds_dir / "index.json").read_text()); best = (0, 10, -1.0)
    for i, e in enumerate(idx["episodes"][-20:]):
        ei = len(idx["episodes"]) - 20 + i if len(idx["episodes"]) > 20 else i
        z = np.load(ds_dir / e["file"], allow_pickle=True); w = np.linalg.norm(z["cube_w"], axis=1); tok = z["tokens"][:, 0, 0]
        for t0 in range(5, len(z["action"]) - H - 1, 3):
            s = float((w[t0:t0 + H] * (tok[t0:t0 + H] > 0.5)).sum())
            if s > best[2]:
                best = (ei, t0, s)
    return best


def main(argv=None):
    do_video = "--no-video" not in (argv or sys.argv[1:])
    M = aggregate(RESULTS, DATA)
    figs = make_all(DATA / "metrics.json", SITE / "assets" / "figures")
    media = collect_media(M, do_video)
    media["figures"] = figs; media["git_commit"] = git_commit()
    dump_json(media, DATA / "media.json")
    print("media.json:", {k: (len(v) if isinstance(v, dict) else v) for k, v in media.items()})


if __name__ == "__main__":
    main()
