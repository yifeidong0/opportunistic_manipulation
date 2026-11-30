"""Phase 6.2: outcome-model shards for the data-curation comparison (docs/cross_effector_wm_6_2/EXECUTION_62.md §2.5; paper Table III).
Same code as scripts/v61/shard61.py (pc55b.build: identical planning features X and labels Y) with two changes for a fair comparison:
  * any data root (--root <dir> with <dir>/data/rec) and any output directory (--out, default <root>/shards; never results/phase_6_1/shards);
  * --min-ok (default 1): rank55.Groups drops decisions with fewer than 3 successfully simulated candidates (a ranking-era filter). Coverage-
    driven play records ONE candidate per decision, so both data sets of the comparison are built with the same --min-ok 1, i.e. every
    recorded transition is used. Applied by replacing that one comparison in rank55.Groups at run time (the file is not edited).
  PYTHONPATH=src ... python scripts/v62/shard62.py --root results/phase_6_2/cov [--out results/phase_6_2/cov/shards] [--cells a,b] [--min-ok 1]"""
import inspect, sys
from pathlib import Path

sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")


def pop(flag, default=None):
    if flag in sys.argv:
        i = sys.argv.index(flag); v = sys.argv[i + 1]; del sys.argv[i:i + 2]; return v
    return default


if __name__ == "__main__":
    root = Path(pop("--root")); out = Path(pop("--out", str(root / "shards"))); min_ok = int(pop("--min-ok", "1"))
    assert out.resolve() != Path("results/phase_6_1/shards").resolve(), "never overwrite the Phase 6.1 shards"
    import rank55 as RK
    src = inspect.getsource(RK.Groups); old = "if ok.sum() < 3:"
    assert src.count(old) == 1, "rank55.Groups changed; update shard62"
    ns = dict(vars(RK)); ns["MIN_OK_62"] = min_ok; exec(src.replace(old, "if ok.sum() < MIN_OK_62:"), ns); RK.Groups = ns["Groups"]
    import shard61 as S
    S.REC = root / "data" / "rec"; S.SH = out; print(f"[shard62] root {root} -> {out}, min_ok {min_ok}", flush=True); S.main()
