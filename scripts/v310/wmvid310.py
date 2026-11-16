"""Phase 3.10 world-model-versus-simulator video: scripts/v38/wmvid38.py unchanged (same start state and same executed primitive shown as
the simulator's recorded rollout | the tick model L1 driving the executor on its own predictions | the macro model's settled-pose keyframe,
with measured / predicted rotations, errors and durations in the sidebar; 1.0x; 0.4 s white between episodes), pointed at the
corrected-geometry play P310 (held-out roots only, sha256(ctx|root) % 5 == 0) and able to load Phase 3.10 macro models
(results/phase_3_10/models/l2_<tag>, falling back to results/phase_3_8/models).
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v310/wmvid310.py --root results/phase_3_10/play/P310 --wm results/phase_3_8/models/l1_38b --l2 310_rank_s0 --n 40 --out results/phase_3_10/videos/wm310/wm310.mp4"""
import os, sys
from pathlib import Path

os.environ.setdefault("OPLAY_CATALOG", "docs/cross_effector_wm_3_9/CATALOG_39.json"); sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v38")
import wmvid38 as W

_load = W.Macro38.load


def _load310(path, feat=None, dev="cpu"):
    p = Path(path)
    if not p.exists() and (Path("results/phase_3_10/models") / p.name).exists():
        p = Path("results/phase_3_10/models") / p.name
    return _load(p, feat, dev)


W.Macro38.load = staticmethod(_load310)

if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    W.main()
