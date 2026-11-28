"""Phase 4.1 closed-loop evaluation (Gate D / E): the frozen Phase 3.11 evaluator (scripts/v311/eval311g.py, loaded as a module, untouched)
with the Phase 4.1 arms of docs/cross_effector_wm_4_1/CONTROLLERS_41.json merged in. For arms with a `dit` checkpoint the local planner's world
model is phase41/ditwm41.DiTWM41 (the anchor's L1 stays for the route step; a per-tick hook on the environment's `measure` feeds the DiT's
contact history), exactly as scripts/v312/eval312.py did for Phase 3.12. Output only under results/phase_4_1/eval/. Resume = rerun.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v41/eval41.py --ctrl ditmpc41_A7_p --manifest docs/cross_effector_wm_3_11/MANIFEST_311_final.json --seed 0 --out results/phase_4_1/eval/gateD/ditmpc41_A7_p --ids ..."""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v311")); sys.path.insert(0, str(ROOT / "scripts/v310"))
argv = sys.argv; ctrl = argv[argv.index("--ctrl") + 1]; out = argv[argv.index("--out") + 1]
C = json.loads((ROOT / "docs/cross_effector_wm_4_1/CONTROLLERS_41.json").read_text()); assert ctrl in C and not ctrl.startswith("_") and "/phase_4_1/eval/" in out, "Phase 4.1 arms only, output under results/phase_4_1/eval/"
_s = importlib.util.spec_from_file_location("eval311g_mod", ROOT / "scripts/v311/eval311g.py"); G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G); E311 = G.E311
for k, v in C.items():
    if not k.startswith("_"):
        assert k not in E311.C311, f"{k} shadows a frozen controller"; E311.C311[k] = v
spec = C[ctrl]; CUR = {}
if spec.get("dit"):
    from opportunistic_play.phase41.ditwm41 import DiTWM41
    _load = E311.load_models

    def load_models41(sp):
        wm, _, l2, feat = _load(dict(sp, wm36=sp["wm"]))
        wm36 = DiTWM41(sp["dit"], dev="cpu", n_samples=int(sp.get("dit_samples", 8)), steps=int(sp.get("dit_steps", 10)), seed=int(sp.get("dit_seed", 0)), edge_y=float(E311.S.CFG["scene"]["edge_y_m"]), use_hist=bool(sp.get("dit_hist", True)), cond=sp.get("dit_cond", "pred"))
        CUR["wm36"] = wm36; print(f"[eval41] DiTWM41 {sp['dit']} cfg {wm36.cfg} samples {wm36.n_members} steps {wm36.steps} params {wm36.dit.n_params() / 1e6:.2f} M", flush=True); return wm, wm36, l2, feat
    E311.load_models = load_models41
    from opportunistic_play.envs import physical_tool as PT
    _meas = PT.OPlayPhysToolEnv.measure

    def measure41(self):
        m = _meas(self); w = CUR.get("wm36")
        if w is not None:
            w.observe(m)
        return m
    PT.OPlayPhysToolEnv.measure = measure41
    _aj = E311.E.atomic_json

    def atomic_json41(obj, f):
        w = CUR.get("wm36")
        if isinstance(obj, dict) and w is not None:
            obj = dict(obj, dit=dict(path=w.path, cfg=w.cfg, samples=w.n_members, steps=w.steps, cond=w.cond, rollout_calls=len(w.lat), rollout_ms_mean=(1000 * sum(w.lat) / len(w.lat)) if w.lat else None, rollout_ms_max=(1000 * max(w.lat)) if w.lat else None), phase="4.1"); w.lat = []
        return _aj(obj, f)
    E311.E.atomic_json = atomic_json41
E311.main()
