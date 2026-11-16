"""Phase 3.10 world-model-versus-simulator video: scripts/v38/wmvid38.py unchanged (same start state and same executed primitive shown as
the simulator's recorded rollout | the tick model L1 driving the executor on its own predictions | the macro model's settled-pose keyframe,
with measured / predicted rotations, errors and durations in the sidebar; 1.0x; 0.4 s white between episodes; grasp catalog CATALOG_39 and
predicted-member wireframes from the scan outline for mesh objects), pointed at the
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
# the P310 contexts were collected with the Phase 3.9 grasp catalog (index.json catalog_sha), not wmvid38's CATALOG_35
import json as _json
W.CAT = _json.load(open("docs/cross_effector_wm_3_9/CATALOG_39.json"))
_ghosts_init = W.Ghosts.__init__


def _ghosts310(self, u, n, color):
    """Predicted-member wireframes from the scan's feature edges for mesh objects (objdecomp.outline_edges, as the Phase 3.9 goal ghosts), so
    concave objects are drawn with their real outline; boxes keep wmvid38's hull edges."""
    import numpy as np
    import sapien
    from scipy.spatial.transform import Rotation as R
    o = u.obj
    if getattr(o, "kind", None) != "mesh":
        return _ghosts_init(self, u, n, color)
    from opportunistic_play.objdecomp import outline_edges
    sc = getattr(o, "scale", 1.0); Vh, E = outline_edges(o.asset, sc if np.ndim(sc) == 0 else list(sc), max_edges=160); self.acts = []
    mtl = sapien.render.RenderMaterial(base_color=[*color, 1.0], emission=[c * 0.5 for c in color] + [1.0])
    for i in range(n):
        b = u.scene.create_actor_builder()
        for a_i, b_i in E:
            a_, b_ = Vh[a_i], Vh[b_i]; d = b_ - a_; L = float(np.linalg.norm(d))
            if L < 1e-4:
                continue
            rot = R.align_vectors([d / L], [[1.0, 0.0, 0.0]])[0].as_quat(); b.add_capsule_visual(sapien.Pose(p=((a_ + b_) / 2).tolist(), q=[float(rot[3]), float(rot[0]), float(rot[1]), float(rot[2])]), radius=0.0009, half_length=L / 2, material=mtl)
        b.initial_pose = sapien.Pose(p=[2.0 + 0.1 * i, 2.0, -1.0]); self.acts.append(b.build_kinematic(name=f"mem_{i}_{len(u.scene.actors)}"))


W.Ghosts.__init__ = _ghosts310

if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    W.main()
