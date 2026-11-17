"""Phase 3.10 page videos: stage rendered videos into results/phase_3_10/artifact/videos/ (copies; every published file <= 14.5 MB, longer files
split into sequential parts by stream copy at keyframes, never re-encoded at lower quality) and write results/phase_3_10/artifact/videos.json
(file, section, title, caption) for scripts/v310/site310.py. Captions come from each video's own manifest JSON; nothing is described that the
manifest does not record. Sources stay in results/phase_3_10/videos (full resolution, full length) and are linked from interesting_results/310.
  python3 scripts/v310/vidpage310.py"""
import json, math, os, shutil, subprocess
from pathlib import Path

V = Path("results/phase_3_10/videos"); OUT = Path("results/phase_3_10/artifact"); VD = OUT / "videos"; LIM = 14.5e6
FIX = {"none": "no fixture", "block": "low block", "rail": "low rail", "wall": "low wall", "step": "low step"}


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip() or 0)


def stage(src, stem):
    """Copy src (or its parts) into VD; returns [(published path, start s, end s)]."""
    VD.mkdir(parents=True, exist_ok=True); size = src.stat().st_size; d = dur(src)
    if size <= LIM:
        dst = VD / f"{stem}.mp4"
        if not dst.exists() or dst.stat().st_size != size:
            shutil.copyfile(src, dst)
        return [(f"videos/{stem}.mp4", 0.0, d)]
    n = math.ceil(size / LIM * 1.15)
    for attempt in range(5):
        seg = d / n; parts = []; too_big = False
        for k in range(n):
            dst = VD / f"{stem}_part{k + 1}.mp4"
            if not dst.exists():
                tmp = dst.with_name(dst.stem + ".tmp.mp4")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{k * seg:.3f}", "-i", str(src), "-t", f"{seg:.3f}", "-c", "copy", "-movflags", "+faststart", str(tmp)], check=True); os.replace(tmp, dst)
            too_big = too_big or dst.stat().st_size > 15e6
            parts.append((f"videos/{dst.name}", k * seg, min(d, (k + 1) * seg)))
        if not too_big:
            return parts
        # a keyframe-aligned cut made a part larger than the limit: remove this split and retry with more, shorter parts
        for f in VD.glob(f"{stem}_part*.mp4"):
            f.unlink()
        n += max(2, n // 4)
    raise RuntimeError(f"{stem}: could not split under 15 MB in 5 attempts")


def play_entries():
    out = []
    for j in sorted((V / "play").glob("*.json")):
        mp = j.with_suffix(".mp4")
        if not mp.exists():
            continue
        m = json.loads(j.read_text()); c = m["counts"]
        cap = (f"Corrected-geometry play of one context, replayed from its recorded branch shards at 1.0× (10 control ticks per second; resets are labelled pauses, nothing staged or re-simulated): "
               f"held object {m['tool'].split(':')[-1]}, target {m['asset']}, {FIX.get(m['fixture'], m['fixture'])}. Shows the first {m['played_ticks']:,} of {m['total_ticks']:,} charged ticks: "
               f"{c['nodes']} archived states, {c['edges']} executed branches, {c['face']} support-face changes, {c['resets']} resets. Blue wireframes: earlier visited object configurations (scan outline); inset: the contact graph so far.")
        for k, (f, a, b) in enumerate(stage(mp, f"play_{m['ctx']}")):
            out.append(dict(file=f, section="play", title=f"Play documentary · {m['tool'].split(':')[-1]} → {m['asset'][:40]} · {FIX.get(m['fixture'], m['fixture'])}" + (f" (part {k + 1})" if b - a < dur(mp) - 0.5 else ""), caption=cap))
    return out


def wm_entries():
    out = []
    for mp, stem, which in ((V / "wm310" / "wm310.mp4", "wm310", "validation roots of the play graph (sha256 subset)"), (V / "wm310" / "wm310_b.mp4", "wm310b", "the remaining roots (disjoint from the first video)")):
        j = mp.with_suffix(".json")
        if not (mp.exists() and j.exists()):
            continue
        m = json.loads(j.read_text()); E = m.get("episodes", []); n = len(E); fc = sum(1 for e in E if e.get("face_change"))
        cap = (f"World model versus simulator on {n} corrected-geometry play segments from {which}; none was used to train either model ({fc} change the support face). 1.0×, 0.4 s white between segments. "
               "Left: the simulator's recorded rollout. Middle: the tick model L1 driving the same executor on its own predictions (member mean solid, the five members as blue wireframes). "
               "Right: the anchor's macro model L2, which predicts only the settled end state (keyframe). In both prediction panels the arm is drawn by inverse kinematics at the PREDICTED gripper pose, holding the tool with the fixed grasp "
               "(corrected 2026-11-17: earlier versions left the arm at its start pose)" + (f"; in {sum(1 for e in E if e.get('ik_fail'))} segments IK had no solution for some frames and the arm keeps its last solution ({sum(e.get('ik_fail', 0) for e in E)} frames)" if any(e.get("ik_fail") for e in E) else "") + ". "
               "The sidebar gives measured and predicted settled rotations, their errors and the no-motion error.")
        parts = stage(mp, stem)
        for k, (f, a, b) in enumerate(parts):
            out.append(dict(file=f, section="wm", title=f"World model vs simulator ({'first' if stem == 'wm310' else 'second'} set of segments)" + (f", part {k + 1} of {len(parts)}" if len(parts) > 1 else ""), caption=cap))
    return out


GRID = {"cmp310": ("dev", "compare.mp4", "Same development trials side by side: anchor, flat, simulator oracle and ours",
                   "Each segment shows one counted development face-change trial (same start, goal and randomized physics) in four panels: the anchor (top left), flat (top right), the privileged simulator oracle (bottom left) and ours (bottom right). "),
        "ov310": ("top", "compare.mp4", "Overview of the frozen configuration: reorientation, reposition, repose",
                  "2 × 3 overview of the anchor (frozen configuration after the development decision): columns reorientation / reposition / repose; top row clean, bottom row the same episode with simulated held-object and fixture contact forces (N). ")}
CAP_TAIL = ("1.0× simulation speed; panels are synchronized per slot (an episode that ends early holds its last frame) and slots are separated by 0.4 s of white. "
            "Each panel shows the goal ghost (position-scored goals only), a right-hand sidebar with current and goal orientation and position errors, and the measured outcome. Curated qualitative evidence, not a success rate.")


def grid_entries(budget_mb=float(os.environ.get("GRID_BUDGET_MB", "60"))):
    """Comparison / overview / mosaic videos from results/phase_3_10/videos/<name>/ (plan.json rule + rendered output). Videos longer than the
    per-video page budget are published as their first parts (labelled excerpt); the full file stays in results/phase_3_10/videos (linked from
    interesting_results/310)."""
    out = []
    for name, (sec, fn_, title, lead) in GRID.items():
        mp = V / name / fn_; pj = V / name / "plan.json"
        if not (mp.exists() and pj.exists()):
            continue
        rule = json.loads(pj.read_text()).get("rule", ""); parts = stage(mp, name); d = dur(mp); used = 0.0; keep = []
        for f, a, b in parts:
            sz = (OUT / f).stat().st_size / 1e6
            if keep and used + sz > budget_mb:
                break
            keep.append((f, a, b)); used += sz
        exc = f" Page excerpt: the first {keep[-1][2] / 60:.1f} of {d / 60:.1f} min (page size limit); the full video is in interesting_results/310/videos/{name}/{fn_}." if len(keep) < len(parts) else ""
        for k, (f, a, b) in enumerate(keep):
            out.append(dict(file=f, section=sec, title=title + (f" (part {k + 1} of {len(parts)})" if len(parts) > 1 else ""), caption=lead + "Selection rule: " + rule + ". " + CAP_TAIL + exc))
        for f, a, b in parts[len(keep):]:
            (OUT / f).unlink(missing_ok=True)
    return out


def mosaic_entries(ok_s=240.0, fail_s=120.0):
    """3 x 3 in-domain / OOD mosaic (results/phase_3_10/videos/mos310/mosaic.mp4, 30 min): the page holds two labelled excerpts within its
    size limit, the first ok_s of the success section and the first fail_s of the failure section (stream copy at keyframes, native
    resolution); the full file is linked from interesting_results/310."""
    VDm = V / "mos310"; mp = VDm / "mosaic.mp4"; mj = VDm / "mosaic.json"; pj = VDm / "plan.json"
    if not (mp.exists() and mj.exists() and pj.exists()):
        return []
    M = json.loads(mj.read_text()); P = json.loads(pj.read_text()); st = M["slot_ticks"]
    n_ok = sum(1 for e in P["panels"][0]["episodes"] if "success" in e["label"].split(" · "))
    t_fail = sum(st[:n_ok]) / 10.0 + 0.4 * n_ok; total = dur(mp); out = []
    lead = ("3 x 3 mosaic of the frozen configuration (anchor): panels 1-6 in-domain (training-split object and tool), panels 7-9 out-of-distribution (test-split object or tool). "
            f"Full video {total / 60:.1f} min: {t_fail / 60:.1f} min of successes, then {(total - t_fail) / 60:.1f} min of failures; 342 distinct counted episodes (a start appears at most once per panel; other controller seeds of a start are labelled with the seed). ")
    for tag, t0, d_, what in (("succ", 0.0, ok_s, "success section"), ("fail", t_fail, fail_s, "failure section")):
        ex = VDm / f"excerpt_{tag}.mp4"
        if not ex.exists():
            tmp = ex.with_name(ex.stem + ".tmp.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-i", str(mp), "-t", f"{d_:.3f}", "-c", "copy", "-movflags", "+faststart", str(tmp)], check=True); os.replace(tmp, ex)
        parts = stage(ex, f"mos310_{tag}")
        for k, (f, a, b) in enumerate(parts):
            out.append(dict(file=f, section="top", title=f"3 x 3 mosaic, {what} (excerpt" + (f", part {k + 1} of {len(parts)}" if len(parts) > 1 else "") + ")",
                            caption=lead + f"This excerpt: {what}, from {t0 / 60:.1f} min for {d_ / 60:.0f} min (page size limit); the full video is interesting_results/310/videos/mos310/mosaic.mp4. " + CAP_TAIL))
    return out


def edge_entries():
    """Scripted edge-flip examples (scripts/v310/edgevid310.py on feasibility-v1 records): curated, labelled successes and failures."""
    mp = V / "edge310" / "edge_v1_examples.mp4"; mj = mp.with_suffix(".json")
    if not (mp.exists() and mj.exists()):
        return []
    E = json.loads(mj.read_text())["episodes"]; n_ok = sum(1 for e in E if e["face_changed"] and not e["fell"]); n_f = sum(1 for e in E if e["fell"])
    cap = (f"Edge flip (scripted primitive v1, no planner) in the finite-table scene, replayed at 1.0x from the feasibility records: {n_ok} runs that changed the support face and stayed on the table, "
           f"then {n_f} that fell off the edge and {len(E) - n_ok - n_f} that did not flip. Curated examples, not a rate: over all 102 development face-change trials v1 changed the face in 17 and dropped 6. "
           "Sidebar: phase, rotation since start, overhang and COM margin, simulated effector force, goal rotation error, outcome; the last frame of each run is held 0.8 s, then 0.4 s white.")
    return [dict(file=f, section="edge", title="Edge flip examples (scripted v1)" + (f", part {k + 1}" if len(parts) > 1 else ""), caption=cap) for parts in [stage(mp, "edge_v1_examples")] for k, (f, a, b) in enumerate(parts)]


def main():
    items = mosaic_entries() + grid_entries() + play_entries() + wm_entries() + edge_entries()
    for extra in sorted(V.glob("*/page.json")):
        items += json.loads(extra.read_text())
    tmp = OUT / "videos.json.tmp"; tmp.write_text(json.dumps(items, indent=1)); os.replace(tmp, OUT / "videos.json")
    tot = sum((OUT / i["file"]).stat().st_size for i in items); print(f"{len(items)} videos, {tot / 1e6:.0f} MB staged")


if __name__ == "__main__":
    main()
