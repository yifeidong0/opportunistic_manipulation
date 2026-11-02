"""What is left of Phase 2.9, read from outputs on disk, never from queue files (those list killed jobs as done). A job's output is its --out path: play is done when index.json holds its --seconds, evaluation when eval.json exists, training when its finish marker exists.
  python scripts/v2/pending29.py [--write jobs/p29_pending.txt] file1 file2 ..."""
import json, re, sys
from pathlib import Path
def done(l):
    o = re.search(r"--out (\S+)", l)
    if o is None:
        return False
    o = Path(o.group(1)); s = re.search(r"--seconds (\S+)", l)
    if s and "play29" in l:
        f = o / "index.json"
        if not f.exists():
            return False
        try:
            return json.loads(f.read_text())["seconds"] >= float(s.group(1))
        except Exception:
            return False
    if "train28" in l:
        f = o / "train_state.json"; return f.exists() and '"finished": true' in f.read_text()
    if "om29" in l:
        f = o / "metrics.json"; return f.exists() and '"finished": true' in f.read_text()
    return (o / "eval.json").exists()
A = sys.argv[1:]; w = None
if A and A[0] == "--write":
    w = A[1]; A = A[2:]
L = []; tot = 0
for f in A:
    J = [l for l in open(f) if l.strip() and not l.startswith("#")]; P = [l for l in J if not done(l)]; tot += len(P); L += P; print(f, len(J) - len(P), "/", len(J))
print("pending", tot)
if w:
    t = Path(w + ".tmp"); t.write_text("".join(L)); t.replace(w)
