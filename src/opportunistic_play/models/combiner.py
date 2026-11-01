"""Learned combiner: from what the world model and the outcome model predict for one proposal, the expected change of the goal error after the primitive. Inputs are model outputs and primitive parameters, never identities; fitted on on-policy labels with whole objects held out for validation."""
from __future__ import annotations

import torch
import torch.nn as nn


class Net(nn.Module):
    def __init__(self, n):
        super().__init__(); self.mu = nn.Parameter(torch.zeros(n), requires_grad=False); self.sd = nn.Parameter(torch.ones(n), requires_grad=False); self.f = nn.Sequential(nn.Linear(n, 128), nn.SiLU(), nn.Dropout(0.1), nn.Linear(128, 128), nn.SiLU(), nn.Dropout(0.1), nn.Linear(128, 1))

    def forward(self, x):
        return self.f((x - self.mu) / self.sd)[..., 0]


def load(path):
    d = torch.load(path, map_location="cpu", weights_only=False); n = Net(d["n"]); n.load_state_dict(d["state"]); return n.eval()
