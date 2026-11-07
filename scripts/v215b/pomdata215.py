"""Phase 2.15b: view of the 2.15 play records in the layout the Phase 2.8 outcome-model trainer reads (<root>/<object>/<tool>/ds/effect_library.json
+ index.json with manifest.object_spec). Every labelled branch record (rec_*.json) of every COMPLETE session is kept; records of the same
(object, tool) from different contexts / fixture families are merged into one file; the scene's fixture box is attached to each record's graph as
fix_c / fix_h (the trainer's fixture features), absent in fixture-free scenes.  python scripts/v215b/pomdata215.py"""
import json
from pathlib import Path

D = json.load(open("results/phase_2_15/DESIGN_215.json")); OUT = Path("results/phase_2_15/pomdata"); n_rec = 0; files = {}
for arm, s in (("G0cw", 1), ("G0c", 1)):
    for c in D["primary"]:
        d = Path(f"results/phase_2_15/play/{arm}/s{s}/{c}"); f = d / "index.json"
        if not f.exists():
            continue
        I = json.loads(f.read_text())
        if I.get("status") != "COMPLETE":
            continue
        ctx = D["contexts"][c]; key = (ctx["object"], ctx["tool"].split(":")[1]); ent = files.setdefault(key, dict(spec=I["manifest"]["object_spec"], records=[]))
        for i, sc in enumerate(I["scenes"]):
            rf = d / f"rec_{i:05d}.json"
            if not rf.exists():
                continue
            fx = (sc.get("fixtures") or [None])[0]
            for r in json.loads(rf.read_text()):
                g = r.get("graph") or {}
                if "q0" not in g:
                    continue
                if fx is not None and "fix_c" not in g:
                    g = dict(g, fix_c=fx["center"], fix_h=fx["half"])
                ent["records"].append(dict(r, graph=g, session=f"{arm}/s{s}/{c}", scene=i)); n_rec += 1
for (obj, tool), ent in files.items():
    o = OUT / obj / tool / "ds"; o.mkdir(parents=True, exist_ok=True)
    (o / "effect_library.json").write_text(json.dumps(dict(size=len(ent["records"]), records=ent["records"]))); (o / "index.json").write_text(json.dumps(dict(manifest=dict(object_spec=ent["spec"], source="Phase 2.15 play view for pom28"))))
print(len(files), "(object, tool) files,", n_rec, "records")
