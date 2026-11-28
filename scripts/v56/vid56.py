"""Phase 5.6 videos through the unchanged Phase 5.5 renderer (scripts/v55/mpcvid55.py via scripts/v55b/vid55b.py: render-only replay of logged
states at 1.0x, synchronized freeze, white separators, goal / current sidebar, simulated tool and rail forces). Adds Phase 5.6 method names.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v56/vid56.py spec --panel <dir with <tag>/root_*.json> --arms A B C D --order-arm B --max-roots 6 --out results/phase_5_6/videos/spec_x
    python scripts/v56/vid56.py grid --spec results/phase_5_6/videos/spec_x_same.json --out results/phase_5_6/videos/x.mp4"""
import json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v55b")
import vid55b as VB

V = VB.V
NAMES = {
    "C_all": "Baseline — learned outcome model on all data (C_all) + MPC, 24 decisions",
    "L_all": "Ours 5.6 — C_all + reachability check, refinement candidates, tolerance-aware cost, 2x pool, 48 decisions",
    "L_allD24": "Ours 5.6 at original budget — same controller, 24 decisions",
    "L_all_stop": "Ours 5.6 — C_all + reachability check, refinement candidates, tolerance-aware cost, 2x pool, measured stop, 48 decisions",
    "O_Lall": "Privileged — simulator outcomes, same candidates / cost / budget as Ours 5.6",
    "O4": "Privileged — simulator outcomes + refinement candidates + tolerance-aware cost, 24 decisions",
    "T0": "Privileged — simulator ranking, default decision limits",
}
V.METHOD55.update(NAMES); V.METHOD55.update({"PL_" + k: v for k, v in NAMES.items()})

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["spec", "grid", "concat"]); ap.add_argument("--spec"); ap.add_argument("--panel"); ap.add_argument("--out", required=True)
    ap.add_argument("--only", type=int); ap.add_argument("--max-roots", type=int); ap.add_argument("--arms", nargs="+"); ap.add_argument("--order-arm"); a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if a.mode == "spec":
        V.build_specs(a.panel, a.out, tuple(a.arms), max_roots=a.max_roots, order_arm=a.order_arm)
    else:
        V.V5.grid5(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
