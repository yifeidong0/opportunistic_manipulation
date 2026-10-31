"""Qualitative video galleries for the phase pages (2.5–2.7). For every finished evaluation cell: render PlayPolicy-style panel videos
(simulator view + goal / current object panel) for a diverse selection of trials — flips first, then yaw180, then yaw90, successes AND
failures — convert them to web clips with posters and return media entries. Also converts play-demo clips (collector videos)."""
from __future__ import annotations

import json
from pathlib import Path

from opportunistic_play.reporting.build_site import poster, web_video

PRI = dict(flip90=0, yaw180=1, yaw90=2)


def pick_trials(trials, n_success=2, n_fail=1):
    """Diverse trials of one cell: successes (flips first, earliest success) and failures (flips first, largest residual error)."""
    ok = sorted([t for t in trials if t.get("success30") and "video" in t and "q_hist" in t and (t.get("t_success30") or 0) >= 16], key=lambda t: (PRI.get(t["goal_class"], 9), t.get("t_success30") or 999))   # < 16 ticks = settling
    bad = sorted([t for t in trials if not t.get("success30") and "video" in t and "q_hist" in t], key=lambda t: (PRI.get(t["goal_class"], 9), -float(t.get("th_final_deg", 0))))
    out, seen = [], set()
    for pool, n in ((ok, n_success), (bad, n_fail)):
        k = 0
        for t in pool:                                                        # spread over goal classes where possible
            if k >= n:
                break
            if (t["goal_class"], t["success30"]) in seen and len(pool) > n:
                continue
            out.append(t); seen.add((t["goal_class"], t["success30"])); k += 1
        for t in pool:
            if k >= n:
                break
            if t not in out:
                out.append(t); k += 1
    return out


def cell_clips(ev_dir: Path, vid_dir: Path, prefix: str, n_success=2, n_fail=1, max_w=960):
    ej = ev_dir / "eval.json"
    if not ej.exists():
        return []
    e = json.loads(ej.read_text()); picks = pick_trials(e["trials"], n_success, n_fail)
    if not picks:
        return []
    try:
        from opportunistic_play.reporting.eval_video import render
    except Exception:
        render = None
    clips = []
    for t in picks:
        pvf = ev_dir / "video" / f"trial{t['trial']:02d}_{t['goal_class']}_panel.mp4"
        if not pvf.exists() and render is not None and Path(t["video"]).exists():
            try:
                render(ev_dir, t["trial"], pvf)
            except Exception:
                pvf = Path(t["video"])                                        # fall back to the raw simulator clip
        src = pvf if pvf.exists() else Path(t["video"])
        if not src.exists():
            continue
        w = web_video(src, vid_dir / f"{prefix}_t{t['trial']:02d}.mp4", max_w=max_w)
        if not w:
            continue
        pj = poster(w, w.with_suffix(".jpg"))
        clips.append(dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{pj.name}" if pj else None, trial=t["trial"], goal=t["goal_class"], success=bool(t["success30"]),
                          t_success=t.get("t_success30"), best=round(float(t.get("th_best_deg", 0)), 1), final=round(float(t.get("th_final_deg", 0)), 1), reason=t.get("reason")))
    return clips


def play_clips(ds_dir: Path, vid_dir: Path, prefix: str, max_n=1, max_w=720):
    """Collector play videos (ds/video/*.mp4) as web clips."""
    out = []
    for mp4 in sorted((ds_dir / "video").glob("*.mp4"))[:max_n] if (ds_dir / "video").exists() else []:
        w = web_video(mp4, vid_dir / f"{prefix}_{mp4.stem}.mp4", max_w=max_w)
        if w:
            pj = poster(w, w.with_suffix(".jpg")); out.append(dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{pj.name}" if pj else None, name=mp4.stem))
    return out


def build_gallery(cells: dict, vid_dir: Path, media_path: Path, n_success=2, n_fail=1, extra: dict | None = None):
    """cells: {key: Path(eval cell dir)} (finished cells only). Updates media.json: gallery[key] = clips. extra: other media keys to merge."""
    vid_dir.mkdir(parents=True, exist_ok=True)
    media = json.loads(media_path.read_text()) if media_path.exists() else {}
    gal = media.get("gallery", {})
    media["gallery"] = gal
    if extra:
        media.update(extra)
    media_path.parent.mkdir(parents=True, exist_ok=True); media_path.write_text(json.dumps(media))
    for key, ev in cells.items():
        if key in gal and gal[key]:
            continue
        clips = cell_clips(Path(ev), vid_dir, "g_" + key.replace("/", "_").replace("@", "__"), n_success, n_fail)
        if clips:
            gal[key] = clips; media["gallery"] = gal
            media_path.write_text(json.dumps(media))                              # incremental: a killed run keeps what it rendered
    return media
