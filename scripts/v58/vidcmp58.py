"""Phase 5.8 same-trial comparison videos (EXECUTION_58 deliverable: same-root O / L1 / H comparisons) through the unchanged Phase 5.5 renderer
(scripts/v55/mpcvid55.py via scripts/v56/vid56.py's stack: render-only replay of logged states at 1.0x, synchronized freeze, white separators,
goal / current sidebar, simulated tool and rail forces), low-memory slot renderer scripts/v57/lowmem57.py. Same controller (Ours 5.6) in every
panel; only the predictor differs. Roots by the fixed rule of mpcvid55.build_specs (ordering arm: first two thirds successes in root order, then
one third non-successes) -- curated qualitative selection, not a success-rate estimate.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v58/vidcmp58.py spec --panel results/phase_5_8/eval/conf58/repose --arms O_MLP L1_MLP H_MLP O_DIT --order-arm H_MLP --max-roots 6 --out results/phase_5_8/videos/spec_cmp_repose
    python scripts/v58/vidcmp58.py grid --spec results/phase_5_8/videos/spec_cmp_repose_same.json --out results/phase_5_8/videos/cmp_repose.mp4"""
import json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v56"); sys.path.insert(0, "scripts/v57")
import vid56 as V6

V = V6.V
NAMES = {
    "Ref_Call": "Reference — Phase 5.7 controller with the all-data outcome MLP (C_all), one prediction per primitive",
    "O_MLP": "Outcome model — MLP ensemble predicts the settled end state of the whole primitive (O-MLP)",
    "O_DIT": "Outcome model — diffusion transformer samples the settled end state of the whole primitive (O-DiT)",
    "L1_MLP": "World model — per-tick MLP ensemble rolled out tick by tick to its predicted end (L1-MLP)",
    "L1_DIT": "World model — per-tick diffusion transformer rolled out tick by tick, 2 samples x 2 steps (L1-DiT)",
    "H_MLP": "Hybrid — per-tick MLP screens contact viability, outcome MLP ranks the survivors (H-MLP)",
    "H_DIT": "Hybrid — per-tick DiT screens contact viability, outcome DiT ranks the survivors (H-DiT)",
}
V.METHOD55.update(NAMES)

if __name__ == "__main__":
    import argparse
    import lowmem57
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["spec", "grid"]); ap.add_argument("--spec"); ap.add_argument("--panel"); ap.add_argument("--out", required=True)
    ap.add_argument("--arms", nargs="*"); ap.add_argument("--order-arm"); ap.add_argument("--max-roots", type=int, default=6); ap.add_argument("--cap", type=int, default=2500); a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if a.mode == "spec":
        V.build_specs(a.panel, a.out, tuple(a.arms), cap=a.cap, max_roots=a.max_roots, order_arm=a.order_arm)
    else:
        lowmem57.install(V.v); V.V5.grid5(json.loads(Path(a.spec).read_text()), a.out, None, False)
