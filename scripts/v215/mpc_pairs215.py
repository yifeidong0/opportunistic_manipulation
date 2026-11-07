"""Same-trial MPC comparison video spec (DECISIONS 5): this phase's pipeline (left) vs the best previous controller r1_m3h (right) on identical trials of
the Phase 2.10b official matrix. Rule: over the trials both ran validly, one trial per held tool in manifest order of first appearance (20 tools ->
diverse tools, objects, fixtures); within a tool prefer, cycling the strata face / repose / yaw / reposition from the previous choice, a trial where
exactly one controller succeeded (alternating which one), else both succeeded, else both failed; by id otherwise. Display cap 200 ticks.
  python scripts/v215/mpc_pairs215.py --left ours215 --out results/phase_2_15/videos/mpc_pairs_spec.json"""
import argparse, json
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--left", default="ours215c"); ap.add_argument("--right", default="r1_m3h"); ap.add_argument("--out", required=True); ap.add_argument("--per-tool", type=int, default=1); a = ap.parse_args()
M = json.load(open("docs/cross_effector_wm_2_11/MANIFEST_210B_official.json")); FAM = ["face", "repose", "yaw", "reposition"]
RL = Path(f"results/phase_2_15/mpc/{a.left}/official_t600"); RR = Path(f"results/oplay210b/eval/{a.right}/official_t600")
if not RR.exists():
    RR = Path(f"results/phase_2_15/mpc/{a.right}/official_t600")


def fam(t):
    return "reposition" if t["family"] == "reposition" else ("repose" if t["family"] == "repose" else t.get("stratum"))


by_tool = {}
for c in M["cells"].values():
    for t in c["trials"]:
        by_tool.setdefault(t["tool"], []).append(t)
slots = []; want_only = "left"; fi = 0; chosen = []
for tool, trials in by_tool.items():
    cand = []
    for t in trials:
        fl, fr = RL / f"{t['id']}.json", RR / f"{t['id']}.json"
        if not (fl.exists() and fr.exists()):
            continue
        rl, rr = json.loads(fl.read_text()), json.loads(fr.read_text())
        if rl["invalid_start"] or rr["invalid_start"]:
            continue
        cand.append((t, bool(rl["success"]), bool(rr["success"])))
    for _ in range(a.per_tool):
        if not cand:
            break
        def pref(x):
            t, sl, sr = x; only = (sl != sr); which_ok = (only and ((sl and want_only == "left") or (sr and want_only == "right"))); f = fam(t); fo = (FAM.index(f) - fi) % 4 if f in FAM else 9
            return (0 if which_ok else (1 if only else (2 if (sl and sr) else 3)), fo, t["id"])
        t, sl, sr = sorted(cand, key=pref)[0]; cand = [x for x in cand if x[0]["id"] != t["id"]]; chosen.append(dict(tool=tool, id=t["id"], asset=t["asset"], family=fam(t), n_fix=t.get("n_fix"), left_ok=sl, right_ok=sr))
        if sl != sr:
            want_only = "right" if want_only == "left" else "left"
        fi = (FAM.index(fam(t)) + 1) % 4 if fam(t) in FAM else fi
        slots.append([dict(rec=str(RL / f"{t['id']}.json"), manifest="official", style="clean", label=f"Phase 2.15 {a.left} (from-scratch pipeline + wedge family)"), dict(rec=str(RR / f"{t['id']}.json"), manifest="official", style="clean", label=f"Phase 2.10b {a.right} (best previous)")])
spec = dict(slots=slots, cols=2, cap=200, title=f"{a.left} vs {a.right}, same trials", chosen=chosen); Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(spec, indent=1))
print(len(slots), "slots;", sum(c["left_ok"] for c in chosen), "left ok,", sum(c["right_ok"] for c in chosen), "right ok;", [c["family"] for c in chosen])
