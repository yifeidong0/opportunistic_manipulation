"""Phase 5.6 risk-averse predictor adapter (PLAN_56 §3 item 4, §11): the Phase 5.5b planning-consistent face head (scripts/v55b/mpc55b.PCPred) with
the ensemble members exposed. 'maxloss' replaces the member-mean loss probability by the maximum over the 3 members (the planner penalises
180 x p_lost); members' face distributions and per-face poses are unchanged (ensemble mean). Also returns member disagreement for logging:
spread = max - min member p_lost.   spec: pc56r:<model dir>"""
import sys, time
import numpy as np
import torch

sys.path.insert(0, "scripts/v55b")
import mpc55b as MB


class PCPredR(MB.PCPred):
    @torch.no_grad()
    def __call__(self, ctx):
        self._keep = True; out = super().__call__(ctx); return out


_orig_decode = MB.PC.decode


def _decode_maxloss(outs, Y, head, prior_ratio=None):
    P = _orig_decode(outs, Y, head, prior_ratio); pl_m = torch.sigmoid(outs[..., 11]).numpy()            # (M, N) member loss probabilities
    P["p_lost_mean"] = P["p_lost"]; P["p_lost"] = pl_m.max(0); P["p_lost_spread"] = pl_m.max(0) - pl_m.min(0); return P


def make(path):
    MB.PC.decode = _decode_maxloss                                                                     # only in processes that load a pc56r model
    return PCPredR(path)
