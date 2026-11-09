"""Phase 3.3 video QA gate: every rendered video plays at 1.0x (duration = simulated time of its slots + 0.4 s white per slot, within 0.5 s, from the
spec's slot ticks and the records), native resolution (panel 870x480; 3x3 mosaic 2610x1440; two-column 1740x480), mosaic panels ordered successes
first (first 2/3 of the slots successes when available, then failures), every shown episode a valid counted trial whose status matches its record.
Fails loudly (exit 1) on any violation.  python scripts/v33/qa33.py"""
import json, subprocess, sys
from pathlib import Path

import os
VD = Path(os.environ.get("VD", "results/phase_3_3/videos")); bad = []; n = 0


def probe(f):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "json", str(f)], capture_output=True, text=True).stdout; j = json.loads(o)
    return float(j["format"]["duration"]), int(j["streams"][0]["width"]), int(j["streams"][0]["height"])


def check(ok, msg):
    global n
    n += 1
    if not ok:
        bad.append(msg)


def slot_seconds(spec):
    ticks = spec.get("slot_ticks")
    if not ticks:
        ticks = []
        for sl in spec["slots"]:
            ticks.append(max(min(len(json.load(open(p["rec"]))["log"]["q"]), int(p.get("cap", 600)) + 1) for p in sl if p))
    return sum(ticks) / 10.0, len(ticks)


for name, w, h in (("arcfix_dev", 1740, 480), ("fixture_attempts_dev", 1740, 480), ("compare/left", 870, 480), ("compare/right", 870, 480), ("compare", 1740, 480)):
    vf = VD / f"{name}.mp4"; sf = VD / f"{name}.json" if name != "compare" else VD / "compare/left.json"
    if not sf.exists():
        continue
    if not vf.exists():
        continue
    spec = json.load(open(sf)); t, k = slot_seconds(spec); d, W, H = probe(vf)
    check(abs(d - t - 0.4 * k) < 0.5, f"{name}: duration {d:.1f} s vs simulated {t:.1f} + {0.4 * k:.1f} s separators")
    check((W, H) == (w, h), f"{name}: resolution {W}x{H} != {w}x{h}")
man = VD / "mosaic_manifest.json"
if man.exists():
    M = json.load(open(man)); spec = json.load(open(VD / "mosaic.json")); t, k = slot_seconds(spec)
    for f, (w, h) in ((VD / "mosaic.mp4", (2610, 1440)), (VD / "mosaic_crf20.mp4", (2610, 1440))):
        if f.exists():
            d, W, H = probe(f); check(abs(d - t - 0.4 * k) < 0.5, f"{f.name}: duration {d:.1f} vs {t + 0.4 * k:.1f}"); check((W, H) == (w, h), f"{f.name}: {W}x{H}")
    for pf in sorted((VD / "panels").glob("panel_*.mp4")):
        d, W, H = probe(pf); check(abs(d - t - 0.4 * k) < 0.5, f"{pf.name}: duration {d:.1f} vs {t + 0.4 * k:.1f}"); check((W, H) == (870, 480), f"{pf.name}: {W}x{H}")
    n_ok = M["n_success_slots"]
    for key, eps in M["panels"].items():
        kinds = [None if e is None else e["ok"] for e in eps]
        check(all(x in (True, None) for x in kinds[:n_ok]) and all(x in (False, None) for x in kinds[n_ok:]), f"{key}: success/failure order {kinds}")
        for e in eps:
            if e:
                r = json.load(open(f"results/phase_3_3/eval/{M['set']}/{M['ctrl']}/physical/{e['trial']}.json")); check(not r.get("invalid_start") and not r.get("acquisition_failed") and bool(r["success"]) == e["ok"], f"{key}: {e['trial']} record mismatch")
print(f"QA {n - len(bad)}/{n} checks passed")
for b in bad:
    print("FAIL", b)
sys.exit(1 if bad else 0)
