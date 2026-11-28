"""Phase 4.2 data manifests (PLAN_42 §4-5) over the Phase 4.1 development pool (admitted Phase 3.8 / 3.11 play + matched-sibling play M):
  X levels   nested scene-hash subsets of the TRAINING episodes (chunks41.scene_u: sha256('x42|ctx|scene') / 2^256 < f), f in 0.03, 0.1, 0.3,
             0.6, 1.0 (strict subsets by construction; scenes keep their matched sibling groups whole). Achieved counts per level (episodes,
             support-change attempts, sibling groups, configurations, contexts) are reported; the plan's nominal 1,500 / 300 / 75 per
             configuration are not reached by tonight's pool and are reported as such.
  C levels   volume-controlled diversity at a fixed total of N_C training episodes (default 1,500 ≈ the X0.03 budget): C1 / C3 / C5 / C10
             configurations (configuration = tool x target x grasp x fixture category), chosen greedily in sha256 order to maximise new tools,
             targets and fixture categories, each configuration contributing N_C / C episodes (scene-hash order inside the configuration).
Reads only index.json / rec_*.json metadata (no tick arrays). Writes results/phase_4_2/manifests/{x42.json, c42.json, registry42.json}.
  python3 scripts/v42/manifests42.py [--nc 1500]"""
import argparse, hashlib, json, os
from collections import Counter, defaultdict
from pathlib import Path

ROOTS = ["results/phase_4_1/data/adm_phase_3_8", "results/phase_4_1/data/adm_phase_3_11", "results/phase_4_1/play/M"]; HOLD38 = ("T12-O6-step-g0", "T14-O16-block-g0", "T5-O7-none-g0", "T23-O7-rail-g0"); OUT = Path("results/phase_4_2/manifests")
X_LEVELS = (0.03, 0.1, 0.3, 0.6, 1.0); C_LEVELS = (1, 3, 5, 10)


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def u_scene(ctx, scene):
    return int(hashlib.sha256(f"x42|{ctx}|{scene}".encode()).hexdigest(), 16) / 2.0 ** 256


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, f)


def load_meta():
    """Episode rows with the chunks41 split rule (train 0 / val 1 / ctx_holdout 2 / test 3) and configuration key."""
    rows = []
    for root in ROOTS:
        src = 1 if "phase_3_11" in root else (2 if root.endswith("/M") else 0)
        for f in sorted(Path(root).glob("*/index.json")):
            d = f.parent; ctx = d.name; I = json.loads(f.read_text()); m = I["manifest"]; spec = m["object_spec"]; asset = spec.get("asset") or spec["name"].split("@")[0]; tool = m["tool"]; grasp = m.get("grasp_id"); fx = m.get("fixture") or "none"
            base = ctx.split("__", 1)[1] if "__" in ctx else ctx; recs = {}
            for e in I["episodes"]:
                si = int(e.get("scene", -1)); j = e.get("key")
                if si not in recs:
                    rf = d / f"rec_{si:05d}.json"; recs[si] = {r["traj"]: r for r in json.loads(rf.read_text()) if r.get("traj") is not None} if rf.exists() else {}
                r = recs[si].get(j)
                if r is None or r["endpoint"] == "entry_fail":
                    continue
                root_key = f"{ctx}|{si}:{r.get('root')}"; split = 2 if ((base in HOLD38) if src == 0 else (src == 1 and h16(ctx) % 8 == 0)) else (1 if h16(root_key) % 5 == 0 else 0)
                if split == 0 and h16(f"test41|{ctx}|{si}") % 8 == 0:
                    split = 3
                rows.append(dict(ctx=ctx, scene=si, traj=j, src=src, split=split, u=u_scene(ctx, si), face=bool(r.get("face_change")), lost=r["endpoint"] == "lost", theta=float(r.get("theta_max_deg") or 0.0), grp=f"{ctx}|{si}|{r.get('decision')}|{r.get('parent')}", cfg=f"{tool}|{asset}|{grasp}|{fx}", tool=tool, asset=asset, fx=fx))
    return rows


def audit(sub):
    g = Counter(r["grp"] for r in sub); return dict(episodes=len(sub), support_change=sum(r["face"] for r in sub), lost=sum(r["lost"] for r in sub), sibling_groups_ge3=sum(1 for n in g.values() if n >= 3), groups=len(g), configurations=len({r["cfg"] for r in sub}), contexts=len({r["ctx"] for r in sub}), scenes=len({(r["ctx"], r["scene"]) for r in sub}),
                                                     tools=len({r["tool"] for r in sub}), targets=len({r["asset"] for r in sub}), fixtures=dict(Counter(r["fx"] for r in sub)), by_src=dict(Counter(r["src"] for r in sub)))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--nc", type=int, default=1500); a = ap.parse_args(); rows = load_meta(); tr = [r for r in rows if r["split"] == 0]
    X = dict(rule="training episodes with u = sha256('x42|ctx|scene') / 2^256 < f; nested; val / test / ctx_holdout untouched", levels={})
    for f in X_LEVELS:
        X["levels"][str(f)] = dict(frac=f, achieved=audit([r for r in tr if r["u"] < f]), subset=dict(scene_frac=f))
    X["pool"] = audit(tr); X["splits"] = dict(Counter(r["split"] for r in rows)); atomic(X, OUT / "x42.json")
    for f in X_LEVELS:
        atomic(dict(scene_frac=f, kind="x42", level=f), OUT / f"subset_x{f}.json")
    # C design: greedy covering over configurations with enough training episodes
    by = defaultdict(list)
    for r in tr:
        by[r["cfg"]].append(r)
    Cm = dict(rule=f"fixed total N_C = {a.nc} training episodes; configurations chosen greedily in sha256('c42|cfg') order maximising new tools / targets / fixture categories among those with >= N_C / C episodes; episodes per configuration in scene-hash order", nc=a.nc, levels={})
    for cl in C_LEVELS:
        per = a.nc // cl; cands = sorted([c for c in by if len(by[c]) >= per], key=lambda c: hashlib.sha256(f"c42|{c}".encode()).hexdigest()); chosen = []; seen_t = set(); seen_o = set(); seen_f = set()
        while len(chosen) < cl and cands:
            best = max(cands, key=lambda c: (int(c.split("|")[0] not in seen_t) + int(c.split("|")[1] not in seen_o) + int(c.split("|")[3] not in seen_f), -cands.index(c)))
            chosen.append(best); cands.remove(best); t, o, g, fx = best.split("|"); seen_t.add(t); seen_o.add(o); seen_f.add(fx)
        keys = []
        for c in chosen:
            eps = sorted(by[c], key=lambda r: (r["u"], r["scene"], r["traj"]))[:per]; keys += [f"{r['ctx']}|{r['scene']}|{r['traj']}" for r in eps]
        sub = [r for r in tr if f"{r['ctx']}|{r['scene']}|{r['traj']}" in set(keys)]; Cm["levels"][f"C{cl}"] = dict(configurations=chosen, per_configuration=per, achieved=audit(sub), feasible=len(chosen) == cl); atomic(dict(keys=keys, kind="c42", level=cl), OUT / f"subset_c{cl}.json")
    Cm["configurations_available"] = {c: len(v) for c, v in sorted(by.items(), key=lambda kv: -len(kv[1]))[:40]}; atomic(Cm, OUT / "c42.json")
    print(json.dumps(dict(pool=X["pool"], x={k: v["achieved"]["episodes"] for k, v in X["levels"].items()}, c={k: (v["achieved"]["episodes"], v["feasible"], v["configurations"]) for k, v in Cm["levels"].items()}), indent=1))


if __name__ == "__main__":
    main()
