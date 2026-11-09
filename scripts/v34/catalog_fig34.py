"""Phase 3.4 catalog figure: the eight tool-grasp choices, each physically acquired from the nest and carried to the ready pose (scripts/v32/atlas32.tile;
figure only, not a selection input), labelled with tool, grasp id, family, exposed end, whether W32's play data contained the family, and the
acquisition prior. -> results/phase_3_4/figures/catalog_grasps.png (+ one tile per grasp in results/phase_3_4/figures/grasps/)."""
import json, sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v32")
import atlas32 as A

D4 = Path("docs/cross_effector_wm_3_4"); CAT = json.load(open(D4 / "CATALOG_34.json")); ACQ = json.load(open(D4 / "ACQ_PRIOR_34.json"))["grasps"]; OUT = Path("results/phase_3_4/figures"); (OUT / "grasps").mkdir(parents=True, exist_ok=True)


def main():
    f1 = ImageFont.truetype(A.FONT, 17); f2 = ImageFont.truetype(A.FONTR, 14); TW, TH = A.TW, A.TH; CH = 88; cols = 2; rows = len(CAT["tools"])
    can = Image.new("RGB", (cols * TW, 40 + rows * (TH + CH)), (250, 250, 247)); d = ImageDraw.Draw(can)
    d.text((10, 10), "Catalog: 4 tools x 2 grasps, each re-acquired physically and carried to the ready pose", font=f1, fill=(20, 20, 20))
    for i, t in enumerate(CAT["tools"]):
        for j, g in enumerate(CAT["grasps"][t]):
            gid = g["id"]; tile = OUT / "grasps" / f"{gid.replace(':', '_')}.png"
            if tile.exists():
                im = Image.open(tile).convert("RGB"); note = json.load(open(tile.with_suffix(".json")))["note"]
            else:
                im, note = A.tile(t, gid, A.BANK["grasps"][gid]); tmp = tile.with_suffix(".tmp.png"); im.save(tmp); tmp.replace(tile); tile.with_suffix(".json").write_text(json.dumps(dict(note=note)))
            x = j * TW; y = 40 + i * (TH + CH); can.paste(im, (x, y)); held = g["split32"] == "test"; col = (205, 50, 40) if held else (40, 110, 210)
            d.rectangle([x, y, x + TW - 1, y + TH - 1], outline=col, width=3)
            d.text((x + 8, y + TH + 4), f"{t[8:].replace('_', ' ')} · grasp {gid.split(':')[1]} ({'ab'[j]})", font=f1, fill=(20, 20, 20))
            d.text((x + 8, y + TH + 25), f"{g['family']} · {g['affordance']} · {'family NOT in W32 play' if held else 'family in W32 play'}", font=f2, fill=col)
            d.text((x + 8, y + TH + 45), f"acquired + carried in {ACQ[gid]['acquired_and_transported']}/{ACQ[gid]['trials']} earlier trials (Phase 3.3)", font=f2, fill=(150, 30, 30) if ACQ[gid]["p_acq"] < 0.8 else (70, 70, 70))
            d.text((x + 8, y + TH + 64), (note or "").replace("held: ", "this render: held ")[:56], font=f2, fill=(70, 70, 70))
    out = OUT / "catalog_grasps.png"; tmp = out.with_suffix(".tmp.png"); can.save(tmp); tmp.replace(out); print("wrote", out)


if __name__ == "__main__":
    main()
