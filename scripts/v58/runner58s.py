"""Phase 5.8 closed-loop runner for the Gate B tool-object systems: scripts/v57/mpc57sd.py UNCHANGED (Ours 5.6 controller + --system / --assets /
--grasp), with the Phase 5.8 predictor specs: gb58:<model dir>|<combo> (scripts/v58/predb58.py), l158: and h58: (scripts/v58/pred58.py).
  P39_CTX=p55 ... python scripts/v58/runner58s.py --task reorient --roots 708 <controller args> --assets docs/cross_effector_wm_5_7/ASSETS_57.json \\
    --system FB --grasp 043_phillips_screwdriver:g0 --model "gb58:results/phase_5_8/models/GB_O_MLP_G2|c_FB_phillips" --tag ... --out ..."""
import sys

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58")
import mpc57sd as X

_orig = X.load_predictor


def load_predictor(spec, seed=0):
    if spec.startswith("gb58:"):
        import predb58 as PB
        return PB.make(spec, seed)
    if spec.startswith("l158:") or spec.startswith("h58:"):
        import pred58 as P58
        return P58.make(spec, seed)
    return _orig(spec, seed)


X.load_predictor = load_predictor

if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp", "Phase 5.4 MPC uses decomposed object collision"
    X.main()
