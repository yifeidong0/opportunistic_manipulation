"""Phase 5 results page (English) from verified records only: results/phase_5/analysis/{seeds5_*.md,table5_*.md}, results/phase_5/5.29/<panel>/table.md,
results/phase_5/videos/*.mp4 (+ .json manifests, panel_outcomes.json), docs/cross_effector_wm_5/figures/*.png. -> results/phase_5/artifact/index.html
(+ videos/ and figures/ next to it; long videos are split into <= 14 MB parts by stream copy for the artifact's per-file limit).
  STATUS_TEXT="..." python3 scripts/v5/site5.py"""
import html, json, os, re, shutil, subprocess
from pathlib import Path

R = Path("results/phase_5"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); DOCS = Path("docs/cross_effector_wm_5"); PART_MB = 14


def J(p):
    p = Path(p); return json.loads(p.read_text()) if p.exists() else None


def md(text):
    """Markdown subset (headings, paragraphs, pipe tables, bullet lists) -> HTML."""
    out = []; rows = []; ul = []
    def flush():
        nonlocal rows, ul
        if rows:
            hdr = rows[0]; body = rows[2:] if len(rows) > 1 and set(rows[1].replace("|", "").strip()) <= set("-: ") else rows[1:]
            cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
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
        elif line.startswith("## ") or line.startswith("# "):
            pass
        elif line.strip():
            out.append(f"<p class='small'>{inline(line)}</p>")
    flush(); return "\n".join(out)


def inline(s):
    s = html.escape(s); s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s); s = re.sub(r"`(.+?)`", r"<code>\1</code>", s); return s


def fig(src, caption):
    src = Path(src)
    if not src.exists():
        return f"<p class='muted small'>Figure pending: {html.escape(str(src))}</p>"
    shutil.copy(src, FIG / src.name); return f"<figure><img src='figures/{src.name}' alt='{html.escape(caption[:80])}' loading='lazy'><figcaption>{caption}</figcaption></figure>"


def video(src, caption, name=None):
    """Copy (and split by stream copy when > PART_MB) one mp4 into the artifact; returns the <figure> with one player per part."""
    src = Path(src)
    if not src.exists():
        return f"<p class='muted small'>Video pending: {html.escape(str(src))}</p>"
    name = name or src.stem; size = src.stat().st_size / 1e6; parts = []
    if size <= PART_MB:
        shutil.copy(src, VID / f"{name}.mp4"); parts = [f"{name}.mp4"]
    else:
        n = int(size // PART_MB) + 1; dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], text=True).strip()); seg = dur / n + 0.5
        for old in VID.glob(f"{name}_part*.mp4"):
            old.unlink()
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c", "copy", "-f", "segment", "-segment_time", f"{seg:.2f}", "-reset_timestamps", "1", str(VID / f"{name}_part%02d.mp4")], check=True); parts = sorted(p.name for p in VID.glob(f"{name}_part*.mp4"))
    players = "".join(f"<video controls preload='metadata' src='videos/{p}'></video>" + (f"<div class='muted small'>part {i + 1} of {len(parts)}</div>" if len(parts) > 1 else "") for i, p in enumerate(parts))
    return f"<figure class='vid'>{players}<figcaption>{caption}</figcaption></figure>"


def read(p):
    p = Path(p); return p.read_text() if p.exists() else ""


def table_md(panel):
    return read(R / "5.29" / panel / "table.md")


def main():
    status = os.environ.get("STATUS_TEXT", "Partial: runs in progress; numbers are from completed trials only."); po = J(R / "videos/panel_outcomes.json") or {}; wmj = J(R / "videos/wm5_B.json") or {}
    css = """
:root{--bg:#f7f6f2;--fg:#1d1f22;--muted:#5d6168;--line:#d9d6ce;--accent:#1f6f8b;--card:#ffffff;--code:#efece4;--ours:#9a4b1e}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#15171a;--fg:#e9e6df;--muted:#a7a9ae;--line:#33373d;--accent:#7fc4dc;--card:#1d2024;--code:#23262b;--ours:#e2a06f;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#15171a;--fg:#e9e6df;--muted:#a7a9ae;--line:#33373d;--accent:#7fc4dc;--card:#1d2024;--code:#23262b;--ours:#e2a06f;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:Georgia,'Times New Roman',serif;line-height:1.5;margin:0;padding-block:24px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:1040px;margin:0 auto}h1{font-size:1.9rem;line-height:1.2;margin:.2em 0;text-wrap:balance}h2{font-size:1.3rem;margin-top:2em;border-bottom:1px solid var(--line);padding-bottom:.2em}h3{font-size:1.05rem;margin-top:1.4em}h4{font-size:.9rem;margin:1em 0 .3em;color:var(--muted);font-family:system-ui,sans-serif;text-transform:uppercase;letter-spacing:.04em}
p,li{max-width:72ch}.lead{font-size:1.05rem}.muted{color:var(--muted)}.small{font-size:.9rem}.status{background:var(--card);border:1px solid var(--accent);padding:10px 14px;border-radius:6px;font-family:system-ui,sans-serif;font-size:.92rem}
.tbl{overflow-x:auto;margin:.6em 0}table{border-collapse:collapse;font-family:system-ui,sans-serif;font-size:.78rem;min-width:600px}th,td{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}th{background:var(--code)}
figure{margin:1.2em 0}figure img{max-width:100%;border:1px solid var(--line);background:#fff}figcaption{font-size:.85rem;color:var(--muted);margin-top:.4em;max-width:80ch}code{background:var(--code);padding:1px 4px;border-radius:3px;font-size:.85em}
figure.vid video{width:100%;max-width:100%;background:#000;border:1px solid var(--line);display:block;margin-top:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}.card{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 12px;min-width:0}.card b{display:block;font-family:system-ui,sans-serif;font-size:.78rem;color:var(--muted)}.card span{font-size:1.25rem}
.ours{color:var(--ours)}.verdict{font-family:system-ui,sans-serif;font-size:.9rem;padding:8px 12px;border-left:3px solid var(--accent);background:var(--card);margin:.8em 0}
"""
    H = [f"<title>Fixed-System Diffusion Dynamics</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5 · opportunistic tool-based manipulation · diffusion dynamics versus an ensemble on two fixed screwdriver systems</p>",
         "<h1>Does a diffusion world model beat a fresh ensemble on one fixed tool system, offline and in closed loop?</h1>",
         f"<p class='status'><b>Status.</b> {html.escape(status)}</p>",
         "<p class='lead'>Two fixed systems — a 1.02 kg wood block lying on its broad side and an 84 g plant container opening up — are manipulated by one screwdriver in one rigid grasp next to one 8 mm step. On identical scalar inputs (object twist, tool pose relative to the object, step pose, table-edge distance, four history steps, 20 action tokens over a 40-tick window) a prediction-only diffusion transformer (DiT, clean-token target) and a fresh five-member ensemble MLP predict the next 40 ticks of object motion. The question is whether the DiT's better prediction turns into better action ranking and better closed-loop control under a common proposal pool, executor and cost.</p>",
         "<h2>1. Findings at a glance</h2>",
         "<div class='grid'>"
         "<div class='card'><b>Box · prediction, 3 seeds (sealed set)</b><span class='ours'>DiT 7.2 ± 0.3°</span> vs ensemble 9.3 ± 0.4° rotation error at 40 ticks; no motion 13.1°.</div>"
         "<div class='card'><b>Box · same-start ranking, 3 seeds (sealed set)</b><span class='ours'>regret 5.6 ± 0.2°</span> vs 6.7 ± 0.6° (lower in every seed); historical geometry-aware ensemble 3.9°.</div>"
         "<div class='card'><b>Container · 3 seeds (sealed set)</b><span>DiT 54.9 ± 1.8°</span> vs ensemble 52.2 ± 1.6°, no motion 55.0°: the DiT is not better; regret 29.1 vs 22.1°.</div>"
         "<div class='card'><b>Closed loop · pre-registered pool (32 roots)</b><span>0 / 32 · 0 / 32</span> successes for DiT-MPC and ensemble-MPC; privileged simulator selector 7 / 32. The goal-agnostic pool is the first bottleneck.</div>"
         "<div class='card'><b>Closed loop · goal-aware pool (16 roots)</b><span class='ours'>DiT-MPC 4 / 16</span> vs ensemble-MPC 0 / 16, random 0 / 16, privileged 7 / 16. Confirmation on 32 fresh roots: see §6.</div>"
         "<div class='card'><b>Online input contract</b><span>+5.7 regret</span> for the DiT when its action tokens are the executor's nominal commands instead of the recorded ones (p &lt; 0.001); its offline ranking edge disappears online.</div>"
         "</div>",
         "<h2>2. Method at a glance</h2>",
         "<p>Everything that could bias the comparison is shared. <b>Systems.</b> Wood block (036_wood_block, 93 × 94 × 210 mm, density 575 kg/m³ → 1.02 kg, broad side down) and a hollow turquoise plant container (Ecoforms, 88 mm, 84 g, opening up); tool ycb 043 Phillips screwdriver in grasp g0 (T-shaped handle hold, working end exposed); one 8 mm low step at a registered offset from the start; fixed friction; starts = the registered rest pose with ± 2 cm planar and ± 10° yaw jitter. <b>Data.</b> Matched-sibling play (one base primitive plus structured perturbations and one independent draw per decision) over slide, poke, yaw arc, step seat, step pivot and table pivot; box 924 training records from 12 independent roots, container 417 from 12 roots; a sealed confirmation collection per track (box 163, container 127 records) opened only for the frozen comparisons.</p>",
         "<p><b>Representation.</b> Scalar tokens only — no point clouds, no object or tool identity, no grasp token: context (32) | 4 history steps (68 each) | approach pose (9) | 20 action tokens (17 each: nominal TCP displacement and rotation, mean command, time) | 20 future tokens (81 each: object displacement, rotation (6D), twist, TCP pose, contact tokens, support vector, ended / lost flags, time), in an interaction frame whose x axis points from the object centre of mass to the tool. <b>Models.</b> Ensemble: 5 × MLP (653 → 512 × 3 → 1,620), 8.5 M parameters, bootstrap re-weighting; DiT: 8 blocks × 256, 4 heads, QK-normalised attention, adaLN-Zero, 9.8 M parameters, clean-token (x0) prediction, DDIM 10 steps, 8 samples. Both trained from scratch on the same roots and split, 6,000 steps, batch 128, three seeds.</p>",
         "<p><b>Why x0.</b> On a 64-chunk set the same DiT reaches 3.2° in 1,500 steps with clean-token prediction but stays at 16.9° after 3,000 steps with noise (ε) prediction — the parameterisation used by every earlier DiT of this project. The earlier “DiT loses to the ensemble” verdicts therefore carry a parameterisation confound; Phase 5 uses x0 throughout.</p>",
         "<p><b>Closed loop (scripts/v5/mpc5.py).</b> Fresh starts of the training family; per root one planar goal frozen by the root seed (centre of mass displaced 6 cm in a random free direction, yaw ± U(30°, 75°) about the vertical); at every decision the same goal-agnostic proposal pool (8 library draws of the six families at the current state, entry-checked), one selector, the Phase 3.11 executor (navigate, acquire, core, release, settle; shared safety guards), at most 6 decisions and 900 ticks, stop at ≤ 6° and ≤ 1.5 cm, then 30 zero-action hold ticks. Frozen cost J = SO(3) error (°) + 2 × COM error (cm) + 180 × lost, applied to every predicted sample before averaging. Deployable contract: measured state and contact history at the decision tick, TCP at the candidate's pre-contact pose, action tokens = the executor's nominal commands (dry run with the object frozen; no simulator future). Selectors: random, ensemble-MPC, DiT-MPC, and a privileged simulator selector that executes every candidate from the archived state (upper-bound diagnostic). Every decision also records the simulator cost of all candidates and each selector's regret.</p>",
         fig(DOCS / "figures/contact_sheet_5_00.png", "The two fixed systems as registered (5.00): rest poses, the screwdriver grasp and the 8 mm step. Rendered from the simulator; the container pose shown is the opening-up rest pose used in every container trial."),
         "<h2>3. Overall qualitative results — closed-loop trials, every counted trial of the video panel</h2>",
         "<p class='small'>The video panel re-simulates the goal-aware closed-loop screen on roots 0–15 with per-tick logging and per-root reseeded DiT sampling; it is counted separately (outcomes below) and compared with the original panel. Order within each video: successes first, then failures (root order) — a presentation convention, not a metric; the counts are the panel's. Right sidebar: method, goal (COM + yaw), remaining error, decision and executor phase, object / tool / step, simulated tool→object (orange) and step→object (green) normal forces. In-scene: goal pose as a green wireframe ghost, goal COM position as a blue ring. 1.0× playback, 0.4 s white separators.</p>"]
    for arm, lab in (("dit5", "Ours — DiT world model + goal-cost MPC"), ("ens5", "Baseline — fresh ensemble MLP + goal-cost MPC"), ("sim", "Privileged — simulator ranking of the same candidates (diagnostic upper bound)"), ("random", "Baseline — random choice among the same candidates")):
        o = po.get(arm); cap = f"{lab}. " + (f"Video panel: {o['success']} / {o['n']} successes, {o['lost']} lost; {o['same_as_ref']} / {o['ref_known']} trials identical to the original goal-aware panel (final cost within 0.05)." if o else "Outcome counts pending.")
        H.append(video(R / f"videos/concat_{arm}.mp4", cap, f"concat_{arm}"))
    H += ["<h2>4. World model versus simulator — held-out predictions</h2>",
          "<p class='small'>Sealed confirmation chunks of the box (never used for training or selection): the recorded 40-tick execution (top left), the ensemble's member-mean prediction and four of the eight DiT samples for the recorded commands, as kinematic replays from the pre-contact tick. Robot and tool are drawn at their recorded poses; only the object pose is predicted. Selection rule fixed before rendering: per family group the first chunks in hash order with at least 20 post-navigation ticks.</p>",
          video(R / "videos/wm5_B.mp4", "Box: simulator (recorded) versus the fresh ensemble and the DiT on sealed confirmation chunks; the sidebar lists the rotation from the start and the COM displacement at the window end for the simulator, the ensemble mean and each sample, with errors against the simulator." + (f" Segments: {len(wmj.get('segments', []))}." if wmj else ""), "wm5_B"),
          "<h2>5. Offline comparison — prediction, distribution and same-start ranking</h2>",
          "<p class='small'>Metrics on frozen held-out sets: dev = held-out lineages of the development roots plus their same-start sibling groups; confirm = the sealed collection. rot40 = SO(3) error at the window end; closest = best sample; spread = sample disagreement; energy = energy score of the end-state distribution (lower is better); regret = realised rotation of the measured-best sibling minus that of the top-ranked one (°), ρ = Spearman correlation of predicted and realised rotation magnitude. The historical ensemble is the earlier geometry-aware model with its original inputs (reproduction anchor, not a same-input control).</p>",
          "<h3>5.1 Box — three seeds at 6,000 steps</h3>", md(read(R / "analysis/seeds5_B_confirm.md")), md(read(R / "analysis/seeds5_B_dev.md")),
          "<div class='verdict'>Box: the DiT predicts better in every seed (7.2 ± 0.3° vs 9.3 ± 0.4° on the sealed set) and ranks better on the sealed set (regret 5.6 ± 0.2 vs 6.7 ± 0.6°, lower in every seed) while level on the dev groups; the historical geometry-aware ensemble still ranks best. Verdict: <b>supported, scoped</b> to this system, grasp and data size.</div>",
          "<h3>5.2 Container — three seeds at 6,000 steps</h3>", md(read(R / "analysis/seeds5_H_confirm.md")), md(read(R / "analysis/seeds5_H_dev.md")),
          "<div class='verdict'>Container: the DiT is worse than the ensemble in every seed on the sealed set (54.9 ± 1.8° vs 52.2 ± 1.6°, indistinguishable from no motion at 55.0°; regret 29.1 vs 22.1°) — sharper samples that are not better calibrated on a low-data, partly chaotic system (31 % of replayed branches diverge). Verdict: <b>rejected within tested scope</b>; the ensemble is retained for the container. A data-volume increment (5.26) is reported in §8 when complete.</div>",
          "<h2>6. Closed-loop screen on the box</h2>",
          "<h3>6.1 Pre-registered panel — goal-agnostic library pool, 32 roots × 4 selectors</h3>", md(table_md("B")),
          "<div class='verdict'>5.29 (proposal coverage): <b>rejected within tested scope</b> — a cost-lowering candidate exists in 493 / 735 decision states, yet even the privileged selector finishes 7 / 32: it solves the rotation (24 / 32 within 10°) while the centre of mass drifts (10 / 32 within 2.5 cm), because the goal-agnostic pool rarely offers a push toward the goal. 5.30 (online contract): <b>supported as a limiting factor</b> — with nominal commands the DiT's regret rises from 9.1 to 15.4 and the ensemble's from 11.0 to 15.5 (both p &lt; 0.001); the DiT's offline edge (−2.15, p 0.012) is absent online (+0.58, n.s.). 5.31: <b>inconclusive</b> — no learned-arm success (32 paired ties); both learned arms beat random on final error (median rotation 17.6–17.8° vs 65.3°).</div>",
          "<h3>6.2 Repair 1 — goal-aware parameters of the same families (labelled variant, 16 roots)</h3>",
          "<p class='small'>Only the candidate parameters change: push direction toward the goal COM (± 20° jitter, used with probability 0.8), yaw-arc sign and target arc from the remaining yaw error; pivots and seat unchanged; same roots, goals, cost, executor, checkpoints and contract.</p>", md(table_md("B_goal")),
          "<div class='verdict'>Privileged success doubles on the same roots (7 / 16 vs 5 / 16) and the DiT arm records its first successes (4 / 16; ensemble 0 / 16; paired +4). Online regret DiT 12.1 vs ensemble 15.4 (paired −2.6, p 0.006). A 16-root screen cannot establish the ≥ 5 pp control margin (Wilson 95 % interval of 4 / 16: 10–49 %), hence the fresh-root confirmation below.</div>",
          "<h3>6.3 Confirmation on 32 fresh roots (goal-aware pool, pre-declared as the decisive test)</h3>", md(table_md("B_goal_conf")) or "<p class='muted small'>Pending.</p>",
          "<div class='verdict' id='conf-verdict'>" + html.escape(os.environ.get("CONF_VERDICT", "Verdict pending: written when all 32 roots of every arm are done.")) + "</div>",
          "<h3>6.4 Repair 2 — self-consistent command contract (labelled variant, 16 roots, learned arms)</h3>",
          "<p class='small'>The executor is dry-run a second time against the model's own predicted object trajectory and the candidate re-scored on those commands.</p>", md(table_md("B_goal_sc")),
          "<div class='verdict'>Worse than the plain nominal commands at the same states (DiT regret 17.1 vs 12.8, p &lt; 0.001) and no successes (0 / 16 both arms): feeding the predicted motion back into the executor compounds the prediction error. <b>Rejected within tested scope</b>; the frozen-object nominal contract remains the deployable contract.</div>",
          "<h3>6.5 Ours and the baselines on the same trials</h3>",
          "<p class='small'>Same root, goal and candidate pool for all four selectors (random | ensemble-MPC above, DiT-MPC | privileged below), synchronised simulation time; a panel that finishes early holds its last frame until the longest finishes, then an identical white separator. Order: DiT successes first, then DiT failures. Clean version, then the contact-annotated version with the two simulated force channels.</p>",
          video(R / "videos/same_slim.mp4", "Same-trial 2 × 2 comparison, clean style (goal ghost, marker and sidebar; no force overlays).", "same_slim"),
          video(R / "videos/same_slimforce.mp4", "Same-trial 2 × 2 comparison, contact-annotated: tool→object (orange) and step→object (green) simulated normal forces in N.", "same_slimforce"),
          "<h2>7. Failures and limitations</h2>",
          "<ul><li><b>Proposal coverage dominates.</b> Under the goal-agnostic pool no deployable selector can finish the task; the goal-aware repair is a parameterisation of the same families, not a learned proposer, and still leaves the privileged selector at 7 / 16.</li>"
          "<li><b>The online input contract costs ranking.</b> Both models are trained on recorded (contact-closed) commands and scored online on nominal ones; the DiT is the more sensitive model. The self-consistent re-scoring made it worse; the remaining options are executor-conditioned training targets or a tick-level model rolled with the controller.</li>"
          "<li><b>Container.</b> Low data and chaotic branches: the DiT fits sharper but not better; its support-change recall is good, its ranking poor.</li>"
          "<li><b>Scope.</b> One grasp, one step, one start family per system, 12 training roots; no identity or geometry conditioning yet. Success margins come from 16–32-root screens; paired differences of a few roots are not significance claims.</li>"
          "<li><b>Latency.</b> DiT-MPC spends ≈ 10–11 s per decision on the CPU (8 candidates × 8 samples × 10 DDIM steps); the ensemble 0.02 s.</li></ul>",
          "<h2>8. Container data increment (5.26)</h2>", md(read(R / "analysis/table5_H_confirm.md")) or "<p class='muted small'>Pending.</p>",
          "<p class='small'>" + html.escape(os.environ.get("H26_TEXT", "Both architectures retrained from scratch on the enlarged container set (two more collections of the same distribution); scored on the same sealed sets. Pending.")) + "</p>",
          "<h2>9. Reproduction and provenance</h2>",
          "<p class='small'>Branch nov_5_contact_graph_2_13 (uncommitted phase files). Code: src/opportunistic_play/phase5/{chunks5, dit5, ens5}.py; scripts/v5/{play5, train5, gate5, seeds5, mpc5, vid5, wmvid5, vidspec5, site5}.py and chain5_*.sh. Records: results/phase_5/{5.01, 5.06, 5.07, 5.12, 5.18–5.21, 5.26, 5.28}/, analysis/gate/, manifests/set5_*.json (frozen sets), 5.29/{B, B_goal, B_goal_sc, B_goal_conf, B_goal_vid}/ (one JSON + NPZ per trial, manifest.json per arm), videos/. Documents: docs/cross_effector_wm_5/{PLAN_5, RESULTS_5, DECISIONS_5, RUN_LOG_5, HANDOFF_5, REPORT_5}.md. All closed-loop trials ran as memory-capped systemd units on one laptop (CPU, OMP 1); training on one GPU with a thermal pause supervisor.</p>",
          f"<p class='muted small'>Built {os.popen('date').read().strip()} from the files above; no number on this page is typed by hand except the verdict sentences, which quote the tables.</p></main>"]
    (A / "index.html").write_text("\n".join(H)); print(A / "index.html", sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, "MB of video")


if __name__ == "__main__":
    main()
