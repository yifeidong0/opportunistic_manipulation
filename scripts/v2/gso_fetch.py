"""Download a seeded sample of Google Scanned Objects (CC-BY 4.0, Google Research, via Gazebo Fuel) as candidate target objects. Metadata of all models is saved as the provenance record.
Names and descriptions only remove obvious excluded types here; the geometric audit decides eligibility.  python scripts/v2/gso_fetch.py --n 320"""
import argparse, io, json, re, time, urllib.request, zipfile
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=320); ap.add_argument("--out", default=str(Path.home() / "datasets/gso_models")); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
BASE = "https://fuel.gazebosim.org/1.0/GoogleResearch/models"; meta = out / "fuel_metadata.json"
if not meta.exists():
    M = []
    for p in range(1, 13):
        L = json.load(urllib.request.urlopen(f"{BASE}?per_page=100&page={p}", timeout=60)); M += L; print("page", p, len(L), flush=True)
        if len(L) < 100:
            break
        time.sleep(0.5)
    meta.write_text(json.dumps(M))
M = json.loads(meta.read_text()); print(len(M), "models", flush=True)
BAD = re.compile(r"\b(can|cans|cup|cups|mug|mugs|tumbler|bottle|bottles|jar|jars|ball|balls|bowl|vase|canister|tube|tubes|vitamin|vitamins|supplement|pill|tablets|capsules|softgels|shampoo|lotion|conditioner|deodorant|spray|tin|thermos|cylinder|ring|rings)\b", re.I)
rows = [m for m in M if not BAD.search(m["name"].replace("_", " ")) and not BAD.search(m.get("description") or "")]; print(len(rows), "after text screen", flush=True)
rng = np.random.default_rng(2811); idx = rng.permutation(len(rows))[:a.n]
for j, i in enumerate(idx):
    m = rows[int(i)]; n = m["name"]; d = out / n
    if (d / "textured.obj").exists():
        continue
    try:
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"{BASE}/{n}/1/{n}.zip", timeout=120).read())); d.mkdir(exist_ok=True); names = z.namelist()
        obj = z.read("meshes/model.obj"); mtl = z.read("meshes/model.mtl").decode(errors="ignore") if "meshes/model.mtl" in names else ""; tex = z.read("materials/textures/texture.png") if "materials/textures/texture.png" in names else None
        if tex is not None:
            (d / "texture.png").write_bytes(tex)
        (d / "material.mtl").write_text(re.sub(r"(map_Kd\s+).*", r"\1texture.png", mtl)); t = re.sub(rb"mtllib\s+\S+", b"mtllib material.mtl", obj, count=1); (d / "textured.obj").write_bytes(t)
        (d / "meta.json").write_text(json.dumps(dict(name=n, description=m.get("description"), license=m.get("license_name"), url=f"{BASE}/{n}")))
        print(j, n, len(obj) // 1024, "kB", flush=True)
    except Exception as e:
        print("failed", n, repr(e)[:120], flush=True)
    time.sleep(0.3)
print("done", flush=True)
