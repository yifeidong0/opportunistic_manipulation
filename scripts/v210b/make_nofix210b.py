"""Fixture-removed twin of a 2.10b manifest: every trial with a fixture, same start, goal, object and tool, box removed (ids suffixed _nf).
Paired with the original trials it measures fixture utility (helped: success only with the box; hindered: only without).
  python scripts/v210b/make_nofix210b.py dev -> docs/cross_effector_wm_2_11/MANIFEST_210B_devnofix.json"""
import hashlib, json, sys
from pathlib import Path
D = Path("docs/cross_effector_wm_2_11"); src = sys.argv[1]; M = json.loads((D / f"MANIFEST_210B_{src}.json").read_text()); cells = {}
for k, c in M["cells"].items():
    tr = [dict(t, id=t["id"] + "_nf", boxes=None, n_fix=0, recipe=None, nofix_of=t["id"]) for t in c["trials"] if t.get("boxes")]
    if tr:
        cells[k + "_nf"] = dict(c, fixtures_removed=True, trials=tr)
body = dict(M, kind=src + "nofix", cells=cells, n=sum(len(c["trials"]) for c in cells.values()), source_sha=M["sha256"]); body.pop("sha256", None)
body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = D / f"MANIFEST_210B_{src}nofix.json"; out.write_text(json.dumps(body, default=float)); print(out, body["n"])
