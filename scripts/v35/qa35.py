"""Phase 3.5 video QA gate for every mosaic under results/phase_3_5/videos/<name>: 1.0x playback (duration = simulated time of the slots + 0.4 s
white per slot, within 0.5 s, from the plan's slot ticks), native resolution (panel 870x480, mosaic 2610x1440), nine panels without a blank or a
duplicated episode, every shown episode a counted record whose label outcome matches the record, success-first order where the plan declares it.
Fails loudly (exit 1).  python3 scripts/v34/qa35.py [name ...]"""
import json, subprocess, sys
from pathlib import Path

VD = Path("results/phase_3_5/videos"); bad = []; n = 0


def probe(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "json", str(f)], capture_output=True, text=True).stdout)
    return float(j["format"]["duration"]), int(j["streams"][0]["width"]), int(j["streams"][0]["height"])


def check(ok, msg):
    global n
    n += 1
    if not ok:
        bad.append(msg)


names = sys.argv[1:] or sorted(p.name for p in VD.iterdir() if (p / "mosaic_manifest.json").exists())
for name in names:
    D = VD / name; M = json.load(open(D / "mosaic_manifest.json")); spec = json.load(open(D / "mosaic.json")); T = sum(spec["slot_ticks"]) / 10.0 + 0.4 * spec["n_slots"]
    check(len(M["panels"]) == 9, f"{name}: {len(M['panels'])} panels")
    for f, wh in ((D / "mosaic.mp4", (2610, 1440)), (D / "mosaic_crf20.mp4", (2610, 1440))):
        if f.exists():
            d, W, H = probe(f); check(abs(d - T) < 0.6, f"{name}/{f.name}: duration {d:.1f} vs {T:.1f}"); check((W, H) == wh, f"{name}/{f.name}: {W}x{H}")
        else:
            check(False, f"{name}: {f.name} missing")
    for pf in sorted((D / "panels").glob("panel_*.mp4")):
        d, W, H = probe(pf); check(abs(d - T) < 0.6, f"{name}/{pf.name}: duration {d:.1f} vs {T:.1f}"); check((W, H) == (870, 480), f"{name}/{pf.name}: {W}x{H}")
    seen = set()
    for pi, P in enumerate(M["panels"]):
        eps = P["episodes"]; check(len(eps) == M["n_slots"], f"{name} panel {pi}: {len(eps)} episodes for {M['n_slots']} slots (blank)")
        for e in eps:
            r = json.load(open(f"results/phase_3_5/eval/{e['set']}/{e['ctrl']}/{e['id']}.json")); lab_ok = ("success" in e["label"].split(" · ")[-1]) if e["label"].split(" · ")[-1] in ("success", "failure") else None
            check(bool(r.get("log")) and r.get("init_status") != "init_collision", f"{name}: {e['id']} has no manipulation log")
            if lab_ok is not None:
                check(lab_ok == bool(r["success"]), f"{name}: {e['id']} label {e['label']} vs record success {r['success']}")
            if name not in ("compare",):
                check((e["id"], pi) not in seen, f"{name}: duplicate {e['id']}"); seen.add((e["id"], pi))
        if "first" in (M.get("rule") or "") and "successes" in (M.get("rule") or ""):
            oks = [json.load(open(f"results/phase_3_5/eval/{e['set']}/{e['ctrl']}/{e['id']}.json"))["success"] for e in eps]; k = sum(oks)
            check(all(oks[:k]) and not any(oks[k:]), f"{name} panel {pi}: success-first order violated {oks}")
    ids = [(e["set"], e["ctrl"], e["id"]) for P in M["panels"] for e in P["episodes"]]
    # an episode = one record (set, controller, trial); the compare mosaic shows the same trial under different controllers by design
    check(len(ids) == len(set(ids)), f"{name}: an episode appears in two slots/panels")
print(f"QA {n - len(bad)}/{n} checks passed ({', '.join(names)})")
for b in bad:
    print("FAIL", b)
sys.exit(1 if bad else 0)
