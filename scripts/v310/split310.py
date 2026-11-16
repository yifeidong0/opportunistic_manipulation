"""Phase 3.10 in-domain vs out-of-distribution table -> results/phase_3_10/analysis/split310.json (atomic) and a Markdown table on stdout.
In-domain = training-split target object AND training-split held object (tool); OOD = test-split object or test-split tool (unseen by every
model's training data; the same 35 objects / 20 tools appear across splits, so this is instance-level, not category-level OOD). Fixture held-out
status is reported as a separate breakdown. Per arm and panel: settled successes / valid trials, and the paired contrast vs anchor310 on trials
valid under both (exact two-sided McNemar), from the same records as scripts/v310/anal310.py.
  python3 scripts/v310/split310.py"""
import json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v310"); import anal310 as A

NAME = dict(anchor310="Anchor (frozen BA-H2MPC)", mpc310="MPC only (no route step)", flat310="Flat (no macro model)", ours310_ft="Adapted (fine-tuned, physical loss)",
            ours310="Ours (fine-tuned + ranking loss)", oracle310="Simulator oracle (PRIVILEGED)", anchor310_k4="Anchor, top-4 shortlist (post-hoc)")
PANELS = [("dev_face", "dev", A.FACE, "development, face changes (102)"), ("dev_all", "dev", A.FACE + A.NONFACE, "development, all goals (179)"),
          ("hold_s0", "hold", A.HOLD, "holdout seed 0 (177)"), ("hold_s1", "hold_s1", A.HOLD, "holdout seed 1 (177)"), ("hold_face_s0", "hold", A.HOLD_FACE, "holdout face changes, seed 0 (59)")]


def split_of(i):
    c = A.T[i]["cell"]; return "in" if c.get("target") == "train" and c.get("tool") == "train" else "ood"


def main():
    ctrls = [c for c in json.loads((A.D / "CONTROLLERS_310.json").read_text()) if not c.endswith("_shadow")]; out = {}
    for pn, sd, ids, lab in PANELS:
        Ra = A.load(sd, "anchor310", ids); out[pn] = dict(label=lab, arms={})
        for c in ctrls:
            R = A.load(sd, c, ids)
            if len([i for i in ids if i in R]) < len(ids):
                continue
            row = {}
            for sp in ("in", "ood"):
                sub = [i for i in ids if split_of(i) == sp]; v = [i for i in sub if A.valid(R[i])]
                row[sp] = dict(n=len(sub), valid=len(v), success=sum(bool(R[i]["success"]) for i in v), lost=sum(R[i].get("reason") == "cube_lost" for i in v))
                if c != "anchor310" and Ra:
                    row[sp]["vs_anchor"] = A.paired(Ra, R, sub)
            out[pn]["arms"][c] = row
    tmp = A.OUT.parent / "split310.json.tmp"; tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, A.OUT.parent / "split310.json")
    pf = lambda p: "p<0.001" if p < 0.001 else f"p={p:.3f}" if p < 0.1 else f"p={p:.2f}"
    print("| panel | method | in-domain: success / valid | vs anchor (W / L, p) | OOD: success / valid | vs anchor (W / L, p) |\n|---|---|---|---|---|---|")
    for pn, d in out.items():
        for c, row in d["arms"].items():
            cell = lambda sp: (f'{row[sp]["success"]} / {row[sp]["valid"]} ({100 * row[sp]["success"] / max(row[sp]["valid"], 1):.0f} %)', (f'{row[sp]["vs_anchor"]["b_only"]} / {row[sp]["vs_anchor"]["a_only"]}, {pf(row[sp]["vs_anchor"]["p"])}' if "vs_anchor" in row[sp] else "—"))
            a, b = cell("in"); x, y = cell("ood")
            print(f"| {d['label']} | {NAME.get(c, c)} | {a} | {b} | {x} | {y} |")


def tips():
    """Face-change trials binned by start rotation error (RESULTS §15): one tip (45-120 deg), 120-150 deg, two tips (>= 150 deg)."""
    ctrls = [c for c in json.loads((A.D / "CONTROLLERS_310.json").read_text()) if not c.endswith("_shadow")]; out = {}
    for pn, sd, ids, lab in (("dev_face", "dev", A.FACE, "development face changes"), ("hold_face_s0", "hold", A.HOLD_FACE, "holdout face changes, seed 0"), ("hold_face_s1", "hold_s1", A.HOLD_FACE, "holdout face changes, seed 1")):
        out[pn] = dict(label=lab, arms={})
        for c in ctrls:
            R = A.load(sd, c, ids)
            if len(R) < len(ids):
                continue
            V = [r for r in R.values() if A.valid(r)]; row = {}
            for lo, hi, k in ((45, 120, "one"), (120, 150, "mid"), (150, 181, "two")):
                sub = [r for r in V if lo <= r["log"]["eR"][0] < hi]; row[k] = dict(n=len(sub), success=sum(bool(r["success"]) for r in sub))
            out[pn]["arms"][c] = row
    tmp = A.OUT.parent / "tip310.json.tmp"; tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, A.OUT.parent / "tip310.json")


if __name__ == "__main__":
    main(); tips()
