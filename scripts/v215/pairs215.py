"""Same-scene play clip selection (DECISIONS 4): over contexts with both G0cw and G0c COMPLETE, per fixture family (i, ii, iii) the context with the
most wedge-family settled face changes in G0cw (ties: most flat -> standing, then id), plus the fixture context with the largest negative
delta face changes (G0cw - G0c) as a counter-example. Scene = that of the first wedge-family settled face change among the scenes both arms played with >= 6 decisions (first such scene for the counter-example).
Writes the job list for video215 (pair_wedge_<ctx>_s1_sc<k>.mp4) and a selection record.
  python scripts/v215/pairs215.py --out jobs/p215_vid_pairs.txt"""
import argparse, json
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--summary", default="results/phase_2_15/summary_play.json"); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=1); a = ap.parse_args()
D = json.load(open("results/phase_2_15/DESIGN_215.json")); S = json.load(open(a.summary))["sessions"]; ROOT = Path("results/phase_2_15/play")


def valid_scenes(ctx):
    """Scenes played by both arms with at least 6 decisions each (a scene can end at once, e.g. an invalid start), by index."""
    dec = {}
    for arm in ("G0cw", "G0c"):
        I = json.loads((ROOT / arm / f"s{a.seed}" / ctx / "index.json").read_text()); dec[arm] = [sc["stat"]["decisions"] for sc in I["scenes"]]
    n = min(len(dec["G0cw"]), len(dec["G0c"])); return [i for i in range(n) if dec["G0cw"][i] >= 6 and dec["G0c"][i] >= 6]


def first_wedge_tip_scene(ctx):
    ok = valid_scenes(ctx)
    G = json.loads((ROOT / "G0cw" / f"s{a.seed}" / ctx / "graph.json").read_text()); B = D["contexts"][ctx]["budget"]
    E = sorted([e for e in G["edges"] if e["charged_after"] <= B], key=lambda e: e["charged_after"])
    for e in E:
        if str(e["family"]).startswith("wedge") and e["labels"]["face_change"] and e["labels"]["contact"] and int(e["scene"]) in ok:
            return int(e["scene"])
    return ok[0] if ok else 0


pairs = {}
for k, v in S.items():
    arm, seed, ctx = k.split("|")
    if arm == "G0c" and int(seed) == a.seed and v["status"] == "COMPLETE":
        w = S.get(f"G0cw|{seed}|{ctx}")
        if w and w["status"] == "COMPLETE" and D["contexts"][ctx]["fixture"] != "none" and valid_scenes(ctx):
            pairs[ctx] = (w, v)
chosen = []
for fam in ("i", "ii", "iii"):
    C = [c for c in pairs if D["contexts"][c]["fixture"] == fam]
    if C:
        c = sorted(C, key=lambda c: (-pairs[c][0].get("wedge_tips", 0), -pairs[c][0].get("flat_to_standing", 0), c))[0]; chosen.append(dict(ctx=c, why=f"most wedge face changes in family {fam}", scene=first_wedge_tip_scene(c), wedge_tips=pairs[c][0].get("wedge_tips", 0), d_tips=pairs[c][0]["tool_tips"] - pairs[c][1]["tool_tips"]))
neg = sorted(((pairs[c][0]["tool_tips"] - pairs[c][1]["tool_tips"], c) for c in pairs if c not in {x["ctx"] for x in chosen}), key=lambda x: (x[0], x[1]))
if neg and neg[0][0] < 0:
    chosen.append(dict(ctx=neg[0][1], why="counter-example: largest negative delta face changes", scene=(valid_scenes(neg[0][1]) or [0])[0], wedge_tips=pairs[neg[0][1]][0].get("wedge_tips", 0), d_tips=neg[0][0]))
L = [f"p215v_pair_{x['ctx']} 4G -- env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v215/video215.py pair --ctx {x['ctx']} --seed {a.seed} --scene {x['scene']} --arms G0cw G0c --root results/phase_2_15/play --out results/phase_2_15/videos/pair_wedge_{x['ctx']}_s{a.seed}_sc{x['scene']}.mp4" for x in chosen]
Path(a.out).write_text("".join(x + "\n" for x in L)); Path(a.out + ".done").unlink(missing_ok=True); Path("results/phase_2_15/videos").mkdir(parents=True, exist_ok=True); Path("results/phase_2_15/videos/pair_selection.json").write_text(json.dumps(dict(rule="DECISIONS 4", chosen=chosen, n_pairs=len(pairs)), indent=1))
print(len(pairs), "pairs;", json.dumps(chosen))
