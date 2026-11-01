"""Command-line entry points (see docs/opportunistic_play/RUN_LOG.md for the exact commands that produced the results).

  python -m opportunistic_play.cli inspect
  python -m opportunistic_play.cli smoke --config src/opportunistic_play/configs/stage1_jaw.yaml
  python -m opportunistic_play.cli collect --config CFG --effector jaw --fixture no_step --teacher none --seed 0 --steps 2000 --out DIR
  python -m opportunistic_play.cli train-wm --dataset DIR [DIR ...] --out DIR --seed 0 [--steps N] [--no-contact] [--id-onehot] [--replay DIR]
  python -m opportunistic_play.cli eval-mpc --checkpoint DIR --effector jaw --fixture no_step --archive DIR/archive.json --eval-seeds 10 --out DIR
  python -m opportunistic_play.cli stage2 --config CFG [--smoke]      (prints the job list; jobs run via scripts/guard)
  python -m opportunistic_play.cli transfer --source jaw --target apple --fixture no_step --budgets 0,1000,2500,5000
  python -m opportunistic_play.cli aggregate --runs results/oplay --site artifacts/opportunistic-play/data
  python -m opportunistic_play.cli viewer --effector apple --fixture step        (interactive SAPIEN window, keyboard teleop)
  python -m opportunistic_play.cli wm-rollout --checkpoint DIR --dataset DIR --episode 0 --t0 20 --out DIR
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from opportunistic_play.common import CONFIGS, RESULTS, SITE, dump_json, load_config, manifest


def cmd_inspect(a):
    import sapien, torch
    from opportunistic_play.envs.effectors import EFFECTOR_IDS, EffectorGeometry, YCB_MODELS
    print(json.dumps(manifest({}), indent=1))
    for e in EFFECTOR_IDS:
        print(e, json.dumps(EffectorGeometry(e).summary(), default=str)[:400])
    print("YCB models dir:", YCB_MODELS, "exists:", YCB_MODELS.exists())
    from opportunistic_play.contacts.teacher_prior import DEXCANVAS, DEFAULT_TRAJS
    print("teacher records:", [(t, (DEXCANVAS / t / "teacher_record.json").exists()) for t in DEFAULT_TRAJS])


def _object_override(cfg, a):
    """--object box:0.057 | box:0.05,0.07,0.05 | mesh:061_foam_brick overrides the config's object; --fixtures JSON overrides fixtures."""
    if getattr(a, "object", None):
        kind, _, arg = a.object.partition(":")
        if kind == "box":
            sz = [float(x) for x in arg.split(",")] if arg else [0.057]; sz = sz * 3 if len(sz) == 1 else sz
            cfg["object"] = dict(kind="box", size=sz, mass=cfg.get("object", {}).get("mass", 0.1), name="box_%dx%dx%d" % tuple(int(round(1000 * v)) for v in sz))
        elif kind == "split":                                                # Phase 2.8: frozen object with its physically screened stable poses
            from opportunistic_play.common import split_file
            sp = json.loads(split_file().read_text()); base, _, sc = arg.partition("@")
            cfg["object"] = dict(kind="mesh", asset=base, name=arg, stable=sp["objects"][base]["poses"]) if not sc else dict(kind="mesh", asset=base, name=arg, scale=[float(v) for v in sc.split(",")])    # a stretched training object: new geometry for the world model, never a benchmark target
        else:
            cfg["object"] = dict(kind="mesh", asset=arg, name=arg)
    if getattr(a, "fixtures", None):
        cfg["fixture_boxes"] = json.loads(a.fixtures)
    return cfg


def cmd_collect(a):
    from opportunistic_play.contacts.archive import ContactArchive
    from opportunistic_play.play.collector import PlayCollector
    cfg = _object_override(load_config(a.config), a)
    out = Path(a.out) if a.out else RESULTS / "datasets" / f"{a.effector}_{a.fixture}_{a.teacher}_{a.policy}_s{a.seed}"
    init_archive = None
    if a.init_archive:
        from opportunistic_play.objects import ObjectModel
        init_archive = ContactArchive.from_dict(json.loads(Path(a.init_archive).read_text()), semantic_only=True, obj=ObjectModel.from_spec(cfg.get("object")) if cfg.get("object") else None)
    init_wm = None
    if a.init_wm:
        from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
        init_wm = EnsembleWorldModel.load(a.init_wm)
    init_library = None
    if getattr(a, "init_library", None):
        from opportunistic_play.objects import ObjectModel
        from opportunistic_play.play.effect_library import EffectLibrary
        init_library = EffectLibrary.load_many(a.init_library, ObjectModel.from_spec(cfg.get("object")))
    c = PlayCollector(cfg, a.effector, a.fixture, a.teacher, a.seed, out, a.steps, policy=a.policy, init_archive=init_archive, init_wm=init_wm,
                      render_every=a.video_every, video_episodes=a.video_episodes, wm_refit_every=a.wm_refit_every, wm_refit_steps=a.wm_refit_steps, init_library=init_library)
    c.run()
    print("dataset:", out)


def cmd_train(a):
    from opportunistic_play.models.trainer import train
    cfg = load_config(a.config) if a.config else {}
    w = cfg.get("wm", {})
    eff_ids = a.effectors.split(",") if a.effectors else None
    train([Path(d) for d in a.dataset], Path(a.out), steps=a.steps or w.get("steps", 3000), batch=w.get("batch", 512), unroll_k=a.unroll_k if a.unroll_k is not None else w.get("unroll_k", 5),
          seed=a.seed, n_members=w.get("n_members", 5), no_contact=a.no_contact, id_onehot=a.id_onehot, extra_replay_dirs=[Path(d) for d in a.replay],
          width=w.get("width", 256), depth=w.get("depth", 3), init=(None if not a.init else __import__("opportunistic_play.models.ensemble_world_model", fromlist=["EnsembleWorldModel"]).EnsembleWorldModel.load(a.init)),
          cond_mode=a.cond_mode, effector_ids=eff_ids, cond_object=bool(getattr(a, "cond_object", False)))
    print("model:", a.out)


def cmd_eval(a):
    from opportunistic_play.contacts.archive import ContactArchive
    from opportunistic_play.planning.evaluation import run_eval
    cfg = _object_override(load_config(a.config) if a.config else {}, a)
    wm = None
    if a.policy in ("cem", "play_mpc", "skill_model", "skill_hybrid"):
        if a.persistence:
            from opportunistic_play.models.ensemble_world_model import PersistenceModel
            wm = PersistenceModel()
        else:
            from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
            wm = EnsembleWorldModel.load(a.checkpoint)
    archive = None
    if a.archive:
        from opportunistic_play.objects import ObjectModel
        archive = ContactArchive.from_dict(json.loads(Path(a.archive).read_text()), obj=ObjectModel.from_spec(cfg.get("object")) if cfg.get("object") else None)
    pc = dict(cfg.get("mpc", {})); pc.pop("max_episode_actions", None)
    if a.horizon:
        pc["horizon"] = a.horizon
    if a.candidates:
        pc["candidates"] = a.candidates
    if getattr(a, "planner_json", None):
        cfg["skill_mpc"] = dict(cfg.get("skill_mpc", {}), **json.loads(a.planner_json))      # Phase 2.1 planner ablations
    library = None
    if getattr(a, "library", None):
        from opportunistic_play.objects import ObjectModel
        from opportunistic_play.play.effect_library import EffectLibrary
        library = EffectLibrary.load_many(a.library, ObjectModel.from_spec(cfg.get("object")))
    run_eval(a.effector, a.fixture, a.out, wm=wm, archive=archive, policy=a.policy, n_starts=a.eval_seeds, max_actions=a.max_actions or cfg.get("mpc", {}).get("max_episode_actions", 150),
             cfg=cfg, seed=a.seed, video_every=a.video_every, step_spec=cfg.get("step_spec"), planner_cfg=pc, label=a.label, record_candidates_trials=a.record_trials,
             object_spec=cfg.get("object"), fixtures=cfg.get("fixture_boxes"), library=library, goals=a.goals)


def cmd_smoke(a):
    """Tiny end-to-end run: 300 ticks of play, a 150-step WM fit, a 2-start MPC evaluation (20 actions). Checks plumbing, not science."""
    import subprocess
    cfg = load_config(a.config); out = RESULTS / "smoke"; out.mkdir(parents=True, exist_ok=True)
    py = [sys.executable, "-m", "opportunistic_play.cli"]
    ds = out / "ds_jaw"; mdl = out / "wm_jaw"; ev = out / "eval_jaw"
    subprocess.run(py + ["collect", "--config", a.config, "--effector", "jaw", "--fixture", "no_step", "--teacher", "none", "--seed", "0", "--steps", "300", "--out", str(ds), "--wm-refit-every", "0"], check=True)
    subprocess.run(py + ["train-wm", "--dataset", str(ds), "--out", str(mdl), "--seed", "0", "--steps", "150", "--unroll-k", "3"], check=True)
    subprocess.run(py + ["eval-mpc", "--checkpoint", str(mdl), "--effector", "jaw", "--fixture", "no_step", "--archive", str(ds / "archive.json"), "--eval-seeds", "1", "--max-actions", "20", "--out", str(ev), "--candidates", "32"], check=True)
    print("smoke OK:", out)


def cmd_jobs(a, substage):
    """Print the guarded job lines for a substage (collect per condition, WMs, evals); writes jobs/oplay_stageN.txt."""
    cfg = load_config(a.config); lines = []
    budget = 600 if a.smoke else cfg["play_budget_ticks"]
    tag = f"s{substage}{'_smoke' if a.smoke else ''}"
    for e in cfg["effectors"]:
        for f in cfg["fixtures"]:
            name = f"op_{tag}_col_{e}_{f}"
            lines.append(f"{name} 3G -- python -m opportunistic_play.cli collect --config {a.config} --effector {e} --fixture {f} --teacher {cfg['teacher']} --seed 0 --steps {budget} "
                         f"--out results/oplay/{tag}/ds_{e}_{f} --video-every 5")
    jf = Path("jobs") / f"oplay_{tag}.txt"; jf.write_text("\n".join(lines) + "\n")
    print("\n".join(lines)); print("->", jf)


def cmd_transfer(a):
    from opportunistic_play.transfer.sample_efficiency import write_jobs
    write_jobs(a.source, a.target, a.fixture, [int(b) for b in a.budgets.split(",")], a.config, a.tag, a.seeds)


def cmd_aggregate(a):
    from opportunistic_play.reporting.aggregate import aggregate
    aggregate(Path(a.runs), Path(a.site))


def cmd_viewer(a):
    from opportunistic_play.reporting.viewer import run_viewer
    run_viewer(a.effector, a.fixture, a.config, checkpoint=a.checkpoint, archive=a.archive, policy=a.policy)


def cmd_wm_rollout(a):
    from opportunistic_play.reporting.wm_rollout import wm_rollout_episode
    wm_rollout_episode(a.checkpoint, a.dataset, a.episode, a.t0, a.horizon, Path(a.out), video=a.video)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="opportunistic_play"); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("inspect").set_defaults(fn=cmd_inspect)
    p = sub.add_parser("smoke"); p.add_argument("--config", default=str(CONFIGS / "stage1_jaw.yaml")); p.set_defaults(fn=cmd_smoke)
    p = sub.add_parser("collect"); p.add_argument("--config", required=True); p.add_argument("--effector", required=True)
    p.add_argument("--fixture", default="no_step", choices=["no_step", "step"]); p.add_argument("--teacher", default="none", choices=["none", "contact_prior"])
    p.add_argument("--seed", type=int, default=0); p.add_argument("--steps", type=int, required=True); p.add_argument("--out", default=None)
    p.add_argument("--policy", default="contact_play", choices=["contact_play", "random_walk"]); p.add_argument("--init-archive", default=None); p.add_argument("--init-wm", default=None)
    p.add_argument("--video-every", type=int, default=0); p.add_argument("--video-episodes", type=int, default=4); p.add_argument("--wm-refit-every", type=int, default=2500); p.add_argument("--wm-refit-steps", type=int, default=300)
    p.add_argument("--object", default=None, help="box:0.057 | box:sx,sy,sz | mesh:<ycb id>"); p.add_argument("--fixtures", default=None, help="JSON list of box fixtures")
    p.add_argument("--init-library", nargs="*", default=None, help="effect_library.json files of earlier play (Phase 2.2 experience reuse)"); p.set_defaults(fn=cmd_collect)
    p = sub.add_parser("train-wm"); p.add_argument("--dataset", nargs="+", required=True); p.add_argument("--out", required=True); p.add_argument("--seed", type=int, default=0)
    p.add_argument("--steps", type=int, default=None); p.add_argument("--unroll-k", type=int, default=None); p.add_argument("--config", default=None); p.add_argument("--no-contact", action="store_true")
    p.add_argument("--id-onehot", action="store_true"); p.add_argument("--replay", nargs="*", default=[]); p.add_argument("--init", default=None)
    p.add_argument("--cond-object", action="store_true", help="Phase 2.7: cross-object model (per-object batches, hull descriptor input)")
    p.add_argument("--cond-mode", default="legacy", choices=["legacy", "local", "global", "both", "id"]); p.add_argument("--effectors", default=None, help="comma list of effector ids the model is indexed over (Phase 2)")
    p.set_defaults(fn=cmd_train)
    p = sub.add_parser("eval-mpc"); p.add_argument("--checkpoint", default=None); p.add_argument("--effector", required=True); p.add_argument("--fixture", default="no_step")
    p.add_argument("--archive", default=None); p.add_argument("--eval-seeds", type=int, default=10); p.add_argument("--out", required=True); p.add_argument("--config", default=None)
    p.add_argument("--policy", default="cem", choices=["cem", "play_mpc", "random", "static", "oracle", "skill_model", "skill_template", "skill_random", "skill_oracle", "skill_hybrid", "skill_sim"]); p.add_argument("--persistence", action="store_true"); p.add_argument("--seed", type=int, default=0)
    p.add_argument("--max-actions", type=int, default=None); p.add_argument("--video-every", type=int, default=0); p.add_argument("--horizon", type=int, default=None)
    p.add_argument("--candidates", type=int, default=None); p.add_argument("--label", default=None); p.add_argument("--record-trials", type=int, default=2)
    p.add_argument("--object", default=None); p.add_argument("--fixtures", default=None); p.add_argument("--planner-json", default=None)
    p.add_argument("--library", nargs="*", default=None, help="effect_library.json files (Phase 2.2 generic planner)")
    p.add_argument("--goals", default="standard", choices=["standard", "long", "all", "flip", "yaw"], help="long = flip180 and flip90+yaw90 (Phase 2.2 long-horizon cells)"); p.set_defaults(fn=cmd_eval)
    for n, s in (("stage2", 2), ("stage3", 3)):
        p = sub.add_parser(n); p.add_argument("--config", required=True); p.add_argument("--smoke", action="store_true"); p.set_defaults(fn=lambda a, s=s: cmd_jobs(a, s))
    p = sub.add_parser("transfer"); p.add_argument("--source", default="jaw"); p.add_argument("--target", default="apple"); p.add_argument("--fixture", default="no_step")
    p.add_argument("--budgets", default="0,1000,2500,5000"); p.add_argument("--config", default=str(CONFIGS / "stage2_three_effectors.yaml")); p.add_argument("--tag", default="tr")
    p.add_argument("--seeds", type=int, default=1); p.set_defaults(fn=cmd_transfer)
    p = sub.add_parser("aggregate"); p.add_argument("--runs", default=str(RESULTS)); p.add_argument("--site", default=str(SITE / "data")); p.set_defaults(fn=cmd_aggregate)
    p = sub.add_parser("viewer"); p.add_argument("--effector", default="jaw"); p.add_argument("--fixture", default="no_step"); p.add_argument("--config", default=str(CONFIGS / "stage3_step_factorial.yaml"))
    p.add_argument("--checkpoint", default=None); p.add_argument("--archive", default=None); p.add_argument("--policy", default="teleop", choices=["teleop", "play", "mpc"]); p.set_defaults(fn=cmd_viewer)
    p = sub.add_parser("wm-rollout"); p.add_argument("--checkpoint", required=True); p.add_argument("--dataset", required=True); p.add_argument("--episode", type=int, default=0)
    p.add_argument("--t0", type=int, default=10); p.add_argument("--horizon", type=int, default=15); p.add_argument("--out", required=True); p.add_argument("--video", action="store_true"); p.set_defaults(fn=cmd_wm_rollout)
    a = ap.parse_args(argv)
    try:
        import os, torch
        torch.set_num_threads(int(os.environ.get("OPLAY_THREADS", "3")))      # launch.sh sets OMP_NUM_THREADS=1; the ensemble benefits from a few threads
    except Exception:
        pass
    a.fn(a)


if __name__ == "__main__":
    main()
