"""Phase 3.11b play-data scaling ablation: the Phase 3.8 tick-model trainer (scripts/v38/train38_l1.py, unchanged recipe: GeomWM31, 5 members x 512 x 3,
4,000 steps, batch 256, lr 1e-3 cosine, seed 0, kmax 16) on a NESTED uniform random subset of the Phase 3.8 play pool (the 10 roots A..Fd that
trained l1_38b_all, 7,179,787 ticks). Subset unit = recorded play episode: kept iff u(episode) < frac, u = sha256('scale311b|<dataset dir>|<file>|<key>')
/ 2^256, so every smaller subset is contained in every larger one and each subset is spread uniformly over all contexts, tools, objects, fixtures
and collectors. The shard-level validation split of the loader (20 % of shard files) is unchanged. frac = 1 reproduces l1_38b_all exactly (reused,
not retrained). Writes subset statistics to <out>/subset.json.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v311b/train311s.py --frac 0.01 --out results/phase_3_11b/models/l1_x1"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v38")
import opportunistic_play.models.train28 as T28
import train38_l1 as TR
from opportunistic_play.common import dump_json

ROOTS = [f"results/phase_3_8/play/{r}" for r in ("A", "B", "C", "D", "E", "E2", "Ep", "Ep2", "F", "Fd")]


def u_ep(d, e):
    return int(hashlib.sha256(f"scale311b|{d}|{e['file']}|{e.get('key', '')}".encode()).hexdigest(), 16) / 2.0 ** 256


def main():
    argv = sys.argv[1:]; frac = float(argv[argv.index("--frac") + 1]); out = argv[argv.index("--out") + 1]
    rest = [x for i, x in enumerate(argv) if x != "--frac" and (i == 0 or argv[i - 1] != "--frac")]
    _init = T28.Data.__init__

    def init(self, wm, dirs, device, *a, skip=None, **kw):
        keep = lambda d, e: u_ep(d, e) < frac
        _init(self, wm, dirs, device, *a, skip=(lambda d, e: (not keep(d, e)) or (skip is not None and skip(d, e))), **kw)
        val = np.asarray(self.val.cpu() if hasattr(self.val, "cpu") else self.val, bool) if hasattr(self, "val") else None
        st = dict(frac=frac, ticks_loaded=int(len(self.w)), episodes=int(self.n_ep), ticks_val=int(val.sum()) if val is not None else None,
                  ticks_train=int((~val).sum()) if val is not None else None, objects=len(wm.obj_ids), tools=len(wm.tool_ids), roots=ROOTS)
        dump_json(st, Path(out) / "subset.json"); print("subset", json.dumps(st), flush=True)

    T28.Data.__init__ = init
    sys.argv = [sys.argv[0], "--roots", *ROOTS, *rest]
    TR.main()


if __name__ == "__main__":
    main()
