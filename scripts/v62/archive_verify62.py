"""Phase 6.2 archive check: compare a copy of the workstation's results/ tree with the workstation manifest (size per file).
  python scripts/v62/archive_verify62.py <manifest_ws_files.tsv.gz> <root of the copy> [--skip prefix,prefix]
The manifest lines are "<size>\t<path relative to the repository root>" (results/...); <root> is the directory that contains "results/"
in the copy ("." on the workstation, e.g. "ws_mirror" on the laptop). Prints missing / size-mismatch counts per second-level directory and
exits 1 if any file is missing or differs. Symlinks (results/phase_6_2/tab3/src) are not in the manifest."""
import gzip, os, sys
from collections import defaultdict

man, root = sys.argv[1], sys.argv[2]; skip = tuple(sys.argv[sys.argv.index("--skip") + 1].split(",")) if "--skip" in sys.argv else ()
st = defaultdict(lambda: [0, 0, 0, 0]); bad = []                                                    # files, bytes, missing, mismatch
for line in gzip.open(man, "rt"):
    s, p = line.rstrip("\n").split("\t", 1)
    if p.startswith(skip) and skip:
        continue
    k = "/".join(p.split("/")[:3]); a = st[k]; a[0] += 1; a[1] += int(s); q = os.path.join(root, p)
    if not os.path.isfile(q):
        a[2] += 1; bad.append(p)
    elif os.path.getsize(q) != int(s):
        a[3] += 1; bad.append(p)
for k in sorted(st):
    f, b, m, x = st[k]; print(f"{'OK ' if m + x == 0 else 'BAD'} {k:45s} files {f:7d}  {b / 1e9:7.2f} GB  missing {m}  size-mismatch {x}")
print("TOTAL files", sum(a[0] for a in st.values()), "missing", sum(a[2] for a in st.values()), "mismatch", sum(a[3] for a in st.values()), "| first:", bad[:5])
sys.exit(1 if bad else 0)
