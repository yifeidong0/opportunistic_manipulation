"""Phase 4.1 / 4.2 results page (English) from verified records only: results/phase_4_1/{manifests,analysis}/*.json, analysis/tables41.md,
analysis/figures/*.png, results/phase_4_2/analysis/{tables42.md, scaling42.png}. -> results/phase_4_1/artifact/index.html (+ figures/).
  STATUS_TEXT="..." python3 scripts/v41/site41.py"""
import html, json, os, re, shutil
from pathlib import Path

R1 = Path("results/phase_4_1"); R2 = Path("results/phase_4_2"); A = R1 / "artifact"; FIG = A / "figures"; FIG.mkdir(parents=True, exist_ok=True)


def J(p):
    p = Path(p); return json.loads(p.read_text()) if p.exists() else None


def md_tables(text):
    """Markdown (headings, paragraphs, pipe tables) -> HTML."""
    out = []; rows = []
    def flush():
        nonlocal rows
        if rows:
            hdr = rows[0]; body = rows[2:] if len(rows) > 1 and set(rows[1].replace("|", "").strip()) <= set("-: ") else rows[1:]
            cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            out.append("<div class='tbl'><table><thead><tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in cells(hdr)) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in cells(r)) + "</tr>" for r in body) + "</tbody></table></div>"); rows = []
    for line in text.splitlines():
        if line.startswith("|"):
            rows.append(line); continue
        flush()
        if line.startswith("### "):
            out.append(f"<h4>{html.escape(line[4:])}</h4>")
        elif line.startswith("# "):
            pass
        elif line.strip():
            out.append(f"<p class='small'>{html.escape(line)}</p>")
    flush(); return "\n".join(out)


def fig(src, caption):
    src = Path(src)
    if not src.exists():
        return f"<p class='muted'>Figure pending: {html.escape(str(src))}</p>"
    shutil.copy(src, FIG / src.name); return f"<figure><img src='figures/{src.name}' alt='{html.escape(caption[:80])}' loading='lazy'><figcaption>{caption}</figcaption></figure>"


def main():
    status = os.environ.get("STATUS_TEXT", "Partial: night run in progress."); cov = J(R1 / "analysis/smoke41_coverage.json"); dat = J(R1 / "manifests/data41.json"); ga = J(R1 / "analysis/gateA41.json"); scr = J(R1 / "analysis/screen41.json")
    t41 = (R1 / "analysis/tables41.md").read_text() if (R1 / "analysis/tables41.md").exists() else ""; t42 = (R2 / "analysis/tables42.md").read_text() if (R2 / "analysis/tables42.md").exists() else ""
    x42 = J(R2 / "manifests/x42.json"); c42 = J(R2 / "manifests/c42.json"); cl = J(R1 / "analysis/closed_gateD.json"); verdict = J(R1 / "analysis/verdict41.json") or {}
    anc = cov["anchor311_on_panel"] if cov else {}
    css = """
:root{--bg:#f7f6f2;--fg:#1d1f22;--muted:#5d6168;--line:#d9d6ce;--accent:#9a4b1e;--card:#ffffff;--code:#efece4}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#15171a;--fg:#e9e6df;--muted:#a7a9ae;--line:#33373d;--accent:#e2a06f;--card:#1d2024;--code:#23262b;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#15171a;--fg:#e9e6df;--muted:#a7a9ae;--line:#33373d;--accent:#e2a06f;--card:#1d2024;--code:#23262b;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:Georgia,'Times New Roman',serif;line-height:1.5;margin:0;padding-block:24px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:980px;margin:0 auto}h1{font-size:1.9rem;line-height:1.2;margin:.2em 0;text-wrap:balance}h2{font-size:1.3rem;margin-top:2em;border-bottom:1px solid var(--line);padding-bottom:.2em}h3{font-size:1.05rem;margin-top:1.4em}h4{font-size:.95rem;margin:1em 0 .3em;color:var(--muted);font-family:system-ui,sans-serif;text-transform:uppercase;letter-spacing:.04em}
p,li{max-width:70ch}.lead{font-size:1.05rem}.muted{color:var(--muted)}.small{font-size:.9rem}.status{background:var(--card);border:1px solid var(--accent);padding:10px 14px;border-radius:6px;font-family:system-ui,sans-serif;font-size:.92rem}
.tbl{overflow-x:auto;margin:.6em 0}table{border-collapse:collapse;font-family:system-ui,sans-serif;font-size:.78rem;min-width:600px}th,td{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}th{background:var(--code)}
figure{margin:1.2em 0}figure img{max-width:100%;border:1px solid var(--line);background:#fff}figcaption{font-size:.85rem;color:var(--muted);margin-top:.4em}code{background:var(--code);padding:1px 4px;border-radius:3px;font-size:.85em}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}.card{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 12px}.card b{display:block;font-family:system-ui,sans-serif;font-size:.8rem;color:var(--muted)}.card span{font-size:1.3rem}
"""
    H = [f"<title>Mode-First Contact DiT</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 4.1 / 4.2 · opportunistic tool-based manipulation · world-model diagnosis</p>",
         "<h1>Can a mode-first, contact-local diffusion world model rank contact-rich actions better than the historical ensemble?</h1>",
         f"<div class='status'><b>Status.</b> {html.escape(status)}</div>",
         "<p class='lead'>Phase 3.12 showed that a masked-token diffusion Transformer (DiT) trained on play data predicts single futures worse than the historical ensemble world model and does not improve closed-loop planning. Phase 4.1 tests four repairs in a controlled, compute-bounded screen: predict contact <em>modes</em> before continuous state, add local tool–object–support geometry, use a fixed densely sampled 40-tick contact window, and train on matched counterfactual siblings. Phase 4.2 asks how prediction and ranking scale with data volume and diversity. All numbers below are measured on held-out chunks of recorded play or on the frozen 96-scene development panel; nothing is tuned on the test split.</p>",
         "<h2>1. Frozen development panel and data</h2>"]
    if cov:
        H.append(f"<div class='grid'><div class='card'><b>Panel scenes (SMOKE41)</b><span>{cov['n']}</span> 32 per stratum: in-domain / unseen instance / unseen category</div><div class='card'><b>Admitted categories</b><span>{len(cov['tool_categories'])} / {len(cov['target_categories'])}</span> tool / target categories ({cov['unique_tools']} tools, {cov['unique_targets']} targets on the panel)</div><div class='card'><b>Anchor-MPC on the panel</b><span>{anc.get('success')} / {anc.get('valid')}</span> valid successes (FINAL311 records, previously evaluated), {anc.get('lost')} objects lost</div><div class='card'><b>Development play data</b><span>{dat['episodes']:,}</span> episodes in {dat['n_contexts']} admitted contexts (30 % of the Phase 3.8 + 3.11 pool)</div></div>")
        H.append("<p class='small'>Rule: tool and target categories (ontology of Phase 3.11) are admitted in a hash order, grown until every stratum has at least 32 admitted scenes; 32 scenes per stratum are then drawn with proportional family × fixture cells. Stratum labels are relative to the Phase 3.11 library split; the Phase 3.8 play pool contains some of the 'unseen-category' objects (inherited caveat). The Gate D micro-panel is 8 scenes per stratum of this panel.</p>")
    H.append("<h2>2. Method at a glance</h2><p>Every chunk starts at the primitive's pre-contact tick with the object state, four history steps (0.2 s apart), the approach pose, the rigid tool-in-gripper transform, the fixture box, the pooled object / tool / support point sets and 16 contact-local pair tokens of the frozen Phase 3.8 feature builder, and 20 action tokens that summarise the next 40 low-level ticks (stride 2). The model predicts 20 future tokens (object displacement, rotation, twist, TCP pose, three contact-pair tokens, support-face vector, ended / lost flags) by denoising. <b>Mode-first</b> variants first run a mode pass that predicts, per tick, the contact relation (free / tool / table / fixture, multi-label), the kinematic regime (none / stick / slide / pivot) and the event (ongoing / released / lost); the sampled labels condition the denoising pass. <b>Local tokens</b> describe the anticipated first contact computed by sweeping the tool along the nominal action path: 8 tool points, 8 object points, 4 support points and a scalar token (tick, distance, approach velocity, normal alignment). All variants share 8 blocks × width 256 (10.2 M parameters), batch 192, 3,000 screening steps, EMA weights with warm-up, DDIM 10 steps and 8 samples at evaluation.</p>")
    H.append("<div class='tbl'><table><thead><tr><th>ID</th><th>Variant</th><th>Question isolated</th></tr></thead><tbody>" + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in [("A0", "compact Phase 3.12-style DiT, future-only (8 anchors, natural horizon)", "reduced-panel reference"), ("A1", "A0 + fixed 40-tick dense horizon", "did variable sparse anchoring hide transitions?"), ("A2", "A1 + flat nine-label auxiliary head", "does any mode supervision help?"), ("A3", "A1 + factorized mode auxiliary heads", "is the non-exclusive representation necessary?"), ("A4", "A3 + mode-first decoder, teacher-forced modes", "maximum value of correct modes"), ("A5", "A4 + predicted-mode conditioning", "deployable mode-first model"), ("A6", "A5 + scheduled oracle / predicted mixing", "exposure control"), ("A7", "A6 + local contact-patch tokens", "proposal-specific local geometry"), ("A8", "A7 without pooled geometry", "local tokens sufficient or complementary?"), ("A9", "A7 + transition-cell-balanced sampler", "balanced optimisation on fixed data"), ("A10", "A9 + matched counterfactual siblings", "paired physical boundaries"), ("A11", "A10 + physics-consistency auxiliaries", "structured continuous supervision")]) + "</tbody></table></div>")
    H.append("<h2>3. Gate A — labels, leakage, implementation</h2>")
    if ga:
        ag = ga["labels"]["kinematic_vs_recorded_token_mode"]; H.append(f"<p><b>{'Passed' if ga['pass'] else 'Failed'}.</b> On {ga['contexts']} contexts ({ga['episodes']:,} episodes, {ga['ticks']:,} ticks): {ga['labels']['counts']['transitions_per_episode']:.1f} label transitions per episode; recorded pivoting ticks are labelled pivot in {100 * ag['pivoting/rolling->pivot']['agree']:.0f} %, recorded tool-sliding ticks slide in {100 * ag['sliding->slide']['agree']:.0f} % (the regime is object-centric: a sticking tool moving the object counts as slide / pivot); the loss label closes every lost record and the released label {100 * ga['labels']['released_at_end_given_tool_contact']:.0f} % of records with tool contact. The local patch tokens are bit-identical after every recorded future state is replaced by noise (no outcome leakage); rotation decoding is proper to 1e-6; no non-finite values; test scenes are disjoint from training and validation scenes. The plan's 100-sequence visual audit was replaced by this numeric audit (deviation).</p>")
    H.append("<h2>4. Gate B — offline screening on 256 held-out chunks</h2><p class='small'>Identical chunks for every model (held-out lineages of the admitted play: 256 random + 64 support-change + complete same-start sibling groups). Rotation errors are geodesic at tick 40 (window end, held at the record end). Ranking: Spearman ρ between predicted and realised rotation magnitude within a sibling group, top-1 regret in degrees. Baselines: no motion; the historical ensemble (anchor controller's tick model, rolled with the recorded actions); the ensemble fine-tuned on Phase 3.11 play. The promotion rule (vs A0) was registered before any variant finished.</p>")
    H.append(fig(R1 / "analysis/figures/gateB41.png", "Screening set: support-change rotation error at tick 40, same-start top-1 regret and factorized-mode F1 per variant (blue) against no motion (grey) and the two ensembles (red). Lower is better for the first two panels."))
    H.append(fig(R1 / "analysis/figures/curves41.png", "Screening runs: training losses and the 256-chunk validation error every 1,000 steps (EMA weights). The dashed line is the no-motion error of the validation chunks."))
    sec = t41.split("### Set `promo`")[0] if "### Set `promo`" in t41 else t41; H.append(md_tables(sec.split("### Screening verdict")[0] if "### Screening verdict" in sec else sec))
    if scr:
        H.append("<h3>Screening verdict</h3>" + md_tables("### Screening verdict" + t41.split("### Screening verdict")[1] if "### Screening verdict" in t41 else ""))
    if "### Set `promo`" in t41:
        H.append("<h2>5. Promoted variants — 1,024-chunk promotion set</h2>" + md_tables("### Set `promo`" + t41.split("### Set `promo`")[1].split("### Set `test`")[0].split("### Screening verdict")[0]))
    if "### Set `test`" in t41:
        H.append("<h2>6. Gate C — untouched test scenes</h2><p class='small'>Test = scenes never used for training, validation or screening (scene hash), the four Phase 3.8 held-out contexts, and held-out lineages of the matched-sibling play. Predicted-mode conditioning determines the verdict; oracle-mode rows are diagnostics.</p>" + md_tables("### Set `test`" + t41.split("### Set `test`")[1].split("### Screening verdict")[0]))
    if cl:
        H.append("<h2>7. Gate D — closed-loop micro-smoke (24 scenes)</h2>" + md_tables(cl.get("md", "")) + f"<p class='small'>{html.escape(cl.get('note', ''))}</p>")
    H.append("<h2>8. Phase 4.2 — data volume and diversity (reduced diagnosis)</h2>")
    if x42:
        lv = x42["levels"]; H.append("<div class='tbl'><table><thead><tr><th>level</th><th>fraction of training scenes</th><th>episodes</th><th>support-change episodes</th><th>sibling groups ≥ 3</th><th>configurations</th><th>contexts</th></tr></thead><tbody>" + "".join(f"<tr><td>X{k}</td><td>{v['frac']}</td><td>{v['achieved']['episodes']:,}</td><td>{v['achieved']['support_change']:,}</td><td>{v['achieved']['sibling_groups_ge3']:,}</td><td>{v['achieved']['configurations']}</td><td>{v['achieved']['contexts']}</td></tr>" for k, v in lv.items()) + "</tbody></table></div><p class='small'>Nested by scene hash; X1 is the whole admitted training pool (the plan's per-configuration quotas are not reached and are reported as such). Diversity levels C1 / C3 / C5 / C10 hold 1,500 training episodes fixed and vary the number of tool × target × grasp × fixture configurations.</p>")
    H.append(fig(R2 / "analysis/scaling42.png", "Reduced scaling diagnosis for the DiT class (one seed): support-change rotation error, same-start regret and ρ against training episodes (X levels) and configurations (C levels), with the ensembles and no motion as dashed references."))
    if t42:
        H.append(md_tables(t42))
    H.append("<h2>9. Verdict, limitations and next step</h2>")
    H.append(f"<p>{html.escape(verdict.get('text', 'Pending: written when the gates close.'))}</p>")
    H.append("<ul class='small'><li>Compute-bounded night run: 3,000 screening steps per variant, two variants extended to 9,000 steps, one seed; a longer schedule may change the ordering of close variants.</li><li>No new qualitative videos were rendered tonight (disk at 100 %); the Phase 3.12 page shows the same planner and panel objects.</li><li>No on-policy MPC failure data; the matched-sibling collection used scripted primitives only.</li></ul>")
    H.append(f"<h2>Provenance</h2><p class='small'>Branch nov_5_contact_graph_2_13 (HEAD 4e6b0a41 + uncommitted Phase 4.1 / 4.2 files). Code: src/opportunistic_play/phase41, scripts/v41, scripts/v42. Records: results/phase_4_1 (manifests, analysis/gate, models), results/phase_4_2. Documents: docs/cross_effector_wm_4_1/RESULTS_41.md, RUN_LOG_41.md, REPORT_41.md; docs/cross_effector_wm_4_2/. Simulator ManiSkill (PhysX), 0.1 s control ticks, decomposed object and tool collision, Phase 3.11 finite-table scene. Built {html.escape(__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M'))}.</p></main>")
    (A / "index.html").write_text("\n".join(H)); print(A / "index.html", "written", sum(len(h) for h in H) // 1024, "kB")


if __name__ == "__main__":
    main()
