"""Re-render one flip key-frame sequence of the method-figure library (user 12-03 16:1x) with:
  * the whole visible table (no table slab), robot base standing on it;
  * the three backdrop walls moved away (their shadow darkened the table behind the robot base);
  * optionally the held tool drawn in ONE uniform colour = the mean colour of its texture (the YCB pear texture shows dark UV-seam lines).
Same rollout, ticks, camera and crop rule as figs62L part_flips (union of the focus boxes over the 10 key frames). Render-only replay.
  python scripts/v62/figs62N.py <flip folder name under method_figs_62/2_flip_keyframes> [--uniform-tool]
Output: method_figs_62/2_flip_keyframes/<folder>_v2/ (transparent and white copies); provenance appended to method_figs_62/provenance.jsonl."""
import argparse, json, sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figs62L as F


def hide_backdrops(S):
    for nm, act in S.u.scene.actors.items():
        if nm.startswith("backdrop"):
            act.set_pose(S.Pose.create_from_pq(S.T([0.0, 0.0, -20.0]), S.T([1, 0, 0, 0])))


def uniform_tool(S, tool_id):
    import sapien
    tex = Path.home() / ".maniskill/data/assets/mani_skill2_ycb/models" / tool_id.split(":")[-1] / "texture_map.png"
    A = np.asarray(Image.open(tex).convert("RGB"), float) / 255.0; px = A.reshape(-1, 3); px = px[px.sum(1) > 0.25]       # ignore black atlas background
    col = list(np.median(px, 0)) + [1.0]; n = 0
    for ent in S.u.tool._objs:
        for c in ent.components:
            if isinstance(c, sapien.render.RenderBodyComponent):
                for sh in c.render_shapes:
                    for part in (sh.parts if hasattr(sh, "parts") else [sh]):
                        m = part.material; m.base_color_texture = None; m.base_color = col; n += 1
    return dict(texture=str(tex), uniform_rgba=[round(float(x), 3) for x in col], parts=n)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--uniform-tool", action="store_true"); a = ap.parse_args()
    rel = f"2_flip_keyframes/{a.folder}/"; P = [json.loads(l) for l in open(F.OUT / "provenance.jsonl") if json.loads(l)["image"].startswith(rel)]
    last = {}
    for p in P:
        last[p["image"]] = p
    P = sorted(last.values(), key=lambda p: p["tick"]); src = P[0]["source"]; ticks = [p["tick"] for p in P]; cam = P[0]["camera"]
    r, L = F.load_eval(src); S = F.scene_of_eval(r); D = F.OUT / "2_flip_keyframes" / f"{a.folder}_v2"
    try:
        hide_backdrops(S); tinfo = uniform_tool(S, S.grasp["tool"]) if a.uniform_tool else None; tgt = np.array(cam["target"]); ub = None
        for i in ticks:                                                                  # same crop rule as part_flips: union of focus boxes
            S.from_log(L, int(i)); _, _, seg, _ = S.shoot(tgt, cam["az"], cam["el"], cam["dist"]); b = F.zoom_box(np.isin(seg, list(S.I["tool"] | S.I["cube"] | S.I["grip"])), 1.25, 1200)
            ub = b if ub is None else (min(ub[0], b[0]), min(ub[1], b[1]), max(ub[2], b[2]), max(ub[3], b[3]))
        for p in P:
            i = int(p["tick"]); S.from_log(L, i); rgb, Pw, seg, c2 = S.shoot(tgt, cam["az"], cam["el"], cam["dist"])
            al = S.mask(seg, Pw, ["robot", "tool", "cube", "fix", "table"]); out = D / Path(p["image"]).name
            F.save(F.finish(rgb, al, ub), out, white=True)
            q = {k: v for k, v in p.items() if k not in ("time", "image", "camera")}
            F.prov(dict(q, image=str(out.relative_to(F.OUT)), camera=c2, redo="v2: whole visible table, backdrop walls moved away (no shadow band behind the robot base)"
                        + ("; held tool in one uniform colour (median texture colour; the texture has dark UV-seam lines)" if tinfo else ""), tool_recolour=tinfo))
            print(out, flush=True)
    finally:
        S.close()


if __name__ == "__main__":
    main()
