"""Frame capture and labelled MP4 writing (imageio-ffmpeg)."""

from __future__ import annotations

from pathlib import Path

import imageio
import numpy as np
from PIL import Image, ImageDraw


def frame(env, idx: int = 0) -> np.ndarray:
    img = env.render()
    img = img[idx]
    return (img.cpu().numpy() if hasattr(img, "cpu") else np.asarray(img)).astype(np.uint8)


def label(img: np.ndarray, lines, color=(20, 20, 20)) -> np.ndarray:
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for i, s in enumerate(lines):
        d.rectangle([6, 6 + 16 * i, 6 + 7 * len(s) + 6, 20 + 16 * i], fill=(255, 255, 255))
        d.text((9, 7 + 16 * i), s, fill=color)
    return np.asarray(im)


def write_mp4(path, frames, fps=20):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    w = imageio.get_writer(str(path), fps=fps, codec="libx264", quality=7, macro_block_size=1)
    for f in frames:
        w.append_data(f)
    w.close()
    return str(path)
