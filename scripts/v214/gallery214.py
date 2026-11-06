"""Concatenate same-scene clips into one overview video with 0.4-s fully white separators (same size and fps as the clips), plus a manifest listing the
source clips (DECISIONS 16).  python scripts/v214/gallery214.py --out results/phase_2_14/videos/gallery_play.mp4 results/phase_2_14/videos/pair_gh_*.mp4"""
import argparse, json, subprocess, tempfile
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("clips", nargs="+"); ap.add_argument("--out", required=True); ap.add_argument("--sep", type=float, default=0.4); a = ap.parse_args()
clips = [c for c in a.clips if not c.endswith(".json")]; pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", clips[0]], capture_output=True, text=True).stdout.strip().split(",")
W, H, fps = int(pr[0]), int(pr[1]), pr[2]; tmp = Path(tempfile.mkdtemp()); white = tmp / "white.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=white:s={W}x{H}:r={fps}:d={a.sep}", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(white)], check=True)
lst = tmp / "list.txt"; lines = []
for i, c in enumerate(clips):
    lines.append(f"file '{Path(c).resolve()}'")
    if i < len(clips) - 1:
        lines.append(f"file '{white.resolve()}'")
lst.write_text("\n".join(lines) + "\n"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-r", fps, a.out], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "3", "-i", a.out, "-frames:v", "1", "-vf", "scale=1100:-2", a.out[:-4] + ".jpg"], check=False)
man = dict(video=Path(a.out).name, clips=[Path(c).name for c in clips], separator_s=a.sep, size=[W, H], fps=fps, note="concatenation of rule-selected same-scene clips (DECISIONS 16); white separators between episodes")
Path(a.out + ".json").write_text(json.dumps(man, indent=1)); print("wrote", a.out, len(clips), "clips")
