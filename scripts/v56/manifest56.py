"""Phase 5.6 frozen splits and baseline snapshot (PLAN_56 §3-§4), written before any Phase 5.6 result.
- Screen56: 8 Dev55 roots per task, stratified by goal type (reorientation: 4 yaw / 4 tilt; repose: 4 same-face / 4 face-change; reposition: 8),
  chosen within each stratum by sha256("screen56|task|root") order. Dev55 roots are already used for tuning (development data).
- Conf56: fresh confirmation roots 600-623 x 3 tasks (72 trials) under the Phase 5.5 salt (Collector5 seed 5590). Independence: every scene
  seed is checked against all integer "seed" values recorded in Phase 5.0-5.5b result JSONs and against the Phase 5.5 panels; no result
  directory may already contain these roots. Run once per arm (frozen C_all baseline and one selected variant).
- Baseline snapshot: sha256 of the source files and checkpoints the Phase 5.6 arms import or load (the tree is dirty; a commit is insufficient).
  P39_CTX=p55 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v56/manifest56.py
-> results/phase_5_6/manifests/{splits56.json, snapshot56.json}"""
import argparse, glob, hashlib, json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import mpc54 as MP

OUT = Path("results/phase_5_6/manifests"); OUT.mkdir(parents=True, exist_ok=True)
DEV = Path("results/phase_5_5/eval/dev55"); CONF = (600, 623)


def atomic(p, obj):
    t = Path(str(p) + ".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, p)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def screen():
    out = {}
    for t in ("reorient", "reposition", "repose"):
        strata = {}
        for f in sorted(glob.glob(str(DEV / t / "C_all" / "root_*.json"))):
            s = Path(f).stem.split("_")[-1]
            if not s.isdigit():
                continue
            r = json.loads(Path(f).read_text()); g = r["goal"]; fc = g["face"] != r["start"]["face"]
            strata.setdefault(f'{g["kind"]}|{"face-change" if fc else "same-face"}', []).append(int(s))
        k = 8 // len(strata); pick = {}
        for key, roots in sorted(strata.items()):
            pick[key] = sorted(sorted(roots, key=lambda r: hashlib.sha256(f"screen56|{t}|{r}".encode()).hexdigest())[:k])
        out[t] = dict(strata={k_: len(v) for k_, v in strata.items()}, roots=sorted(r for v in pick.values() for r in v), by_stratum=pick)
    return out


def conf():
    P5 = MP.P5; P38 = MP.P38; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); old = set()
    for d in ("results/phase_5", "results/phase_5_1", "results/phase_5_2", "results/phase_5_3", "results/phase_5_4", "results/phase_5_5", "results/phase_5_5b"):
        if Path(d).exists():
            o = subprocess.run(["grep", "-rhoE", "--include=*.json", '"seed": [0-9]+', d], capture_output=True, text=True).stdout
            old |= {int(l.split(":")[1]) for l in o.splitlines() if l.strip()}
    p55 = json.loads(Path("results/phase_5_5/registry/panels55.json").read_text())
    used55 = set()
    for v in p55["panels"].values():
        lo, hi = map(int, v["roots"].split("-")); used55 |= set(range(lo, hi + 1))
    seeds = {r: int(C.scene5(r)["seed"]) for r in range(CONF[0], CONF[1] + 1)}
    p55_seeds = {int(C.scene5(r)["seed"]) for r in used55}
    existing = sorted({f for r in range(CONF[0], CONF[1] + 1) for f in glob.glob(f"results/phase_5_5*/**/root_{r}.json", recursive=True)})
    return dict(roots=f"{CONF[0]}-{CONF[1]}", n_roots=CONF[1] - CONF[0] + 1, tasks=["reorient", "reposition", "repose"], n_trials=3 * (CONF[1] - CONF[0] + 1),
                scene_seed_sha=hashlib.sha256(json.dumps(seeds, sort_keys=True).encode()).hexdigest()[:16], n_phase5_seeds_checked=len(old),
                clashes_with_recorded_seeds=sorted(r for r, s in seeds.items() if s in old), clashes_with_phase55_panels=sorted(r for r, s in seeds.items() if s in p55_seeds),
                overlaps_phase55_root_ranges=sorted(set(seeds) & used55), existing_result_files=existing[:20], unique=len(set(seeds.values())) == len(seeds),
                rule="fresh confirmation: frozen C_all baseline and one selected learned variant, run once; if used for redesign, relabel as development")


def snapshot():
    files = sorted(set(glob.glob("scripts/v55/*.py") + glob.glob("scripts/v55/*.sh") + glob.glob("scripts/v55b/*.py") + glob.glob("scripts/v55b/*.sh") + glob.glob("scripts/v54/*.py") + glob.glob("scripts/v52/*.py")
                       + glob.glob("scripts/v5/*.py") + glob.glob("scripts/v51/*.py") + glob.glob("scripts/guard/*")))
    ck = {p: sha(p) for p in ("results/phase_5_5b/models/ctl/C_all/model.pt", "results/phase_5_5b/models/ctl/C_all/metrics.json", "results/phase_5_5b/models/pc_face_flip/model.pt",
                              "results/phase_5_5/wm/models/Bcomb2_all/model.pt" if Path("results/phase_5_5/wm/models/Bcomb2_all/model.pt").exists() else "results/phase_5_5b/models/pc_face/model.pt",
                              "results/phase_5_5b/data/grid_pool.pt", "results/phase_5_5b/data/pc_cache.pt") if Path(p).exists()}
    src = sorted(glob.glob("src/**/*.py", recursive=True))
    return dict(created=time.strftime("%Y-%m-%d %H:%M:%S %Z"), git_head=subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
                git_dirty_files=len(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.splitlines()),
                scripts={f: sha(f) for f in files}, src_tree_sha=hashlib.sha256("".join(f + sha(f) for f in src).encode()).hexdigest()[:16], n_src_files=len(src), checkpoints=ck,
                c_all=dict(model="results/phase_5_5b/models/ctl/C_all", spec="pc55b:results/phase_5_5b/models/ctl/C_all", recipe="scripts/v55b/ctl55b.py --tag C_all --face-src old,T1flip,edge,refine --rest-src old,T1flip,edge,refine --n 0 --face-frac 0.25 (3 members, 6000 steps, bs 256, lr 3e-4, seed 0)"))


if __name__ == "__main__":
    sp = OUT / "splits56.json"
    if sp.exists():
        print("splits56.json exists (frozen); not rewritten")
    else:
        atomic(sp, dict(created=time.strftime("%Y-%m-%d %H:%M:%S %Z"), screen56=screen(), conf56=conf(), dev55="roots 200-223 x 3 tasks (historical development; tuned on)",
                        placement_panel="results/phase_5_5b/data/panel_starts (ids 5000200-5000247; shares the refinement-state sampler with part of C_all's training data)"))
    atomic(OUT / "snapshot56.json", snapshot()); print(json.dumps(json.loads(sp.read_text()), indent=1)[:3000])
