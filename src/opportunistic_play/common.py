"""Paths, orientation helpers, configuration hashing and run manifests shared by every module."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

REPO = Path(__file__).resolve().parents[2]


def split_file() -> Path:
    """Benchmark file in use: docs/cross_object_2_8/SPLIT.json unless OPLAY_SPLIT names another version."""
    import os
    return Path(os.environ.get("OPLAY_SPLIT", REPO / "docs" / "cross_object_2_8" / "SPLIT.json"))
RESULTS = REPO / "results" / "oplay"
SITE = REPO / "artifacts" / "opportunistic-play"
CONFIGS = Path(__file__).resolve().parent / "configs"

# Canonical face map of the task cube (body frame axis -> Rubik colour). Opposite pairs: white/yellow, red/orange, blue/green.
FACE_AXES = {"+z": "white", "-z": "yellow", "+x": "red", "-x": "orange", "+y": "blue", "-y": "green"}
FACE_RGB = {"white": (0.95, 0.95, 0.95), "yellow": (1.0, 0.84, 0.0), "red": (0.80, 0.07, 0.10),
            "orange": (1.0, 0.45, 0.0), "blue": (0.0, 0.27, 0.75), "green": (0.0, 0.62, 0.25)}
AXIS_VEC = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}
WORLD_UP = np.array([0.0, 0.0, 1.0])
WORLD_FRONT = np.array([0.0, -1.0, 0.0])        # "front" face = the face whose outward normal points to world -y (camera side)


# ------------------------------------------------------------------------------------------------ orientation helpers
def wxyz_to_R(q) -> R:
    q = np.asarray(q, float)
    return R.from_quat([q[1], q[2], q[3], q[0]])


def R_to_wxyz(r: R) -> np.ndarray:
    x, y, z, w = r.as_quat()
    q = np.array([w, x, y, z])
    return q if q[0] >= 0 else -q


def geodesic_deg(Ra: R, Rb: R) -> float:
    """Angle of Ra^T Rb in degrees (full SO(3), NOT quotiented by the cube's symmetries)."""
    return float(np.degrees((Ra.inv() * Rb).magnitude()))


def face_up_front(Rc: R):
    """Which colour faces up (+z world) and which faces front (world -y) for cube orientation Rc (body->world)."""
    best = {}
    for k, ref in (("top", WORLD_UP), ("front", WORLD_FRONT)):
        scores = {ax: float(Rc.apply(np.asarray(v, float)) @ ref) for ax, v in AXIS_VEC.items()}
        ax = max(scores, key=scores.get)
        best[k] = (FACE_AXES[ax], ax, scores[ax])
    return best


def goal_rotation(top: str, front: str) -> R:
    """Cube orientation with colour `top` up and colour `front` toward world -y (exact, the two faces must be adjacent)."""
    inv = {v: k for k, v in FACE_AXES.items()}
    a_top = np.asarray(AXIS_VEC[inv[top]], float); a_front = np.asarray(AXIS_VEC[inv[front]], float)
    assert abs(a_top @ a_front) < 1e-9, "top and front must be adjacent faces"
    # body axes (a_top, a_front, a_top x a_front) -> world (up, front, up x front)
    B = np.stack([a_top, a_front, np.cross(a_top, a_front)], 1)
    W = np.stack([WORLD_UP, WORLD_FRONT, np.cross(WORLD_UP, WORLD_FRONT)], 1)
    return R.from_matrix(W @ B.T)


# ------------------------------------------------------------------------------------------------ config / manifest
def load_config(path) -> dict:
    import yaml
    with open(path) as f:
        cfg = yaml.safe_load(f)
    cfg["_config_path"] = str(path)
    return cfg


def config_hash(cfg: dict) -> str:
    c = {k: v for k, v in cfg.items() if not k.startswith("_")}
    return hashlib.sha256(json.dumps(c, sort_keys=True, default=str).encode()).hexdigest()[:12]


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    except Exception:
        return "unknown"


def file_sha(path, n=12) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def manifest(cfg: dict, **extra) -> dict:
    import sapien
    try:
        import mani_skill
        ms = mani_skill.__version__
    except Exception:
        ms = "unknown"
    try:
        import torch
        tv = torch.__version__; cuda = bool(torch.cuda.is_available())
    except Exception:
        tv, cuda = "none", False
    m = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), git_commit=git_commit(), config_hash=config_hash(cfg),
             config_path=cfg.get("_config_path"), sapien=sapien.__version__, mani_skill=ms, torch=tv, cuda=cuda,
             platform=platform.platform(), cpu_count=os.cpu_count(), hostname=platform.node())
    m.update(extra)
    return m


def _sanitize(o):
    """NaN / inf are not valid JSON (browsers refuse the whole file): replace by None."""
    if isinstance(o, float):
        return None if (o != o or o in (float("inf"), float("-inf"))) else o
    if isinstance(o, dict):
        return {k: _sanitize(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_sanitize(v) for v in o]
    if isinstance(o, np.ndarray):
        return _sanitize(o.tolist())
    if isinstance(o, (np.floating, np.integer)):
        return _sanitize(o.item())
    return o


def dump_json(obj, path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w") as f:
        json.dump(_sanitize(obj), f, indent=1, default=_json_default, allow_nan=False)
    os.replace(tmp, path)


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    return str(o)


def seeded_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(int(seed))
