"""Phase 5.7 closed-loop runner for the DiT outcome model: scripts/v56/mpc56x.py UNCHANGED, with one extra predictor spec
`dit57:<model dir>` (scripts/v57/dit57.make: PCPred token construction, K = 8 DDIM samples per candidate as equally weighted outcome modes).
Every other spec is passed to mpc56x.load_predictor.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src \\
    python scripts/v57/runner_dit57.py --task reposition --roots 200 --arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 \\
    --kin-check --refine-multi --wm-sel hinge --pool-mult 2 --model dit57:results/phase_5_7/models/DIT_a --tag DIT_smoke --out results/phase_5_7/smoke"""
import sys

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v56"); sys.path.insert(0, "scripts/v57")
import mpc56x as X

_orig = X.load_predictor


def load_predictor(spec, seed=0):
    if spec.startswith("dit57:"):
        import dit57 as D57
        return D57.make(spec.split(":", 1)[1])
    return _orig(spec, seed)


X.load_predictor = load_predictor

if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp", "Phase 5.4 MPC uses decomposed object collision"
    X.main()
