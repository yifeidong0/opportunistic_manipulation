"""Phase 5 x0-DiT trainer (scripts/v5/train5.py, unchanged recipe) with the Phase 5.4 PHYSICAL object-loss label (mpc54.LOSS54; the executor
endpoint 'lost' means the tool lost contact) so that the DiT's loss flag means the same thing as the Phase 5.4 ensembles'. A5-DiT control.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v54/train5_54.py --model dit --pred x0 --roots results/phase_5_4/wm/data/Base54 --out results/phase_5_4/wm/models/A5_dit --steps 6000"""
import sys
import numpy as np
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v5")
from opportunistic_play.phase5 import chunks5 as C5
_Data5 = C5.Data5


class Data5Phys(_Data5):
    def __init__(self, roots, **kw):
        super().__init__(roots, **kw); e = self.e; com = self.s["com"].numpy(); f = e["off"]; l = e["off"] + e["T"] - 1; edge = np.where(np.isnan(e["edge"]), -1e9, e["edge"])
        self.endpoint_lost = np.asarray(e["lost"]).copy(); e["lost"] = (np.abs(com[l, 2] - com[f, 2]) > 0.12) | (com[l, 1] < edge) | (np.linalg.norm(com[l, :2], axis=1) > 0.6)
        print(f"train5_54: physical losses {int(e['lost'].sum())} (endpoint lost {int(self.endpoint_lost.sum())}) of {self.n_ep}", flush=True)


C5.Data5 = Data5Phys
import train5
if __name__ == "__main__":
    train5.main()
