"""Audit of benchmark v2; exits non-zero on any violation. Exact counts, uniqueness, excluded types, no overlap, no earlier target in the test set, checksums.  python scripts/v2/check_split.py"""
import hashlib, json, re, sys
from pathlib import Path
sys.path.insert(0, "src")
from opportunistic_play.objects import GSO_MODELS, YCB_MODELS
p = Path("docs/cross_object_2_8b/SPLIT_V2.json"); S = json.loads(p.read_text()); Mf = json.load(open("docs/cross_object_2_8b/SPLIT_V2_MANIFEST.json")); Old = json.load(open("docs/cross_object_2_8/SPLIT.json")); tr, te, ex = S["train"], S["test"], S["dev_exposed"]
assert len(tr) == 25 and len(te) == 10, (len(tr), len(te)); assert len(set(tr + te + ex)) == len(tr) + len(te) + len(ex), "overlap"
assert hashlib.sha256(p.read_bytes()).hexdigest() == Mf["split_sha256"], "split changed after freezing"
BAD = re.compile(r"(^|[ _-])(can|cans|cup|cups|mug|mugs|bottle|bottles|jar|jars|ball|balls|bowl|marker|pen)($|[ _-])", re.I)
TOOLS = {t.split(":")[1] for t in S["tools"]}
for n in tr + te + ex:
    assert not BAD.search(n.replace("_", " ")), n; assert n not in TOOLS, n; o = S["objects"][n]; assert o["axis_index"] >= 0.10 and o["roll_share"] <= 0.25, n; assert len(o["trials"]) == 78, n
    d = (YCB_MODELS if (YCB_MODELS / n).exists() else GSO_MODELS) / n; assert hashlib.sha256((d / "collision.ply").read_bytes()).hexdigest() == Mf["collision_sha256"][n], n
assert not set(te) & (set(Old["train"]) | set(Old["test"])), "test object already used"; assert len(S["tools"]) == 8
print("split v2 ok:", len(tr), "train,", len(te), "test,", len(ex), "exposed")
