"""FACTORIAL38 (extrinsic dexterity, instructions §8 "Extrinsic dexterity"): for the fixture trials of the 72-trial development prefix, three
derived conditions evaluated with the frozen Phase 3.6 inner controller exactly as FACTORIAL36 (eval36.run): tool + no fixture, bare closed gripper
+ fixture, bare + no fixture; tool + fixture = the ours36 dev record. 2 x 2 effector x fixture on paired starts.
  OPLAY_SPLIT=... PYTHONPATH=src OPLAY_DEVICE=cpu python scripts/v38/factorial38.py --ids <base ids> [--out results/phase_3_8/eval/factorial]"""
import argparse, hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v33")
import eval36 as E36

D = Path("docs/cross_effector_wm_3_8"); M = json.loads((D / "MANIFEST_38_full.json").read_text()); T = {t["id"]: t for t in M["trials"]}


def derived(t):
    out = [dict(t, id=t["id"] + "__tool_none", cond="tool_none", base_id=t["id"], boxes=None, n_fix=0, height_m=0.0, constraint="none", recipe=None),
           dict(t, id=t["id"] + "__bare_fix", cond="bare_fix", base_id=t["id"], tool="bare", grasp_id=None, grasp_split="bare"),
           dict(t, id=t["id"] + "__bare_none", cond="bare_none", base_id=t["id"], tool="bare", grasp_id=None, grasp_split="bare", boxes=None, n_fix=0, height_m=0.0, constraint="none", recipe=None)]
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--out", default="results/phase_3_8/eval/factorial"); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    s36 = dict(E36.C35["ours36"], name="ours36"); wm = None
    if s36.get("wm"):
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(s36["wm"]); s36["wm_sha"] = hashlib.sha256(open(Path(s36["wm"]) / "ensemble.pt", "rb").read()).hexdigest()[:16]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for i in a.ids:
        for t in derived(T[i]):
            f = out / f"{t['id']}.json"
            if f.exists():
                continue
            E36.run(t, s36, wm, ("bare" if t["tool"] == "bare" else None), 600, a.seed, f)


if __name__ == "__main__":
    main()
