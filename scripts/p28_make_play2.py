"""Adaptive second play pass: pairs with few realised large effects and support changes get more ticks (3000-9000). Seeds: only the same object's w1 libraries (geometry matches by construction)."""
import json, glob
from pathlib import Path
import numpy as np
S = json.load(open("docs/cross_object_2_8/SPLIT.json")); st = json.load(open("results/oplay28/play_stats_w1.json")); arm = "w2"
score = {k: v["big"] + 3 * v["support_changes"] + 1 for k, v in st.items()}; med = float(np.median(list(score.values()))); L = ["# Phase 2.8 adaptive second pass"]; total = 0
for i, a in enumerate(S["train"]):
    libs = " ".join(sorted(glob.glob(f"results/oplay28/play/w1/{a}/*/ds/effect_library.json")))
    for j, t in enumerate(S["tools"]):
        e = t.split(":")[1]; s = score.get(f"{a}/{e}", 1); ticks = int(np.clip(5000 * med / s, 3000, 9000)); total += ticks
        L.append(f"p28_pl_w2_{a}_{e} 3G -- python -m opportunistic_play.cli collect --config src/opportunistic_play/configs/phase28_play.yaml --effector {t} --fixture step --teacher none --seed {29000 + 100 * i + j} --steps {ticks} --out results/oplay28/play/w2/{a}/{e}/ds --wm-refit-every 0 --object split:{a} --init-library {libs}")
open("jobs/p28_play_w2.txt", "w").write("\n".join(L) + "\n"); print(len(L) - 1, "pairs", total, "ticks")
