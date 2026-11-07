"""Collision pieces actually loaded by the actor builder per coacd threshold (coacd needs a script file: it spawns workers)."""
import sys
sys.path.insert(0, "src")
from opportunistic_play.envs.physical_tool import make_phys_env

if __name__ == "__main__":
    for tool in ("ycb:031_spoon", "ycb:042_adjustable_wrench"):
        for th in (0.04, 0.02, 0.01):
            env = make_phys_env(tool, tool_collision="coacd", coacd_threshold=th); u = env.unwrapped; env.reset(seed=0); print(tool, "threshold", th, "pieces", u.n_collision_pieces, flush=True); env.close()
