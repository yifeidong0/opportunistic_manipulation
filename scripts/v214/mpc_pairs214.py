"""Same-task MPC comparison video spec (DECISIONS 26): Phase 2.14 M_Gg (left) vs the Phase 2.10b post-hoc controller r1_m3h (right) on identical
trials of the 2.14 manifest. Rule: over the trials both ran validly, one trial per context in manifest order (22 contexts -> diverse tools, objects,
fixtures, categories); within a context prefer, cycling over the families face / repose / yaw / reposition from the previous context's choice, a
trial where exactly one controller succeeded (alternating which one), else both succeeded, else both failed; by id otherwise. Display cap 200 ticks.
  python scripts/v214/mpc_pairs214.py --out results/phase_2_14/videos/mpc_pairs_spec.json"""
import argparse, json
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--left", default="M_Gg"); ap.add_argument("--right", default="M_r1m3h"); ap.add_argument("--out", required=True); a = ap.parse_args()
M = json.load(open("docs/cross_effector_wm_2_14/MANIFEST_214.json")); R = Path("results/phase_2_14/mpc"); FAM = ["face", "repose", "yaw", "reposition"]
def fam(t):
    return "reposition" if t["family"] == "reposition" else ("repose" if t["family"] == "repose" else t.get("stratum"))
slots = []; want_only = "left"; fi = 0; chosen = []
for cid, c in M["cells"].items():
    cand = []
    for t in c["trials"]:
        fl, fr = R / a.left / f"{t['id']}.json", R / a.right / f"{t['id']}.json"
        if not (fl.exists() and fr.exists()):
            continue
        rl, rr = json.loads(fl.read_text()), json.loads(fr.read_text())
        if rl["invalid_start"] or rr["invalid_start"]:
            continue
        cand.append((t, rl["success"], rr["success"]))
    if not cand:
        continue
    def pref(x):
        t, sl, sr = x; only = (sl != sr); which_ok = (only and ((sl and want_only == "left") or (sr and want_only == "right"))); f = fam(t); fo = (FAM.index(f) - fi) % 4 if f in FAM else 9
        return (0 if which_ok else (1 if only else (2 if (sl and sr) else 3)), fo, t["id"])
    t, sl, sr = sorted(cand, key=pref)[0]; chosen.append(dict(ctx=cid, id=t["id"], family=fam(t), left_ok=bool(sl), right_ok=bool(sr)))
    if sl != sr:
        want_only = "right" if want_only == "left" else "left"
    fi = (FAM.index(fam(t)) + 1) % 4 if fam(t) in FAM else fi
    slots.append([dict(rec=str(R / a.left / f"{t['id']}.json"), manifest="p214", style="clean", label=f"Phase 2.14 {a.left} (G0c/Gg pipeline)"), dict(rec=str(R / a.right / f"{t['id']}.json"), manifest="p214", style="clean", label="Phase 2.10b r1_m3h (best previous)")])
spec = dict(slots=slots, cols=2, cap=200, title=f"{a.left} vs r1_m3h, same trials", chosen=chosen); Path(a.out).write_text(json.dumps(spec, indent=1)); print(len(slots), "slots;", sum(c["left_ok"] for c in chosen), "left ok,", sum(c["right_ok"] for c in chosen), "right ok;", [c["family"] for c in chosen])
