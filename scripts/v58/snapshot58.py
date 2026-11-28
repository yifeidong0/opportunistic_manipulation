"""Phase 5.8 step 1 (EXECUTION_58 §6.1): snapshot of the Phase 5.7 state every 5.8 comparison builds on: code hashes (scripts v55 / v55b / v56 / v57,
src/opportunistic_play), reference checkpoints (C_all, DIT_a, J5, J5g, DIT_J5, per-combination P_*), root manifests (splits, Conf57, geo roots), the
Ours 5.6 controller flags and the success / loss / support-face criteria as recorded in a reference trial record. Read-only on everything it hashes.
  python3 scripts/v58/snapshot58.py   -> results/phase_5_8/manifests/snapshot58.json (atomic; refuses to overwrite)"""
import glob, hashlib, json, os, subprocess, time
from pathlib import Path

OUT = Path("results/phase_5_8/manifests/snapshot58.json")


def sha(p, n=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:n] if n else h.hexdigest()


def tree(globs):
    return {f: sha(f, 16) for g in globs for f in sorted(glob.glob(g, recursive=True)) if os.path.isfile(f) and "__pycache__" not in f}


if __name__ == "__main__":
    assert not OUT.exists(), f"{OUT} exists (snapshot is immutable)"
    ref = json.loads(Path("results/phase_5_7/eval/geox/a_B2_flat/repose/J5/root_200.json").read_text())
    S = dict(created=time.strftime("%Y-%m-%d %H:%M %Z"), git_head=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
             git_dirty_files=len(subprocess.check_output(["git", "status", "--porcelain"], text=True).splitlines()),
             code=tree(["scripts/v55/*.py", "scripts/v55b/*.py", "scripts/v56/*.py", "scripts/v56/*.sh", "scripts/v57/*.py", "scripts/v57/*.sh", "src/opportunistic_play/**/*.py"]),
             checkpoints={m: {f: sha(f, 16) for f in sorted(glob.glob(m + "/*")) if f.endswith((".pt", ".json"))} for m in
                          ["results/phase_5_5b/models/ctl/C_all", "results/phase_5_7/models/DIT_a"] + sorted(glob.glob("results/phase_5_7/models/geo/[A-Z]*"))},
             roots={f: sha(f, 16) for f in ["results/phase_5_7/manifests/splits57.json", "docs/cross_effector_wm_5_7/ASSETS_57.json", "docs/cross_object_2_8b/SPLIT_V3.json"] if os.path.exists(f)},
             used_roots=dict(dev55="Dev55 (results/phase_5_5/eval/dev55; development set, used for selection since 5.5)", conf56="600-623", conf56b="624-647", conf57="648-671",
                             geo="200-207 (Phase 5.7 combinations a-f; privileged + learned evaluation)", geo_train="1000+ / 1500+ (Phase 5.7 cross-category teacher data)"),
             controller=dict(name="Ours 5.6 at the original budget", flags="--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2",
                             env="P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1",
                             runner_block="scripts/v56/mpc56x.py (q56.sh)", runner_geo="scripts/v57/mpc57s.py / mpc57sd.py (q57s.sh / q57sd.sh)"),
             criteria=dict(success_rule=ref.get("success_rule"), loss_rule=ref.get("loss_rule"), hold_ticks=ref.get("hold_ticks"), exec_protocol=ref.get("exec_protocol"), goal_rule=ref.get("goal_rule"), pool_rule=ref.get("pool_rule"), cost=ref.get("cost"), limit=ref.get("limit")),
             references_57=dict(conf57={"Ours56_D24": "55/72 (3 lost)", "D_DIT_a": "59/72 (3 lost)", "D_Hs": "57/72", "P_nohinge": "54/72", "D_S_teacher": "55/72"},
                                geo_a_to_e={"J5": "83/120 (6 lost)", "DIT_J5": "92/120 (11 lost)", "P_<combo>": "84/120 (6 lost)", "J5g": "83/120 (5 lost)", "Z_Call": "74/120 (13 lost)", "O_geo": "103/120 (1 lost)"},
                                geo_f={"J5": "19/24", "DIT_J5": "19/24", "O_geo": "24/24"}))
    OUT.parent.mkdir(parents=True, exist_ok=True); tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(S, indent=1, default=str)); os.replace(tmp, OUT)
    print("SNAPSHOT58", len(S["code"]), "code files,", sum(len(v) for v in S["checkpoints"].values()), "checkpoint files")
