"""Phase 5.2 chunks (CLAUDE_INSTRUCTIONS_52 §9.1): the Phase 5 scalar fixed-horizon chunk (chunks5: ctx5 32 | hist 4x68 | appr 9 | act 20x17 →
fut 20x81; 40 ticks from the pre-contact start, F5 interaction frame, lineage / sibling-group split rules of chunks41) PLUS a 20-dim route /
action descriptor per episode read from the Phase 5.2 registry annotations (play52), so that the model is conditioned on the candidate
primitive / route stage and its pivot geometry — quantities the proposer computes BEFORE execution (route, stage, control flag, pivot-axis
class, planned moment arm, source fixture gap / overhang; constructed-source flag is 0 at planning time and is given here only for the
'reached vs constructed' analysis, see DESC_PLAN_MASK) — never on outcomes.
Descriptor layout (20): route one-hot table/fixture/edge [0:3] | stage one-hot 1/2 [3:5] | constructed source [5] | matched control [6] |
axis family one-hot tpivot/hpivot/yaw/edge [7:11] | axis sign [11] | axis body-axis one-hot b0/b1/b2 [12:15] | moment arm / 0.1 m [15] |
source fixture gap / 0.1 m (−1 = none) [16] | source overhang / 0.1 m (−1 = none) [17] | final-stage flag [18] | primitive family id / 10 [19]."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.phase5 import chunks5 as C5
from opportunistic_play.phase5.chunks5 import DIMS5, build_tokens5, decode_future  # noqa: F401

D_DESC = 20; DESC_PLAN_MASK = np.ones(D_DESC, np.float32); DESC_PLAN_MASK[5] = 0.0          # multiply by this mask at planning time (constructed flag unknown → 0)
FAMS = ("slide", "poke", "yawarc", "tpivot", "hpivot", "seat", "rand", "recontact", "eflip5", "to_edge")


def descriptor(an, fam_name):
    """20-d descriptor from one annotation record (play52 execute) and the primitive family name."""
    v = np.zeros(D_DESC, np.float32); route = an.get("route"); stage = an.get("stage")
    if route in ("table", "fixture", "edge"):
        v[("table", "fixture", "edge").index(route)] = 1.0
    if stage in (1, 2):
        v[3 + stage - 1] = 1.0
    v[5] = float(an.get("source_class") == "constructed"); v[6] = float(bool(an.get("control"))); ax = an.get("axis_class") or ""
    for i, k in enumerate(("tpivot", "hpivot", "yaw", "edge")):
        if ax.startswith(k):
            v[7 + i] = 1.0
    if ":" in ax:
        tail = ax.split(":", 1)[1]; v[11] = 1.0 if tail.startswith("+") else (-1.0 if tail.startswith("-") else 0.0)
        if tail[-2:-1] == "b" and tail[-1].isdigit():
            v[12 + min(int(tail[-1]), 2)] = 1.0
    ma = an.get("moment_arm_m"); v[15] = float(np.clip((ma or 0.0) / 0.1, 0, 3)); g = an.get("fixture_gap_src"); v[16] = -1.0 if g is None else float(np.clip(g / 0.1, -3, 3)); o = an.get("overhang_src"); v[17] = -1.0 if o is None else float(np.clip(o / 0.1, -3, 3))
    final = dict(table=1, fixture=2, edge=2).get(route); v[18] = float(stage == final) if final else 0.0; v[19] = (FAMS.index(fam_name) / 10.0) if fam_name in FAMS else 0.0; return v


def descriptor_from_proposal(u, d, route, stage, moment_arm, axis_class):
    """Planning-time descriptor from a candidate (play52 proposal dict u, source descriptor d, route / stage of the proposer)."""
    an = dict(route=route, stage=stage, source_class="reached", control=bool(u.get("control")), axis_class=axis_class, moment_arm_m=moment_arm, fixture_gap_src=d.get("step_gap"), overhang_src=d.get("overhang")); return descriptor(an, u.get("family")) * DESC_PLAN_MASK


class Data52(C5.Data5):
    """Data5 + per-episode descriptors (self.desc, (n_ep, 20)) joined through rec transition ids and the registry annotations."""

    def __init__(self, roots, **kw):
        super().__init__(roots, **kw); e = self.e; self.desc = np.zeros((self.n_ep, D_DESC), np.float32); self.route = np.array([""] * self.n_ep, dtype=object); self.constructed = np.zeros(self.n_ep, bool); n_hit = 0
        ann = {}; recs = {}
        for root in map(Path, roots):
            for f in sorted(root.glob("*/index.json")):
                d = f.parent; ctx = d.name; af = d / "registry" / "annotation.jsonl"
                if af.exists():
                    ann[ctx] = {}
                    for line in af.read_text().splitlines():
                        if line.strip().endswith("}"):
                            a = json.loads(line); ann[ctx][a["transition_id"]] = a
                for rf in sorted(d.glob("rec_*.json")):
                    si = int(rf.stem.split("_")[1])
                    for r in json.loads(rf.read_text()):
                        if r.get("traj") is not None:
                            recs[(ctx, si, int(r["traj"]))] = r
        for i in range(self.n_ep):
            r = recs.get((str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])))
            if r is None:
                continue
            a = ann.get(str(e["ctx"][i]), {}).get(r.get("transition_id"), {}); fam = r.get("family") or r.get("primitive_family") or ""
            if a:
                n_hit += 1
            self.desc[i] = descriptor(a, fam); self.route[i] = a.get("route") or ""; self.constructed[i] = a.get("source_class") == "constructed"
        self.n_desc = n_hit; print(f"data52: descriptors for {n_hit} / {self.n_ep} episodes; routes {dict(zip(*np.unique(self.route.astype(str), return_counts=True)))}; constructed {int(self.constructed.sum())}", flush=True)

    def build52(self, spec, dev, with_future=True):
        out = self.build5(spec, dev, with_future=with_future); out["desc"] = torch.as_tensor(self.desc[np.asarray(spec["ep"])], device=dev); out["meta"]["route"] = self.route[np.asarray(spec["ep"])]; out["meta"]["constructed"] = self.constructed[np.asarray(spec["ep"])]; return out
