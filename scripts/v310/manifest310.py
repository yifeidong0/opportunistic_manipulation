"""Phase 3.10 benchmark FULL310 and training-root manifest TRAIN310 (PLAN_310 §A.5), corrected physical contracts:
  * the Phase 3.6/3.9 core generator (36 cells = 3 task families x object split x tool split x fixture none / in-domain / held-out pool,
    fixtures 2-10 mm, thin-upright rule), fresh salt ':310', 10 draws per cell;
  * objects failing the geometric multi-body rule (phase310.geom310; results/phase_3_10/audit/geom_audit310.json) are not drawn;
  * randomized physics with the Phase 3.9 ranges (dr39.draw_phys) but mass = density x DECOMPOSITION volume (geom310.attach_mass310);
  * starts / goals sampled on the scaled hull's stable rest poses (on a flat table the decomposition rests on the same support polygon);
  * grasp drawn from the tool's G39 bank (controllers with grasp_policy opt39 replace it by GRASP_OPT_39's choice).
Splits per cell, by sha256(id + ':310split') rank: 0 -> SMOKE310, 1-3 -> DEV310, 4-8 -> HOLD310 (untouched until Gate D), 9 -> spare.
TRAIN310 (CF-root manifest, never an evaluation claim): training-split objects and tools, fixtures none / in-domain, 3 families, salt ':310train'.
Nothing here looks at an outcome.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v310/manifest310.py [train]"""
import hashlib, json, os, sys, time
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v210b")
import manifest39 as M39
M = M39.M; M.SALT = ":310"
from make_manifest210b import FAM, SHORT
from opportunistic_play.bench210b.goals210b import sample_trial
from opportunistic_play.phase310.geom310 import GEOM310_VERSION, attach_mass310
from opportunistic_play.phase39.dr39 import draw_phys, rng_of as hrng, RANGES, DR39_VERSION

D = Path("docs/cross_effector_wm_3_10"); N_PER_CELL = 10; CAT39 = M39.CAT39
AUDIT = json.loads(Path("results/phase_3_10/audit/geom_audit310.json").read_text()); EXCL = {r["asset"]: r["excluded"] for r in AUDIT["rows"] if r["excluded"]}


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def draw310(name, assets, tools, family, pool, n):
    rng = M.rng_of(name); A = [a for a in assets if a not in EXCL]; T = list(tools); rng.shuffle(A); rng.shuffle(T); out = []; k = 0
    for i in range(n):
        a = A[i % len(A)]; tool = T[(i * 7 + i // len(A)) % len(T)]; tid = f"{name}_{i:02d}"; ph = draw_phys(tid); (V, com_b, size, table), _ = M39.obj_scaled(a, ph["obj"]["scale"])
        t = sample_trial(tid, i, a, tool, family, V, com_b, size, table, pool, rng)
        if M.thin_upright(t):
            t["excluded"] = "thin_upright"
        if pool is not None:
            t = M.lower(t, M.HEIGHTS[k % len(M.HEIGHTS)]); k += 1
        else:
            t["height_m"] = 0.0
        ph = attach_mass310(ph, a)
        if t.get("boxes"):
            t["boxes"] = [dict(b, mu=ph["fixture_mu"], mu_pool=b.get("mu")) for b in t["boxes"]]
        gl = CAT39["tools"][tool]["grasp_ids_39"]; g = gl[int(hrng(tid + ":grasp").integers(len(gl)))]
        t.update(tool_hist=tool, grasp_id=g, grasp_split=("reference" if g == M.REF[tool] else ("catalog35" if ":g" in g else "g39")), pair_id=tid, constraint=M.fixture_kind(t), phys=ph, geometry=dict(collision="decomp", version=GEOM310_VERSION, table_half_m=1.0, loss_xy_m=0.42)); out.append(t)
    return out


def atomic(p, obj):
    tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(obj, default=lambda x: x.item() if hasattr(x, "item") else x.tolist())); os.replace(tmp, p)


def main():
    SP = M.SP; F = SP["fixtures"]; tr = SP["targets"]; tl = SP["tools"]; cells = {}; allt = []
    for ts, ls, fs, fam in product(("train", "test"), ("train", "test"), ("none", "id", "ood"), FAM):
        name = f"c310_{ts[:2]}{ls[:2]}_{fs}_{SHORT[fam]}"; pool = None if fs == "none" else F[fs]
        T = draw310(name, tr[ts], tl[ls], fam, pool, N_PER_CELL)
        for t in T:
            t["cell"] = dict(family=fam, fixtures=fs, target=ts, tool=ls, name=name); t["source"] = "310_fresh_dr_decomp"
        cells[name] = dict(family=fam, fixtures=fs, target=ts, tool=ls, n=len(T)); allt += T; print(name, len(T), flush=True)
    keep, drop = M.finish(allt); SPL = {}
    for name in cells:
        ids = sorted([t["id"] for t in keep if t["cell"]["name"] == name], key=lambda i: h(i + ":310split"))
        for r, i in enumerate(ids):
            SPL[i] = "smoke" if r == 0 else ("dev" if r <= 3 else ("hold" if r <= 8 else "spare"))
    for t in keep:
        t["split310"] = SPL[t["id"]]
    full = dict(kind="manifest", version="3.10", set="full310", salt=":310", created=time.strftime("%Y-%m-%d %H:%M"), dr=dict(version=DR39_VERSION, ranges=RANGES, mass_rule="density x decomposition volume", geom=GEOM310_VERSION), catalog39_sha=CAT39["sha256"], excluded_objects=EXCL,
                rules=dict(min_rot_deg=60, min_disp_m=0.06, episode_cap_ticks=600, control_dt_s=0.1, heights_m=M.HEIGHTS, thin_upright="scripts/v35/manifest35.thin_upright", split="per cell sha256(id+':310split') rank 0 smoke, 1-3 dev, 4-8 hold, 9 spare"),
                cells=cells, trials=keep, dropped=drop, counts={s: sum(1 for t in keep if t["split310"] == s) for s in ("smoke", "dev", "hold", "spare")})
    full["sha256"] = h(json.dumps(dict(full, sha256=None), sort_keys=True, default=str)); atomic(D / "MANIFEST_310_full.json", full)
    for s, f in (("smoke", "SMOKE310"), ("dev", "DEV310"), ("hold", "HOLD310"), ("spare", "SPARE310")):
        (D / f"{f}_ids.txt").write_text("\n".join(sorted(t["id"] for t in keep if t["split310"] == s)) + "\n")
    print("full", len(keep), "dropped", drop, full["counts"]); import collections
    for s in ("dev", "hold"):
        print(s, dict(collections.Counter(f"{t['family']}/{t.get('stratum')}" for t in keep if t["split310"] == s)), dict(collections.Counter(t["constraint"] for t in keep if t["split310"] == s)))


def main_train(n_per_cell=50):
    SP = M.SP; allt = []
    for fs, fam in product(("none", "id"), FAM):
        name = f"t310_{fs}_{SHORT[fam]}"; T = draw310(name, SP["targets"]["train"], SP["tools"]["train"], fam, None if fs == "none" else SP["fixtures"]["id"], n_per_cell)
        for t in T:
            t["cell"] = dict(family=fam, fixtures=fs, target="train", tool="train", name=name); t["source"] = "310_train_dr_decomp"; t["split310"] = "train310"
        allt += T; print(name, len(T), flush=True)
    keep, drop = M.finish(allt); body = dict(kind="manifest", version="3.10", set="train310", salt=":310", created=time.strftime("%Y-%m-%d %H:%M"), dr=dict(version=DR39_VERSION, ranges=RANGES, mass_rule="density x decomposition volume", geom=GEOM310_VERSION), catalog39_sha=CAT39["sha256"], excluded_objects=EXCL, trials=keep, dropped=drop)
    body["sha256"] = h(json.dumps(dict(body, sha256=None), sort_keys=True, default=str)); atomic(D / "MANIFEST_310_train.json", body)
    (D / "TRAIN310_ids.txt").write_text("\n".join(sorted(t["id"] for t in keep)) + "\n"); print("train310", len(keep), "dropped", drop)


def main_face(n_draw=14, n_keep=3, salt=":310face", set_name="devface310", fname="MANIFEST_310_devface.json", ids_name="DEVFACE310_ids.txt", prefix="f310", tag="devface", source="310_face_dr_decomp", fixtures=("none", "id", "ood")):
    """DEVFACE310: extra development trials with support-face-change goals only (the phase's primary task stratum; DEV310 holds 31). The 24
    reorientation / repose cells of FULL310 with salt ':310face', n_draw draws per cell, the face-change ones (stratum 'face') kept, the first
    n_keep per cell by sha256(id + ':310face') rank. Development only; HOLD310 stays the untouched panel."""
    M.SALT = salt; SP = M.SP; F = SP["fixtures"]; tr = SP["targets"]; tl = SP["tools"]; allt = []
    for ts, ls, fs, fam in product(("train", "test"), ("train", "test"), fixtures, [f for f in FAM if f != "reposition"]):
        name = f"{prefix}_{ts[:2]}{ls[:2]}_{fs}_{SHORT[fam]}"; T = [t for t in draw310(name, tr[ts], tl[ls], fam, None if fs == "none" else F[fs], n_draw) if t.get("stratum") == "face"]
        T = sorted(T, key=lambda t: h(t["id"] + salt))[: n_keep * 2]
        for t in T:
            t["cell"] = dict(family=fam, fixtures=fs, target=ts, tool=ls, name=name); t["source"] = source
        allt += T; print(name, len(T), flush=True)
    keep, drop = M.finish(allt); out = []
    for name in sorted({t["cell"]["name"] for t in keep}):
        out += sorted([t for t in keep if t["cell"]["name"] == name], key=lambda t: h(t["id"] + salt))[:n_keep]
    for t in out:
        t["split310"] = tag
    body = dict(kind="manifest", version="3.10", set=set_name, salt=salt, created=time.strftime("%Y-%m-%d %H:%M"), dr=dict(version=DR39_VERSION, ranges=RANGES, mass_rule="density x decomposition volume", geom=GEOM310_VERSION), catalog39_sha=CAT39["sha256"], excluded_objects=EXCL, trials=out, dropped=drop)
    body["sha256"] = h(json.dumps(dict(body, sha256=None), sort_keys=True, default=str)); atomic(D / fname, body)
    (D / ids_name).write_text("\n".join(sorted(t["id"] for t in out)) + "\n"); import collections
    print(set_name, len(out), "dropped", drop, dict(collections.Counter(t["constraint"] for t in out)), dict(collections.Counter(t["family"] for t in out)))


if __name__ == "__main__":
    # fresh: FRESHFACE310, an untouched face-change confirmation set for configurations tuned on development after Gate D (written 2026-11-16
    # 22:33, before any post-hoc tuning result; RESULTS §12); same generator as DEVFACE310 with salt ':310fresh', 5 per cell
    fresh = lambda: main_face(n_draw=24, n_keep=5, salt=":310fresh", set_name="freshface310", fname="MANIFEST_310_freshface.json", ids_name="FRESHFACE310_ids.txt", prefix="x310", tag="freshface", source="310_fresh_dr_decomp")
    # edge / edgefresh: table-edge face-change sets (RESULTS §17; written 2026-11-17 00:50 before any edge-panel run): no fixture (the table
    # edge is the environmental feature), reorientation and repose face changes, development (12 per cell) and untouched confirmation (8 per cell)
    edge = lambda: main_face(n_draw=30, n_keep=12, salt=":310edge", set_name="edgedev310", fname="MANIFEST_310_edgedev.json", ids_name="EDGEDEV310_ids.txt", prefix="e310", tag="edgedev", source="310_edge_dr_decomp", fixtures=("none",))
    edgefresh = lambda: main_face(n_draw=30, n_keep=8, salt=":310edgefresh", set_name="edgefresh310", fname="MANIFEST_310_edgefresh.json", ids_name="EDGEFRESH310_ids.txt", prefix="y310", tag="edgefresh", source="310_edgefresh_dr_decomp", fixtures=("none",))
    {"train": main_train, "face": main_face, "fresh": fresh, "edge": edge, "edgefresh": edgefresh}.get(sys.argv[1] if len(sys.argv) > 1 else "", main)()
