"""Phase 6.2: train the outcome DiT (scripts/v61/train61.py, unchanged architecture and schedule) on the shards of any data root, with models
written to results/phase_6_2/models (docs/cross_effector_wm_6_2/EXECUTION_62.md §2.5). All train61 arguments pass through (--tag, --subset,
--steps, --val-every, --family, --seed).
  OPLAY_DEVICE=cuda PYTHONPATH=src ... python scripts/v62/train62.py --shards results/phase_6_2/cov/shards --tag C62_L500 --subset results/phase_6_2/subsets/cov_L500.json"""
import sys
from pathlib import Path

sys.path.insert(0, "scripts/v61")
import train61 as T

if __name__ == "__main__":
    i = sys.argv.index("--shards"); T.SH = Path(sys.argv[i + 1]); del sys.argv[i:i + 2]; T.MD = Path("results/phase_6_2/models"); T.main()
