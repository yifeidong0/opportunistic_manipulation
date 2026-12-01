"""Phase 6.2 curated MPC rollout video of ours (user 12-01 14:50): 50 counted TEST62 trials of one run, 10 per split (8 successes then 2
failures), chosen to differ in object, tool and task: within a split, trials are taken in TEST62 order with priority to objects, tools and
tasks used least so far (deterministic). Curated qualitative evidence, NOT a success-rate estimate (the rates are in RESULTS_62.md).
  python scripts/v62/vidsel62.py --run E16h1_O62_s0 -> results/phase_6_2/videos/mpc/<run>_<split>.json (mpcvid61 reel --trials format)"""
import argparse, json, os
from pathlib import Path
SPLITS = ("in_domain", "unseen_combination", "heldout_physics", "ood_tool", "ood_object")


def pick(cands, k, used):
    out = []
    for _ in range(k):
        if not cands:
            break
        e = min(cands, key=lambda e: (used["obj"].get(e["system"], 0) + used["tool"].get(e["tool"], 0), used["task"].get(e["task"], 0), cands.index(e)))
        cands.remove(e); out.append(e)
        for key, v in (("obj", e["system"]), ("tool", e["tool"]), ("task", e["task"])):
            used[key][v] = used[key].get(v, 0) + 1
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--ns", type=int, default=8); ap.add_argument("--nf", type=int, default=2); a = ap.parse_args()
    T = json.loads(Path("docs/cross_effector_wm_6_2/TEST62.json").read_text())["trials"]; base = Path("results/phase_6_1/checks") / a.run
    out = Path("results/phase_6_2/videos/mpc"); out.mkdir(parents=True, exist_ok=True); summary = {}
    for s in SPLITS:
        S, F = [], []
        for e in T:
            if e["suite"] != s:
                continue
            f = base / e["suite"] / e["cell"] / e["task"] / "W61" / f"root_{e['root']:03d}.json"
            if not f.exists():
                continue
            r = json.loads(f.read_text())
            if r.get("status") == "DONE" and r.get("log") and (f.parent / r["log"]).exists():
                (S if r.get("success") else F).append(e)
        used = dict(obj={}, tool={}, task={}); sel = pick(S, a.ns, used) + pick(F, a.nf, used)
        o = out / f"{a.run}_{s}.json"; t = o.with_suffix(".tmp"); t.write_text(json.dumps(dict(run=a.run, split=s, rule=__doc__.split("\n")[1], trials=sel), indent=1)); os.replace(t, o)
        summary[s] = dict(successes=sum(1 for e in sel[:a.ns]), failures=len(sel) - min(len(sel), a.ns), objects=len({e["system"] for e in sel}), tools=len({e["tool"] for e in sel}), available=(len(S) + a.ns, len(F)))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
