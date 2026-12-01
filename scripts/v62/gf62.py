"""Phase 6.2 goal-free play (paper Table III row 1, "Goal-free play", in the spirit of Lynch et al. 2020; DECISIONS_62 E37: lowest priority,
same per-combination simulation budget as ours at 500 transitions). Identical to coverage-driven play (scripts/v62/cov62.py: same scene,
fixtures, physics randomization, v3 candidate generator, feasibility check, geometric off-table guard, controller, recording, goal fallback)
except for the two choices coverage makes:
  starts   one of the N_START start proposals (ordinary / near-fixture / near-edge in turn) chosen uniformly at random (seeded per root),
           instead of the least-visited one;
  skills   each decision samples uniformly among the candidates (BETA = 0; the off-table guard weight still applies), then the first
           kinematically feasible one is executed, instead of sampling by coverage need.
Visit counts are still written (results/phase_6_2/gf/counts) for the coverage maps; they never influence a choice here.
  P62_ROOT=results/phase_6_2/gf bash scripts/v62/q62.sh ... (q62.sh runs cov62.py; for goal-free use: python scripts/v62/gf62.py <same args>)"""
import hashlib, os, sys

os.environ.setdefault("P62_ROOT", "results/phase_6_2/gf")
sys.path.insert(0, "scripts/v62")
import numpy as np
import cov62 as V

V.BETA = 0.0                                                                                       # uniform over candidates (x guard weight)


def gf_draw_variant(_draw):
    def draw(cell, task, r, source, poses, obj, phys_mode="train", coverage=None):
        g = np.random.default_rng(int(hashlib.sha256(f"gf62start|{cell}|{task}|{r}".encode()).hexdigest(), 16) % (2 ** 32)); k = int(g.integers(V.N_START))
        v = _draw(cell, task, int(r) * 64 + k + 1, ("teacher", "fixture", "edge")[k % 3], poses, obj, phys_mode, None)
        s = v["start"]; Rm = (V.R.from_euler("z", s["yaw_deg"], degrees=True) * V.R.from_quat(poses[int(s["pose_i"]) % len(poses)]["q_xyzw"])).as_matrix()
        f = v["fixture"]; bx = [dict(center=f["center"], half=f["half"], yaw=f["yaw"])] if f["kind"] != "none" else []
        b = V.state_bins(Rm, s["xy"], float(s["footprint_radius_m"]), bx, V.X.EDGE_Y)
        v = dict(v, root=int(r)); v["cov62"] = dict(proposal=k, n_proposals=V.N_START, bin=V.full_key(b), visits_before=int(V.CNT["full"].get(V.full_key(b), 0)), source=v.get("source"), scheme="goal_free")
        V.CUR["start"] = v["cov62"]; return v
    return draw


V.cov_draw_variant = gf_draw_variant

if __name__ == "__main__":
    V.main()
