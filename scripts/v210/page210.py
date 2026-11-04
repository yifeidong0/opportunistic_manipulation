"""Phase 2.10 page from the records on disk: python scripts/v210/page210.py "<status line>" -> artifacts/cross-effector-wm-2-10/index.html
Numbers come from the trial files (official matrix, legacy Panel A, development panel), the world-model error tables, the shadow suite and the RQ2
files; prose that is not a number comes from docs/cross_effector_wm_2_10/PAGE_NOTES.json. Videos are the files in assets/ (scripts/v210/assets210.sh);
a missing video or figure is left out, never replaced."""
import glob, html, json, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v210")
from summary import boot, load, wilson  # noqa: E402

D = Path("docs/cross_effector_wm_2_10"); OUT = Path("artifacts/cross-effector-wm-2-10"); A = OUT / "assets"; OUT.mkdir(parents=True, exist_ok=True)
SP = json.loads((D / "SPLITS_210.json").read_text()); C = json.loads((D / "CONTROLLERS.json").read_text()); N = json.loads((D / "PAGE_NOTES.json").read_text()) if (D / "PAGE_NOTES.json").exists() else {}
status = sys.argv[1] if len(sys.argv) > 1 else "live"; e = html.escape; NAMES = N.get("names", {})
FAMS = ("reorientation", "reposition", "repose"); FL = dict(reorientation="Reorientation", reposition="Reposition", repose="Repose")
nm = lambda c: NAMES.get(c, c)


def pct(k, n):
    return f"{k}/{n} <span class=pct>({100 * k / n:.0f} %)</span>" if n else "–"


def video(name, cap, wide=False):
    f = A / f"{name}.mp4"
    if not f.exists():
        return ""
    poster = f' poster="assets/{name}.jpg"' if (A / f"{name}.jpg").exists() else ""
    return f'<figure class="vid{" wide" if wide else ""}"><video src="assets/{name}.mp4"{poster} controls muted loop playsinline preload="metadata"></video><figcaption>{cap}</figcaption></figure>'


def fig(name):
    cap = N.get("fig_captions", {}).get(name); f = OUT / "fig" / f"{name}.svg"
    if not cap or not f.exists():
        return ""
    s = f.read_text(); return f'<figure class="fig">{s[s.index("<svg"):]}<figcaption>{cap}</figcaption></figure>'


# ------------------------------------------------------------------ official matrix
M = json.loads((D / "MANIFEST_official.json").read_text()); CELL = {t["id"]: c for c in M["cells"].values() for t in c["trials"]}
OFF = {c: load("results/oplay210/eval", c, "official") for c in ("ours", "base29")}
n_off = {c: len(v) for c, v in OFF.items()}
ood = lambda i: CELL[i]["target"] == "test" or CELL[i]["tool"] == "test" or CELL[i]["fixtures"] == "ood"


def agg(c, pred):
    v = [r for i, r in OFF[c].items() if pred(i, r) and not r["invalid_start"]]; return sum(r["success"] for r in v), len(v)


def paired(pred, a="ours", b="base29"):
    ids = [i for i in OFF[a] if i in OFF[b] and pred(i, OFF[a][i]) and not OFF[a][i]["invalid_start"] and not OFF[b][i]["invalid_start"]]
    P = [(OFF[a][i]["asset"], int(OFF[a][i]["success"]), int(OFF[b][i]["success"])) for i in ids]; est, ci = boot(P); return len(ids), sum(p[1] > p[2] for p in P), sum(p[2] > p[1] for p in P), est, ci


def headline():
    if not n_off["ours"]:
        return "<p>The official matrix has not run yet.</p>"
    done = f"{n_off['ours']}/{M['n']}"; part = n_off["ours"] < M["n"]
    rows = []
    for lab, pr in (("In-domain (training objects and tools; no or in-domain fixtures)", lambda i, r: not ood(i)), ("Out-of-domain (any held-out axis)", lambda i, r: ood(i)), ("Triple OOD (unseen object + tool + fixture layout)", lambda i, r: CELL[i]["target"] == "test" and CELL[i]["tool"] == "test" and CELL[i]["fixtures"] == "ood")):
        cells = []
        for f in (None,) + FAMS:
            p = (lambda i, r, pr=pr, f=f: pr(i, r) and (f is None or r["family"] == f))
            k, n = agg("ours", p); kb, nb = agg("base29", p); cells.append(f"<td><b>{pct(k, n)}</b><div class=sub>baseline {pct(kb, nb)}</div></td>")
        rows.append(f"<tr><th>{lab}</th>{''.join(cells)}</tr>")
    n, w, l, est, ci = paired(lambda i, r: True)
    return (f'<div class="tw"><table><thead><tr><th>Official matrix{" (partial: " + done + " trials of ours)" if part else ""}</th><th>All</th><th>Reorientation</th><th>Reposition</th><th>Repose</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
            f"<p class=note>Ours vs baseline on the same {n} valid trials: {w} solved only by ours, {l} only by the baseline, difference {100 * est:+.1f} points (95 % bootstrap over objects {100 * ci[0]:+.0f} to {100 * ci[1]:+.0f}). Target: 80 % in-domain and 80 % out-of-domain.</p>")


def matrix():
    if not n_off["ours"]:
        return ""
    rows = []
    for ts in ("train", "test"):
        for ls in ("train", "test"):
            cells = []
            for fs in ("none", "id", "ood"):
                p = (lambda i, r, ts=ts, ls=ls, fs=fs: CELL[i]["target"] == ts and CELL[i]["tool"] == ls and CELL[i]["fixtures"] == fs); k, n = agg("ours", p); kb, nb = agg("base29", p); sr = k / n if n else 0
                cells.append(f'<td style="background:rgba(31,95,174,{0.08 + 0.5 * sr:.2f})"><b>{pct(k, n)}</b><div class=sub>baseline {pct(kb, nb)}</div></td>')
            rows.append(f"<tr><th>{'training' if ts == 'train' else 'unseen'} objects × {'training' if ls == 'train' else 'unseen'} tools</th>{''.join(cells)}</tr>")
    return f'<div class="tw"><table><thead><tr><th>Ours (all three tasks pooled)</th><th>No fixture</th><th>In-domain fixture layouts</th><th>OOD fixture layouts</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def legacy():
    out = {}
    for sp in ("test", "train"):
        k = n = 0; k9 = n9 = 0
        for f in glob.glob(f"results/oplay210/legacyA/ours/{sp}/*/*/eval.json"):
            d = json.load(open(f)); v = [t for t in d["trials"] if not t["invalid_start"]]; k += sum(t["success30"] for t in v); n += len(v)
        out[sp] = (k, n)
    if not out["test"][1] and not out["train"][1]:
        return ""
    return (f'<div class="tw"><table><thead><tr><th>Phase 2.8 step benchmark (rotation goals, unchanged cells)</th><th>Test objects (15)</th><th>Training objects (21)</th></tr></thead><tbody>'
            f'<tr><th>Ours (frozen 2.10)</th><td><b>{pct(*out["test"])}</b></td><td><b>{pct(*out["train"])}</b></td></tr>'
            f'<tr><th>Phase 2.9 frozen controller (= baseline)</th><td>{pct(489, 720)}</td><td>{pct(735, 1008)}</td></tr><tr><th>Phase 2.8</th><td>{pct(501, 720)}</td><td>{pct(757, 1008)}</td></tr>'
            f'<tr><th>Privileged: simulator dynamics + MPC (Phase 2.8 run)</th><td>{pct(602, 720)}</td><td>–</td></tr></tbody></table></div>')


def dev_table():
    S = json.loads(Path("results/oplay210/dev_summary.json").read_text()) if Path("results/oplay210/dev_summary.json").exists() else {}
    rows = []
    for c in N.get("dev_ctrls", []):
        if c not in S or c == "base29" or "paired" not in S[c].get("all", {}):
            continue
        p = S[c]["all"]["paired"]; fam = lambda f: (f"{S[c][f]['paired']['only_var']} / {S[c][f]['paired']['only_ref']}" if f in S[c] and "paired" in S[c][f] else "–")
        rows.append(f"<tr><th class=m>{e(nm(c))}<div class=sub>{e(C.get(c, {}).get('desc', ''))}</div></th><td>{p['n']}</td><td>{100 * p['diff']:+.1f}<div class=sub>{100 * p['ci'][0]:+.0f} to {100 * p['ci'][1]:+.0f}</div></td><td>{p['only_var']} / {p['only_ref']}</td><td>{fam('reorientation')}</td><td>{fam('reposition')}</td><td>{fam('repose')}</td></tr>")
    return f'<div class="tw"><table><thead><tr><th>Variant (development panel, paired with the baseline)</th><th>Trials</th><th>Points vs baseline</th><th>Only variant / only baseline</th><th>Reorientation</th><th>Reposition</th><th>Repose</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def section(title, body):
    return f"<section><h2>{title}</h2>{body}</section>" if body.strip() else ""


V = N.get("videos", {})
tools = lambda k: ", ".join(t.split(":")[1].split("_", 1)[1].replace("_", " ") for t in SP["tools"][k])
body = f"""
<header class="hero">
  <p class="eyebrow">Phase 2.10 · simulation · {e(status)}</p>
  <h1>One world model and planner for reorienting, moving and posing unseen objects with unseen held tools among passive fixtures</h1>
  <p class="lede">{e(N.get("lede", ""))}</p>
  <div class="steps">
    <div><span>1</span><h3>Goal-free play</h3><p>The arm holds a rigid object as a tool and pushes, tips and slides target objects next to 0–2 walls, steps, blocks or rails. No task goal is used.</p></div>
    <div><span>2</span><h3>Shared models</h3><p>A geometry-conditioned world model predicts the object's motion tick by tick from point samples of object, tool and fixtures; an outcome model predicts each push's end pose.</p></div>
    <div><span>3</span><h3>Goal-conditioned MPC</h3><p>Contact primitives are proposed, checked against the arm's kinematics and the fixtures, scored by both models against one masked goal (orientation, position or both) and executed closed loop.</p></div>
  </div>
</header>
<section><h2>Main result</h2>{N.get("current_html", "")}{headline()}</section>
{section("Rollouts at a glance", video("mosaic_ours", V.get("mosaic_ours", ""), True) + video("mosaic_base29", V.get("mosaic_base29", ""), True))}
<section><h2>Benchmark</h2>
<div class="grid3">
 <div class="card"><h3>Reorientation</h3><p>Turn 90° or 180° about the vertical, or flip onto another stable face. Success: within 30°, at rest and supported for 3 ticks, after the first robot contact.</p></div>
 <div class="card"><h3>Reposition</h3><p>Move the centre of mass 10–18 cm. Orientation free. Success: within 5 cm, at rest, 3 ticks.</p></div>
 <div class="card"><h3>Repose</h3><p>A turn or flip and an 8–15 cm move at once; both tolerances in the same 3 ticks.</p></div>
</div>
<p><b>Held-out axes.</b> Objects: 21 training / 15 test (test objects were evaluated in Phases 2.8–2.9). Tools: 10 training ({e(tools("train"))}) / 4 never-seen ({e(tools("test"))}). Fixture layouts: 600 training, 100 in-domain validation, 200 out-of-domain from reserved bins (every box turned 35–45° from facing the object; walls 1.3–1.5×, steps 0.6–0.7× the object's height). Official matrix: 36 cells × 40 trials, frozen before any experiment; 300 control ticks; force reflex 45 N, stop 80 N.</p>
{video("panel_2x3", V.get("panel_2x3", ""), True)}
</section>
{section("Generalisation matrix and failures (official)", matrix() + "<p class=note>" + e(N.get("matrix_note", "")) + "</p>" + fig("family_sr") + fig("failures"))}
{section("Ours and the baseline on the same trials", "".join(video(f"pairs_{f}", V.get(f"pairs_{f}", ""), False) for f in FAMS))}
{section("What changed and what helped (development panel)", "<p>" + e(N.get("dev_caption", "")) + "</p>" + dev_table() + "<div class=grid2>" + video("abl_planner", V.get("abl_planner", "")) + video("abl_wm", V.get("abl_wm", "")) + "</div>")}
{section("World model: prediction against the simulator", "<p>" + e(N.get("wm_caption", "")) + "</p>" + fig("wm_error") + "<div class=grid2>" + video("wm_a", V.get("wm_a", "")) + video("wm_c5w", V.get("wm_c5w", "")) + "</div>")}
{section("Planner: ranking, coverage and the privileged bound", "<p>" + e(N.get("planner_caption", "")) + "</p>" + fig("shadow") + "<div class=grid2>" + video("mpc_ours", V.get("mpc_ours", "")) + video("mpc_base29", V.get("mpc_base29", "")) + "</div>")}
{section("Exploration at equal interaction budgets (RQ2)", "<p>" + e(N.get("play_caption", "")) + "</p>" + fig("rq2") + video("play", V.get("play", "")))}
{section("Fixtures: help or obstruction (RQ5)", "<p>" + e(N.get("fixture_caption", "")) + "</p>" + fig("fixtures") + video("fixpairs", V.get("fixpairs", "")))}
{section("Phase 2.8/2.9 benchmark, unchanged", legacy())}
{section("Stability and attempts after the official run (development data, post hoc)", N.get("posthoc_html", ""))}
<section><h2>Limits and next steps</h2>{N.get("limits_html", "")}</section>
<footer><h2>Provenance</h2><p>Branch <code>nov_3_cross_fixture_2_10</code>; frozen controller <code>docs/cross_effector_wm_2_10/FROZEN_210.json</code>; splits sha {SP['sha256'][:12]}; official manifest sha {M['sha256'][:12]}. Trial records <code>results/oplay210/eval/&lt;controller&gt;/&lt;manifest&gt;/</code>, legacy <code>results/oplay210/legacyA/</code>. Videos are exact replays of logged joint and object states of counted trials (<code>scripts/v210/render210.py</code>, <code>reel210.py</code>, <code>videos210.py</code>); selection rules in those scripts, fixed before the official run. Report <code>docs/cross_effector_wm_2_10/PHASE_2_10_RESULTS.md</code>. Built {time.strftime('%Y-%m-%d %H:%M %Z')} by <code>scripts/v210/page210.py</code>.</p></footer>
"""
css = """
:root{--bg:#f6f7f9;--ink:#15191f;--muted:#5b6573;--line:#d9dee5;--accent:#1f5fae;--card:#ffffff;--display:"Source Serif 4",Georgia,serif;--body:"IBM Plex Sans",system-ui,sans-serif;}
/* layout: one reading column; videos and tables may use the full width */
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#11151a;--ink:#e6eaf0;--muted:#9aa5b3;--line:#2a313b;--accent:#7fb0ef;--card:#181d24;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#11151a;--ink:#e6eaf0;--muted:#9aa5b3;--line:#2a313b;--accent:#7fb0ef;--card:#181d24;color-scheme:dark}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--body)}
main{max-width:1180px;margin:0 auto;padding:24px 20px 60px;display:flex;flex-direction:column;gap:34px}
h1{font:600 2rem/1.2 var(--display);text-wrap:balance;margin:.2rem 0 .6rem} h2{font:600 1.35rem/1.3 var(--display);margin:0 0 .6rem;text-wrap:balance} h3{margin:.2rem 0;font-size:1rem}
p{max-width:76ch;margin:.4rem 0} .note{color:var(--muted);font-size:.92rem}
.eyebrow{color:var(--accent);font-weight:600;letter-spacing:.04em;text-transform:uppercase;font-size:.78rem} .lede{font-size:1.06rem;color:var(--muted)}
.steps,.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin-top:12px} .grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}
.steps>div,.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.steps span{display:inline-block;width:24px;height:24px;border-radius:50%;background:var(--accent);color:var(--bg);text-align:center;font-weight:700;font-size:.85rem;line-height:24px}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:.92rem} th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
thead th{font-size:.8rem;color:var(--muted);font-weight:600} th.m{min-width:220px} .sub{font-weight:400;color:var(--muted);font-size:.78rem;max-width:40ch} .pct{color:var(--muted)}
.vid,.fig{margin:10px 0 18px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px} .vid video{width:100%;border-radius:6px;background:#111} .vid figcaption,.fig figcaption{color:var(--muted);font-size:.88rem;margin-top:6px;max-width:90ch}
.fig{background:#fcfcfb;overflow-x:auto} .fig svg{max-width:100%;height:auto}
code{font-size:.85em} footer{color:var(--muted);font-size:.9rem}
"""
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Phase 2.10 cross-object, cross-tool, cross-fixture manipulation</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&family=Source+Serif+4:wght@600&display=swap" rel="stylesheet"><style>{css}</style></head><body><main>{body}</main></body></html>"""
tmp = OUT / "index.html.tmp"; tmp.write_text(page); tmp.replace(OUT / "index.html"); print(OUT / "index.html", len(page))
