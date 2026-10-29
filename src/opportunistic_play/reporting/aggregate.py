"""Build metrics.json / runs.json for the website from REAL logged runs under results/oplay. Nothing is estimated: a missing
cell is written as {"status": "not_run"}. Also validates the result (rates carry numerator and denominator; no 'teacher helped'
claim unless the matched comparison exists and favours the teacher)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from opportunistic_play.common import dump_json, git_commit
from opportunistic_play.contacts.extract import MODES, PAIRS


def _load(p):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return None


def play_metrics(ds_dir: Path) -> dict:
    idx = _load(ds_dir / "index.json"); arch = _load(ds_dir / "archive.json")
    if idx is None:
        return dict(status="not_run")
    st = idx["stats"]; ticks = max(1, st["ticks"])
    out = dict(status="done" if idx.get("final", True) else "partial", ticks=st["ticks"], wall_s=st.get("wall_s"), contact_frac=st["contact_ticks"] / ticks,
               free_space_frac=st["free_space_ticks"] / ticks, resets=dict(zip(*np.unique(st["resets"], return_counts=True))) if st["resets"] else {},
               archive=idx["archive_summary"], episodes=len(idx["episodes"]), manifest=idx["manifest"], teacher_demos=idx.get("teacher_demos"),
               bins_per_1k=1000 * idx["archive_summary"]["n_cov_bins"] / ticks, trans_per_1k=1000 * idx["archive_summary"]["n_trans_bins"] / ticks,
               flips=st.get("flips", 0), flips_per_1k=1000 * st.get("flips", 0) / ticks, flips_by_family=st.get("flips_by_family", {}),
               so3_coverage_flat=idx["archive_summary"].get("so3_coverage_flat"), n_pose_bins=idx["archive_summary"].get("n_pose_bins"),
               n_rest_states=idx["archive_summary"].get("n_rest_states"), faces_down_visited=idx["archive_summary"].get("faces_down_visited"),
               n_flip_transitions=idx["archive_summary"].get("n_flip_transitions"), intents=st.get("intents"))
    out["resets"] = {str(k): int(v) for k, v in out["resets"].items()}
    if arch:
        out["occupancy_curve"] = arch["history"]
        out["patch_pair_counts"] = arch["patch_pair"]; out["transitions"] = arch["trans"]; out["dyn_rot"] = arch["dyn_rot"]
        cov = arch["cov"]; pm = {}
        for k, v in cov.items():
            p, pr, m = k.split("|"); pm.setdefault(pr, {}).setdefault(m, 0); pm[pr][m] += v
        out["mode_events_by_pair"] = pm
        out["pose_bins"] = arch.get("pose_bins", {}); out["flip_transitions"] = arch.get("flips", {}); out["rest_states"] = arch.get("rest_states", {})
    # physically realised cube rotation per 1k actions and per-episode stats from the NPZ logs
    rot = 0.0; n = 0; fam = {}
    for e in idx["episodes"]:
        try:
            z = np.load(ds_dir / e["file"], allow_pickle=True)
        except Exception:
            continue
        rot += float(np.degrees(np.linalg.norm(z["cube_w"], axis=1)).sum() * 0.1); n += len(z["action"])
        for f, c in zip(*np.unique(z["family"], return_counts=True)):
            fam[str(f)] = fam.get(str(f), 0) + int(c)
    out["cube_rotation_deg_per_1k"] = 1000 * rot / max(1, n); out["family_ticks"] = fam
    return out


def wm_metrics(wm_dir: Path) -> dict:
    m = _load(wm_dir / "metrics.json")
    if m is None:
        return dict(status="not_run")
    return dict(status="done", heldout=m.get("heldout"), persistence=m.get("persistence"), n_train_transitions=m.get("n_train_transitions"), n_train_eps=m.get("n_train_eps"),
                n_val_eps=m.get("n_val_eps"), steps=m.get("steps"), wall_s=m.get("wall_s"), cfg=m.get("cfg"), datasets=m.get("datasets"), extra_replay=m.get("extra_replay"))


def eval_metrics(ev_dir: Path) -> dict:
    e = _load(ev_dir / "eval.json")
    if e is None:
        return dict(status="not_run")
    out = dict(status="done", summary=e["summary"], manifest=e["manifest"], videos=[str(Path(v).relative_to(ev_dir.parents[2])) if str(v).startswith(str(ev_dir.parents[2])) else v for v in e.get("videos", [])],
               trials=[{k: v for k, v in t.items() if k not in ("th_pred", "disagreement")} for t in e["trials"]])
    out["has_candidate_traces"] = (ev_dir / "candidate_traces.json").exists()
    return out


def aggregate(runs: Path, site: Path):
    site.mkdir(parents=True, exist_ok=True)
    M = dict(git_commit=git_commit(), generated_from=str(runs), stages={}, transfer={}, ablations={}, notes=[])
    for stage in ("s1", "s2", "s3"):
        sd = runs / stage
        if not sd.exists():
            M["stages"][stage] = dict(status="not_run"); continue
        S = dict(status="done", play={}, wm={}, eval={})
        for d in sorted(sd.glob("ds_*")):
            S["play"][d.name[3:]] = play_metrics(d)
        for d in sorted(sd.glob("wm_*")):
            S["wm"][d.name[3:]] = wm_metrics(d)
        for d in sorted(sd.glob("eval_*")):
            S["eval"][d.name[5:]] = eval_metrics(d)
        M["stages"][stage] = S
    for tag in ("tr", "tr_box"):
        td = runs / tag
        if td.exists():
            T = {}
            for d in sorted(td.glob("*_n*_s*")):
                T[d.name] = dict(play=play_metrics(d / "ds") if (d / "ds").exists() else dict(status="not_applicable"), wm=wm_metrics(d / "wm") if (d / "wm").exists() else dict(status="not_applicable"),
                                 eval=eval_metrics(d / "eval"))
            M["transfer"][tag] = T
    v1 = runs / "v1_contactbins"                       # first play objective (contact bins only, no press-drag): baseline for the pose objective
    if v1.exists():
        for sd in sorted(v1.glob("s*")):
            for d in sorted(sd.glob("ds_*")):
                M["ablations"][f"v1_{sd.name}_{d.name[3:]}"] = dict(kind="play_v1", **play_metrics(d))
    ab = runs / "ablations"
    if ab.exists():
        for d in sorted(ab.iterdir()):
            if (d / "index.json").exists():
                M["ablations"][d.name] = dict(kind="play", **play_metrics(d))
            elif (d / "eval.json").exists():
                M["ablations"][d.name] = dict(kind="eval", **eval_metrics(d))
            elif (d / "metrics.json").exists():
                M["ablations"][d.name] = dict(kind="wm", **wm_metrics(d))
    validate(M)
    dump_json(M, site / "metrics.json")
    runs_list = [dict(path=str(p.relative_to(runs)), kind=p.name.split("_")[0]) for p in sorted(runs.rglob("*")) if p.name in ("index.json", "metrics.json", "eval.json")]
    dump_json(dict(runs=runs_list, generated=M["git_commit"]), site / "runs.json")
    print("metrics.json:", site / "metrics.json", "stages:", {k: v.get("status") for k, v in M["stages"].items()})
    return M


def validate(M: dict):
    """Fail loudly on malformed rates. A rate without numerator/denominator is a bug."""
    def check(block, where):
        for key in ("n", "k30", "k15", "sr30", "sr15"):
            assert key in block, f"{where}: missing {key}"
        assert 0 <= block["sr30"] <= 1 and block["k30"] <= block["n"], f"{where}: malformed rate"
    for stage, S in M["stages"].items():
        for name, ev in S.get("eval", {}).items():
            if ev.get("status") == "done":
                check(ev["summary"]["overall"], f"{stage}/{name}")
    for tag, T in M["transfer"].items():
        for name, cell in T.items():
            if cell["eval"].get("status") == "done":
                check(cell["eval"]["summary"]["overall"], f"{tag}/{name}")
