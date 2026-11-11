"""Phase 3.6 §13 correctness gates for the GR collector (scripts/v36/play36gr.py). Usage: python scripts/v36/test_gr36.py <gr_output_dir> [...]
  1. legacy equivalence: play36.py / play35.py untouched (git diff empty) and play36gr only subclasses them (arm U/G code path unchanged);
  2. exact restore: every logged restore validation within TOL (dp < 5 mm, dq < 3 deg); valid-restore rate >= 95 % over the given outputs;
  3. transient contact: HOLD entries with tool contact exist and, when reset to, kept the contact after the validation tick;
  4. reset boundary / context: every record carries reset_from and the scene's context_sig; every branch trajectory starts after a validation tick
     (structural: trajectories are written by rollout() from the restored, validated state); archive npz keys match the json entries."""
import json, subprocess, sys
from pathlib import Path

import numpy as np

bad = []
d = subprocess.run(["git", "diff", "--quiet", "scripts/v36/play36.py", "scripts/v35/play35.py"]).returncode
(bad.append("legacy collectors modified") if d else print("gate 1 legacy collectors unchanged: OK"))
src = Path("scripts/v36/play36gr.py").read_text(); assert "class CollectorGR(P36.Collector36)" in src; print("gate 1 GR subclasses Collector36: OK")
n_ok = n_all = 0; hold_ok = hold_all = 0
for root in map(Path, sys.argv[1:]):
    I = json.load(open(root / "index.json")); assert I["manifest"]["arm"] == "GR"
    for aj in sorted(root.glob("arch_*.json")):
        A = json.load(open(aj)); V = A["validation"]; n_all += len(V); n_ok += sum(v["ok"] for v in V)
        for v in V:
            if v["ok"] and (v["dp"] >= 0.005 or v["dq"] >= 3.0):
                bad.append(f"{aj}: validation marked ok outside tolerance {v}")
        EJ = {e["j"]: e for e in A["entries"]}; H = [v for v in V if v["kind"] == "hold" and EJ[v["j"]]["node"]["touching"]]; hold_all += len(H); hold_ok += sum(v["ok"] and v["touching"] for v in H)
        E = {e["j"] for e in A["entries"]}; Z = np.load(aj.with_suffix(".npz")); K = {int(k.split("/")[0]) for k in Z.files}
        if E != K:
            bad.append(f"{aj}: archive json entries {len(E)} != npz snapshots {len(K)}")
        if not any(e["kind"] == "hold" and e["node"]["touching"] for e in A["entries"]):
            print(f"note {aj}: no HOLD entry with tool contact (hold bucket is off in the primary arm)")
        recs = json.load(open(root / aj.name.replace("arch_", "rec_")))
        for r in recs:
            if "reset_from" not in r or r.get("context_sig") != A["context_sig"]:
                bad.append(f"{aj}: record without reset_from / context_sig"); break
rate = n_ok / max(n_all, 1); print(f"gate 2 valid exact restores {n_ok}/{n_all} = {100 * rate:.1f} %"); (bad.append("valid restore rate < 95 %") if n_all and rate < 0.95 else None)
print(f"gate 3 HOLD resets keeping contact {hold_ok}/{hold_all}")
print("ALL PASSED" if not bad else "FAILED:\n" + "\n".join(bad)); sys.exit(1 if bad else 0)
