"""Compose the newest play / evaluation clip of every running condition into one tiled progress video (ffmpeg).
Writes results/oplay/progress/progress_latest.mp4 (+ a timestamped copy) and progress_latest.txt listing the clips used.
  python -m opportunistic_play.reporting.progress_video            # once
  scripts/oplay_progress.sh                                          # every 10 min (guarded unit)"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from opportunistic_play.common import RESULTS

OUT = RESULTS / "progress"
TILE_W, TILE_H, CLIP_S = 426, 320, 24


def newest_clips():
    clips = []
    for stage in ("s1", "s2", "s3", "tr"):
        for d in sorted((RESULTS / stage).glob("**/video")) if (RESULTS / stage).exists() else []:
            vids = sorted(d.glob("*.mp4"), key=lambda p: p.stat().st_mtime)
            vids = [v for v in vids if time.time() - v.stat().st_mtime > 20]          # skip files still being written
            if vids:
                label = str(d.parent.relative_to(RESULTS)).replace("/", " · ").replace("ds_", "play ").replace("eval_", "eval ")
                clips.append((vids[-1], label))
    return clips[:12]


def compose(clips, out: Path):
    n = len(clips); cols = 1 if n == 1 else (2 if n <= 4 else 3); rows = -(-n // cols)
    inputs = []; filters = []
    for i, (v, lab) in enumerate(clips):
        inputs += ["-i", str(v)]
        lab = lab.replace("'", "").replace(":", " ")
        filters.append(f"[{i}:v]trim=duration={CLIP_S},setpts=PTS-STARTPTS,scale={TILE_W}:{TILE_H}:force_original_aspect_ratio=decrease,pad={TILE_W}:{TILE_H}:(ow-iw)/2:(oh-ih)/2,"
                       f"drawtext=text='{lab}':x=8:y=8:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=4,tpad=stop_mode=clone:stop_duration={CLIP_S}[v{i}]")
    layout = "|".join(f"{(i % cols) * TILE_W}_{(i // cols) * TILE_H}" for i in range(n))
    if n > 1:
        filters.append("".join(f"[v{i}]" for i in range(n)) + f"xstack=inputs={n}:layout={layout}:fill=black[out]")
        mapping = ["-map", "[out]"]
    else:
        mapping = ["-map", "[v0]"]
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), *mapping, "-t", str(CLIP_S), "-c:v", "libx264", "-crf", "28", "-pix_fmt", "yuv420p", "-r", "10", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:                              # retry without text labels (fontconfig missing)
        filters2 = [f.replace(f.split("drawtext=")[1].split("[v")[0] if "drawtext=" in f else "", "").replace("drawtext=", "") if "drawtext=" in f else f for f in filters]
        filters2 = [f.replace(",,", ",").replace(",[v", "[v") for f in filters2]
        r = subprocess.run(cmd[:cmd.index("-filter_complex") + 1] + [";".join(filters2)] + cmd[cmd.index("-filter_complex") + 2:], capture_output=True, text=True)
    return r.returncode == 0, r.stderr[-400:]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clips = newest_clips()
    if not clips:
        print("no clips yet"); return
    stamp = time.strftime("%H%M")
    ok, err = compose(clips, OUT / "progress_latest.mp4")
    if ok:
        subprocess.run(["cp", str(OUT / "progress_latest.mp4"), str(OUT / f"progress_{stamp}.mp4")])
        (OUT / "progress_latest.txt").write_text(time.strftime("%Y-%m-%d %H:%M") + "\n" + "\n".join(f"{lab}: {v}" for v, lab in clips) + "\n")
        print(f"{time.strftime('%H:%M')} progress video: {OUT / 'progress_latest.mp4'} ({len(clips)} clips)")
    else:
        print("ffmpeg failed:", err)


if __name__ == "__main__":
    main()
