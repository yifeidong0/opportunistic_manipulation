"""Paired fixture-removal manifests (RQ5): every trial of a manifest that has fixtures, copied with the boxes removed and nothing else changed
(same object, tool, start, goal, seeds). Difference with/without = the fixtures' net effect for a controller on identical tasks.
  python scripts/v210/make_nofix.py dev -> MANIFEST_dev_nofix.json"""
import copy, hashlib, json, sys
from pathlib import Path
D = Path("docs/cross_effector_wm_2_10"); w = sys.argv[1]; M = json.loads((D / f"MANIFEST_{w}.json").read_text()); cells = {}
for cn, c in M["cells"].items():
    T = [t for t in c["trials"] if t["n_fix"] > 0]
    if T:
        cells[cn + "_nf"] = dict(c, fixtures="removed", trials=[dict(copy.deepcopy(t), id=t["id"] + "_nf", paired_with=t["id"], boxes=None, n_fix=0, recipe=None, n_fix_removed=t["n_fix"]) for t in T])
body = dict(kind=w + "_nofix", derived_from=M["sha256"], cells=cells, n=sum(len(c["trials"]) for c in cells.values())); body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest()
(D / f"MANIFEST_{w}_nofix.json").write_text(json.dumps(body, default=float)); print(body["n"], "trials")
