"""Phase 5.7 low-memory, resumable copy of scripts/v210b/video210b.py render_slot (same frames, timing, freeze and white separators).
Changes: (0) frames after a panel's last tick reuse its final frame instead of re-rendering it (identical pixels: frame() clamps k); (1) a panel segment already on disk with exactly ticks * REP + SEP frames is reused (resume after a kill); (2) the grid is stacked
by ffmpeg with single-threaded decoders, one filter thread and a small x264 lookahead / thread count, so the stacking step needs far less
memory (the stock version was killed by systemd-oomd on the shared machine, 2026-11-27 05:05). Installed by setting v.render_slot = render_slot."""
import os, subprocess

import numpy as np


def nframes(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=120).stdout.strip()
        return int(out)
    except Exception:
        return -1


def install(v):
    import imageio
    from PIL import Image

    def render_slot(eps, ticks, out, cols, title, fonts):
        Hm = v.VH + (v.TL if any(getattr(e, "style", "clean") == "force" for e in eps) else 0); W = v.VW + v.SB; segs = []; need = ticks * v.REP + v.SEP
        for j, e in enumerate(eps):
            seg = f"{out}.p{j}.mp4"; segs.append(seg)
            if os.path.exists(seg) and nframes(seg) == need:
                print("reuse", seg, flush=True); continue
            e.open(); tmp = seg + ".w.mp4"
            try:
                wr = imageio.get_writer(tmp, fps=v.FPS, codec="libx264", pixelformat="yuv420p", quality=8, macro_block_size=2)
                last = None
                for k in range(ticks):
                    if last is not None and k > e.n - 1:
                        a = last                                                                 # synchronized freeze: identical final frame (frame() clamps k to n - 1), not re-rendered
                    else:
                        can = Image.new("RGB", (W, Hm), (18, 20, 24)); can.paste(e.frame(k, fonts), (0, 0)); a = np.asarray(can)
                        if k >= e.n - 1:
                            last = a
                    for _ in range(v.REP):
                        wr.append_data(a)
                white = np.full((Hm, W, 3), 255, np.uint8)
                for _ in range(v.SEP):
                    wr.append_data(white)
                wr.close(); os.replace(tmp, seg)
            finally:
                e.close()
        n = len(segs); rows = (n + cols - 1) // cols
        if n == 1:
            os.replace(segs[0], out); return
        if n < rows * cols:
            raise SystemExit("lowmem57: grid with empty cells requested -- the Phase 5.7 videos must not contain blank panels")
        lay = "|".join(f"{(i % cols) * W}_{(i // cols) * Hm}" for i in range(n)); ins = sum([["-threads", "1", "-i", x] for x in segs], [])
        flt = "".join(f"[{i}:v]" for i in range(n)) + f"xstack=inputs={n}:layout={lay}[v]"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-filter_threads", "1", *ins, "-filter_complex", flt, "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "veryfast", "-threads", "3", "-x264-params", "rc-lookahead=8", out], check=True)
        for x in segs:
            os.remove(x)

    v.render_slot = render_slot
