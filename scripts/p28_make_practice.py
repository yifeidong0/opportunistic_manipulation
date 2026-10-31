"""Practice job file: python scripts/p28_make_practice.py <arm> <seconds> <seed> [library]. Shuffled order, so a partial pass stays balanced over objects and tools. Training objects only."""
import json, random, sys
arm, sec, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); lib = sys.argv[4] if len(sys.argv) > 4 else "results/oplay28/lib/l1.npz"; extra = " " + sys.argv[5] if len(sys.argv) > 5 else ""; S = json.load(open("docs/cross_object_2_8/SPLIT.json")); P = [(a, t) for a in S["train"] for t in S["tools"]]; random.Random(seed).shuffle(P); L = [f"# practice {arm}"]
for i, (a, t) in enumerate(P):
    e = t.split(":")[1]; L.append(f"p28_pr_{arm}_{a}_{e} 3G -- python -m opportunistic_play.play.practice28 --asset {a} --tool {t} --seconds {sec} --seed {seed * 1000 + i} --out results/oplay28/practice/{arm}/{a}/{e}/ds --library {lib}{extra}")
open(f"jobs/p28_practice_{arm}.txt", "w").write("\n".join(L) + "\n"); print(len(P), "pairs")
