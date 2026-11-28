"""Phase 3.11 closed-loop evaluation in the common scene (scene311: finite table with the reachable edge, decomposed object AND tool collision;
edge-aware planning costs installed for every arm, phase310/edge310aware). The hybrid loop is Phase 3.10's run_hyb310 (frozen MPC36 local
planner + route step + orientation-first staging, same success gate, safety monitor and record schema) with, per controller
(docs/cross_effector_wm_3_11/CONTROLLERS_311.json):
  planner311 = false  the anchor's route step (Planner310: old pool, L2 Macro38) -> historical anchor port;
  planner311 = true   phase311/plan311.Planner311 (pool old|new, edge on|off, L2 Macro311 or none, L1 imagination with v311 executors);
  hybrid.route        learned | flat (L1 only, no L2, no uncertainty gate) | oracle (PRIVILEGED same-pool simulator outcomes);
  hybrid.chunk        maximum ticks a route primitive runs before MPC36 resumes.
Episode cap: the trial's cap_ticks (a deterministic function of the initial task, frozen in the manifest; identical for every arm) unless
--max-actions is given. Every record adds arm / cap / scene provenance and the route pool statistics. Records are atomic; existing records are
skipped (resume = rerun the same command). The tool grasp is the trial's (no grasp optimisation in Phase 3.11 controller evaluation).
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \
    python scripts/v311/eval311.py --ctrl anchor311 --manifest docs/cross_effector_wm_3_11/MANIFEST_311_dev.json --ids <id> ... --out results/phase_3_11/eval/dev/anchor311"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v310")
from opportunistic_play.phase311 import scene311 as S
S.install()
import eval310 as E
from opportunistic_play.phase310 import edge310aware
edge310aware.install()
from opportunistic_play.phase311.plan311 import Planner311

D = Path("docs/cross_effector_wm_3_11"); C311 = json.loads((D / "CONTROLLERS_311.json").read_text()); CUR = {}
_mk = E.make_rigid_env


def make_env311(tool, T_GT, grasp_width=0.02, tool_collision="hull", **kw):
    return _mk(tool, T_GT, grasp_width=grasp_width, tool_collision=S.CFG["scene"]["tool_collision"], coacd_threshold=S.CFG["scene"]["tool_coacd_threshold"], **kw)


def planner_factory(*a, **kw):
    cls = Planner311 if CUR["spec"].get("planner311") else E.Planner310_orig
    pl = cls(*a, **kw); CUR["pl"] = pl; return pl


_aj = E.atomic_json


def atomic_json311(obj, f):
    pl = CUR.get("pl"); extra = dict(arm=CUR["spec"]["name"], phase="3.11", cap_ticks=CUR.get("cap"), scene311=dict(edge_y=S.CFG["scene"]["edge_y_m"], tool_collision=S.CFG["scene"]["tool_collision"], object_collision=os.environ.get("OPLAY_OBJ_COLLISION"), cfg=S.CFG["version"]),
                                      controller311=CUR["spec"], pool_stats=(getattr(pl, "pool_stats", None) or [])[:200] if pl is not None else None, t60_success=None)
    if isinstance(obj, dict) and obj.get("t_success") is not None:
        extra["t60_success"] = bool(obj["t_success"] <= 600)
    elif isinstance(obj, dict):
        extra["t60_success"] = False
    return _aj(dict(obj, **extra) if isinstance(obj, dict) else obj, f)


E.make_rigid_env = make_env311; E.Planner310_orig = E.Planner310; E.Planner310 = planner_factory; E.atomic_json = atomic_json311


def load_models(spec):
    from opportunistic_play.models.wm28 import load_any
    wm = load_any(spec["wm"]); wm36 = wm if spec.get("wm36") in (None, spec["wm"]) else load_any(spec["wm36"]); l2 = feat = None
    if spec.get("l2"):
        from opportunistic_play.phase38.macro38 import FeatWM, Macro38
        feat = FeatWM("results/phase_3_6/models/w36_G", "cpu")
        if spec.get("l2_kind") == "311":
            from opportunistic_play.phase311.macro311 import Macro311
            l2 = Macro311.load(Path(spec["l2"]), feat, "cpu")
        else:
            l2 = Macro38.load(Path("results/phase_3_8/models") / f"l2_{spec['l2']}", feat, "cpu")
    return wm, wm36, l2, feat


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True); ap.add_argument("--manifest", required=True); ap.add_argument("--ids", nargs="*", default=[]); ap.add_argument("--ids-file", default=None); ap.add_argument("--max-actions", type=int, default=None); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", required=True); a = ap.parse_args()
    assert E.object_collision_mode() == "decomp"
    man = json.loads(Path(a.manifest).read_text()); T = {t["id"]: t for t in man["trials"]}
    for t in man["trials"]:
        E.E38.TRIALS[t["id"]] = t
    ids = list(a.ids) + ([l.strip() for l in open(a.ids_file) if l.strip()] if a.ids_file else []); spec = dict(C311[a.ctrl], name=a.ctrl); CUR["spec"] = spec; out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    wm, wm36, l2, feat = load_models(spec)
    prov = dict(E.code_state(), manifest=a.manifest, manifest_sha=man.get("sha256"), controller_sha=hashlib.sha256(json.dumps(C311[a.ctrl], sort_keys=True).encode()).hexdigest()[:16], wm_sha=E.sha_file(Path(spec["wm"]) / "ensemble.pt"), wm36_sha=E.sha_file(Path(spec.get("wm36") or spec["wm"]) / "ensemble.pt"),
                l2_sha=(E.sha_file(Path(spec["l2"]) / "model.pt") if spec.get("l2_kind") == "311" else E.sha_file(Path("results/phase_3_8/models") / f"l2_{spec['l2']}" / "model.pt")) if spec.get("l2") else None, executor=E.PRIMS38_SHA, cmd=" ".join(sys.argv), host_pid=os.getpid())
    for i in ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        t = dict(T[i]); cap = int(a.max_actions or t.get("cap_ticks", 600)); CUR["cap"] = cap; CUR["pl"] = None
        E.run_hyb310(t, spec, wm36, wm, l2, feat, cap, a.seed, f, prov)


if __name__ == "__main__":
    main()
