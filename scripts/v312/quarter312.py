"""Phase 3.12 Gate C panel: a hash-selected quarter of FINAL311 (480 scenes), stratified over stratum311 (ID / unseen instance / unseen
category) x task family (reorientation / reposition / repose) x fixture presence (0 / 1): per cell the first round(cell/4) scenes in
sha256('quarter312|<id>') order, largest remainders filling to 120. Fixed before any Phase 3.12 model exists; the anchor's FINAL311 records
of these scenes are the Anchor-MPC arm. Writes docs/cross_effector_wm_3_12/QUARTER312_ids.txt and QUARTER312.json.
  python3 scripts/v312/quarter312.py"""
import hashlib, json
from collections import defaultdict
from pathlib import Path

D = Path("docs/cross_effector_wm_3_12"); MAN = json.loads(Path("docs/cross_effector_wm_3_11/MANIFEST_311_final.json").read_text())
T = MAN["trials"]; h = lambda i: hashlib.sha256(f"quarter312|{i}".encode()).hexdigest()
cells = defaultdict(list)
for t in T:
    cells[(t["stratum311"], t["family"], int(t["n_fix"] > 0))].append(t["id"])
N = 120; quota = {k: len(v) * N / len(T) for k, v in cells.items()}; base = {k: int(q) for k, q in quota.items()}; rem = N - sum(base.values())
for k in sorted(quota, key=lambda k: -(quota[k] - base[k]))[:rem]:
    base[k] += 1
sel = []; detail = {}
for k, ids in sorted(cells.items()):
    pick = sorted(ids, key=h)[:base[k]]; sel += pick; detail["|".join(map(str, k))] = dict(cell=len(ids), picked=len(pick))
sel = sorted(sel, key=h); assert len(sel) == N and len(set(sel)) == N
(D / "QUARTER312_ids.txt").write_text("\n".join(sel) + "\n")
face = sum(1 for i in sel if "transition" in {t["id"]: t for t in T}[i]["task_class"])
(D / "QUARTER312.json").write_text(json.dumps(dict(n=N, rule="sha256('quarter312|id') order within stratum x family x fixture cells, proportional quota, largest remainder", manifest_sha=MAN.get("sha256"), cells=detail, support_change_tasks=face, ids=sel), indent=1))
print(N, "scenes;", {k: v["picked"] for k, v in detail.items()}, "support-change tasks", face)
