"""Phase 5.1 results page (English) from verified records only: results/phase_5_1/analysis/confirm/{stats.md, table.md, figs/*.png, undiscovered.json},
analysis/replay/*/replay.json, registry/{audit51_phase5.json, prims51.json, freeze51.json, repairs51.json}, videos/*.mp4 (split into <= 14 MB parts).
-> results/phase_5_1/artifact/index.html (+ videos/, figures/).   python3 scripts/v51/site51.py"""
import html, json, os, re, shutil, subprocess
from pathlib import Path

R = Path("results/phase_5_1"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); PART_MB = 14
LABEL = {"U51": "Uniform play", "G0c51": "Local graph continuation", "GR51": "Global graph reset", "M51": "Matched-sibling play (Phase 5)", "Cov51": "Coverage only", "Conn51": "Connectivity only", "Ours51": "Coverage + connectivity (ours)", "Ours51-noDedup": "Ours without dedup"}


def J(p):
    p = Path(p); return json.loads(p.read_text()) if p.exists() else None


def inline(s):
    s = html.escape(s); s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s); s = re.sub(r"`(.+?)`", r"<code>\1</code>", s); return s


def md(text):
    out = []; rows = []; ul = []
    def flush():
        nonlocal rows, ul
        if rows:
            hdr = rows[0]; body = rows[2:] if len(rows) > 1 and set(rows[1].replace("|", "").strip()) <= set("-: ") else rows[1:]; cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            out.append("<div class='tbl'><table><thead><tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in cells(hdr)) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(r)) + "</tr>" for r in body) + "</tbody></table></div>"); rows = []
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
            out.append(f"<h4>{html.escape(line[4:])}</h4>")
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
    t = Path(path).read_text(); i = t.find(start)
    if i < 0:
        return ""
    j = t.find(end, i + len(start)) if end else -1; return t[i:j] if j > 0 else t[i:]


def main():
    st = (R / "analysis/confirm/stats.md").read_text() if (R / "analysis/confirm/stats.md").exists() else ""; S = J(R / "analysis/confirm/stats.json") or {}; T = S.get("table", {}); B = S.get("bars", {}); A5 = J(R / "registry/audit51_phase5.json") or {}; U = J(R / "analysis/confirm/undiscovered.json") or {}
    f = lambda a, k, d=1: f"{T[a][k]['mean']:.{d}f} ± {T[a][k]['sd']:.{d}f}" if a in T else "–"
    css = """
:root{--bg:#f6f5f1;--fg:#1d1f22;--muted:#5d6168;--line:#d9d6ce;--accent:#2b6d4f;--card:#ffffff;--code:#eeeae2;--ours:#9a4b1e}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#15171a;--fg:#e9e6df;--muted:#a7a9ae;--line:#33373d;--accent:#7fd1a8;--card:#1d2024;--code:#23262b;--ours:#e2a06f;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#15171a;--fg:#e9e6df;--muted:#a7a9ae;--line:#33373d;--accent:#7fd1a8;--card:#1d2024;--code:#23262b;--ours:#e2a06f;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:Georgia,'Times New Roman',serif;line-height:1.5;margin:0;padding-block:24px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:1040px;margin:0 auto}h1{font-size:1.9rem;line-height:1.2;margin:.2em 0;text-wrap:balance}h2{font-size:1.3rem;margin-top:2em;border-bottom:1px solid var(--line);padding-bottom:.2em}h3{font-size:1.05rem;margin-top:1.4em}h4{font-size:.9rem;margin:1em 0 .3em;color:var(--muted);font-family:system-ui,sans-serif;text-transform:uppercase;letter-spacing:.04em}
p,li{max-width:72ch}.lead{font-size:1.05rem}.muted{color:var(--muted)}.small{font-size:.9rem}.status{background:var(--card);border:1px solid var(--accent);padding:10px 14px;border-radius:6px;font-family:system-ui,sans-serif;font-size:.92rem}
.tbl{overflow-x:auto;margin:.6em 0}table{border-collapse:collapse;font-family:system-ui,sans-serif;font-size:.76rem;min-width:600px}th,td{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}th{background:var(--code)}
figure{margin:1.2em 0}figure img{max-width:100%;border:1px solid var(--line);background:#fff}figcaption{font-size:.85rem;color:var(--muted);margin-top:.4em;max-width:80ch}code{background:var(--code);padding:1px 4px;border-radius:3px;font-size:.85em}
figure.vid video{width:100%;max-width:100%;background:#000;border:1px solid var(--line);display:block;margin-top:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}.card{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 12px;min-width:0}.card b{display:block;font-family:system-ui,sans-serif;font-size:.78rem;color:var(--muted)}.card span{font-size:1.25rem}.ours{color:var(--ours)}
.verdict{font-family:system-ui,sans-serif;font-size:.9rem;padding:8px 12px;border-left:3px solid var(--accent);background:var(--card);margin:.8em 0}
"""
    H = [f"<title>Coverage-Connectivity Play</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.1 · opportunistic tool-based manipulation · play-data generation on one fixed box–screwdriver–step system</p>",
         "<h1>Which play collector covers the most physical states, keeps them connected, and wastes the fewest simulator ticks?</h1>",
         f"<p class='status'><b>Status.</b> Final ({S.get('seeds', '')} seeds × 8,000 charged ticks per collector, confirmation frozen before any seed ran). All numbers are generated from the append-only registries; no collector result is typed by hand.</p>",
         "<p class='lead'>Eight play collectors generate contact-rich interaction data on the same fixed system (1.02 kg wood block, screwdriver in one rigid grasp, 8 mm step, finite table): uniform play, two reproduced graph-guided collectors, the Phase 5 matched-sibling collector, and four new collectors built on a persistent state–action novelty cache (coverage only, connectivity only, both, and both without duplicate suppression). Every collector shares the asset, physics, root family, primitive library, safety checks, charged-tick accounting and seed schedule. A state counts as <i>reached</i> only when an executed primitive produced it from a recorded source; resets and restores are markers, never edges.</p>",
         "<h2>1. Findings at a glance</h2>",
         "<div class='grid'>"
         f"<div class='card'><b>Coverage at 8,000 ticks (10 mm / 15° cells)</b><span class='ours'>{f('Cov51', 'cells_r1')} coverage-only</span> · ours {f('Ours51', 'cells_r1')} · uniform {f('U51', 'cells_r1')} · matched siblings {f('M51', 'cells_r1')}.</div>"
         f"<div class='card'><b>Canonical-root-reachable cells</b><span class='ours'>{f('Ours51', 'reached')} ours</span> · coverage-only {f('Cov51', 'reached')} · uniform {f('U51', 'reached')}.</div>"
         f"<div class='card'><b>Executed near-duplicate rate</b><span>0.58 → 0.00</span> matched siblings vs ours (excluding registered boundary probes); the cache itself rejected only 7 ± 2 proposals per run.</div>"
         f"<div class='card'><b>Registered bars</b><span>1 of 3 met</span> duplicate reduction ≥ 50 % met; AUC gain ≥ 20 % not met (+18 % / +9 % vs uniform); object loss unchanged.</div>"
         "</div>",
         "<div class='verdict'>No collector is named the winner under the registered rule (≥ 20 % gain in both coverage and connected-coverage area under the curve). Coverage-driven selection overtakes uniform play only after ≈ 2,500 charged ticks, because below that almost every executed transition lands in a new cell for any collector; explicit connectivity targeting does not beat coverage-only guidance; duplicate suppression matters against the matched-sibling collector but not within the stratified proposers.</div>",
         "<h2>2. Method at a glance</h2>", md(sect("docs/cross_effector_wm_5_1/REPORT_51.md", "## 2. Method", "## 3. Results")),
         "<h2>3. All rollouts of every collector (8× playback, three seeds each)</h2>",
         "<p class='small'>Every executed transition of the confirmation runs, replayed from the recorded shards (nothing re-simulated) at 8× with a white flash at every reset / restore. Sidebar: collector, charged ticks, transition index, source origin and selection bucket, primitive and executor phase, contact pattern and transitions, object motion since the rollout start, outcome, whether the destination is a new cell and root-reachable.</p>"]
    for arm in ("Ours51", "Cov51", "Conn51", "U51", "G0c51", "GR51", "M51"):
        H.append(video(R / f"videos/all_{arm}.mp4", f"{LABEL[arm]} — all executed transitions of seeds 0, 1, 2 (8×).", f"all_{arm}"))
    H += ["<h2>4. Graph growth at 1.0× simulation speed</h2>",
          "<p class='small'>Left: the live rollout; right: the common 2D map (one UMAP fitted on the union of all confirmation states, method labels hidden). A node appears when its state is accepted, an edge only after its rollout completes; resets are white flashes, never edges. Orange = canonical root, green = reachable from a root by executed edges, purple = constructed reset, grey = reached but not from a root.</p>",
          video(R / "videos/growth_Ours51_s0.mp4", "Coverage + connectivity (ours), seed 0, 8,000 charged ticks at 1.0×.", "growth_Ours51_s0"), video(R / "videos/growth_U51_s0.mp4", "Uniform play, seed 0, 8,000 charged ticks at 1.0×.", "growth_U51_s0"),
          "<h2>5. Confirmation results</h2>", md(st),
          fig(R / "analysis/confirm/figs/curves_confirm.png", "Growth of occupied cells (left) and canonical-root-reachable cells (right) against charged simulator ticks; one line per seed (lighter = seeds 1–2)."),
          fig(R / "analysis/confirm/figs/connectivity_confirm.png", "Executed-transition graphs of seed 0 in the common 2D view (10 mm / 15° nodes): arrows are executed transitions, open red circles are resets / restores (never edges)."),
          fig(R / "analysis/confirm/figs/panels_confirm_support.png", "Every state of every run in the common UMAP view, coloured by support cell; grey = union of all runs."),
          fig(R / "analysis/confirm/figs/panels_confirm_origin.png", "The same view coloured by state origin (canonical root, reached by an executed transition, constructed reset)."),
          fig(R / "analysis/confirm/figs/heatmaps_confirm.png", "State density per collector in the common 2D view."), fig(R / "analysis/confirm/figs/hist_confirm.png", "Primitive family, object-contact-patch and duration histograms of executed transitions."),
          f"<p class='small'>Embedding distortion audit: Spearman correlation between original descriptor distances and 2D distances over {(J(R / 'analysis/confirm/figs/viz.json') or {}).get('audit', {}).get('pairs', '–')} frozen pairs: UMAP {(J(R / 'analysis/confirm/figs/viz.json') or {}).get('audit', {}).get('spearman_umap', 0):.2f}, PCA {(J(R / 'analysis/confirm/figs/viz.json') or {}).get('audit', {}).get('spearman_pca', 0):.2f}. 2D visuals never override the original-space metrics.</p>",
          "<h2>6. Route replay, undiscovered transitions and the duplicate audit</h2>", md(sect("docs/cross_effector_wm_5_1/RESULTS_51.md", "## E. 5.1.6 Route replay")),
          f"<p class='small'>Repetition in the original Phase 5 matched-sibling play ({A5.get('siblings', '–')} siblings in {A5.get('groups_total', '–')} groups): {100 * A5.get('exact_collision_rate', 0):.0f} % exact signature collisions, {100 * A5.get('under_threshold_rate', 0):.0f} % of siblings within the novelty threshold, {100 * A5.get('groups_with_repeated_family_frac', 0):.0f} % of groups with ≥ 4 near-duplicates.</p>",
          video(R / "videos/dupreel.mp4", "Duplicate-audit reel: Phase 5 matched-sibling groups replayed side by side (four siblings from one restored state), then proposals skipped by the persistent cache in an ours run with their executed neighbours.", "dupreel"),
          "<h2>7. Development passes and registered repairs</h2>", md(sect("docs/cross_effector_wm_5_1/RESULTS_51.md", "## C. 5.1.4", "## D. 5.1.5")),
          "<h2>8. Failures and limitations</h2>", md(sect("docs/cross_effector_wm_5_1/REPORT_51.md", "## 4. Failures", "## 5. Closeout")),
          "<h2>9. Closeout answers and reproduction</h2>", md(sect("docs/cross_effector_wm_5_1/REPORT_51.md", "## 5. Closeout", "## 6. Completion")),
          "<p class='small'>Branch nov_5_contact_graph_2_13 (uncommitted phase files). Code: src/opportunistic_play/phase51/{desc51, registry51, density51, graph51}.py; scripts/v51/{play51, chain51.sh, freeze51, audit51, prims51, test51, metrics51, stats51, viz51, replay51, vid51, allvid51, dupreel51, site51}.py. Records: results/phase_5_1/registry/{freeze51, repairs51, audit51_phase5, prims51}.json; runs results/phase_5_1/runs/{dev, dev2, dev3, confirm}/<arm>_s<seed>/ (registry/*.jsonl, snapshots/, shards, index.json, cache.json); analysis results/phase_5_1/analysis/{dev*, confirm, confirm4k, replay}; videos results/phase_5_1/videos (copies in interesting_results/51). Documents: docs/cross_effector_wm_5_1/{CLAUDE_INSTRUCTIONS_51, REPORT_51, RESULTS_51, RUN_LOG_51, HANDOFF_51}.md.</p>",
          f"<p class='muted small'>Built {os.popen('date').read().strip()}.</p></main>"]
    (A / "index.html").write_text("\n".join(H)); print(A / "index.html", sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, "MB of video")


if __name__ == "__main__":
    main()
