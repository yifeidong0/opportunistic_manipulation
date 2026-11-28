"""Collection v2 checks (DECISIONS_61 D25): fixture heights, size classes, small objects off the edge, determinism, version recorded.
  P39_CTX=p55 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v61/test_v2_61.py"""
import glob, json, sys
from pathlib import Path
sys.argv = [sys.argv[0]]; sys.path.insert(0, "scripts/v61")
import mpc61 as X
from opportunistic_play.objects import ObjectModel

for k, h in X.FIXTURES61.items():
    assert 2 * h[2] <= 0.015 + 1e-9, k
assert X.size_class(0.08) == "large" and X.size_class(0.06) == "medium" and X.size_class(0.04) == "small"
split = json.loads(Path("docs/cross_object_2_8b/SPLIT_V3.json").read_text())
specs = {}
for ix in glob.glob("results/phase_6_1/data/br/*/*/j*/index.json") + glob.glob("../opportunistic_manipulation/results/phase_6_1/data/br/*/*/j*/index.json"):
    s = json.loads(Path(ix).read_text())["manifest"]["object_spec"]; specs.setdefault(s.get("asset") or s["name"], s)
    if len(specs) >= 10: break
seen = {"small": 0, "large": 0, "medium": 0}
for name, spec in specs.items():
    obj = ObjectModel.from_spec(spec); poses = spec["stable"]
    for r in range(60):
        for src in ("edge", "teacher", "fixture", "coverage"):
            v = X.draw_variant("c", "repose", r, src, poses, obj)
            assert v == X.draw_variant("c", "repose", r, src, poses, obj)
            st = v["start"]; seen[st["size_class"]] += 1; assert v["collection_version"] == "v2"
            assert v["fixture"]["kind"] in list(X.FIXTURES61) + ["none"] and 2 * v["fixture"]["half"][2] <= 0.015 + 1e-9
            clear = st["xy"][1] - (X.EDGE_Y + st["footprint_radius_m"])
            if st["size_class"] == "small":
                assert v["source_eff"] != "edge" and clear >= X.V2["small_edge_clear_m"] - 1e-4, (name, v)
            if v["source_eff"] == "edge" and st["size_class"] == "large":
                assert st["edge_mode"] in ("prep", "at_edge")
                lo, hi = X.V2["large_prep"] if st["edge_mode"] == "prep" else X.V2["large_edge"]; assert lo - 1e-4 <= clear <= hi + 1e-4, (name, st)
            if v["source_eff"] == "edge" and st["size_class"] == "medium":
                assert X.V2["medium_edge"][0] - 1e-4 <= clear <= X.V2["medium_edge"][1] + 1e-4
print("objects", len(specs), "size classes", seen); print("TEST_V2_OK")
