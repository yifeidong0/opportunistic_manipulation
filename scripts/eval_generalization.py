"""Held-out geometry evaluation on procedural tool families (sprint item 3).

  python scripts/eval_generalization.py -> results/bench_proc_summary.json
Train the scorer on one shape region (thin/narrow = "low" or thick/wide = "high"), test on the other; one try per
(scene, stage); paired bootstrap CIs over test groups. Rule-based rankings (geometry, physics) need no training and are
scored on the same test groups. Requires rows_phys.jsonl (annotate_physics.py) in results/bench_proc_{low,high}.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eval_physics import boot_ci, fv, score_phys  # noqa: E402

from bdex.eval.policies import score_geometry, train_scorer  # noqa: E402


def load(region):
    out = defaultdict(list)
    for f in sorted(Path(f"results/bench_proc_{region}").glob("*/rows_phys.jsonl")):
        for l in f.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                r["_ok"] = bool(r["eval"].get(f"stage{r['stage']}"))
                r["_task"] = f.parent.name
                out[(f.parent.name, r["seed"], r["stage"])].append(r)
    return out


def main():
    G = {reg: load(reg) for reg in ("low", "high")}
    res = {}
    for tr, te in (("low", "high"), ("high", "low")):
        for task in sorted({k[0] for k in G[te]}):
            train = [r for k, rs in G[tr].items() if k[0] == task for r in rs]
            test = {k: rs for k, rs in G[te].items() if k[0] == task}
            if not train or not test:
                continue
            y = np.array([r["_ok"] for r in train], float)
            models = {}
            for wp in (False, True):
                models[wp] = (train_scorer(np.stack([fv(r, wp) for r in train]), y, seed=0)
                              if 0 < y.mean() < 1 else None)
            V = defaultdict(list)
            for k, opts in sorted(test.items()):
                V["oracle"].append(float(any(r["_ok"] for r in opts)))
                V["random"].append(float(np.mean([r["_ok"] for r in opts])))
                V["geometry"].append(float(max(opts, key=score_geometry)["_ok"]))
                V["physics"].append(float(max(opts, key=score_phys)["_ok"]))
                for wp, name in ((False, "learned"), (True, "learned+phys")):
                    m = models[wp]
                    V[name].append(float(opts[int(np.argmax(m(np.stack([fv(r, wp) for r in opts]))))]["_ok"]) if m else np.nan)
            res[f"{task}|train_{tr}->test_{te}"] = dict(
                n_groups=len(test), n_train=len(train), **{p: boot_ci(np.nan_to_num(v)) for p, v in V.items()},
                diff_physics_minus_learned=boot_ci(np.array(V["physics"]) - np.nan_to_num(V["learned"])),
                diff_learnedphys_minus_learned=boot_ci(np.nan_to_num(V["learned+phys"]) - np.nan_to_num(V["learned"])))
    Path("results/bench_proc_summary.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, v["n_groups"], {p: round(v[p][0], 2) for p in ("oracle", "random", "geometry", "physics", "learned", "learned+phys")})


if __name__ == "__main__":
    main()
