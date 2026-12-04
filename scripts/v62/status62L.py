"""Laptop status line for the 5-minute reviews (user 12-03 21:1x): every running task on BOTH machines with its completion fraction, then the
remaining (not yet started) work of the Phase 6.2 plan. Read-only (laptop files + `ssh yif-aloe`). Prints a Markdown table.
  python3 scripts/v62/status62L.py"""
import json, subprocess
from pathlib import Path

WS = "cd ~/Documents/git/opportunistic_manipulation; "


def sh(cmd, remote=False, timeout=60):
    try:
        return subprocess.run(["ssh", "yif-aloe", WS + cmd] if remote else ["bash", "-c", cmd], capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


GF = r'''python3 - <<"EOF"
import json
from pathlib import Path
s=json.loads(Path("results/phase_6_2/gf/state.json").read_text()); st=s.get("steps") or {}
B=json.loads(Path("docs/cross_effector_wm_6_2/BUDGET62_ours500.json").read_text())["budget"]
c=json.loads(Path("docs/cross_effector_wm_6_2/GF62_CELLS_%s.json").read_text()); c=c if isinstance(c,list) else c.get("cells",c)
t=sum(B[x]*0.2 for x in c); d=sum(min(st.get(x,0),B[x]*0.2) for x in c); print(round(d), round(t))
EOF'''


def last_progress(log, remote):
    out = sh(f"tail -n 1 {log} 2>/dev/null", remote).strip()
    p = out.split()
    try:
        i = p.index("done"); return p[i - 1], int(p[i + 1]), int(p[i + 3])
    except Exception:
        return None


def main():
    rows = []
    for host, remote, cells in (("laptop", False, "laptop"), ("workstation", True, "ws")):
        if sh("systemctl --user is-active bdex-p62g_orch", remote).strip() == "active":
            o = sh(GF % cells, remote).split()
            if len(o) == 2:
                d, t = int(o[0]), int(o[1]); rows.append((host, f"Goal-free play L100 (E71, {cells} cells)", f"{d / 1e3:.0f}k / {t / 1e3:.0f}k sim. steps", 100 * d / max(t, 1)))
    lap = sh("systemctl --user is-active bdex-p62_sel64_lap")
    if lap.strip() == "active":
        lp = last_progress("results/logs/p62_sel64_lap.log", False)
        if lp:
            rows.append(("laptop", f"Table IV selection {lp[0]} (laptop share)", f"{lp[1]} / {lp[2]}", 100 * lp[1] / lp[2]))
    gq = sh("tail -n 1 results/logs/p62_gfq.log", True).strip()
    if gq and "DONE" not in gq.split()[-1:]:
        rows.append(("workstation", "Table III goal-free queue (p62_gfq): " + " ".join(gq.split()[2:])[:60], "see step", float("nan")))
    for k in range(3):                                                                 # Table III goal-free closed loops (TEST62: 480 trials)
        t = f"results/phase_6_1/checks/E31h1_F62t3_gf_L100_s{k}"
        o = sh(f'[ -d {t} ] && [ ! -f {t}/summary.json ] && find {t} -name "root_*.json" ! -name "*goal*" | wc -l', True).strip()
        if o.isdigit():
            rows.append(("workstation", f"Table III goal-free closed loop seed {k}", f"{o} / 480 trials", 100 * int(o) / 480))
    for log, name in (("results/logs/p62_sel64q.log", "Table IV queue"), ("results/logs/p62_seedq.log", "Table I seed queue")):
        if "DONE" in sh(f"tail -n 1 {log}", True):
            continue
        lp = last_progress(log, True)
        if lp:
            rows.append(("workstation", f"{name}: {lp[0]}", f"{lp[1]} / {lp[2]}", 100 * lp[1] / lp[2]))
    print("| Machine | Running task | Progress | % |\n|---|---|---|---|")
    for h, n, p, f in rows:
        print(f"| {h} | {n} | {p} | {f:.1f} % |" if f == f else f"| {h} | {n} | {p} | -- |")


if __name__ == "__main__":
    main()
