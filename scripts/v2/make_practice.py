"""Labelled proposals on benchmark v2, with tick-level trajectories: python scripts/v2/make_practice.py <round> <seconds> <seed> [--policy wm --checkpoint X] [--planner json]. Training objects and exposed objects; test objects never."""
import argparse, json, random
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("seconds", type=int); ap.add_argument("seed", type=int); ap.add_argument("--policy", default="oracle"); ap.add_argument("--checkpoint"); ap.add_argument("--pom"); ap.add_argument("--planner", default=None); a = ap.parse_args()
S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); P = [(o, t) for o in S["train"] + S["dev_exposed"] for t in S["tools"]]; random.Random(a.seed).shuffle(P); L = [f"# v2 practice {a.name}"]
pl = a.planner or '{"candidates": 12, "frac_arc": 0.7, "frac_chain": 0.0, "frac_direct": 0.0, "w_library": 0.0, "w_chain": 0.0, "mem": true, "rising": true, "fly_turn": true, "min_turn": true, "kin": true}'
for i, (o, t) in enumerate(P):
    e = t.split(":")[1]; c = f"env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json python -m opportunistic_play.play.practice28 --asset {o} --tool {t} --seconds {a.seconds} --seed {a.seed * 1000 + i} --out results/oplay28b/practice/{a.name}/{o}/{e}/ds --near 0.3 --p-tilt 0.5 --trajectories --planner-json '{pl}'"
    c += f" --policy {a.policy}" if a.policy != "oracle" else ""; c += f" --checkpoint {a.checkpoint}" if a.checkpoint else ""; c += f" --pom {a.pom}" if a.pom else ""; L.append(f"p2b_pr_{a.name}_{i:03d} 3G -- {c}")
open(f"jobs/p2b_practice_{a.name}.txt", "w").write("\n".join(L) + "\n"); print(len(P), "pairs")
