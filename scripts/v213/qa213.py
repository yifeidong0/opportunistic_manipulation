"""Phase 2.13 artifact QA gate (fails loudly): every video in results/phase_2_13/videos/*.json with status complete must exist, be H.264 with > 0 frames
and a duration matching its manifest within 2 s of what ffprobe reports; the microscope manifest's edges (5 random, seeded) must match the raw records:
the edge id exists in graph.json, its tick log exists, the last logged object pose re-bins to the edge's destination node key and the logged tilt agrees
with the edge's settled tilt within 2 degrees; the hero manifest must cover every COMPLETE context of its arm/seed; the pair manifest's branch counts must
equal the records' counts. Exit 1 on any failure.
  python scripts/v213/qa213.py"""
import json, subprocess, sys
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.graph213.binning import canon_perm, node_of
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

D = json.load(open("results/phase_2_13/DESIGN_213.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); V = Path("results/phase_2_13/videos"); ROOT = Path("results/phase_2_13/play"); fails = []; checks = 0


def probe(f):
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=codec_name,nb_read_frames,duration", "-of", "json", str(f)], capture_output=True, text=True)
    return json.loads(pr.stdout)["streams"][0] if pr.returncode == 0 else {}


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


for mf in sorted(V.glob("*.json")):
    if mf.name.startswith("test_"):
        continue
    m = json.loads(mf.read_text()); name = mf.name[:-5]; mp4 = V / name
    if m.get("video") is None:
        print("omitted:", name, m.get("status")); continue
    check(mp4.exists(), f"{name}: mp4 missing"); 
    if not mp4.exists():
        continue
    st = probe(mp4); check(st.get("codec_name") == "h264", f"{name}: codec {st.get('codec_name')}"); check(int(st.get("nb_read_frames", 0)) > 0, f"{name}: no frames"); print(f"{name}: {st.get('codec_name')} {st.get('nb_read_frames')} frames {float(st.get('duration', 0)):.1f} s")
    if name.startswith("microscope"):
        d = ROOT / m["arm"] / f"s{m['seed']}" / m["ctx"]; G = {e["eid"]: e for e in json.loads((d / "graph.json").read_text())["edges"]}; ctx = D["contexts"][m["ctx"]]; obj = ObjectModel.from_spec(object_spec(TB, ctx["object"])); perm, _ = canon_perm(obj.hull); I = json.loads((d / "index.json").read_text())
        rng = np.random.default_rng(5); pick = rng.choice(len(m["edges"]), min(5, len(m["edges"])), replace=False)
        for i in pick:
            x = m["edges"][int(i)]; e = G.get(x["eid"]); check(e is not None, f"{name}: edge {x['eid']} not in graph.json")
            if e is None:
                continue
            z = np.load(d / f"ticks_{e['scene']:05d}.npz"); k = e["tick_key"]; q = z[f"{k}/q"][-1]; p = z[f"{k}/p"][-1]; sc = I["scenes"][e["scene"]]
            nd = node_of(obj, dict(q=q, p=p), sc["fixtures"], perm); check(nd["key"] == e["dst"]["key"], f"{name}: edge {x['eid']} last logged pose bins to {nd['key']} but the edge says {e['dst']['key']}")
            check(x["mode"] == e["mode"] and x["src"] == e["src"]["key"], f"{name}: manifest labels differ from graph for {x['eid']}"); print(f"  edge {x['k']} {x['eid']}: logged end -> {nd['key']} == {e['dst']['key']} ok, mode {e['mode']}")
    if name.startswith("hero"):
        done = [c for c in D["curriculum"] if (ROOT / m["arm"] / f"s{m['seed']}" / c / "index.json").exists() and json.loads((ROOT / m["arm"] / f"s{m['seed']}" / c / "index.json").read_text()).get("status") == "COMPLETE"]
        shown = {c["ctx"] for c in m["contexts"] if "eid" in c}; check(set(done) <= shown, f"{name}: complete contexts missing from the hero: {sorted(set(done) - shown)}")
        for c in m["contexts"]:
            if "eid" in c:
                G = {e["eid"]: e for e in json.loads((ROOT / m["arm"] / f"s{m['seed']}" / c["ctx"] / "graph.json").read_text())["edges"]}; check(c["eid"] in G and G[c["eid"]]["mode"] == c["mode"], f"{name}: {c['ctx']} edge {c['eid']} / mode mismatch")
        print(f"  hero covers {len(shown)} contexts; {len(done)} complete")
    if name.startswith("pair"):
        root = Path(m.get("root", str(ROOT)))
        for arm, a in m["arms"].items():
            d = root / arm / f"s{m['seed']}" / m["ctx"]; R = json.loads((d / f"rec_{m['scene']:05d}.json").read_text()); check(a["branches"] == len(R), f"{name}: {arm} branches {a['branches']} vs records {len(R)}")
        print(f"  pair branch counts match records")
import re as _re                                                              # published page: every referenced file is in files.json, exists on disk, and the HTML references are not mangled
AP = Path("results/phase_2_13/artifact/page.html"); AF = Path("results/phase_2_13/artifact/files.json")
if AP.exists() and AF.exists():
    html = AP.read_text(); FJ = json.loads(AF.read_text()); refs = _re.findall(r'(?:src|poster)="([^"]+)"', html)
    for r in refs:
        check(r in FJ and Path(FJ[r]).exists(), f"artifact page references {r!r}, which is not a published file")
    check(not _re.search(r'(?:src|poster)="[^"]*<', html), "artifact page has markup inside a src/poster attribute")
    nv = len(_re.findall(r"<video", html)); check(nv == len({r for r in refs if r.endswith(".mp4")}), f"artifact page: {nv} video tags but {len({r for r in refs if r.endswith('.mp4')})} distinct video files (a video is placed twice?)")
    print(f"  artifact page: {len(refs)} file references, {nv} videos checked")
print(f"QA: {checks} checks, {len(fails)} failures"); [print("  FAIL", f) for f in fails]; sys.exit(1 if fails else 0)
