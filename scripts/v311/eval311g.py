"""Phase 3.11 development evaluator (self-improvement loop, ITERATION_311.md): scripts/v311/eval311.py unchanged (loaded as a module, its main()
runs as is) plus (1) the development controllers of docs/cross_effector_wm_3_11/CONTROLLERS_311_dev.json merged into its controller table
(the frozen CONTROLLERS_311.json is not modified), (2) the boundary guard hook (phase311/guard311.py; inactive unless a controller's
planner36 sets bguard) and (3) the targeted tipping candidates of S1-CL (phase311/tgt311.py; inactive unless a controller's planner sets
tgt). Used only on development panels (DEV311), never on FINAL311.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v311/eval311g.py --ctrl anchor311_bg --manifest docs/cross_effector_wm_3_11/MANIFEST_311_dev.json --seed 0 --out results/phase_3_11/eval/dev/anchor311_bg --ids ..."""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v311"))
from opportunistic_play.phase311 import fix311, guard311, scene311, tgt311

guard311.install(scene311.CFG["scene"]["edge_y_m"]); tgt311.install(); fix311.install()   # fix311: edge-flip a_w crash in L1 imagination (development runs only)
_s = importlib.util.spec_from_file_location("eval311", ROOT / "scripts/v311/eval311.py"); E311 = importlib.util.module_from_spec(_s); _s.loader.exec_module(E311)
DEV = json.loads((ROOT / "docs/cross_effector_wm_3_11/CONTROLLERS_311_dev.json").read_text())
for k, v in DEV.items():
    if not k.startswith("_"):
        assert k not in E311.C311, f"development controller {k} shadows a frozen controller"
        E311.C311[k] = v

_load311 = E311.load_models


def load_models_g(spec):
    """eval311.load_models plus the development L2 kind '311m' (contact-mode-conditioned macro model wrapped as an expected-cost ensemble,
    phase311/l2mode_adapter.py)."""
    if spec.get("l2_kind") != "311m":
        return _load311(spec)
    from opportunistic_play.models.wm28 import load_any
    from opportunistic_play.phase38.macro38 import FeatWM
    from opportunistic_play.phase311.l2mode_adapter import ModeEnsembleL2
    from opportunistic_play.phase311.macro311m import Macro311M
    wm = load_any(spec["wm"]); wm36 = wm if spec.get("wm36") in (None, spec["wm"]) else load_any(spec["wm36"]); feat = FeatWM("results/phase_3_6/models/w36_G", "cpu")
    l2 = ModeEnsembleL2(Macro311M.load(Path(spec["l2"]), feat, "cpu"), int(spec.get("n_per", 4))); return wm, wm36, l2, feat


E311.load_models = load_models_g
_aj311 = E311.E.atomic_json


def atomic_json_g(obj, f):
    """Adds the guard's per-trial counters (MPC36 calls with the guard enabled, calls near a boundary, proposals rejected, fallbacks) and the
    S1-CL counters (route-pool calls, calls needing a support change, targeted candidates added / rejected by the entry and kinematic filter,
    second-level additions, route choices that picked a targeted candidate)."""
    if isinstance(obj, dict) and obj.get("success") is not None:
        spec = E311.CUR.get("spec") or {}
        obj = dict(obj, bguard=dict(guard311.TRIAL, enabled=bool(spec.get("planner36", {}).get("bguard"))), tgt311=dict(tgt311.TRIAL, enabled=bool(spec.get("planner", {}).get("tgt")), version=tgt311.TGT311_VERSION), fix311=fix311.FIX311_VERSION)
        for T in (guard311.TRIAL, tgt311.TRIAL):
            for k in T:
                T[k] = 0
    return _aj311(obj, f)


E311.E.atomic_json = atomic_json_g

if __name__ == "__main__":
    argv = " ".join(sys.argv)
    if "MANIFEST_311_final" in argv:
        # single exception (2026-11-18, RESULTS_311 §7 'Evaluator crash'): POST-HOC sensitivity rerun of FINAL311 trials on which the frozen
        # evaluator crashed -- a FROZEN controller (CONTROLLERS_311.json), output only under eval/final_fix/, development flags off; the only
        # difference from eval311.py is fix311 (identical behaviour wherever the frozen code did not crash)
        ctrl = sys.argv[sys.argv.index("--ctrl") + 1]; out = sys.argv[sys.argv.index("--out") + 1]
        frozen = json.load(open("docs/cross_effector_wm_3_11/CONTROLLERS_311.json"))
        assert "/eval/final_fix/" in out and ctrl in frozen and not frozen[ctrl].get("planner", {}).get("tgt") and not frozen[ctrl].get("planner36", {}).get("bguard"), "development evaluator: never on FINAL311 (except the crash-fix sensitivity rerun)"
    E311.main()
