"""Phase 3.9 benchmark FULL39 (PLAN_39.md §2): the Phase 3.6 core generator (36 cells = 3 task families x object split x tool split x fixture
none / in-domain / held-out pool, fixtures lowered to 2, 5, 8, 10 mm, thin-upright rule) with salt ':39' and 15 draws per cell, plus per trial
(i) randomized physics from dr39.draw_phys(id) — object density, friction, isotropic scale, table / tool / fixture friction — with starts,
goals and fixture clearances sampled on the scaled hull, and (ii) one grasp drawn uniformly from the tool's G39 bank (CATALOG_39.json,
stream sha256(id + ':grasp')). DEV39 = within every cell the 5 trials ranked first by sha256(id + ':39dev'); LOCKED39 = the rest, untouched
until the final comparison. Nothing here looks at an outcome.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v39/manifest39.py"""
import hashlib, json, sys, time
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v210b")
import manifest36 as M
from make_manifest210b import FAM, SHORT
from opportunistic_play.bench210b.goals210b import sample_trial, stable_table
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec
from opportunistic_play.phase39.dr39 import draw_phys, attach_mass, obj_name, rng_of as hrng, RANGES, DR39_VERSION

D = Path("docs/cross_effector_wm_3_9"); M.SALT = ":39"; CAT39 = json.load(open(D / "CATALOG_39.json")); N_PER_CELL = 15; N_DEV = 5; _cache = {}


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def obj_scaled(asset, s):
    key = (asset, float(s))
    if key not in _cache:
        o = ObjectModel.from_spec(dict(object_spec(M.TB, asset), scale=float(s), name=obj_name(asset, s)))
        _cache[key] = ((np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float), float(o.size), stable_table(M.TB["objects"][asset])), float(o.hull.volume))
    return _cache[key]


def draw39(name, assets, tools, family, pool, n):
    rng = M.rng_of(name); A = list(assets); T = list(tools); rng.shuffle(A); rng.shuffle(T); out = []; k = 0
    for i in range(n):
        a = A[i % len(A)]; tool = T[(i * 7 + i // len(A)) % len(T)]; tid = f"{name}_{i:02d}"; ph = draw_phys(tid); (V, com_b, size, table), vol = obj_scaled(a, ph["obj"]["scale"])
        t = sample_trial(tid, i, a, tool, family, V, com_b, size, table, pool, rng)
        if M.thin_upright(t):
            t["excluded"] = "thin_upright"
        if pool is not None:
            t = M.lower(t, M.HEIGHTS[k % len(M.HEIGHTS)]); k += 1
        else:
            t["height_m"] = 0.0
        ph = attach_mass(ph, a, vol)
        if t.get("boxes"):
            t["boxes"] = [dict(b, mu=ph["fixture_mu"], mu_pool=b.get("mu")) for b in t["boxes"]]
        gl = CAT39["tools"][tool]["grasp_ids_39"]; g = gl[int(hrng(tid + ":grasp").integers(len(gl)))]
        t.update(tool_hist=tool, grasp_id=g, grasp_split=("reference" if g == M.REF[tool] else ("catalog35" if ":g" in g else "g39")), pair_id=tid, constraint=M.fixture_kind(t), phys=ph); out.append(t)
    return out


def main():
    SP = M.SP; F = SP["fixtures"]; tr = SP["targets"]; tl = SP["tools"]; cells = {}; allt = []
    for ts, ls, fs, fam in product(("train", "test"), ("train", "test"), ("none", "id", "ood"), FAM):
        name = f"c39_{ts[:2]}{ls[:2]}_{fs}_{SHORT[fam]}"; pool = None if fs == "none" else F[fs]
        T = draw39(name, tr[ts], tl[ls], fam, pool, N_PER_CELL)
        for t in T:
            t["cell"] = dict(family=fam, fixtures=fs, target=ts, tool=ls, name=name); t["source"] = "39_fresh_dr"
        cells[name] = dict(family=fam, fixtures=fs, target=ts, tool=ls, n=len(T)); allt += T; print(name, len(T), flush=True)
    keep, drop = M.finish(allt); dev = set()
    for name in cells:
        dev.update(sorted([t["id"] for t in keep if t["cell"]["name"] == name], key=lambda i: h(i + ":39dev"))[:N_DEV])
    for t in keep:
        t["split39"] = "dev" if t["id"] in dev else "locked"
    def by_of(T):
        P = [t["phys"] for t in T]; q = lambda v: [round(float(x), 3) for x in np.percentile(v, [0, 50, 100])]
        by = dict(n=len(T), objects=len({t["asset"] for t in T}), tools=len({t["tool"] for t in T}), grasps=len({t["grasp_id"] for t in T}), grasp_split={}, fixtures={}, heights_mm={}, family_stratum={},
                  phys=dict(mass_kg=q([p["obj"]["mass"] for p in P]), density=q([p["obj"]["density"] for p in P]), obj_mu=q([p["obj"]["mu"] for p in P]), scale=q([p["obj"]["scale"] for p in P]), table_mu=q([p["table_mu"] for p in P]), tool_mu=q([p["tool_mu"] for p in P]), fixture_mu=q([p["fixture_mu"] for p in P])))
        for t in T:
            for k, key in (("fixtures", t["constraint"]), ("heights_mm", int(round(1000 * t["height_m"]))), ("family_stratum", f"{t['family']}/{t['stratum']}"), ("grasp_split", t["grasp_split"])):
                by[k][key] = by[k].get(key, 0) + 1
        return by
    full = dict(kind="manifest", version="3.9", set="full", salt=":39", created=time.strftime("%Y-%m-%d %H:%M"), dr=dict(version=DR39_VERSION, ranges=RANGES), catalog39_sha=CAT39["sha256"],
                rules=dict(min_rot_deg=60, min_disp_m=0.06, episode_cap_ticks=600, control_dt_s=0.1, heights_m=M.HEIGHTS, thin_upright="scripts/v35/manifest35.thin_upright"),
                cells=cells, trials=keep, dropped=drop, by=by_of(keep), by_dev=by_of([t for t in keep if t["split39"] == "dev"]), by_locked=by_of([t for t in keep if t["split39"] == "locked"]))
    full["sha256"] = h(json.dumps(dict(full, sha256=None), sort_keys=True, default=str))
    out = D / "MANIFEST_39_full.json"; tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(full, default=lambda x: x.item() if hasattr(x, "item") else x.tolist())); tmp.replace(out)
    dev_ids = sorted(dev); (D / "DEV39_ids.txt").write_text("\n".join(dev_ids) + "\n"); (D / "LOCKED39_ids.txt").write_text("\n".join(sorted(t["id"] for t in keep if t["split39"] == "locked")) + "\n")
    print("full", len(keep), "dropped", drop, "dev", len(dev_ids), "locked", len(keep) - len(dev_ids)); print(json.dumps(full["by_dev"], indent=0)[:1800])


def main_train(n_per_cell=40):
    """TRAIN39 (tuning / ranker labels, never an evaluation claim): training-split objects and tools only, fixtures none / in-domain pool,
    3 task families, salt ':39' with names t39_*, same randomization and grasp draw as FULL39."""
    SP = M.SP; allt = []
    for fs, fam in product(("none", "id"), FAM):
        name = f"t39_{fs}_{SHORT[fam]}"; T = draw39(name, SP["targets"]["train"], SP["tools"]["train"], fam, None if fs == "none" else SP["fixtures"]["id"], n_per_cell)
        for t in T:
            t["cell"] = dict(family=fam, fixtures=fs, target="train", tool="train", name=name); t["source"] = "39_train_dr"; t["split39"] = "train39"
        allt += T; print(name, len(T), flush=True)
    keep, drop = M.finish(allt); body = dict(kind="manifest", version="3.9", set="train39", salt=":39", created=time.strftime("%Y-%m-%d %H:%M"), dr=dict(version=DR39_VERSION, ranges=RANGES), catalog39_sha=CAT39["sha256"], trials=keep, dropped=drop)
    body["sha256"] = h(json.dumps(dict(body, sha256=None), sort_keys=True, default=str)); out = D / "MANIFEST_39_train.json"; tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=lambda x: x.item() if hasattr(x, "item") else x.tolist())); tmp.replace(out)
    (D / "TRAIN39_ids.txt").write_text("\n".join(sorted(t["id"] for t in keep)) + "\n"); print("train39", len(keep), "dropped", drop)


if __name__ == "__main__":
    main_train() if len(sys.argv) > 1 and sys.argv[1] == "train" else main()
