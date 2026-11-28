"""Phase 5.7 predictor adapter: the Phase 5.5b planning-consistent face head (scripts/v55b/mpc55b.PCPred) for checkpoints with any MLP width /
depth / member count (read from model.pt; defaults 512 / 3 as in C_all). spec: pc57:<model dir>
Geometry-conditioned checkpoints (scripts/v57/traingeo57.py --geom; model.pt has a non-empty geom_vec): the run's global geometry descriptor
(target hull extents / 0.1 m, mass / 1 kg, tool tip reach / 0.1 m, grasp width / 0.01 m) is read from env OPLAY_GEOM57 (6 comma-separated
numbers, computed from measured geometry by the evaluation launcher) and appended to every input. Checkpoints without geom_vec are unchanged."""
import functools, os, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "scripts/v55b")
import mpc55b as MB


class _GeomFlat:
    def __init__(self, inner, gv):
        self.inner = inner; self.gv = torch.as_tensor(np.asarray(gv, np.float32))

    def flat(self, tok):
        x = self.inner.flat(tok); return torch.cat([x, self.gv[None].expand(x.shape[0], -1).to(x.dtype)], 1)


class PC57(MB.PCPred):
    def __init__(self, path):
        M = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu"); net0 = MB.PC.Net
        MB.PC.Net = functools.partial(net0, h=M.get("h", 512), depth=M.get("depth", 3))
        try:
            super().__init__(path)
        finally:
            MB.PC.Net = net0
        if M.get("geom_vec"):
            gv = [float(v) for v in os.environ["OPLAY_GEOM57"].split(",")]; assert len(gv) == 6, gv
            self.flat = _GeomFlat(self.flat, gv); self.geom57 = gv
