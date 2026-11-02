"""Rebuilds the queue of split v3 from what is really on disk: a job counts as done only if its output file exists and parses. Ignores queue .done files, which also list cells that were killed. Most important jobs first.  python scripts/v2/pending_v3.py [--write]  (run from the worktree om_locked_v2)"""
import glob, json, re, shlex, sys
from pathlib import Path
ORDER = ["ours_test", "ours_train", "b0_test", "sim_test", "w_test", "p_test", "rand_test", "dv_h", "dv_w", "dv_p", "st", "sh", "b0_train"]
def done(line):
    o = re.search(r"--out (\S+)", line).group(1); P = [o] if o.endswith(".json") else [o + "/eval.json"]
    if "stress.py" in line:
        s, b = re.search(r"--scene (\S+)", line).group(1), re.search(r"--object (\S+)", line).group(1); t = re.search(r"--tool ycb:(\S+)", line).group(1); P = glob.glob(f"{o}/{s}/{b}/*/eval.json") if s == "new_tool" else [f"{o}/{s}/{b}/{t}/eval.json"]
    for p in P:
        try:
            json.load(open(p)); return True
        except (OSError, ValueError):
            pass
    return False
def group(name):
    return next((g for g in ORDER if name.startswith("p3_fi_" + g)), "other")
J = {}
for f in ("jobs/p3_all.txt", "jobs/p3_sim.txt", "jobs/p3_final_b0_test.txt"):
    for l in Path(f).read_text().splitlines():
        if l.strip() and not l.startswith("#"):
            J[l.split()[0]] = l
T = {}; Pend = []
for n, l in J.items():
    g = group(n); d = done(l); e = T.setdefault(g, [0, 0]); e[0] += d; e[1] += 1
    if not d:
        Pend.append((ORDER.index(g) if g in ORDER else 99, n, l))
for g in ORDER + ["other"]:
    if g in T:
        print(f"{g:12s} {T[g][0]}/{T[g][1]}")
print("pending", len(Pend))
if "--write" in sys.argv:
    Path("jobs/p3_resume.txt").write_text("\n".join(l for _, _, l in sorted(Pend, key=lambda x: (x[0], x[1]))) + "\n"); Path("jobs/p3_resume.txt.done").unlink(missing_ok=True)
