"""Phase 5.8 closed-loop runner: scripts/v56/mpc56x.py UNCHANGED (Ours 5.6 controller), with two extra predictor specs (scripts/v58/pred58.py):
  l158:<L1 model dir>[:samples:steps]               L1-only world-model planning (per-tick rollout to the predicted end of the primitive)
  h58:<L1 model dir>|<outcome spec>|<tag>[|s:st]    L1 contact-viability gate + outcome-model ranking
Every other spec (pc55b:, dit57:, ...) is passed to mpc56x.load_predictor.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src \\
    python scripts/v58/runner58.py --task reorient --roots 696 --arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 \\
    --kin-check --refine-multi --wm-sel hinge --pool-mult 2 --model l158:results/phase_5_8/models/GA_L1_MLP --tag L1_MLP --out results/phase_5_8/eval/smoke58"""
import sys

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v56"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58")
import mpc56x as X

_orig = X.load_predictor


def load_predictor(spec, seed=0):
    if spec.startswith("l158:") or spec.startswith("h58:"):
        import pred58 as P58
        return P58.make(spec, seed)
    return _orig(spec, seed)


X.load_predictor = load_predictor

if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp", "Phase 5.4 MPC uses decomposed object collision"
    X.main()
