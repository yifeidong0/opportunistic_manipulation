"""Copy (not move) the Phase 3.4 page videos, full-resolution mosaic panels and figures to interesting_results/304 and write its README.
  python3 scripts/v34/copy304.py <artifact url> <version>"""
import json, shutil, sys, time
from pathlib import Path

SRC = Path("results/phase_3_4"); DST = Path("interesting_results/304"); URL = sys.argv[1] if len(sys.argv) > 1 else "(not published yet)"; VER = sys.argv[2] if len(sys.argv) > 2 else "-"
CAP = dict(ours="Overall test rollouts of the world-model selector (tool + grasp + fixture), success-first", compare="Same test task, three selectors (universal fixed / geometry / world model)",
           ranking="One dev task per slot, its configurations in the world model's ranking order", tools="Same dev task, three different tools", fixtures="Same dev task and tool-grasp, three fixture options", transfer="Objects outside W32 training: same task, three selectors (universal fixed / geometry / world model)", universal="Block-B tasks where the two universal configurations disagree (outcome-count choice / model-average choice / per-task model choice)")


def main():
    DST.mkdir(parents=True, exist_ok=True); rows = []
    for d in sorted((SRC / "videos").iterdir()):
        if not (d / "mosaic.mp4").exists():
            continue
        o = DST / d.name; (o / "panels").mkdir(parents=True, exist_ok=True)
        for f in ("mosaic.mp4", "mosaic_crf20.mp4", "mosaic.jpg", "mosaic_manifest.json", "plan.json"):
            if (d / f).exists():
                shutil.copy2(d / f, o / f)
        for f in sorted((d / "panels").glob("panel_*.mp4")):
            shutil.copy2(f, o / "panels" / f.name)
        man = json.load(open(d / "mosaic_manifest.json")); rows.append(f"| `{d.name}/mosaic.mp4` (+ `mosaic_crf20.mp4`, 9 panels in `{d.name}/panels/`) | {CAP.get(d.name, d.name)} | {man['n_slots']} slots, {man['encoded_s'] / 60:.1f} min at 1.0×, {man['episodes']} episodes | `{d}` |")
    (DST / "figures").mkdir(exist_ok=True)
    for f in list((SRC / "figures").glob("*.png")) + list((SRC / "figures").glob("*.svg")):
        shutil.copy2(f, DST / "figures" / f.name)
    shutil.copytree(SRC / "figures" / "grasps", DST / "figures" / "grasps", dirs_exist_ok=True)
    txt = f"""# Phase 3.4 — interesting results (copies)

Copied {time.strftime('%Y-%m-%d %H:%M CET')} from `results/phase_3_4` (sources stay in place so the page can be rebuilt). Artifact page: {URL} (version {VER}); page builder `scripts/v34/site34.py`.

| file | page section / content | size | source |
|---|---|---|---|
""" + "\n".join(rows) + """

Figures (`figures/`): `catalog_grasps.png` (the 8 tool-grasp choices), `fixture_options.png`, `dev_matrix.svg` (dev crossed matrix), `grasps/*.png` (one tile per grasp).
All videos: native resolution (panel 870×480, mosaic 2610×1440), 1.0× playback, 0.4 s white separators, synchronized slots, no blank panels; curated qualitative evidence (never a rate). QA: `python3 scripts/v34/qa34.py`.
"""
    (DST / "README.md").write_text(txt); print("copied", len(rows), "mosaics to", DST)


if __name__ == "__main__":
    main()
