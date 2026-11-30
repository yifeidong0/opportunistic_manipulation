"""Fetch Google Scanned Objects from Gazebo Fuel (CC-BY 4.0) into ~/datasets/gso_models/<name> in the layout the code reads (as the bundled
objects): textured.obj (the original mesh, mtllib material.mtl), material.mtl, texture.png, collision.ply (convex hull of the mesh, as in the
existing entries), meta.json. Existing entries are not overwritten. Downloads are extracted in a separate directory (untrusted archives).
  python scripts/v61/gso61.py --work <empty dir> NAME [NAME ...]"""
import argparse, json, shutil, subprocess, zipfile
from pathlib import Path

import trimesh

GSO = Path.home() / "datasets/gso_models"; URL = "https://fuel.gazebosim.org/1.0/GoogleResearch/models/{n}/1/{n}.zip"


def fetch(name, work):
    out = GSO / name
    if (out / "textured.obj").exists():
        print("exists", name); return
    d = Path(work) / name; d.mkdir(parents=True, exist_ok=True); z = d / "model.zip"
    if not z.exists():
        subprocess.run(["curl", "-sSfL", "-o", str(z), URL.format(n=name)], check=True)
    x = d / "x"
    with zipfile.ZipFile(z) as f:
        for m in f.namelist():                                                                     # refuse absolute / parent paths
            assert not m.startswith("/") and ".." not in Path(m).parts, m
        f.extractall(x)
    tmp = GSO / (name + ".tmp"); shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    obj = (x / "meshes" / "model.obj").read_text().replace("mtllib model.mtl", "mtllib material.mtl"); (tmp / "textured.obj").write_text(obj)
    shutil.copy(x / "meshes" / "model.mtl", tmp / "material.mtl"); shutil.copy(x / "materials" / "textures" / "texture.png", tmp / "texture.png")
    m = trimesh.load(tmp / "textured.obj", force="mesh"); m.convex_hull.export(tmp / "collision.ply")
    (tmp / "meta.json").write_text(json.dumps(dict(name=name, description=name.replace("_", " "), license="Creative Commons Attribution 4.0 International", url=URL.format(n=name).rsplit("/1/", 1)[0])))
    tmp.rename(out); print("ok", name, "extent cm", (100 * m.extents).round(1).tolist())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); ap.add_argument("names", nargs="+"); a = ap.parse_args()
    for n in a.names:
        fetch(n, a.work)
