"""Phase 3.6 manifests: fresh tasks (new seeds, salt ':36'), 0 or 1 LOW fixture (height above the table in {2, 5, 8, 10} mm; 0 = absent),
rigid attachment at a catalog grasp. Goals and clearance rules are those of Phase 2.10b (bench210b/goals210b.py); fixture footprints come from
the 2.10b recipes (SPLITS_210B.json) and only the height is overridden after placement (centre z = h/2, half z = h/2). Thin-lying-box-upright
goals are removed with the Phase 3.3 rule and counted. Nothing here looks at any outcome.

Sets (docs/cross_effector_wm_3_6/MANIFEST_36_<set>.json):
  core      CORE36: the 36 cells of the 2.10b official suite (target train/test x tool train/test x fixture none/id/ood x 3 families), 30 fresh
            trials per cell, reference grasp g0 of the historical tool; heights cycle 2/5/8/10 mm over the fixture trials.
  smoke     SMOKE36: 6 development tools x 4 grasps x 6 development objects x {no fixture, low fixture} = 288 cells on 12 fresh scenes
            (4 face : 1 yaw : 1 position per 6 scenes; pair_id = scene id shared by the 24 configurations).
  cross_dev CROSS_DEV36: 128 fresh task groups on the 21 training targets x 8 configurations (4 tools rotating over the whole usable catalog x 2 grasps each).
  cross_test CROSS_TEST36: 64 fresh task groups on all 36 targets x 8 configurations, different seed; selectors are scored by lookup on this panel.
  deploy    DEPLOY36: 256 fresh tasks on all 36 targets, 0/low fixtures; the configuration is chosen by a selector at run time.
  catalog   CATALOG36: the 27 usable tools outside the 20 core tools x 8 fresh tasks each, cycling grasps.
  factorial FACTORIAL36: 288 fixture trials of CORE36 (8 per target) with three derived conditions: tool + no fixture, bare + fixture, bare + no fixture.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v36/manifest36.py"""
import hashlib, json, sys, time
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v210b")
from manifest35 import thin_upright, fixture_kind, sha, obj as obj35
from make_manifest210b import obj, FAM, SHORT
from opportunistic_play.bench210b.goals210b import CLEAR, STABLE, TOL, sample_trial

D = Path("docs/cross_effector_wm_3_6"); D35 = Path("docs/cross_effector_wm_3_5")
SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); CAT = json.load(open(D35 / "CATALOG_35.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
HEIGHTS = [0.002, 0.005, 0.008, 0.010]; SALT = ":36"
OK = sorted(k for k, v in CAT["tools"].items() if v["status"] == "ok"); REF = {k: CAT["tools"][k]["reference_grasp"] for k in OK}
GR = {k: CAT["tools"][k]["grasp_ids"] for k in OK}; CORE_TOOLS = SP["tools"]["train"] + SP["tools"]["test"]; EXTRA_TOOLS = [t for t in OK if t not in CORE_TOOLS]
TARGETS = SP["targets"]["train"] + SP["targets"]["test"]; SMOKE_OBJ = json.load(open(D35 / "MANIFEST_35_smoke.json"))["objects"]; SMOKE_TOOLS = CAT["smoke6"]


def rng_of(name):
    return np.random.default_rng(int(hashlib.sha256((name + SALT).encode()).hexdigest(), 16) % 2 ** 32)


def lower(t, h):
    """Override the fixture height of a sampled trial: h = 0 removes the fixture; otherwise top at h above the table."""
    t = dict(t)
    if not t.get("boxes"):
        t["height_m"] = 0.0; return t
    if h <= 0:
        t.update(boxes=None, n_fix=0, recipe=None, layout_turn=None, height_m=0.0); return t
    bx = []
    for b in t["boxes"]:
        b = dict(b); b["half"] = [float(b["half"][0]), float(b["half"][1]), h / 2]; b["center"] = [float(b["center"][0]), float(b["center"][1]), h / 2]; b["height_m"] = h; b["type_hist"] = b["type"]; b["type"] = "low_" + b["type"]; bx.append(b)
    t.update(boxes=bx, height_m=h); return t


def draw(name, assets, tools, family, pool, n, heights=None, grasps=None):
    rng = rng_of(name); A = list(assets); T = list(tools); rng.shuffle(A); rng.shuffle(T); out = []; k = 0
    for i in range(n):
        a = A[i % len(A)]; V, com_b, size, table = obj(a); tool = T[(i * 7 + i // len(A)) % len(T)]
        t = sample_trial(f"{name}_{i:02d}", i, a, tool, family, V, com_b, size, table, pool, rng)
        if thin_upright(t):
            t["excluded"] = "thin_upright"
        if pool is not None:
            t = lower(t, (heights or HEIGHTS)[k % len(heights or HEIGHTS)]); k += 1
        else:
            t["height_m"] = 0.0
        g = REF[tool] if grasps is None else grasps(tool, i)
        t.update(tool_hist=tool, grasp_id=g, grasp_split="reference" if g == REF[tool] else "catalog", pair_id=t["id"], constraint=fixture_kind(t)); out.append(t)
    return out


def finish(trials):
    keep = [t for t in trials if not t.get("excluded")]; drop = {}
    for t in trials:
        if t.get("excluded"):
            drop[t["excluded"]] = drop.get(t["excluded"], 0) + 1
    return keep, drop


def write(name, body):
    body = dict(body, kind=name, version="3.6", frozen=time.strftime("%Y-%m-%d %H:%M"), catalog_sha=CAT["sha256"], splits_210b_sha=SP["sha256"], salt=SALT, heights_m=HEIGHTS,
                rules=dict(stable=STABLE, clear=CLEAR, tol=TOL, min_rot_deg=60, min_disp_m=0.06, max_fixtures=1, fixture_height_m=[0.0, 0.010], thin_ratio=0.4, tall_ratio=1.8, episode_cap_ticks=600, control_dt_s=0.1))
    body["n"] = len(body["trials"]); body["sha256"] = sha(body); out = D / f"MANIFEST_36_{name}.json"; tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    print(name, body["n"], "trials", body.get("dropped"), body["sha256"][:12])


def main():
    F = SP["fixtures"]; tr = SP["targets"]; tl = SP["tools"]
    # ---- CORE36
    cells = {}; allt = []
    for ts, ls, fs, fam in product(("train", "test"), ("train", "test"), ("none", "id", "ood"), FAM):
        name = f"c36_{ts[:2]}{ls[:2]}_{fs}_{SHORT[fam]}"; pool = None if fs == "none" else F[fs]
        T = draw(name, tr[ts], tl[ls], fam, pool, 30)
        for t in T:
            t["cell"] = dict(family=fam, fixtures=fs, target=ts, tool=ls, name=name); t["source"] = "36_fresh"
        cells[name] = dict(family=fam, fixtures=fs, target=ts, tool=ls, n=len(T)); allt += T
    keep, drop = finish(allt); core_ids = [t["id"] for t in keep]
    by = dict(objects=len({t["asset"] for t in keep}), tools=len({t["tool"] for t in keep}), fixtures={}, heights_mm={}, family_stratum={})
    for t in keep:
        by["fixtures"][t["constraint"]] = by["fixtures"].get(t["constraint"], 0) + 1; h = int(round(1000 * t["height_m"])); by["heights_mm"][h] = by["heights_mm"].get(h, 0) + 1
        k = f"{t['family']}/{t['stratum']}"; by["family_stratum"][k] = by["family_stratum"].get(k, 0) + 1
    write("core", dict(cells=cells, trials=keep, dropped=drop, by=by))
    # ---- SMOKE36: 12 fresh scenes on the 6 development objects (4 face : 1 yaw : 1 position per 6), x 24 configurations
    scenes = []
    for ctx_i, ctx in enumerate(("none", "fix")):
        for j, a in enumerate(SMOKE_OBJ):
            fam, strat_hint = [("reorientation", "face"), ("reorientation", "face"), ("repose", "face"), ("repose", "face"), ("reorientation", "yaw"), ("reposition", None)][j % 6]
            name = f"s36_{ctx}_{a[:12]}"; rng = rng_of(name); V, com_b, size, table = obj(a); idx = 1 if strat_hint == "face" else 0
            for att in range(20):
                t = sample_trial(f"{name}_{att:02d}", idx, a, SMOKE_TOOLS[0], fam, V, com_b, size, table, None if ctx == "none" else F["id"], rng)
                if not thin_upright(t):
                    break
            t = lower(t, [0.002, 0.005, 0.008, 0.010, 0.005, 0.010][j] if ctx == "fix" else 0.0); t["id"] = name; scenes.append(t)
    trials = []
    for sc in scenes:
        for tool in SMOKE_TOOLS:
            for gi, g in enumerate(GR[tool][:4]):
                t = dict(sc, id=f"{sc['id']}__{tool[4:]}-g{gi}", tool=tool, tool_hist=tool, grasp_id=g, grasp_split="catalog", pair_id=sc["id"], constraint=fixture_kind(sc), cell=dict(tool=tool, grasp_id=g, asset=sc["asset"], context="none" if sc["height_m"] == 0 else "low"), source="36_fresh"); trials.append(t)
    write("smoke", dict(tools=SMOKE_TOOLS, objects=SMOKE_OBJ, scenes=[s["id"] for s in scenes], trials=trials, dropped={}))
    # ---- crossed panels and deployment: fresh tasks, configurations rotating over the whole usable catalog
    def cfgs(rng, k_tools=4, per_tool=2):
        tools = list(rng.choice(OK, size=k_tools, replace=False)); out = []
        for tl_ in tools:
            gs = GR[tl_]; pick = list(rng.choice(gs, size=min(per_tool, len(gs)), replace=False)) if len(gs) > 1 else gs[:1]
            out += [(tl_, g) for g in pick]
        return out

    def panel(name, n_groups, targets, seed_name):
        rng = rng_of(seed_name); groups = []; trials = []; fams = ["reorientation", "repose", "reposition", "reorientation", "repose"]
        for gi in range(n_groups):
            a = targets[gi % len(targets)]; fam = fams[gi % len(fams)]; V, com_b, size, table = obj(a); ctx = ["none", "id", "ood", "id"][gi % 4]; h = HEIGHTS[(gi // 4) % 4]
            for att in range(20):
                t = sample_trial(f"{name}_{gi:03d}", gi, a, CORE_TOOLS[0], fam, V, com_b, size, table, None if ctx == "none" else F[ctx], rng)
                if not thin_upright(t):
                    break
            t = lower(t, h if ctx != "none" else 0.0); t["id"] = f"{name}_{gi:03d}"; t["pair_id"] = t["id"]; t["constraint"] = fixture_kind(t); cf = cfgs(rng); groups.append(dict(id=t["id"], asset=a, family=fam, configs=[f"{g}" for _, g in cf]))
            for tool, g in cf:
                trials.append(dict(t, id=f"{t['id']}__{g.replace(':', '-')}", tool=tool, tool_hist=tool, grasp_id=g, grasp_split="catalog", task_id=t["id"], source="36_fresh"))
        return groups, trials
    g_dev, t_dev = panel("x36d", 128, tr["train"], "cross_dev"); write("cross_dev", dict(groups=g_dev, trials=t_dev, dropped={}, targets="train (21)"))
    g_te, t_te = panel("x36t", 64, TARGETS, "cross_test"); write("cross_test", dict(groups=g_te, trials=t_te, dropped={}, targets="all 36 (train + test targets)"))
    rng = rng_of("deploy"); dep = []
    for gi in range(256):
        a = TARGETS[gi % len(TARGETS)]; fam = FAM[gi % 3]; V, com_b, size, table = obj(a); ctx = ["none", "id", "ood", "id"][gi % 4]; h = HEIGHTS[(gi // 4) % 4]
        for att in range(20):
            t = sample_trial(f"d36_{gi:03d}", gi, a, CORE_TOOLS[0], fam, V, com_b, size, table, None if ctx == "none" else F[ctx], rng)
            if not thin_upright(t):
                break
        t = lower(t, h if ctx != "none" else 0.0); t.update(pair_id=t["id"], constraint=fixture_kind(t), tool=None, tool_hist=None, grasp_id=None, grasp_split="selected", candidates="catalog_ok", source="36_fresh"); dep.append(t)
    write("deploy", dict(trials=dep, dropped={}, candidates=OK, n_candidates=sum(len(GR[k]) for k in OK)))
    # ---- CATALOG36: the 27 extra tools x 8 tasks, cycling grasps
    ct = []
    for ti, tool in enumerate(EXTRA_TOOLS):
        T = draw(f"k36_{tool[4:]}", TARGETS, [tool], FAM[ti % 3], F["id"] if ti % 2 else None, 8, grasps=lambda tl_, i: GR[tl_][i % len(GR[tl_])])
        for t in T:
            t["source"] = "36_fresh"
        ct += T
    keep, drop = finish(ct); write("catalog", dict(trials=keep, dropped=drop, tools=EXTRA_TOOLS))
    # ---- FACTORIAL36: 288 fixture trials of CORE36, 8 per target, derived conditions
    core = json.load(open(D / "MANIFEST_36_core.json"))["trials"]; byo = {}
    for t in core:
        if t["n_fix"] == 1:
            byo.setdefault(t["asset"], []).append(t)
    base = []
    for a, L in sorted(byo.items()):
        rng = rng_of("fact_" + a); idx = rng.permutation(len(L))[:8]; base += [L[i] for i in sorted(idx)]
    fac = []
    for t in base:
        fac.append(dict(t, id=t["id"] + "__tool_none", cond="tool_none", base_id=t["id"], boxes=None, n_fix=0, height_m=0.0, constraint="none", recipe=None))
        fac.append(dict(t, id=t["id"] + "__bare_fix", cond="bare_fix", base_id=t["id"], tool="bare", grasp_id=None, grasp_split="bare"))
        fac.append(dict(t, id=t["id"] + "__bare_none", cond="bare_none", base_id=t["id"], tool="bare", grasp_id=None, grasp_split="bare", boxes=None, n_fix=0, height_m=0.0, constraint="none", recipe=None))
    write("factorial", dict(base_ids=[t["id"] for t in base], trials=fac, dropped={}, note="condition tool_fix = the CORE36 record of base_id"))
    # ---- SPLITS_36
    sp = dict(kind="splits", version="3.6", targets=dict(train=tr["train"], test=tr["test"], development_exposed=SMOKE_OBJ), tools=dict(core_train=tl["train"], core_test=tl["test"], extra=EXTRA_TOOLS, development_exposed=SMOKE_TOOLS),
              exposure=dict(w32="all 17 Phase 3.2 tools, physical grasps, tall fixtures (results/phase_3_2/wm/w32/data_manifest.json)", w35="6 development tools, tall fixtures", selector="CROSS_DEV36 only"),
              task_groups=dict(cross_dev=[g["id"] for g in g_dev], cross_test=[g["id"] for g in g_te], deploy=[t["id"] for t in dep]), note="all tasks are fresh draws (salt :36); object and tool assets were used by earlier phases (not unseen); fixtures are low (<= 10 mm) and new to every checkpoint")
    sp["sha256"] = sha(sp); (D / "SPLITS_36.json").write_text(json.dumps(sp)); print("splits ok")


if __name__ == "__main__":
    main()
