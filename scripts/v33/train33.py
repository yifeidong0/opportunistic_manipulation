"""Phase 3.3 world-model training: scripts/v31/train31.py unchanged except the data sampler's support-change weighting (train28.Data event_weight,
already in the loader, off in Phase 3.1/3.2): windows in which the body-frame gravity direction turns by > 30 deg within 15 ticks (tips) are
sampled event_weight times more. Tips are rare in goal-free play and decide face changes.
  python scripts/v33/train33.py --event-weight 20 <train31 arguments>"""
import sys
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v31"))
import opportunistic_play.models.train28 as T28

ew = 0.0
if "--event-weight" in sys.argv:
    i = sys.argv.index("--event-weight"); ew = float(sys.argv[i + 1]); del sys.argv[i:i + 2]
_Data = T28.Data


class Data(_Data):
    def __init__(self, *a, **k):
        k.setdefault("event_weight", ew); super().__init__(*a, **k)


T28.Data = Data
import train31

if __name__ == "__main__":
    print("event_weight", ew, flush=True); train31.main()
