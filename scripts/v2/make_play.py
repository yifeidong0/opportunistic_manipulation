"""Play job file for benchmark v2: python scripts/v2/make_play.py <pass> <ticks> <seed> [--objects train|exposed] [--config path]. Shuffled, so a partial pass stays balanced over objects and tools. Never touches test objects."""
import argparse, json, random
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("ticks", type=int); ap.add_argument("seed", type=int); ap.add_argument("--objects", default="train"); ap.add_argument("--config", default="src/opportunistic_play/configs/phase28_play3.yaml"); a = ap.parse_args()
S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); O = S["train"] if a.objects == "train" else S["dev_exposed"]; assert not set(O) & set(S["test"]); P = [(o, t) for o in O for t in S["tools"]]; random.Random(a.seed).shuffle(P); L = [f"# v2 play {a.name}"]
for i, (o, t) in enumerate(P):
    e = t.split(":")[1]; L.append(f"p2b_pl_{a.name}_{i:03d} 3G -- env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json python -m opportunistic_play.cli collect --config {a.config} --effector {t} --fixture step --teacher none --seed {a.seed * 1000 + i} --steps {a.ticks} --out results/oplay28b/play/{a.name}/{o}/{e}/ds --wm-refit-every 0 --object split:{o}")
open(f"jobs/p2b_play_{a.name}.txt", "w").write("\n".join(L) + "\n"); print(len(P), "pairs")
