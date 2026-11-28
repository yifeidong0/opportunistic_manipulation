"""Phase 3.11 job files (resumable queues; every command skips outputs already on disk).
  play [--seed S] [--n 40] [--ticks 7500]  -> jobs/q311_play_s<S>.txt: the matched collector study (§8.2), arms U / P / G1 / G2 on the SAME
        contexts (tool, grasp, target, fixture category, scale, domain-randomisation stream P39_CTX) with the same charged-tick budget,
        decisions per scene and branches per decision. Contexts: in-domain tools x in-domain targets (ONTOLOGY_311 split311), drawn by sha256
        order with salt ':311play<S>'; fixture category none 40 % / step, wall, block, rail 15 % each; isotropic scale U(0.85, 1.10).
Context list written to docs/cross_effector_wm_3_11/PLAY311_CONTEXTS_s<S>.json before any collection."""
import argparse, hashlib, json, sys
from pathlib import Path

D = Path("docs/cross_effector_wm_3_11"); ONT = json.loads((D / "ONTOLOGY_311.json").read_text()); C39 = json.loads(Path("docs/cross_effector_wm_3_9/CATALOG_39.json").read_text())
ENV = "env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"


def h(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:12], 16)


def play(seed, n, ticks):
    salt = f":311play{seed}"; tools = sorted(ONT["split311"]["tools"]["id"], key=lambda t: h(t + salt)); targets = sorted(ONT["split311"]["targets"]["id"], key=lambda a: h(a + salt)); bank = {}
    for gid, g in C39["grasps"].items():
        bank.setdefault(g["tool"], []).append(gid)
    ctxs = []
    for i in range(n):
        tool = tools[i % len(tools)]; asset = targets[(i * 5 + i // len(targets)) % len(targets)]; gl = sorted(bank[tool]); g = gl[h(f"{i}{salt}:g") % len(gl)]; r = (h(f"{i}{salt}:fx") % 100) / 100.0
        fx = "none" if r < 0.4 else ("step", "wall", "block", "rail")[int((r - 0.4) / 0.15) % 4]; sc = round(0.85 + 0.25 * (h(f"{i}{salt}:s") % 1000) / 1000.0, 3)
        name = f"C{i:02d}-{tool[4:][:10]}-{asset[:10]}-{fx}"; ctxs.append(dict(i=i, name=name, tool=tool, grasp=g, asset=asset, fixture=fx, scale=sc, play_seed=311000 + 100 * seed + i))
    (D / f"PLAY311_CONTEXTS_s{seed}.json").write_text(json.dumps(dict(seed=seed, salt=salt, ticks=ticks, decisions=10, k=6, max_scenes=60, arms=["U", "P", "G1", "G2"], contexts=ctxs), indent=1))
    lines = [f"# Phase 3.11 matched collector study, seed {seed}: arms U/P/G1/G2 on {n} identical contexts, {ticks} charged ticks each (PLAY311_CONTEXTS_s{seed}.json); interleaved by context"]
    for c in ctxs:
        for arm in ("U", "P", "G1", "G2"):
            lines.append(f"p311p{seed}_{arm}_{c['i']:02d} 3G -- {ENV} P39_SCALE={c['scale']} P39_CTX={c['name']} python scripts/v311/play311.py --arm {arm} --tool {c['tool']} --grasp {c['grasp']} --asset {c['asset']} --fixture {c['fixture']} --ticks {ticks} --decisions 10 --k 6 --max-scenes 60 --seed {c['play_seed']} --out results/phase_3_11/play/s{seed}/{arm}/{c['name']}")
    Path(f"jobs/q311_play_s{seed}.txt").write_text("\n".join(lines) + "\n"); print(len(lines) - 1, "jobs"); print(json.dumps(ctxs[:3]))


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "play":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--n", type=int, default=40); ap.add_argument("--ticks", type=int, default=7500); a = ap.parse_args()
    play(a.seed, a.n, a.ticks)


def evaljobs(panel, arms, manifest, ids_file, chunk=3, prefix="p311e", seed=0, mem="5G"):
    """Interleaved eval jobs (arm-major within each trial chunk) for scripts/v311/eval311.py; written to jobs/q311_<panel>_<tag>.txt."""
    import hashlib as _h
    ids = sorted([l.strip() for l in open(ids_file) if l.strip()], key=lambda i: _h.sha256((i + ":order").encode()).hexdigest())
    env = "env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=1"; L = []
    for k in range(0, len(ids), chunk):
        for arm in arms:
            L.append(f"{prefix}_{arm}_{panel}_s{seed}_{k // chunk:03d} {mem} -- {env} python scripts/v311/eval311.py --ctrl {arm} --manifest {manifest} --seed {seed} --out results/phase_3_11/eval/{panel}/{arm}{'' if seed == 0 else f'_s{seed}'} --ids " + " ".join(ids[k:k + chunk]))
    return L


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "eval":
    ap2 = argparse.ArgumentParser(); ap2.add_argument("cmd"); ap2.add_argument("--panel", required=True); ap2.add_argument("--arms", nargs="+", required=True); ap2.add_argument("--manifest", required=True); ap2.add_argument("--ids-file", required=True); ap2.add_argument("--tag", required=True); ap2.add_argument("--seed", type=int, default=0); b = ap2.parse_args()
    L = evaljobs(b.panel, b.arms, b.manifest, b.ids_file, seed=b.seed)
    Path(f"jobs/q311_{b.panel}_{b.tag}.txt").write_text(f"# Phase 3.11 evaluation {b.panel}: arms {' '.join(b.arms)} (seed {b.seed}), chunks of 3 trials, interleaved\n" + "\n".join(L) + "\n"); print(len(L), "jobs")
