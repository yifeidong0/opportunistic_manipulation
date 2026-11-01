"""Files of the page for one publish call: data files, figures and every clip listed in media.json. Prints a JSON map for the Artifact files argument."""
import json, os
s = "artifacts/cross-object-2-8"; F = {"data/metrics.json": f"{s}/data/metrics.json", "data/media.json": f"{s}/data/media.json"}
for n in ("objects_20", "tools_8", "reorient_pairs", "rising_sheet"):
    F[f"assets/figures/{n}.jpg"] = f"{s}/assets/figures/{n}.jpg"
M = json.load(open(f"{s}/data/media.json"))
for L in M.values():
    for c in L:
        for k in ("src", "poster"):
            if c.get(k) and os.path.exists(f"{s}/{c[k]}"):
                F[c[k]] = f"{s}/{c[k]}"
print(json.dumps(F))
