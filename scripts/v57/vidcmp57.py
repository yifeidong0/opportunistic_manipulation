"""Phase 5.7 same-trial comparison videos (user request 04:25: compare Phase 5.5, Phase 5.6 and the near-perfect privileged controller) through the
unchanged Phase 5.5 renderer (scripts/v55/mpcvid55.py via scripts/v56/vid56.py's stack: render-only replay of logged states at 1.0x, synchronized
freeze, white separators, goal / current sidebar, simulated tool and rail forces). Fresh suite Conf56 (roots 600-623), arms B55_comb, C_all,
L_all_stop, O_Lall_stop; roots by the fixed rule of mpcvid55.build_specs (ordering arm L_all_stop: first two thirds successes in root order, then
one third non-successes). Cap 2500 ticks so the 48-decision runs are not cut.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v57/vidcmp57.py spec --panel results/phase_5_6/eval/conf/repose --out results/phase_5_7/videos/spec_cmp_repose
    python scripts/v57/vidcmp57.py grid --spec results/phase_5_7/videos/spec_cmp_repose_same.json --out results/phase_5_7/videos/cmp_repose.mp4"""
import json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v56")
import vid56 as V6

V = V6.V
NAMES = {
    "B55_comb": "Phase 5.5 — learned world-model ensemble (B-combined) + MPC, 24 decisions",
    "C_all": "Phase 5.5b — learned outcome model on all data (C_all) + Phase 5.5 controller, 24 decisions",
    "L_all_stop": "Ours 5.6 — C_all + reachability check, refinement candidates, tolerance-aware cost, 2x pool, measured stop, 48 decisions",
    "O_Lall_stop": "Privileged — simulator outcomes, same candidates / cost / budget / stop as Ours 5.6",
}
V.METHOD55.update(NAMES)
ARMS = ("B55_comb", "C_all", "L_all_stop", "O_Lall_stop")

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["spec", "grid"]); ap.add_argument("--spec"); ap.add_argument("--panel"); ap.add_argument("--out", required=True); ap.add_argument("--max-roots", type=int, default=6); a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if a.mode == "spec":
        V.build_specs(a.panel, a.out, ARMS, cap=2500, max_roots=a.max_roots, order_arm="L_all_stop")
    else:
        V.V5.grid5(json.loads(Path(a.spec).read_text()), a.out, None, False)
