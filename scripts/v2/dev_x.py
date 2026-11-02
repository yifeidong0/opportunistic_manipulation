"""Second look at unseen shapes: the exposed objects with all 8 tools on one more reserve start, to pick between finalists on what the test set will ask for.  python scripts/v2/dev_x.py <name of a dev run>"""
import json, sys
n = sys.argv[1]; S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); L0 = next(l for l in open(f"jobs/p2b_dev_{n}.txt") if not l.startswith("#")); import re
tail = L0.split(" -- ", 1)[1]; L = []; c = 0
for o in S["dev_exposed"]:
    for t in S["tools"]:
        e = t.split(":")[1]; x = re.sub(r"--asset \S+", f"--asset {o}", tail); x = re.sub(r"--tool \S+", f"--tool {t}", x); x = re.sub(r"--starts \S+", "--starts 24", x); x = re.sub(r"--out \S+", f"--out results/oplay28b/dev/x_{n}/exposed/{o}/{e}", x); L.append(f"p2b_dv_x{n}_{c:03d} 3G -- {x}"); c += 1
open(f"jobs/p2b_devx_{n}.txt", "w").write("\n".join(L) + "\n"); print(c)
