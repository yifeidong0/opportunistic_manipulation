"""Phase 2.10b artifact page from verified records on disk -> artifacts/cross-effector-wm-2-10b/index.html. Numbers come from result files
(early.json, value_eval.json, atlas stats, trial records via scripts/v210b/summary210b.py); prose that is not a number is written here.
A missing input leaves its section marked pending, never filled with placeholders.
  python scripts/v210b/page210b.py "<status line>" """
import html, json, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v210b")
OUT = Path("artifacts/cross-effector-wm-2-10b"); R = Path("results/oplay210b"); D = Path("docs/cross_effector_wm_2_11")
J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
esc = html.escape

CSS = """
:root{--ink:#1d2329;--mut:#5b6670;--line:#dde2e6;--bg:#fbfbfa;--acc:#1f5fa8;--acc2:#b35a12;--ok:#2f7d4f;--warn:#9a6a00}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 'Inter',system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1060px;margin:0 auto;padding:28px 22px 80px}h1{font-size:30px;line-height:1.2;margin:8px 0 6px}h2{font-size:22px;margin:44px 0 10px;padding-top:6px;border-top:1px solid var(--line)}
h3{font-size:17px;margin:24px 0 6px}.sub{color:var(--mut);font-size:15px}.status{display:inline-block;padding:3px 10px;border-radius:12px;background:#fff3d6;color:#6b4b00;font-size:13px;font-weight:600}
.box{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:14px 0}.lead{font-size:17px}
table{border-collapse:collapse;width:100%;font-size:14px;background:#fff}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:#f3f5f6;font-weight:600}
.tw{overflow-x:auto;margin:10px 0}.note{color:var(--mut);font-size:14px}.cap{color:var(--mut);font-size:14px;margin:4px 0 18px}code{font-size:13px;background:#f1f3f4;padding:1px 4px;border-radius:4px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}.pend{color:var(--warn);font-weight:600}
svg text{font-family:inherit}video{width:100%;border-radius:8px;background:#000}
"""


def md2html(md):
    """Paragraphs and pipe tables (the summary's Markdown blocks) to HTML."""
    out, tab = [], []
    def flush():
        if tab:
            rows = [r.strip("|").split("|") for r in tab if not set(r.replace("|", "").strip()) <= set("-: ")]
            out.append("<div class='tw'><table>" + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{esc(c.strip())}</{'th' if i == 0 else 'td'}>" for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table></div>"); tab.clear()
    for line in md.split("\n"):
        if line.startswith("|"):
            tab.append(line); continue
        flush()
        if line.strip():
            out.append(f"<p>{esc(line)}</p>")
    flush(); return "".join(out)


def pct(r):
    return f"{r['k']}/{r['n']} ({r['pct']} %)" if r and r.get("n") else "–"


def pipeline_svg():
    box = lambda x, y, w, t, c="#eef3f9": f'<rect x="{x}" y="{y}" width="{w}" height="46" rx="8" fill="{c}" stroke="#9fb3c8"/><text x="{x + w / 2}" y="{y + 28}" text-anchor="middle" font-size="13">{t}</text>'
    arr = lambda x1, y1, x2, y2: f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#5b6670" stroke-width="1.6" marker-end="url(#a)"/>'
    s = ['<svg viewBox="0 0 1000 250" width="100%" role="img" aria-label="Method pipeline"><defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#5b6670"/></marker></defs>',
         '<text x="10" y="18" font-size="13" fill="#1f5fa8" font-weight="600">H1 · transfer-guided play for a new held tool B</text>',
         box(10, 30, 170, "goal-free play, source tools"), arr(180, 53, 210, 53), box(210, 30, 190, "contact-effect atlas"), arr(400, 53, 430, 53), box(430, 30, 200, "B play: explore where the atlas", "#fdf1e6"),
         arr(630, 53, 660, 53), box(660, 30, 150, "shared world model"), arr(810, 53, 840, 53), box(840, 30, 150, "MPC (all tasks)"),
         '<text x="430" y="94" font-size="12" fill="#5b6670">expects rare contact modes for B</text>',
         '<text x="10" y="138" font-size="13" fill="#b35a12" font-weight="600">H2 · goal-conditioned reachability from the same play</text>',
         box(10, 150, 170, "play chains (no goals)"), arr(180, 173, 210, 173), box(210, 150, 190, "hindsight goals → V(s, g)"), arr(400, 173, 430, 173), box(430, 150, 200, "rank 256 cheap proposals", "#fdf1e6"),
         arr(630, 173, 660, 173), box(660, 150, 150, "24 → world model"), arr(810, 173, 840, 173), box(840, 150, 150, "MPC choice"),
         '<text x="430" y="214" font-size="12" fill="#5b6670">outcome model predicts each successor; V scores it</text>', '</svg>']
    return "".join(s)


def curve_svg(series, xs, ymax=100):
    W, H, l, b, t, r = 640, 260, 46, 34, 14, 120; X = lambda x: l + (W - l - r) * x / xs[-1]; Y = lambda y: H - b - (H - b - t) * y / ymax
    cols = ["#1f5fa8", "#b35a12", "#2f7d4f"]; s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Success rate against episode cap">']
    for yv in (0, 25, 50, 75, 100):
        s.append(f'<line x1="{l}" x2="{W - r}" y1="{Y(yv)}" y2="{Y(yv)}" stroke="#e7eaec"/><text x="{l - 8}" y="{Y(yv) + 4}" font-size="11" text-anchor="end" fill="#5b6670">{yv}</text>')
    for xv in (0, 200, 300, 400, 600, 800):
        s.append(f'<text x="{X(xv)}" y="{H - b + 16}" font-size="11" text-anchor="middle" fill="#5b6670">{xv}</text>')
    s.append(f'<text x="{(W - r + l) / 2}" y="{H - 4}" font-size="12" text-anchor="middle" fill="#5b6670">episode cap (control ticks, 10 per second)</text>')
    for i, (name, ys) in enumerate(series):
        pts = " ".join(f"{X(x)},{Y(y)}" for x, y in zip(xs, ys)); s.append(f'<polyline points="{pts}" fill="none" stroke="{cols[i]}" stroke-width="2"/>')
        s.append(f'<text x="{X(xs[-1]) + 6}" y="{Y(ys[-1]) + 4}" font-size="12" fill="{cols[i]}">{esc(name)} {ys[-1]:.0f} %</text>')
    s.append("</svg>"); return "".join(s)


def main():
    status = sys.argv[1] if len(sys.argv) > 1 else "Live, preliminary"; now = time.strftime("%Y-%m-%d %H:%M"); E = J(R / "early.json"); VE = J(R / "value/v1/value_eval.json"); AS = J(R / "atlas/atlas_stats.json")
    S = J(R / "summary.json") or {}
    h = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Borrowed dexterity 2.10b: transfer-guided play and play-learned reachability</title><style>{CSS}</style></head><body><main>",
         f"<span class='status'>{esc(status)}</span><h1>Borrowed dexterity 2.10b: does experience from other held tools make a new tool learn faster, and does a reachability model learned from play pick better pushes?</h1>",
         f"<p class='sub'>A robot arm with a simple parallel gripper holds an everyday object as a tool and pushes, tips and turns a target object on a table, sometimes next to one passive fixture. Simulation only (ManiSkill 3, xArm7). Phase 2.10b (research iteration 2.11), run 2026-11-04 13:47 to 2026-11-05 09:47 CET. Page built {now} CET from result files.</p>"]
    # ---------------------------------------------------------------- videos (overall evidence first)
    A = OUT / "assets"; vid = lambda n, cap: (f"<figure><video controls preload='none' poster='assets/{n}.jpg' src='assets/{n}.mp4'></video><figcaption class='cap'>{cap}</figcaption></figure>" if (A / f"{n}.mp4").exists() else "")
    VC = {"mosaic_force_c10b_m0": "Overall: the frozen 2.10b controller on counted official trials with simulated contact forces — orange arrows and readout: held tool on the object; green: fixture on the object (N/A without a fixture); force timeline under each panel with the 45 N reflex level. Same trials, layout and selection rule as the clean overview below; 0.6x real time, panels time-synchronised, white between episodes. Forces are simulator contact impulses converted to newtons, not a sensor. Curated qualitative evidence, not a success rate.",
          "mosaic_c10b_m0": "Frozen 2.10b controller on counted official trials, replayed exactly at 0.6x real time. Rows: reorientation, reposition, repose; columns: in-domain, one held-out axis (object, tool or OOD fixture), all three held out. Per panel 6 successes that finished within 400 ticks, then 2 failures (first 200 ticks shown), chosen by trial id (the most every panel can fill: the all-held-out columns hold about 30 trials per family); panels are time-synchronised, a finished episode holds its last frame, white separates episodes. Green wireframe: goal pose; blue ring: goal position (scored parts only). Curated qualitative evidence, not a success rate.",
          "overview_2x3": "One counted official trial per task family (columns), clean (top) and with simulated normal forces of the held tool (orange) and of the fixture (green) on the object (bottom); same rollout.",
          "pairs_reorientation": "Ours and the baseline on the same trials (reorientation): left the frozen 2.10b controller, right the Phase 2.10 controller; trials only ours solved, only the baseline solved, both (fewer than planned where too few qualified).",
          "pairs_reposition": "Ours and the baseline on the same trials (reposition).", "pairs_repose": "Ours and the baseline on the same trials (repose).",
          "mosaic_ours210": "Baseline (Phase 2.10 controller under the 2.10b protocol), same layout and selection rule on its own counted official trials.",
          "fixture_pairs": "Same development trial with its fixture (left) and with the box removed (right): trials the fixture helped, then hindered.",
          "h1_pairs": "New held tools (banana, sponge): world model adapted with transfer-guided play (left) vs uniform play (right), same 40k-tick budget, same trial."}
    order = ["overview_2x3", "mosaic_force_c10b_m0"] + [k for k in VC if k not in ("overview_2x3", "mosaic_force_c10b_m0")]
    vids = "".join(vid(n, VC[n]) for n in order)
    if vids:
        h.append("<h2>What the robot does: videos of counted trials</h2><p class='cap'>Exact replays of counted official trials at 0.6x real time. Below the videos: what the phase tests, the verdict and every table.</p>" + vids)
    intro = ["<div class='box lead'><b>What this phase tests.</b> <b>H1:</b> can contact-effect experience of other tools (where a contact on an object tends to make it slide, pivot, tip or brace on a fixture) steer the first interactions of a new held tool so that its dynamics model and task success improve with fewer of its own interactions? <b>H2:</b> can a goal-conditioned reachability model, learned only from goal-free play by relabelling later states as goals, (a) guide play and (b) choose which cheap proposals deserve an expensive world-model rollout in model-predictive control? Both are tested against the strongest simple baselines on the same trials.</div>",
         pipeline_svg(), "<p class='cap'>Two separate contributions on one pipeline. Top (H1): an atlas of source-tool contact events, described by tool- and object-agnostic contact geometry and the contact mode it produced, proposes contacts for the new tool B that are expected to produce modes B has rarely produced, calibrated online by B's own outcomes. Bottom (H2): a reachability model V(s, g) trained from play chains scores the outcome model's predicted successor of each of 256 cheap proposals; the 24 best (plus a random share) go to the world-model rollout.</p>"]
    h += intro
    # ---------------------------------------------------------------- verdict
    h.append("<h2>Current verdict</h2>")
    v = S.get("verdict_html")
    h.append(v if v else "<div class='box'><span class='pend'>Preliminary.</span> Official evaluation has not run yet; the numbers below are development-panel results and diagnostics. The 80 % in-domain and 80 % out-of-domain targets are judged only on the frozen official matrix.</div>")
    # ---------------------------------------------------------------- benchmark
    h.append("<h2>Benchmark: random stable goals, one fixture at most</h2>")
    h.append("<p>Three task families share one goal interface: <b>reorientation</b> (a stable orientation at least 60° away, position free), <b>reposition</b> (planar centre of mass moved 6–18 cm, orientation free) and <b>repose</b> (both). Goal orientations are random stable resting poses of the object (from a per-object stable-pose table; fragile poses such as a box standing on its small end are excluded), half of them a turn about the vertical and half a change of the face it rests on. Success: within 30° and/or 3 cm, resting on the table, for 3 consecutive control ticks after the robot touched it; the episode stops at once. Goals are placed on free table at least 2 cm plus 10 % of the object size from the fixture, with an unobstructed straight path. Every trial's validity (start settles, goal pose is stable) is decided once, without any controller.</p>")
    h.append("<div class='tw'><table><tr><th>Axis</th><th>Training / in-domain</th><th>Held out</th></tr><tr><td>Held tool</td><td>15 tools (10 from Phase 2.10 + tennis ball, flat screwdriver, cup, sponge, banana)</td><td>5 tools: large clamp, knife, scissors, toy airplane, baseball</td></tr><tr><td>Target object</td><td>21 objects (+3 development)</td><td>15 objects</td></tr><tr><td>Fixture</td><td>none, or one box (wall, step, block, rail) from the training ranges</td><td>one box turned 35–45°, taller walls and steps</td></tr><tr><td>Official matrix</td><td colspan='2'>object ID/OOD × tool ID/OOD × fixture none/ID/OOD × 3 families = 36 cells × 30 trials = 1,080 trials per controller, 600-tick cap</td></tr></table></div>")
    # ---------------------------------------------------------------- early ablations
    h.append("<h2>Early ablations: episode length and number of scored proposals</h2>")
    if E:
        C = E["caps"]; byc = C["by_cap"]; g = lambda T, k: byc[str(T)][k] if str(T) in byc else byc[T][k]
        h.append(f"<p><b>Longer episodes help, mostly for repose; 600 ticks is the default.</b> The Phase 2.10 frozen controller under the new protocol on the 144-trial development panel ({C['n']} trials finished{' — partial' if C['n'] < 144 else ''}). One 800-tick run is read at each cap (the controller never sees the cap and stops at success){'; a separate 300-tick run reproduced ' + str(C['check_300']['identical']) + ' of ' + str(C['check_300']['n']) + ' outcomes exactly' if C.get('check_300') else ''}.</p>")
        xs = list(range(0, 801, 50)); h.append(curve_svg([("all trials", C["curve_every_50"])], xs))
        h.append("<p class='cap'>Share of development trials solved by each tick (success stops the episode, so this is the success rate under each cap). Most successes come early (median " + str(C["median_t"]) + " ticks); the curve keeps rising slowly up to 800.</p>")
        h.append("<div class='tw'><table><tr><th>Group</th><th>300 ticks</th><th>400</th><th>600 (default)</th><th>800</th></tr>" + "".join(f"<tr><td>{k.replace('_', ' ')}</td>" + "".join(f"<td>{pct(g(T, k))}</td>" for T in (300, 400, 600, 800)) + "</tr>" for k in ("all", "ID", "OOD", "reorientation", "reposition", "repose", "no_fixture", "fixture")) + "</table></div>")
        if E.get("K"):
            h.append("<h3>Scored proposals K (600 ticks, paired with K = 24)</h3><div class='tw'><table><tr><th>K</th><th>trials</th><th>success</th><th>ID</th><th>OOD</th><th>repose</th><th>paired points vs K = 24 [95 % CI]</th><th>planning ms / call</th><th>successes per wall-hour</th></tr>" + "".join(
                f"<tr><td>{k}</td><td>{x['n']}{' (partial)' if x['n'] < 144 else ''}</td><td>{pct(x['sr']['all'])}</td><td>{pct(x['sr']['ID'])}</td><td>{pct(x['sr']['OOD'])}</td><td>{pct(x['sr']['repose'])}</td><td>{x['paired_pts']} [{x['paired_ci'][0]}, {x['paired_ci'][1]}]</td><td>{x['plan_ms']}</td><td>{x['succ_per_wall_hour']}</td></tr>" for k, x in sorted(E["K"].items(), key=lambda z: int(z[0]))) + "</table></div>")
            h.append("<p class='cap'>More scored proposals means more world-model rollouts per decision. A larger K is adopted only if it beats K = 24 on the same trials beyond noise at acceptable cost.</p>")
    else:
        h.append("<p class='pend'>Running.</p>")
    # ---------------------------------------------------------------- H2
    h.append("<h2>H2: a reachability model learned from goal-free play</h2>")
    if VE:
        va, ge = VE["value"], VE["geometric"]; row = lambda k: f"<tr><td>{k.replace('_', ' ')}</td>" + "".join(f"<td>{va[k][hh]['auc']:.3f} / {ge[k][hh]['auc']:.3f}</td><td>{va[k][hh]['brier']:.3f} / {ge[k][hh]['brier']:.3f}</td>" for hh in ("h1", "h2", "h4")) + "</tr>"
        h.append(f"<p><b>Held-out calibration: V separates reachable from unreached goals somewhat better than goal distance, mostly at longer horizons; on goals the play actually reached it is no better at 1-2 primitives.</b> V is trained on {VE['n_train']:,} relabelled (state, goal) pairs from play of 13 training tools on 17 objects and tested on {VE['n_heldout']:,} pairs from 4 held-out objects. Baseline: logistic regression on goal distance only (rotation still needed, support-face change, planar distance, masks).</p>")
        h.append("<div class='tw'><table><tr><th rowspan='2'>Goals</th><th colspan='2'>within 1 primitive</th><th colspan='2'>within 2</th><th colspan='2'>within 4</th></tr><tr><th>AUC V / dist.</th><th>Brier V / dist.</th><th>AUC</th><th>Brier</th><th>AUC</th><th>Brier</th></tr>" + "".join(row(k) for k in ("all", "achieved_goals", "distractors", "support_change", "with_fixture", "joint") if k in va) + "</table></div>")
        h.append("<p class='cap'>AUC: probability that a reached goal scores above an unreached one (higher is better); Brier: mean squared probability error (lower is better). Distractor goals are random stable poses and positions, which play rarely reaches, so they are easy; achieved goals compare goals reached at different depths. Absence of a goal in play does not prove it unreachable: V estimates support in the data, not physics.</p>")
    if S.get("cov_html"):
        h.append(S["cov_html"])
    h2 = S.get("h2_html"); h.append(h2 if h2 else "<p class='pend'>Closed-loop comparison of proposal rankers (M0 original, M2 distance pre-rank, M3 V pre-rank, M4 terminal V, M5 both) on the development panel: running.</p>")
    # ---------------------------------------------------------------- H1
    h.append("<h2>H1: transfer-guided play for a new held tool</h2>")
    if AS:
        m = AS["modes"]; h.append(f"<p>Source atlas: {AS['n']:,} contact events of {len(AS['tools'])} training tools on {AS['objects']} training objects (tip {m['tip']:,}, fixture-braced {m['fixture']:,}, pivot {m['pivot']:,}, slide {m['slide']:,}, no motion {m['none']:,}). New tools B: banana and sponge (no play data in any phase). Arms with equal simulated-tick budgets (counterfactual branches counted): P0 uniform, P1 world-model disagreement, P2 disagreement + novelty, P3 the Phase 2.10 cross-tool library, <b>P4 the new geometry-aware transfer</b>, P5 P4 with shuffled atlas labels (control).</p>")
    h1 = S.get("h1_html") or (md2html(S["h1_md"]) if S.get("h1_md") else None); h.append(h1 if h1 else "<p class='pend'>Play, fine-tuning and evaluation running.</p>")
    if S.get("fix_md"):
        h.append("<h2>Does one passive fixture help?</h2>" + md2html(S["fix_md"]))
    if S.get("wm_md"):
        h.append("<h2>World-model prediction on held-out objects, tools and fixtures</h2>" + md2html(S["wm_md"]))
    if S.get("official_md"):
        h.append("<h2>Official evaluation (frozen controller vs the Phase 2.10 controller)</h2>" + md2html(S["official_md"]))
    # ---------------------------------------------------------------- repro
    h.append("<h2>Reproduction and provenance</h2><div class='box note'>Branch <code>nov_4_cross_effector_2_10b</code>. Instruction <code>docs/cross_effector_wm_2_11/PHASE_2_10B_CLAUDE.md</code>; plan, decisions, run log and handoff in the same folder. Splits <code>SPLITS_210B.json</code>, manifests <code>MANIFEST_210B_*.json</code>, validity <code>VALIDITY_210B_*.json</code>, controllers <code>CONTROLLERS_210B.json</code> (append-only). Trial records <code>results/oplay210b/eval/&lt;controller&gt;/&lt;manifest&gt;_t&lt;cap&gt;/&lt;trial&gt;.json</code>; early ablations <code>results/oplay210b/early.json</code>; V calibration <code>results/oplay210b/value/v1/value_eval.json</code>; atlas <code>results/oplay210b/atlas/</code>. Resume commands: <code>PHASE_2_10B_HANDOFF.md</code>.</div>")
    h.append("</main></body></html>")
    OUT.mkdir(parents=True, exist_ok=True); tmp = OUT / "index.html.tmp"; tmp.write_text("".join(h)); tmp.replace(OUT / "index.html"); print(OUT / "index.html")


if __name__ == "__main__":
    main()
