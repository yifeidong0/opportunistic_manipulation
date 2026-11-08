"""Phase 3.2 copy of scripts/v31/qa31.py (paths of Phase 3.2; separators timed at 1.0x playback = 3 frames per 0.1 s tick at 30 fps). Phase 3.1 video QA gate (fails loudly, exit 1): the two mosaics exist, are >= 1,200 s and equal in duration (same slot timing), their specs carry
the same pair ids and slot_ticks, nine panel videos per mosaic exist with the same duration, 30 fps everywhere, white separators present at the
slot boundaries (a sampled frame inside the separator window is near-white; a frame 1 s before is not), every page video has a web copy <= 15 MB
and a poster, and the artifact files.json points at existing files.  python scripts/v31/qa31.py"""
import json, subprocess, sys
from pathlib import Path

import numpy as np

VD = Path("results/phase_3_2/videos"); checks = 0; fails = []


def check(ok, msg):
    global checks; checks += 1; print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        fails.append(msg)


def probe(p):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,width,height:format=duration", "-of", "json", str(p)], capture_output=True, text=True).stdout; j = json.loads(o or "{}")
    st = (j.get("streams") or [{}])[0]; fr = st.get("r_frame_rate", "0/1"); n, d = fr.split("/"); return float(j.get("format", {}).get("duration", 0)), float(n) / float(d), int(st.get("width", 0)), int(st.get("height", 0))


def frame_mean(p, t):
    o = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(p), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout; a = np.frombuffer(o, np.uint8); return float(a.mean()) if len(a) else -1.0


def main():
    man = json.loads((VD / "mosaic_manifest.json").read_text()) if (VD / "mosaic_manifest.json").exists() else None; check(man is not None, "mosaic_manifest.json exists")
    specs = {}; durs = {}
    for att in ("physical", "frozen"):
        sf = VD / f"mosaic_{att}.json"; mv = VD / f"mosaic_{att}.mp4"; check(sf.exists() and mv.exists(), f"mosaic {att}: spec and video exist")
        if not (sf.exists() and mv.exists()):
            continue
        specs[att] = json.loads(sf.read_text()); d, fps, w, h = probe(mv); durs[att] = d; check(d >= 1200, f"mosaic {att}: duration {d:.1f} s >= 1200"); check(abs(fps - 30) < 0.01, f"mosaic {att}: 30 fps ({fps:.2f})"); check(w == 3 * (640 + 230), f"mosaic {att}: width {w} = 3 panels")
        # separators: the slot k ends at sum_{j<=k}(slot_ticks[j] * 3 / 30) + 0.4 k; sample the middle of the white window after slots 0, 1, 2
        st = specs[att]["slot_ticks"]; t_end = 0.0
        # 1.0x playback against simulation time: every 0.1 s control tick occupies 0.1 s of video, plus one 0.4 s separator per slot (the last one optional)
        t_sim = 0.1 * sum(st); check(abs(specs[att].get("speed", 0) - 1.0) < 1e-9, f"mosaic {att}: spec speed 1.0x"); check(min(abs(d - t_sim - 0.4 * len(st)), abs(d - t_sim - 0.4 * (len(st) - 1))) < 0.5, f"mosaic {att}: 1.0x playback (video {d:.1f} s = simulated {t_sim:.1f} s + {len(st)} separators)")
        for k in range(min(3, len(st))):
            t_end += st[k] * 3 / 30; m_white = frame_mean(mv, t_end + 0.2); m_before = frame_mean(mv, t_end - 1.0); check(m_white > 240 and m_before < 230, f"mosaic {att}: white separator after slot {k} (mean {m_white:.0f} vs {m_before:.0f} one second earlier)"); t_end += 0.4
        for pf in sorted((VD / "panels").glob(f"panel_{att}_*.json")):
            pv = pf.with_suffix(".mp4"); ok = pv.exists(); check(ok, f"panel video {pv.name} exists")
            if ok:
                d2, fps2, w2, h2 = probe(pv); check(abs(d2 - d) < 0.2, f"panel {pv.name}: duration {d2:.1f} s matches the mosaic {d:.1f} s")
        check(len(list((VD / "panels").glob(f"panel_{att}_*.mp4"))) == 9, f"mosaic {att}: nine panel videos")
    if len(specs) == 2:
        check(specs["physical"]["pair_ids"] == specs["frozen"]["pair_ids"], "both mosaics: identical pair ids per slot and panel"); check(specs["physical"]["slot_ticks"] == specs["frozen"]["slot_ticks"], "both mosaics: identical slot_ticks"); check(abs(durs["physical"] - durs["frozen"]) < 0.1, f"both mosaics: equal duration ({durs['physical']:.1f} / {durs['frozen']:.1f} s)")
        # every slot's pair id is a counted record in both conditions with the stated outcome
        if man:
            for key, L in man["panels"].items():
                for e in L:
                    for att in ("physical", "frozen"):
                        rp = Path(f"results/phase_3_2/eval/{man['ctrl']}/{att}/{e['pair_id']}.json"); r = json.loads(rp.read_text()) if rp.exists() else None; check(r is not None and r["success"] == e[f"{att}_ok"], f"{key} {e['pair_id']} {att}: record exists and outcome matches the manifest")
    af = VD / "affordance_ends.json"; avid = VD / "affordance_ends.mp4"; check(af.exists() and avid.exists(), "affordance video: spec and video exist")
    if af.exists() and avid.exists():
        sa = json.loads(af.read_text()); da = probe(avid)[0]; ta = 0.1 * sum(sa["slot_ticks"]); n = len(sa["slot_ticks"])
        check(abs(sa.get("speed", 0) - 1.0) < 1e-9 and min(abs(da - ta - 0.4 * n), abs(da - ta - 0.4 * (n - 1))) < 0.5, f"affordance video: 1.0x playback (video {da:.1f} s = simulated {ta:.1f} s + {n} separators)")
    for mv in sorted(VD.glob("*.mp4")):
        if mv.name.endswith("_web.mp4") or mv.name.startswith("test_") or mv.name.startswith("wmclip_smoke"):
            continue
        d, fps, w, h = probe(mv); check(abs(fps - 30) < 0.01, f"{mv.name}: 30 fps"); check(mv.with_suffix(".jpg").exists(), f"{mv.name}: poster")
        parts_d = mv.with_name(mv.stem + "_parts")
        if parts_d.exists():                                                       # long videos are published as sequential parts (site31.web_parts)
            parts = sorted(parts_d.glob("part_*.mp4")); tot = sum(probe(q)[0] for q in parts)
            check(bool(parts) and max(q.stat().st_size for q in parts) <= 15e6, f"{mv.name}: {len(parts)} web parts, each <= 15 MB"); check(abs(tot - d) < 1.0, f"{mv.name}: web parts cover the full video ({tot:.1f} of {d:.1f} s)")
        else:
            check(mv.stat().st_size <= 15e6, f"{mv.name}: published at native resolution (original <= 15 MB)")
    fj = Path("results/phase_3_2/artifact/files.json")
    if fj.exists():
        for k, v in json.loads(fj.read_text()).items():
            check(Path(v).exists(), f"artifact file {k} -> {v} exists")
    print(f"{checks} checks, {len(fails)} failures"); sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
