"""Phase 3.10 evaluation on FRESHFACE310 (RESULTS §12): scripts/v310/eval310.py unchanged, with MANIFEST_310_freshface.json registered before
its main() runs (eval310.py itself is not edited while its queues run). Records name the extra manifest in prov.manifests.
  python scripts/v310/eval310f.py --ctrl anchor310 --seed 0 --out results/phase_3_10/eval/fresh/anchor310 --ids x310_..."""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1].parent
_s = importlib.util.spec_from_file_location("eval310", ROOT / "scripts/v310/eval310.py"); E = importlib.util.module_from_spec(_s); _s.loader.exec_module(E)
_f = E.D / "MANIFEST_310_freshface.json"; _m = json.loads(_f.read_text())
for t in _m["trials"]:
    E.E38.TRIALS[t["id"]] = t
E.MSHA["MANIFEST_310_freshface.json"] = _m.get("sha256")

if __name__ == "__main__":
    E.main()
