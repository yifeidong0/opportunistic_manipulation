"""Phase 2.10 page from the records on disk: python scripts/v210/page210.py "<status line>" -> artifacts/cross-effector-wm-2-10/index.html
Reads SPLITS_210.json, the manifests, trial records (scripts/v210/summary.py logic), play indexes, world-model error tables and PAGE_NOTES.json
(hand-written captions and the current method text). Every number on the page comes from those files."""
import glob, html, json, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v210")
from summary import load, wilson  # noqa: E402

D = Path("docs/cross_effector_wm_2_10"); OUT = Path("artifacts/cross-effector-wm-2-10"); OUT.mkdir(parents=True, exist_ok=True)
SP = json.loads((D / "SPLITS_210.json").read_text()); C = json.loads((D / "CONTROLLERS.json").read_text()); N = json.loads((D / "PAGE_NOTES.json").read_text()) if (D / "PAGE_NOTES.json").exists() else {}
status = sys.argv[1] if len(sys.argv) > 1 else "live"
NAMES = N.get("names", {})
e = html.escape


def nm(c):
    return NAMES.get(c, c)


def rate(rs):
    v = [r for r in rs if not r["invalid_start"]]; k = sum(r["success"] for r in v); n = len(v); lo, hi = wilson(k, n)
    return k, n, lo, hi, len(rs) - n


def cell(rs):
    k, n, lo, hi, inv = rate(rs)
    if n == 0:
        return '<td class="na">–</td>'
    return f'<td><b>{k}/{n}</b> <span class="pct">{100 * k / n:.0f} %</span><div class="ci">{100 * lo:.0f}–{100 * hi:.0f}</div></td>'


def table_dev(ctrls, man="dev"):
    R = {c: load("results/oplay210/eval", c, man) for c in ctrls}; R = {c: v for c, v in R.items() if v}
    if not R:
        return "<p>No finished trials yet.</p>"
    cols = [("All", lambda r: True), ("Reorientation", lambda r: r["family"] == "reorientation"), ("Flip only", lambda r: r.get("rot_kind") == "flip" and r["family"] == "reorientation"), ("Reposition", lambda r: r["family"] == "reposition"), ("Repose", lambda r: r["family"] == "repose"), ("0 fixtures", lambda r: r["n_fix"] == 0), ("1 fixture", lambda r: r["n_fix"] == 1), ("2 fixtures", lambda r: r["n_fix"] == 2)]
    h = '<div class="tw"><table><thead><tr><th>Controller</th>' + "".join(f"<th>{e(c)}</th>" for c, _ in cols) + "</tr></thead><tbody>"
    for c, T in R.items():
        rs = list(T.values()); h += f'<tr><th class="m">{e(nm(c))}<div class="sub">{e(C.get(c, {}).get("desc", ""))}</div></th>' + "".join(cell([r for r in rs if f(r)]) for _, f in cols) + "</tr>"
    return h + "</tbody></table></div>"


def play_stats():
    rows = []
    for arm in ("A1", "B1", "C1", "D1", "val7"):
        I = [json.load(open(f)) for f in glob.glob(f"results/oplay210/play/{arm}/*/*/ds/index.json")]
        if not I:
            continue
        ticks = sum(i["ticks"] for i in I); budget = sum(i["manifest"]["args"]["budget"] for i in I); recs = sum(s["n_rec"] for i in I for s in i["scenes"]); bins = {}
        for i in I:
            for k, v in i.get("ecount", {}).items():
                bins[k] = bins.get(k, 0) + v
        tip = sum(v for k, v in bins.items() if "t2" in k or "t3" in k); fx = sum(v for k, v in bins.items() if k.endswith("f1"))
        rows.append(f"<tr><th>{e(N.get('arms', {}).get(arm, arm))}</th><td>{len(I)}</td><td>{ticks:,} / {budget:,}</td><td>{recs:,}</td><td>{len(bins)}</td><td>{tip:,}</td><td>{fx:,}</td></tr>")
    if not rows:
        return "<p>Play has not started.</p>"
    return '<div class="tw"><table><thead><tr><th>Exploration arm</th><th>Datasets</th><th>Simulated ticks / budget</th><th>Labelled pushes</th><th>Distinct effect bins</th><th>Settled tilt &gt; 30°</th><th>Fixture contact</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>"


def bins_text():
    F = SP["fixtures"]; return f"{len(F['train'])} training layouts ({sum(r['n'] == 1 for r in F['train'])} single, {sum(r['n'] == 2 for r in F['train'])} double), {len(F['val'])} in-domain validation layouts, {len(F['ood'])} OOD layouts ({sum(r['n'] == 1 for r in F['ood'])} single, {sum(r['n'] == 2 for r in F['ood'])} double)"


def figs_html():
    """Figures written by figures210.py, inlined as SVG with the caption from PAGE_NOTES.json fig_captions; a figure without a caption is not shown."""
    caps = N.get("fig_captions", {}); out = []
    for name, cap in caps.items():
        f = Path("artifacts/cross-effector-wm-2-10/fig") / f"{name}.svg"
        if f.exists():
            svg = f.read_text(); svg = svg[svg.index("<svg"):]; out.append(f'<figure class="fig">{svg}<figcaption>{cap}</figcaption></figure>')
    return ('<section><h2>Figures</h2>' + "".join(out) + "</section>") if out else ""


tools = lambda k: ", ".join(t.split(":")[1].split("_", 1)[1].replace("_", " ") for t in SP["tools"][k])
body = f"""
<header class="hero">
  <p class="eyebrow">Phase 2.10 · simulation · {e(status)}</p>
  <h1>One world model and planner for reorienting, moving and posing unseen objects with unseen held tools among passive fixtures</h1>
  <p class="lede">{e(N.get("lede", ""))}</p>
  <div class="steps">
    <div><span>1</span><h3>Goal-free play</h3><p>A robot arm holds a rigid object as a tool and pushes, tips and slides target objects in scenes with 0–2 passive fixtures (walls, steps, blocks, rails). No task goal is used.</p></div>
    <div><span>2</span><h3>Shared models</h3><p>A geometry-conditioned world model predicts the object's motion tick by tick from point samples of object, tool and fixtures; an outcome model predicts each push's end pose.</p></div>
    <div><span>3</span><h3>Goal-conditioned MPC</h3><p>Contact primitives are proposed, filtered by the arm's kinematics, scored by both models against one masked goal (orientation, position or both) and executed closed loop.</p></div>
  </div>
</header>
<section><h2>Current result</h2>{N.get("current_html", "<p>Development runs in progress; no official result yet.</p>")}</section>
<section><h2>Benchmark</h2>
<div class="grid3">
 <div class="card"><h3>Reorientation</h3><p>Reach a target orientation (turn 90° or 180° about the vertical, or flip onto another stable face). Success: within 30°, at rest and supported for 3 ticks.</p></div>
 <div class="card"><h3>Reposition</h3><p>Move the centre of mass 10–18 cm (towards, away from or across the robot). Orientation is free. Success: within 5 cm, at rest, 3 ticks.</p></div>
 <div class="card"><h3>Repose</h3><p>Both at once: a turn or flip plus a 8–15 cm move. Success needs both tolerances in the same 3 ticks.</p></div>
</div>
<p><b>Generalisation axes.</b> Targets: {len(SP['targets']['train'])} training and {len(SP['targets']['test'])} test objects (the Phase 2.8/2.9 split; the test objects were evaluated in earlier phases). Held tools: 10 training ({e(tools('train'))}) and 4 held out ({e(tools('test'))}). Fixtures: {bins_text()}. OOD layouts come only from reserved bins no play ever produced: every fixture turned 35–45° from facing the object, walls 1.3–1.5× and steps 0.6–0.7× the object's height.</p>
<p>Official matrix: target (train/test) × tool (train/test) × fixtures (none / in-domain / OOD) × task = 36 cells × 40 trials, frozen before any experiment. Every controller runs the same trials; 300 control ticks (30 s); force reflex at 45 N, safety stop at 80 N.</p>
</section>
<section><h2>Development panel (training objects and tools, training fixture layouts)</h2>
<p>{e(N.get("dev_caption", "360 trials on training objects at held-out starts and 3 development objects. Numbers are successes over valid trials with 95 % Wilson intervals; invalid starts are excluded."))}</p>
{table_dev(N.get("dev_ctrls", ["base29"]))}
</section>
{figs_html()}
<section><h2>Exploration arms (data-efficiency study)</h2>
<p>{e(N.get("play_caption", ""))}</p>
{play_stats()}
</section>
<section><h2>What failed or is not done</h2>{N.get("limits_html", "")}</section>
<footer><h2>Provenance</h2><p>Branch <code>nov_3_cross_fixture_2_10</code>. Splits sha {SP['sha256'][:12]}. Records: <code>results/oplay210/eval/&lt;controller&gt;/&lt;manifest&gt;/</code>; report <code>docs/cross_effector_wm_2_10/PHASE_2_10_RESULTS.md</code>. Page built {time.strftime('%Y-%m-%d %H:%M %Z')} by <code>scripts/v210/page210.py</code>.</p></footer>
"""
css = """
:root{--bg:#f6f7f9;--ink:#15191f;--muted:#5b6573;--line:#d9dee5;--accent:#1f5fae;--card:#ffffff;--good:#1d7a46;--display:"Source Serif 4",Georgia,serif;--body:"IBM Plex Sans",system-ui,sans-serif;}
/* layout: one reading column, tables allowed wider and scrollable */
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#11151a;--ink:#e6eaf0;--muted:#9aa5b3;--line:#2a313b;--accent:#7fb0ef;--card:#181d24;--good:#5fc48b;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#11151a;--ink:#e6eaf0;--muted:#9aa5b3;--line:#2a313b;--accent:#7fb0ef;--card:#181d24;--good:#5fc48b;color-scheme:dark}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--body);}
main{max-width:1060px;margin:0 auto;padding:24px 20px 60px;display:flex;flex-direction:column;gap:34px}
h1{font:600 2rem/1.2 var(--display);text-wrap:balance;margin:.2rem 0 .6rem}
h2{font:600 1.35rem/1.3 var(--display);margin:0 0 .6rem;text-wrap:balance}
h3{margin:.2rem 0;font-size:1rem}
p{max-width:72ch;margin:.4rem 0}
.eyebrow{color:var(--accent);font-weight:600;letter-spacing:.04em;text-transform:uppercase;font-size:.78rem}
.lede{font-size:1.06rem;color:var(--muted)}
.steps,.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin-top:12px}
.steps>div,.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.steps span{display:inline-block;width:24px;height:24px;border-radius:50%;background:var(--accent);color:var(--bg);text-align:center;font-weight:700;font-size:.85rem;line-height:24px}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:.92rem}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
thead th{font-size:.8rem;color:var(--muted);font-weight:600}
th.m{min-width:220px}.sub{font-weight:400;color:var(--muted);font-size:.78rem;max-width:36ch}
.pct{color:var(--muted)}.ci{color:var(--muted);font-size:.75rem}.na{color:var(--muted)}
code{font-size:.85em}
footer{color:var(--muted);font-size:.9rem}
.fig{margin:0 0 22px;background:#fcfcfb;border:1px solid var(--line);border-radius:10px;padding:10px;overflow-x:auto}.fig svg{max-width:100%;height:auto}.fig figcaption{color:#52514e;font-size:.88rem;margin-top:6px;max-width:80ch}
.big{display:flex;flex-wrap:wrap;gap:14px}.big div{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;min-width:180px}.big b{font-size:1.5rem;display:block}
"""
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Phase 2.10 cross-object, cross-tool, cross-fixture manipulation</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&family=Source+Serif+4:wght@600&display=swap" rel="stylesheet"><style>{css}</style></head><body><main>{body}</main></body></html>"""
tmp = OUT / "index.html.tmp"; tmp.write_text(page); tmp.replace(OUT / "index.html"); print(OUT / "index.html", len(page))
