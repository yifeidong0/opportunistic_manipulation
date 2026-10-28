"""Print the Artifact files map (JSON) of results/crt_site/media for publishing."""
import json, os
from pathlib import Path
d = Path(__file__).resolve().parents[2] / "results" / "crt_site" / "media"
print(json.dumps({"media/" + f: str(d / f) for f in sorted(os.listdir(d))}))
