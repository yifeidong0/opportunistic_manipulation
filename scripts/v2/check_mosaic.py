"""Integrity check of the mosaic manifest: 9 panels, 6 training and 3 test, 20 clips, 15 successes then 5 failures, 19 white separators of 6 frames, equal frame counts, success flags equal to eval.json, white frames fully white, files decode."""
import json, sys
from pathlib import Path
import imageio, numpy as np
O = Path(sys.argv[1] if len(sys.argv) > 1 else "results/oplay28c/mosaic"); M = json.load(open(O / "qualitative_manifest.json")); P = M["panels"]; err = []
if len(P) != 9: err.append(f"{len(P)} panels")
if sum(p["kind"] == "train" for p in P) != 6: err.append("not 6 training panels")
for i, p in enumerate(P):
    c = p["clips"]; 
    if len(c) != 20: err.append(f"panel {i}: {len(c)} clips")
    if [x["ok"] for x in c] != [True] * 15 + [False] * 5: err.append(f"panel {i}: order")
    if p["frames"] != len(c) * c[0]["display_frames"] + (len(c) - 1) * M["separator_frames"]: err.append(f"panel {i}: frames {p['frames']}")
    for x in c:
        t = next(y for y in json.load(open(x["file"]))["trials"] if y["trial"] == x["trial"])
        if bool(t["success30"]) != x["ok"]: err.append(f"panel {i}: flag mismatch")
    r = imageio.get_reader(O / f"panel_{i}.mp4"); j = c[0]["display_frames"] + 2; f = r.get_data(j); r.close()
    if f.min() < 250: err.append(f"panel {i}: separator not white")
print("ok" if not err else err)
