# Opportunistic Manipulation — project page

Standalone static page (`index.html`) that loads `data/metrics.json` and `data/media.json`, both generated from the logged runs by

```bash
source ~/miniconda3/etc/profile.d/conda.sh && conda activate opman && export PYTHONPATH=src
python -m opportunistic_play.reporting.build_site        # aggregate -> figures -> WM rollouts -> traces -> web videos -> media.json
python -m pytest src/opportunistic_play/tests/test_site_data.py -q   # validator: rates carry n/k, media paths exist, no unsupported teacher claim
```

Local preview (the page fetches its JSON, so it needs an HTTP server, not `file://`):

```bash
cd artifacts/opportunistic-play && python3 -m http.server 8765   # then open http://localhost:8765/
```

`index.html` is written as an artifact fragment (no `<html>/<head>/<body>`; the host wraps it). For a plain static host or GitHub Pages
wrap it once: `printf '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>' > site/index.html && cat index.html >> site/index.html && echo '</body></html>' >> site/index.html`
and copy `assets/` and `data/` next to it. Deployment to an external host is a separate, explicit step and has not been done.

Layout: single file (styles and script inline) instead of the `styles.css` / `script.js` split suggested in the specification, because the
artifact host serves one page plus supporting files and inline assets keep the page self-contained. Media: `assets/videos` (web-sized
clips of real physics), `assets/renders` (scene screenshots), `assets/figures` (matplotlib PNG/SVG), `data/rollout_*.json` (predicted vs
real cube poses for the slider), `data/traces_*.json` (recorded CEM candidates).
