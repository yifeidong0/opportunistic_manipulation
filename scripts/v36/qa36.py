"""Phase 3.6 video QA gate (exit 1 on any failure). Panel size = 640 (scene) + 250 (sidebar) x 480 = 890x480 (video36.py, v.SB = 250).
  python3 scripts/v36/qa36.py [name ...]                 every mosaic (mosaic_manifest.json) / compare (compare_manifest.json) dir under results/phase_3_6/videos
  python3 scripts/v36/qa36.py --spec spec.json --video out.mp4    one rendered spec (verification renders)
Checks: 1.0x playback (duration = slot ticks / 10 + 0.4 s white per slot, within 0.6 s), native resolution (panel 890x480, mosaic 2670x1440, compare
cols*890 x rows*480), nine panels without a blank or duplicated episode, every shown episode a counted record with a manipulation log whose label
outcome matches the record, success-first order where the rule declares it, compare rows made of the same task (pair / task id)."""
import argparse, json, subprocess, sys
from pathlib import Path

VD = Path("results/phase_3_6/videos"); PW, PH = 890, 480; bad = []; n = 0


def probe(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,nb_frames", "-of", "json", str(f)], capture_output=True, text=True).stdout)
    s = j["streams"][0]; return float(j["format"]["duration"]), int(s["width"]), int(s["height"]), int(s.get("nb_frames") or 0)


def check(ok, msg):
    global n
    n += 1
    if not ok:
        bad.append(msg)


def rec_of(e):
    return json.load(open(e.get("rec") or f"results/phase_3_6/eval/{e['set']}/{e['ctrl']}/{e['id']}.json"))


def check_episode(name, e):
    r = rec_of(e); tail = e.get("label", "").split(" · ")[-1]; check(bool(r.get("log")) and r.get("init_status") != "init_collision", f"{name}: {e.get('id', e.get('rec'))} has no manipulation log")
    if tail in ("success", "failure"):
        check((tail == "success") == bool(r["success"]), f"{name}: {e.get('id')} label '{tail}' vs record success {r['success']}")
    return r


def check_spec(name, spec, video, W_exp, H_exp):
    T = sum(spec["slot_ticks"]) / 10.0 + 0.4 * len(spec["slot_ticks"]); d, W, H, nf = probe(video)
    check(abs(d - T) < 0.6, f"{name}/{Path(video).name}: duration {d:.1f} s vs {T:.1f} s expected at 1.0x"); check((W, H) == (W_exp, H_exp), f"{name}/{Path(video).name}: {W}x{H} vs {W_exp}x{H_exp}")
    F_exp = sum(3 * t + 12 for t in spec["slot_ticks"]); check(nf == 0 or nf == F_exp, f"{name}/{Path(video).name}: {nf} frames vs {F_exp} (3 per tick + 12 white per slot)")
    return d, W, H, nf


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("names", nargs="*"); ap.add_argument("--spec"); ap.add_argument("--video"); a = ap.parse_args()
    if a.spec:
        spec = json.load(open(a.spec)); per = len(spec["slots"][0]); cols = int(spec.get("cols", per)); rows = (per + cols - 1) // cols
        d, W, H, nf = check_spec(Path(a.spec).stem, spec, a.video, cols * PW, rows * PH)
        for slot in spec["slots"]:
            for p in slot:
                check_episode(Path(a.spec).stem, p)
        print(f"{a.video}: {d:.2f} s, {W}x{H}, {nf} frames, slots {spec['slot_ticks']}")
    names = a.names or ([] if a.spec else sorted(p.name for p in VD.iterdir() if (p / "mosaic_manifest.json").exists() or (p / "compare_manifest.json").exists()))
    for name in names:
        Dn = VD / name
        if (Dn / "compare_manifest.json").exists():
            M = json.load(open(Dn / "compare_manifest.json")); spec = json.load(open(Dn / "compare.json")); per = M["per_slot"]; cols = M["cols"]; rows = (per + cols - 1) // cols
            if (Dn / "compare.mp4").exists():
                check_spec(name, spec, Dn / "compare.mp4", cols * PW, rows * PH)
            else:
                check(False, f"{name}: compare.mp4 missing")
            for row in M["rows"]:
                R_ = [check_episode(name, e) for e in row]; tids = {r.get("task_id") or r.get("pair_id") or r["id"] for r in R_}
                check(len(tids) == 1, f"{name}: compare row mixes tasks {sorted(tids)}"); check(len({(e['set'], e['ctrl'], e['id']) for e in row}) == len(row), f"{name}: duplicate record inside a compare row")
            continue
        M = json.load(open(Dn / "mosaic_manifest.json")); spec = json.load(open(Dn / "mosaic.json")); check(len(M["panels"]) == 9, f"{name}: {len(M['panels'])} panels")
        for f in (Dn / "mosaic.mp4", Dn / "mosaic_crf20.mp4"):
            if f.exists():
                check_spec(name, spec, f, 3 * PW, 3 * PH)
            else:
                check(False, f"{name}: {f.name} missing")
        for pf in sorted((Dn / "panels").glob("panel_*.mp4")):
            check_spec(name, spec, pf, PW, PH)
        seen = set()
        for pi, P in enumerate(M["panels"]):
            eps = P["episodes"]; check(len(eps) == M["n_slots"], f"{name} panel {pi}: {len(eps)} episodes for {M['n_slots']} slots (blank)"); oks = []
            for e in eps:
                oks.append(bool(check_episode(name, e)["success"])); check((e["set"], e["ctrl"], e["id"]) not in seen, f"{name}: duplicate {e['id']}"); seen.add((e["set"], e["ctrl"], e["id"]))
            if "first" in (M.get("rule") or "") and "successes" in (M.get("rule") or ""):
                k = sum(oks); check(all(oks[:k]) and not any(oks[k:]), f"{name} panel {pi}: success-first order violated {oks}")
    print(f"QA {n - len(bad)}/{n} checks passed ({', '.join(names) or a.spec})")
    for b in bad:
        print("FAIL", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
