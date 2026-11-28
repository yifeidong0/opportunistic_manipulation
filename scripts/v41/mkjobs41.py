"""Phase 4.1 job files.
  play [--n 36] [--seeds 3] [--ticks 6000] -> docs/cross_effector_wm_4_1/PLAY41_CONTEXTS.json + jobs/q41_play.txt: matched-counterfactual
  collection (scripts/v41/play41.py, arm M) on contexts whose tool AND target categories are admitted by SMOKE41: first the admitted Phase 3.11
  play contexts (PLAY311_CONTEXTS_s0.json, same names / scales / domain-randomisation streams, new seeds), then new in-domain contexts (ONTOLOGY
  split311 id tools x id targets, admitted categories only) in sha256 order with salt ':41play' (grasp by hash over the CATALOG_39 bank,
  fixture none 40 % / step, wall, block, rail 15 % each, isotropic scale U(0.85, 1.10)); `seeds` seeds per context, interleaved seed-major."""
import argparse, hashlib, json, sys
from pathlib import Path

D = Path("docs/cross_effector_wm_4_1"); D311 = Path("docs/cross_effector_wm_3_11"); ONT = json.loads((D311 / "ONTOLOGY_311.json").read_text()); C39 = json.loads(Path("docs/cross_effector_wm_3_9/CATALOG_39.json").read_text())
SM = json.loads(Path("results/phase_4_1/manifests/smoke41.json").read_text()); TS = ONT["tool_super"]; TC = ONT["target_category"]
ENV = "env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"


def h(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:12], 16)


def play(n, seeds, ticks):
    tc = set(SM["tool_categories"]); oc = set(SM["target_categories"]); salt = ":41play"; P = json.loads((D311 / "PLAY311_CONTEXTS_s0.json").read_text())["contexts"]
    ctxs = [dict(c, origin="play311_s0") for c in P if TS[c["tool"]] in tc and TC[c["asset"]] in oc]
    tools = sorted([t for t in ONT["split311"]["tools"]["id"] if TS[t] in tc], key=lambda t: h(t + salt)); targets = sorted([a for a in ONT["split311"]["targets"]["id"] if TC[a] in oc], key=lambda a: h(a + salt)); bank = {}
    for gid, g in C39["grasps"].items():
        bank.setdefault(g["tool"], []).append(gid)
    seen = {(c["tool"], c["asset"]) for c in ctxs}; i = 0
    while len(ctxs) < n and i < 10 * n:
        tool = tools[i % len(tools)]; asset = targets[(i * 5 + i // len(targets)) % len(targets)]; i += 1
        if (tool, asset) in seen or tool not in bank:
            continue
        seen.add((tool, asset)); gl = sorted(bank[tool]); g = gl[h(f"{i}{salt}:g") % len(gl)]; r = (h(f"{i}{salt}:fx") % 100) / 100.0
        fx = "none" if r < 0.4 else ("step", "wall", "block", "rail")[int((r - 0.4) / 0.15) % 4]; sc = round(0.85 + 0.25 * (h(f"{i}{salt}:s") % 1000) / 1000.0, 3)
        ctxs.append(dict(i=len(ctxs), name=f"M{len(ctxs):02d}-{tool[4:][:10]}-{asset[:10]}-{fx}", tool=tool, grasp=g, asset=asset, fixture=fx, scale=sc, origin="new41"))
    for j, c in enumerate(ctxs):
        c["i"] = j
    (D / "PLAY41_CONTEXTS.json").write_text(json.dumps(dict(salt=salt, ticks=ticks, decisions=10, k=10, max_scenes=60, seeds=seeds, tool_categories=sorted(tc), target_categories=sorted(oc), contexts=ctxs), indent=1))
    lines = [f"# Phase 4.1 matched-counterfactual play, arm M: {len(ctxs)} admitted contexts x {seeds} seeds, {ticks} charged ticks each (PLAY41_CONTEXTS.json); seed-major"]
    for s in range(seeds):
        for c in ctxs:
            seed = 41000 + 100 * s + c["i"]
            lines.append(f"p41m_{c['i']:02d}_{s} 3G -- {ENV} P39_SCALE={c['scale']} P39_CTX={c['name']} python scripts/v41/play41.py --tool {c['tool']} --grasp {c['grasp']} --asset {c['asset']} --fixture {c['fixture']} --ticks {ticks} --decisions 10 --k 10 --max-scenes 60 --seed {seed} --out results/phase_4_1/play/M/{c['name']}_s{s}")
    Path("jobs/q41_play.txt").write_text("\n".join(lines) + "\n"); print(len(lines) - 1, "jobs;", len(ctxs), "contexts:", sum(1 for c in ctxs if c["origin"] == "play311_s0"), "reused,", sum(1 for c in ctxs if c["origin"] == "new41"), "new")


def gateD(models, panel="gateD", chunk=2, mem="5G", seed=0, tag=None):
    tag = tag or panel
    """Closed-loop arms ditmpc41_<model> (CONTROLLERS_41.json, from the _template) and interleaved jobs for scripts/v41/eval41.py on the
    SMOKE41 Gate D micro-panel (panel=gateD, 24 scenes) or the full SMOKE41 panel (panel=smoke, 96 scenes) -> jobs/q41_<panel>.txt."""
    import hashlib as _h
    cf = D / "CONTROLLERS_41.json"; C = json.loads(cf.read_text()); T = C["_template"]
    for m in models:
        arm = f"ditmpc41_{m}"; C[arm] = dict(T, dit=f"results/phase_4_1/models/{m}", wm36=f"results/phase_4_1/models/{m}", label=T["label"].replace("<variant>", m), desc=T["desc"] + f" Checkpoint results/phase_4_1/models/{m}.")
    cf.write_text(json.dumps(C, indent=1))
    ids_file = D / ("SMOKE41_gateD_ids.txt" if panel == "gateD" else "SMOKE41_ids.txt"); ids = sorted([l.strip() for l in open(ids_file) if l.strip()], key=lambda i: _h.sha256((i + ":order41").encode()).hexdigest())
    env = "env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=1"; L = [f"# Phase 4.1 {panel} closed-loop ({tag}): arms {', '.join('ditmpc41_' + m for m in models)} on {len(ids)} SMOKE41 scenes, {chunk} scenes per job, arm-major within chunk"]
    for k in range(0, len(ids), chunk):
        for m in models:
            L.append(f"p41e_{tag}_{m}_{k // chunk:03d} {mem} -- {env} python scripts/v41/eval41.py --ctrl ditmpc41_{m} --manifest docs/cross_effector_wm_3_11/MANIFEST_311_final.json --seed {seed} --out results/phase_4_1/eval/{panel}/ditmpc41_{m} --ids {' '.join(ids[k:k + chunk])}")
    Path(f"jobs/q41_{tag}.txt").write_text("\n".join(L) + "\n"); print(len(L) - 1, "jobs ->", f"jobs/q41_{tag}.txt")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--n", type=int, default=36); ap.add_argument("--seeds", type=int, default=3); ap.add_argument("--ticks", type=int, default=6000); ap.add_argument("--models", nargs="*", default=[]); ap.add_argument("--panel", default="gateD"); ap.add_argument("--tag", default=None); a = ap.parse_args()
    if a.cmd == "play":
        play(a.n, a.seeds, a.ticks)
    elif a.cmd == "gateD":
        gateD(a.models, panel=a.panel, tag=a.tag)
