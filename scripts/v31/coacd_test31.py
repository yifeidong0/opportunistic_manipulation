"""Convex-decomposition settings for the Phase 3.1 tools (coacd needs a script file: it spawns workers that re-import __main__)."""
import sys
import trimesh
from sapien.wrapper.coacd import do_coacd
from opportunistic_play.envs.effectors import ROBOT_DIR

if __name__ == "__main__":
    for asset in sys.argv[1:] or ("031_spoon", "042_adjustable_wrench"):
        for kw in (dict(threshold=0.02, preprocess_mode="auto"), dict(threshold=0.01, preprocess_mode="auto"), dict(threshold=0.01, preprocess_mode="auto", resolution=4000, mcts_iterations=200)):
            try:
                f = do_coacd(str(ROBOT_DIR / f"phys_{asset}" / "mesh.obj"), max_convex_hull=16, seed=0, **kw); m = trimesh.load(f, force="scene"); n = len(m.geometry) if hasattr(m, "geometry") else 1; print(asset, kw, "pieces", n, flush=True)
            except Exception as e:
                print(asset, kw, "FAILED", str(e)[:80], flush=True)
