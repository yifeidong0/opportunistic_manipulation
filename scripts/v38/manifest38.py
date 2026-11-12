"""Phase 3.8 manifests: FULL38 = the Phase 3.6 core generator (36 cells x 30 fresh draws, reference grasp, fixtures {2,5,8,10} mm or none,
thin-upright rule) with salt ':38' (fresh starts/goals); SMOKE38_DEV = within every cell the 10 trials ranked first by sha256(id + ':38dev')
(one third, stratified by cell); LOCKED38 = the rest, untouched until Gate D. Nothing here looks at any outcome.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v38/manifest38.py"""
import hashlib, json, sys, time
from itertools import product
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v210b")
import manifest36 as M

D = Path("docs/cross_effector_wm_3_8"); M.SALT = ":38"; M.D = D
from make_manifest210b import FAM, SHORT


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def main():
    SP = M.SP; F = SP["fixtures"]; tr = SP["targets"]; tl = SP["tools"]; cells = {}; allt = []
    for ts, ls, fs, fam in product(("train", "test"), ("train", "test"), ("none", "id", "ood"), FAM):
        name = f"c38_{ts[:2]}{ls[:2]}_{fs}_{SHORT[fam]}"; pool = None if fs == "none" else F[fs]
        T = M.draw(name, tr[ts], tl[ls], fam, pool, 30)
        for t in T:
            t["cell"] = dict(family=fam, fixtures=fs, target=ts, tool=ls, name=name); t["source"] = "38_fresh"
        cells[name] = dict(family=fam, fixtures=fs, target=ts, tool=ls, n=len(T)); allt += T
    keep, drop = M.finish(allt)
    dev = set()
    for name in cells:
        ids = sorted([t["id"] for t in keep if t["cell"]["name"] == name], key=lambda i: h(i + ":38dev"))[:10]; dev.update(ids)
    for t in keep:
        t["split38"] = "dev" if t["id"] in dev else "locked"
    def by_of(T):
        by = dict(n=len(T), objects=len({t["asset"] for t in T}), tools=len({t["tool"] for t in T}), grasps=len({t["grasp_id"] for t in T}), fixtures={}, heights_mm={}, family_stratum={}, object_counts={}, tool_counts={}, cell_counts={})
        for t in T:
            for k, key in (("fixtures", t["constraint"]), ("heights_mm", int(round(1000 * t["height_m"]))), ("family_stratum", f"{t['family']}/{t['stratum']}"), ("object_counts", t["asset"]), ("tool_counts", t["tool"]), ("cell_counts", t["cell"]["name"])):
                by[k][key] = by[k].get(key, 0) + 1
        return by
    full = dict(kind="manifest", version="3.8", set="full", salt=":38", created=time.strftime("%Y-%m-%d %H:%M"), rules=dict(min_rot_deg=60, min_disp_m=0.06, episode_cap_ticks=600, control_dt_s=0.1, heights_m=M.HEIGHTS, thin_upright="scripts/v35/manifest35.thin_upright"),
                cells=cells, trials=keep, dropped=drop, by=by_of(keep), by_dev=by_of([t for t in keep if t["split38"] == "dev"]), by_locked=by_of([t for t in keep if t["split38"] == "locked"]))
    full["sha256"] = h(json.dumps(dict(full, sha256=None), sort_keys=True, default=str))
    (D / "MANIFEST_38_full.json").write_text(json.dumps(full, default=lambda x: x.item() if hasattr(x, "item") else x.tolist()))
    dev_ids = sorted(dev); (D / "SMOKE38_DEV_ids.txt").write_text("\n".join(dev_ids) + "\n"); (D / "LOCKED38_ids.txt").write_text("\n".join(sorted(t["id"] for t in keep if t["split38"] == "locked")) + "\n")
    print("full", len(keep), "dropped", drop, "dev", len(dev_ids), "locked", len(keep) - len(dev_ids)); print(json.dumps(full["by_dev"], indent=0)[:1500])


if __name__ == "__main__":
    main()
