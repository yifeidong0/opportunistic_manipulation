"""Phase 5.4 offline world-model gates on the sealed rail evaluation set (PLAN_54 §3): the Phase 5.2 gate (scripts/v52/gate52.py, unchanged
window metrics) with (i) output / manifest directories redirected to results/phase_5_4 so that no Phase 5.2 record is touched, (ii) Data54 tokens
(primitive / geometry / nominal flags) so that Phase 5.4 models (model54.Ens54, detected from the checkpoint cfg) are scored on exactly the same
chunks through their tick-level head. Terminal (settled-end) metrics are computed by scripts/v54/onpol54.py.
Set `eval` = results/phase_5_4/runs/eval (Balanced54 seed 9 + Uniform54 seed 9, 10,000 charged ticks each; frozen to
results/phase_5_4/manifests/set52_eval.json on first use).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v54/gate54.py --eval-roots results/phase_5_4/runs/eval --set eval --models ens52:results/phase_5_4/wm/models/Base54 --baselines"""
import sys
from pathlib import Path
import torch
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v41"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v54")
import gate52 as G
import train54 as T54
from opportunistic_play.phase54 import model54 as W
G.OUT = Path("results/phase_5_4/wm/gate"); G.MAN = Path("results/phase_5_4/manifests")
_table = G.table; _load52 = G.E52.load


def load_any(path, dev="cpu", name="best.pt"):
    p = Path(path); f = p / name if p.is_dir() else p; cfg = torch.load(f, map_location="cpu", weights_only=False)["cfg"]
    if cfg.get("kind") == "ens54":
        m = W.load(path, dev, name); a = T54.model_fut(m); a.n_params = m.n_params; a.extra = m.extra; return a
    return _load52(path, dev, name=name)


G.E52.load = load_any; G.C52.Data52 = W.Data54; G.T52.batch = T54.batch


def main():
    a = sys.argv
    if "--table" in a:
        s = a[a.index("--set") + 1] if "--set" in a else "eval"; t = _table(s); Path("results/phase_5_4/wm").mkdir(parents=True, exist_ok=True); (Path("results/phase_5_4/wm") / f"table_gate_{s}.md").write_text(t); print(t); return
    G.main()


if __name__ == "__main__":
    main()
