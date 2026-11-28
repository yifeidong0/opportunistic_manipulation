"""Phase 3.11 executor-conditioned macro model L2-311: the Phase 3.8 geometry-conditioned macro network (phase38/macro38.MacroNet: object /
tool / tool-object pair / support / fixture point encoders from the GeomWM31 tables, no learned identity) with the v311 parameter vector
(exec311.u_vec311, 28 = the 22 Phase 3.8 dims + yaw-arc / edge-flip / random flags, yaw sign and two family-specific scalars). Extras =
u (28) + start contact tokens (51) + joints (13) = 92. Targets, endpoint and flag heads, NLL / Huber loss, root-level bootstrap ensemble:
unchanged from Macro38. It predicts the physical state after the executor runs (settled pose, duration, endpoint, contact flags), never task
success. X layout: seg311 (163 columns)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from opportunistic_play.phase38.macro38 import FeatWM, Macro38, MacroNet

N_EXTRA311 = 28 + 51 + 13


def extra_raw(X):
    return np.concatenate([X[:, 135:163], X[:, 59:110], X[:, 46:59]], 1)


class Macro311(Macro38):
    def __init__(self, feat: FeatWM, cfg):
        cfg = dict(dict(M=3, pw=48, width=256, depth=3, idcond=False, seed=0, loss="nll"), **cfg); self.feat = feat; self.cfg = cfg; torch.manual_seed(self.cfg["seed"])
        self.net = MacroNet(cfg["M"], cfg["pw"], cfg["width"], cfg["depth"], n_extra=N_EXTRA311).to(feat.dev); self.norm = None; self.log = []; self._Xtr = None

    def fit_norm(self, E, Y):
        if getattr(self, "keep_norm", False):                                    # historical initialisation keeps the historical normalisation
            return
        E2 = extra_raw(self._Xtr) if self._Xtr is not None else E; super().fit_norm(E2, Y)

    def init_from_38(self, path38):
        """Historical initialisation from a Phase 3.8 Macro38 checkpoint (e.g. l2_38b_all_s0): every tensor copied (first M members); the first
        trunk layer gets zero rows for the 6 new parameter inputs (u_vec311 dims 22-27), all other rows mapped to their old positions
        (input = 59 scalars | u 22 (+6 new) | tokens 51 | joints 13 | 10 x 48 point encodings); the historical input / target normalisation is
        kept for the shared inputs (new inputs: mean 0, sd 1) and NOT refitted, so the copied weights see inputs on the scale they were trained on."""
        import numpy as np
        d = torch.load(Path(path38) / "model.pt", map_location="cpu", weights_only=False); W = d["net"]; M = self.cfg["M"]; sd = self.net.state_dict()
        for k, v in W.items():
            v = v[:M].clone()
            if k == "layers.0.W":
                new = torch.zeros_like(sd[k]); new[:, :81] = v[:, :81]; new[:, 87:] = v[:, 81:]; v = new
            assert v.shape == sd[k].shape, (k, v.shape, sd[k].shape)
            sd[k] = v
        self.net.load_state_dict(sd); n = d["norm"]; ex_mu = np.zeros(N_EXTRA311, np.float32); ex_sd = np.ones(N_EXTRA311, np.float32)
        ex_mu[:22] = n["ex_mu"][:22]; ex_sd[:22] = n["ex_sd"][:22]; ex_mu[28:] = n["ex_mu"][22:]; ex_sd[28:] = n["ex_sd"][22:]
        self.norm = dict(ex_mu=ex_mu, ex_sd=ex_sd, y_mu=np.asarray(n["y_mu"]), y_sd=np.asarray(n["y_sd"])); self.keep_norm = True; self.cfg["init_from"] = str(path38)

    def _extra(self, X):
        return np.clip((extra_raw(X) - self.norm["ex_mu"]) / self.norm["ex_sd"], -6, 6).astype(np.float32)

    def train(self, D, **kw):
        self._Xtr = D["X"][D["split"] == "train"]; out = super().train(D, **kw); self._Xtr = None; return out
