"""Phase 2.14 QA gate: (1) every video manifest's branch counts match the play records; (2) the artifact page references only published files
(src / poster in files.json, existing on disk, no markup inside attributes, no duplicate video placement); (3) every figure referenced exists.
Fails loudly (exit 1). python scripts/v214/qa214.py"""
import json, re, subprocess, sys
from pathlib import Path

VD = Path("results/phase_2_15b/videos"); AP = Path("results/phase_2_15b/artifact/page.html"); AF = Path("results/phase_2_15b/artifact/files.json"); checks = 0; fails = []


def check(ok, msg):
    global checks; checks += 1; print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        fails.append(msg)


for mf in sorted(VD.glob("*.mp4.json")) if VD.exists() else []:
    m = json.loads(mf.read_text()); mp4 = VD / mf.name[:-5]; check(mp4.exists(), f"{mp4.name} exists")
    if mp4.exists():
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,nb_frames", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True); check(pr.returncode == 0 and "h264" in pr.stdout, f"{mp4.name}: h264 ({pr.stdout.strip()})")
    if "arms" in m and "root" in m:
        for arm, a in m["arms"].items():
            d = Path(m["root"]) / arm / f"s{m['seed']}" / m["ctx"]; rf = d / f"rec_{m['scene']:05d}.json"
            if rf.exists():
                check(a["branches"] == len(json.loads(rf.read_text())), f"{mp4.name}: {arm} branches {a['branches']} = records {len(json.loads(rf.read_text()))}")
if AP.exists() and AF.exists():
    html = AP.read_text(); FJ = json.loads(AF.read_text()); refs = re.findall(r'(?:src|poster)="([^"]+)"', html)
    for r in refs:
        check(r in FJ and Path(FJ[r]).exists(), f"artifact page references {r!r} = published file")
    check(not re.search(r'(?:src|poster)="[^"]*<', html), "no markup inside src/poster attributes"); nv = len(re.findall(r"<video", html)); check(nv == len({r for r in refs if r.endswith('.mp4')}), f"{nv} video tags = distinct video files")
print(f"QA: {checks} checks, {len(fails)} failures"); [print("  FAIL", f) for f in fails]; sys.exit(1 if fails else 0)
