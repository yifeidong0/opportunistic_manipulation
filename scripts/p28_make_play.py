"""Phase 2.8 play jobs: python scripts/p28_make_play.py <arm> <ticks> <seed> [--pairs a|t,b|t ...]  -> jobs/p28_play_<arm>.txt  (training objects x 8 tools; sealed objects are not in the list)."""
import json, sys
S = json.load(open("docs/cross_object_2_8/SPLIT.json")); arm, ticks, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
L = [f"# Phase 2.8 play arm {arm}: {ticks} ticks per pair, fixture-aware generic play, sealed objects excluded"]; n = 0
for i, a in enumerate(S["train"]):
    for j, t in enumerate(S["tools"]):
        e = t.split(":")[1]; n += 1
        L.append(f"p28_pl_{arm}_{a}_{e} 3G -- python -m opportunistic_play.cli collect --config src/opportunistic_play/configs/phase28_play.yaml --effector {t} --fixture step --teacher none --seed {seed + 100 * i + j} --steps {ticks} --out results/oplay28/play/{arm}/{a}/{e}/ds --wm-refit-every 0 --object split:{a}")
open(f"jobs/p28_play_{arm}.txt", "w").write("\n".join(L) + "\n"); print(n, "pairs")
