"""Phase 5.2 results page (English) from verified records only: docs/cross_effector_wm_5_2/{REPORT_52, RESULTS_52}.md sections, results/phase_5_2/
analysis/confirm/{stats.md, stats.json, figs/*.png}, analysis/replay/*/replay.json, registry/{freeze52, repairs52, prims52, wm52}.json,
wm/{table_gate_eval.md, curves_*.png, models/capacity.json}, mpc/{oracle20, dev24, confirm96}/table.md, videos/*.mp4 (split into <= 14 MB parts,
stream copy). -> results/phase_5_2/artifact/index.html (+ videos/, figures/).   python3 scripts/v52/site52.py"""
import html, json, os, re, shutil, subprocess
from pathlib import Path

R = Path("results/phase_5_2"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); PART_MB = 14; D = Path("docs/cross_effector_wm_5_2")
LABEL = {"U52": "Uniform play", "G3R52": "Phase 3 graph continuation", "Cov51R52": "Phase 5.1 coverage-only", "Ours52": "Staged rare-transition coverage (ours)", "Ours52-noNovelty": "Ours without the novelty cache"}


def J(p):
    p = Path(p); return json.loads(p.read_text()) if p.exists() else None


def inline(s):
    s = html.escape(s); s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s); s = re.sub(r"\*(.+?)\*", r"<i>\1</i>", s); s = re.sub(r"`(.+?)`", r"<code>\1</code>", s); return s


def md(text):
    out = []; rows = []; ul = []
    def flush():
        nonlocal rows, ul
        if rows:
            hdr = rows[0]; body = rows[2:] if len(rows) > 1 and set(rows[1].replace("|", "").strip()) <= set("-: ") else rows[1:]; cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            out.append("<div class='tbl'><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells(hdr)) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(r)) + "</tr>" for r in body) + "</tbody></table></div>"); rows = []
        if ul:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in ul) + "</ul>"); ul = []
    for line in text.splitlines():
        if line.startswith("|"):
            rows.append(line); continue
        if line.startswith("- "):
            if rows:
                flush()
            ul.append(line[2:]); continue
        flush()
        if line.startswith("### "):
            out.append(f"<h4>{inline(line[4:])}</h4>")
        elif line.startswith("#"):
            pass
        elif line.strip():
            out.append(f"<p class='small'>{inline(line)}</p>")
    flush(); return "\n".join(out)


def fig(src, caption):
    src = Path(src)
    if not src.exists():
        return f"<p class='muted small'>Figure pending: {html.escape(str(src))}</p>"
    shutil.copy(src, FIG / src.name); return f"<figure><img src='figures/{src.name}' alt='{html.escape(caption[:80])}' loading='lazy'><figcaption>{caption}</figcaption></figure>"


def video(src, caption, name=None):
    src = Path(src)
    if not src.exists():
        return f"<p class='muted small'>Video pending: {html.escape(str(src))}</p>"
    name = name or src.stem; size = src.stat().st_size / 1e6
    if size <= PART_MB:
        shutil.copy(src, VID / f"{name}.mp4"); parts = [f"{name}.mp4"]
    else:
        n = int(size // PART_MB) + 1; dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], text=True).strip()); seg = dur / n + 0.5
        for old in VID.glob(f"{name}_part*.mp4"):
            old.unlink()
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c", "copy", "-f", "segment", "-segment_time", f"{seg:.2f}", "-reset_timestamps", "1", str(VID / f"{name}_part%02d.mp4")], check=True); parts = sorted(p.name for p in VID.glob(f"{name}_part*.mp4"))
    players = "".join(f"<video controls preload='metadata' src='videos/{p}'></video>" + (f"<div class='muted small'>part {i + 1} of {len(parts)}</div>" if len(parts) > 1 else "") for i, p in enumerate(parts))
    return f"<figure class='vid'>{players}<figcaption>{caption}</figcaption></figure>"


def sect(path, start, end=None):
    t = Path(path).read_text() if Path(path).exists() else ""; i = t.find(start)
    if i < 0:
        return ""
    j = t.find(end, i + len(start)) if end else -1; return t[i:j] if j > 0 else t[i:]


def read(p):
    p = Path(p); return p.read_text() if p.exists() else ""


def main():
    S = J(R / "analysis/confirm/stats.json") or {}; T = S.get("table", {}); B = S.get("bars", {}); cap = J(R / "wm/models/capacity.json") or {}; fr = J(R / "registry/freeze52_collector.json") or {}
    f = lambda a, k, d=1: f"{T[a][k]['mean']:.{d}f} ± {T[a][k]['sd']:.{d}f}" if a in T else "–"
    css = """
:root{--bg:#f7f6f2;--fg:#1c1e21;--muted:#5c6067;--line:#d8d5cd;--accent:#2a5d8f;--card:#ffffff;--code:#ecebe5;--ours:#9a4b1e}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#15171a;--fg:#e9e6df;--muted:#a7a9ae;--line:#33373d;--accent:#8fc1ee;--card:#1d2024;--code:#23262b;--ours:#e2a06f;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#15171a;--fg:#e9e6df;--muted:#a7a9ae;--line:#33373d;--accent:#8fc1ee;--card:#1d2024;--code:#23262b;--ours:#e2a06f;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:Georgia,'Times New Roman',serif;line-height:1.5;margin:0;padding-block:24px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:1060px;margin:0 auto}h1{font-size:1.9rem;line-height:1.2;margin:.2em 0;text-wrap:balance}h2{font-size:1.3rem;margin-top:2em;border-bottom:1px solid var(--line);padding-bottom:.2em}h3{font-size:1.05rem;margin-top:1.4em}h4{font-size:.9rem;margin:1em 0 .3em;color:var(--muted);font-family:system-ui,sans-serif;text-transform:uppercase;letter-spacing:.04em}
p,li{max-width:74ch}.lead{font-size:1.05rem}.muted{color:var(--muted)}.small{font-size:.9rem}.status{background:var(--card);border:1px solid var(--accent);padding:10px 14px;border-radius:6px;font-family:system-ui,sans-serif;font-size:.92rem}
.tbl{overflow-x:auto;margin:.6em 0}table{border-collapse:collapse;font-family:system-ui,sans-serif;font-size:.76rem;min-width:600px}th,td{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}th{background:var(--code)}
figure{margin:1.2em 0}figure img{max-width:100%;border:1px solid var(--line);background:#fff}figcaption{font-size:.85rem;color:var(--muted);margin-top:.4em;max-width:84ch}code{background:var(--code);padding:1px 4px;border-radius:3px;font-size:.85em}
figure.vid video{width:100%;max-width:100%;background:#000;border:1px solid var(--line);display:block;margin-top:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}.card{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 12px;min-width:0}.card b{display:block;font-family:system-ui,sans-serif;font-size:.78rem;color:var(--muted)}.card span{font-size:1.2rem}.ours{color:var(--ours)}
.verdict{font-family:system-ui,sans-serif;font-size:.9rem;padding:8px 12px;border-left:3px solid var(--accent);background:var(--card);margin:.8em 0}
"""
    concl = sect(D / "REPORT_52.md", "## 0. Conclusions so far", "## 1. Audit"); n_seeds = T.get("Ours52", {}).get("orient", {}).get("n", "–")
    H = [f"<title>Staged Rare-Transition Play</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.2 · opportunistic tool-based manipulation · play-data generation, world models and MPC on one fixed box–screwdriver–step system</p>",
         "<h1>Does play that deliberately prepares and executes table, fixture and edge pivots cover more support-face transitions, and does a world model trained on it plan reorientations better?</h1>",
         f"<p class='status'><b>Status.</b> {html.escape(read(D / 'REPORT_52.md').splitlines()[2][len('Updated: '):] if read(D / 'REPORT_52.md') else 'pending')}</p>",
         "<p class='lead'>Four play collectors run on the same fixed system (1.02 kg wood block, screwdriver in one rigid grasp, an 8 mm step on the interior side, a finite table edge): uniform play, the Phase 3 graph-continuation selector, the Phase 5.1 coverage-only selector, and a new staged collector that spends 70 % of its budget after a uniform bootstrap on three pivot routes (table pivot; transport to the step then pivot over it; transport to the edge then flip) with adaptive route weights, constructed pre-pivot sources (≤ 40 % of route ticks, never counted as reachable) and a novelty cache. An ensemble world model with a route / action descriptor is trained on each collector's data at matched budgets and capacity, scored offline on a sealed collection, and used by a route-stage MPC on 90° reorientation goals against random and privileged-simulator selectors.</p>",
         "<h2>1. Findings at a glance</h2>", md(concl),
         "<div class='grid'>"
         f"<div class='card'><b>Stable face changes per 1,000 ticks ({n_seeds} seeds × 40,000 ticks)</b><span class='ours'>{f('Ours52', 'fc_per_1k', 2)} ours</span> · coverage-only {f('Cov51R52', 'fc_per_1k', 2)} · graph continuation {f('G3R52', 'fc_per_1k', 2)} · uniform {f('U52', 'fc_per_1k', 2)}.</div>"
         f"<div class='card'><b>Orientation cells (15°, symmetry-reduced)</b><span class='ours'>{f('Ours52', 'orient')} ours</span> · coverage-only {f('Cov51R52', 'orient')} · graph continuation {f('G3R52', 'orient')} · uniform {f('U52', 'orient')}.</div>"
         f"<div class='card'><b>Distinct support transitions</b><span class='ours'>{f('Ours52', 'trans')} ours</span> · coverage-only {f('Cov51R52', 'trans')} · uniform {f('U52', 'trans')}.</div>"
         f"<div class='card'><b>Registered bars (Ours52 vs uniform and graph continuation)</b><span>{'all met' if B.get('all_passed') else 'not all met'}</span> AUC ≥ +25 %: {'yes' if B.get('vs_U52', {}).get('pass_auc_25') and B.get('vs_G3R52', {}).get('pass_auc_25') else 'no'}; face changes ≥ +50 %: {'yes' if B.get('vs_U52', {}).get('pass_fc_50') and B.get('vs_G3R52', {}).get('pass_fc_50') else 'no'}; effective signatures ≥ +20 %: {'yes' if B.get('vs_U52', {}).get('pass_sig_20') and B.get('vs_G3R52', {}).get('pass_sig_20') else 'no'}; loss ≤ +5 pp: {'yes' if B.get('loss_vs_safest', {}).get('passed') else 'no'}; ≥ 2 replayable routes: {'yes' if B.get('replayable_routes', {}).get('passed') else 'no'}.</div>"
         "</div>",
         "<h2>2. Method at a glance</h2>", md(sect(D / "REPORT_52.md", "## 2. Method", "## 3. Results")),
         fig(R / "registry/layout52_top.png", "Registered Phase 5.2 layout (top view): the box at its start pose, the 8 mm step on the interior +x side with its long axis along y, the table edge at y = −0.22 m, and the TCP workspace limit."),
         "<h2>3. Complete play videos (every accepted transition, 16×)</h2>",
         "<p class='small'>Every accepted discovery transition of the seed-0 confirmation run of each collector, replayed from the recorded shards at 16× (160 simulated ticks per second of video) with a white flash at every reset / restore. Sidebar: charged ticks, route / stage and source class, support face and contact mode, contact patch and pivot-axis class, moment arm, novelty (nearest prior signature distance), rotation / translation since the rollout start, outcome. Nothing is cut: preparation moves, failures, losses and verification repeats are all included.</p>"]
    for arm in ("Ours52", "U52", "G3R52", "Cov51R52"):
        H.append(video(R / f"videos/play_{arm}_s0.mp4", f"{LABEL[arm]} — all accepted transitions of confirmation seed 0 (40,000 charged ticks, 16×).", f"play_{arm}_s0"))
    H += ["<h2>4. Matched collector comparison, route reel and coverage animation</h2>",
          video(R / "videos/compare_s0.mp4", "The four collectors (seed 0) synchronized by executed discovery ticks, 16×; each panel counts its orientation cells and stable face changes as it proceeds; a panel that exhausts its budget freezes on its last frame.", "compare_s0"),
          video(R / "videos/routes_Ours52_s0.mp4", "Three-route reel at 1.0× simulation speed: complete table-pivot, fixture-pivot and edge-flip chains of the ours collector (seed 0), including the preparation transports; route title cards between routes, white separators between chains.", "routes_Ours52_s0"),
          video(R / "videos/coverage_s0.mp4", "Coverage animation: the orientation-centric embedding (one UMAP fitted on all confirmation states) filling up per collector at 1,000 charged ticks per second; blue = stable, orange = transient states; hollow = constructed pre-pivot sources; bottom: executed primitives by family.", "coverage_s0"),
          "<h2>5. Confirmation results (three paired seeds × 40,000 charged ticks)</h2>", md(sect(D / "RESULTS_52.md", "## D. Gate 5.2.3", "## E.")),
          fig(R / "analysis/confirm/figs/curves_confirm.png", "Growth against charged ticks: orientation cells, stable face changes, state–action signatures and effective signatures; one line per seed (lighter = seeds 1–2)."),
          fig(R / "analysis/confirm/figs/support_matrix_confirm.png", "Stable support-face transition matrices (source face → destination face, all seeds pooled) per collector."),
          fig(R / "analysis/confirm/figs/orient_confirm_support.png", "Every state of every run in the orientation-centric UMAP (symmetry-reduced rotation vector + stability / contact flags), coloured by support face; grey = union of all runs."),
          fig(R / "analysis/confirm/figs/orient_confirm_route.png", "The same view coloured by the route that produced the state."),
          fig(R / "analysis/confirm/figs/actions_confirm.png", "Action-coverage histograms over executed transitions: contact patch, approach cone, push direction, preload and duration class."),
          fig(R / "analysis/confirm/figs/route_weights_confirm.png", "Adaptive route weights of the ours collector per seed (bounded to [0.15, 0.50], updated every 2,000 ticks)."),
          "<h3>Route replay</h3>", md(sect(D / "RESULTS_52.md", "## E. Route replay", "## F.")),
          "<h2>6. World models trained on each collector's data</h2>", md(sect(D / "RESULTS_52.md", "## F. World models", "## G.")),
          fig(R / "wm/curves_capacity.png", "Capacity screen on the ours data (widths 128 / 256 / 512, five members each): train and validation loss, rotation and position errors, same-start ranking, spread–error correlation, composite."),
          fig(R / "wm/curves_collectors.png", "Matched models at the frozen capacity, one per collector, plus the matched-count control."),
          video(R / "videos/wm_predictions.mp4", "World-model prediction video on sealed held-out chunks: the recorded simulator future beside the member-mean prediction of every collector's ensemble (object at the predicted pose, robot and tool at recorded poses); orange ring = member spread; sidebar errors per model.", "wm_predictions"),
          "<h2>7. MPC: reorientation with the route-stage objective</h2>", md(sect(D / "RESULTS_52.md", "## G. MPC", "## H.")),
          video(R / "videos/mpc_same_trials.mp4", "Same root, goal and candidate pool for WM-U52, WM-Cov51R52, WM-Ours52 and the privileged simulator selector (2 × 2, synchronized, 1.0×); ours successes first, then failures; every common root of the panel is included. Orientation-only goals draw no in-scene ghost (sidebar orientation only); full-pose goals show the goal ghost and the COM marker.", "mpc_same_trials"),
          (video(R / "videos/mpc_concat_WM-Ours52.mp4", "WM-Ours52 + route-stage MPC: every logged trial of the panel, successes first then failures (curated order, not a metric).", "mpc_concat_ours") if not os.environ.get("SKIP_CONCAT") else "<p class='small muted'>The per-controller concatenation of every development trial (41 MB) is kept in interesting_results/52/videos/mpc_concat_WM-Ours52.mp4 and omitted here to stay within the page's 256 MB file budget.</p>"),
          "<h2>8. Development passes, registered repairs and the oracle gate</h2>", md(sect(D / "RESULTS_52.md", "## C. Gate 5.2.2", "## D.")),
          "<h2>9. Failures and limitations</h2>", md(sect(D / "REPORT_52.md", "## 4. Failures", "## 5. Required")),
          "<h2>10. Required final answers and reproduction</h2>", md(sect(D / "REPORT_52.md", "## 5. Required")),
          f"<p class='small'>Branch nov_5_contact_graph_2_13. Code: src/opportunistic_play/phase52/{{chunks52, ens52}}.py; scripts/v52/{{scene52, freeze52, play52, chain52.sh, prims52, metrics52, stats52, viz52, replay52, allvid52, compare52, reel52, anim52, render52, train52, curves52, gate52, wm52.sh, mpc52, wmvid52, mpcvid52, site52}}.py. Records: results/phase_5_2/registry/{{layout52, freeze52, freeze52_collector, repairs52, prims52, wm52}}.json; runs/{{dev, dev_r1, confirm, eval, extra}}; analysis/{{confirm, replay}}; wm/{{models, gate}}; mpc/{{oracle20, dev24, confirm96}}. Collector code sha {fr.get('play52_sha', '–')}, layout {fr.get('layout_sha', '–')}, executor {fr.get('exec311_sha', '–')}.</p>",
          f"<p class='muted small'>Built {os.popen('date').read().strip()}.</p></main>"]
    (A / "index.html").write_text("\n".join(H)); print(A / "index.html", round(sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, 1), "MB of video")


if __name__ == "__main__":
    main()
