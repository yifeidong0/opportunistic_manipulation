"""Phase 5.5 failure taxonomy (PLAN_55 §10.1, CLAUDE.md): every non-successful trial of an arm is assigned to exactly one class, in this order:
  physical_loss      registered physical object loss (LOSS54)
  wrong_face         the goal requires a support-face change and the final support face differs from the goal face
  unintended_face    the goal keeps the support face, but the final face differs from the start face
  precision_miss     goal face reached and final error within 2x the tolerance (rotation <= 30 deg, position <= 6 cm when scored)
  no_progress        final goal cost >= 80 % of the start cost
  other              remaining failures (partial progress)
  python scripts/v55/fail55.py --panel results/phase_5_5/eval/dev55 --tags A_DP_S1 A_DP_SR1 Full54 T1a --out results/phase_5_5/analysis/fail_dev55"""
import argparse, glob, json, os
from pathlib import Path

CLASSES = ("physical_loss", "wrong_face", "unintended_face", "precision_miss", "no_progress", "other")


def classify(r):
    if r.get("success"):
        return None
    if r.get("lost"):
        return "physical_loss"
    g = r["goal"]; fin = r.get("final") or {}; face = fin.get("face"); f0 = (r.get("start") or {}).get("face")
    if g.get("needs_face") and face != g.get("face"):
        return "wrong_face"
    if not g.get("needs_face") and face is not None and f0 is not None and face != f0:
        return "unintended_face"
    rot = fin.get("rot"); pos = fin.get("pos_cm")
    if rot is not None and rot <= 30.0 and (not g.get("scored_pos") or (pos is not None and pos <= 6.0)):
        return "precision_miss"
    J0 = (r.get("J0") or {}).get("J"); J = fin.get("J")
    if J0 and J is not None and J >= 0.8 * J0:
        return "no_progress"
    return "other"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", required=True); ap.add_argument("--tags", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--roots", default=None); a = ap.parse_args(); rr = None
    if a.roots:
        lo, hi = map(int, a.roots.split("-")); rr = set(range(lo, hi + 1))
    out = {}; L = ["| Arm | Trials | Successes | " + " | ".join(c.replace("_", " ") for c in CLASSES) + " |", "|---|---|---|" + "---|" * len(CLASSES)]
    for tag in a.tags:
        C = {c: 0 for c in CLASSES}; n = s = 0; ex = {c: [] for c in CLASSES}
        for f in sorted(glob.glob(f"{a.panel}/*/{tag}/root_*.json")):
            if not Path(f).stem.split("_")[-1].isdigit():
                continue
            r = json.loads(Path(f).read_text())
            if r.get("status") != "DONE" or (rr is not None and int(r["root"]) not in rr):
                continue
            n += 1; c = classify(r)
            if c is None:
                s += 1
            else:
                C[c] += 1; ex[c].append(f"{r['task']}/{r['root']}")
        out[tag] = dict(n=n, success=s, classes=C, examples={c: v[:6] for c, v in ex.items()}); L.append(f"| {tag} | {n} | {s} | " + " | ".join(str(C[c]) for c in CLASSES) + " |")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out + ".json.tmp").write_text(json.dumps(out, indent=1)); os.replace(a.out + ".json.tmp", a.out + ".json"); Path(a.out + ".md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
