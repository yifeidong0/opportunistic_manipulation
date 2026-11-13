"""Phase 3.9 play P39 (PLAN_39.md §4): the Phase 3.8 collector (scripts/v38/play38.py, arm F = coupled two-graph collector with
fixture-leaning roots) unchanged, plus domain randomization and the G39 grasp bank:
  - grasps from CATALOG_39.json (the catalog dict shared by play35/play36/play38 is replaced in place before play38 is imported);
  - per context an isotropic object scale (env P39_SCALE; object name asset@s<scale>, so hull caches and model tables are per scale);
  - per scene randomized physics dr39.draw_phys(P39_CTX:scene) — object density (mass = density x scaled hull volume) and friction,
    table, tool and fixture friction — applied to the simulator only and stored in the scene record (index.json scenes[i].phys).
The index manifest keeps the nominal object spec (asset, scale, name; no mass / friction), as the planners see it at evaluation.
  P39_SCALE=1.07 P39_CTX=<ctx> OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v39/play39.py --arm F --tool ... (play38 flags)"""
import json, os, sys

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v38"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play35 as P35
CAT39 = json.load(open("docs/cross_effector_wm_3_9/CATALOG_39.json")); P35.CAT.clear(); P35.CAT.update(CAT39)
import play38 as P38
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase39.dr39 import attach_mass, draw_phys, obj_name

SCALE = float(os.environ.get("P39_SCALE", "1.0")); CTX = os.environ["P39_CTX"]; _cur = {}; _orig = P38.make_rigid_env


def make_env_dr(tool, T_GT, grasp_width=0.02, tool_collision="hull", object_spec=None, fixtures=None, **kw):
    ph = _cur.get("phys")
    if ph:
        object_spec = dict(object_spec, mass=ph["obj"]["mass"], mu=ph["obj"]["mu"]); kw = dict(kw, table_mu=ph["table_mu"], tool_mu=ph["tool_mu"])
        fixtures = [dict(f, mu=ph["fixture_mu"]) for f in fixtures] if fixtures else fixtures
    return _orig(tool, T_GT, grasp_width=grasp_width, tool_collision=tool_collision, object_spec=object_spec, fixtures=fixtures, **kw)


class Collector39(P38.Collector38):
    def __init__(self, a, split, grasp):
        super().__init__(a, split, grasp); self.spec = dict(self.spec, scale=SCALE, name=obj_name(a.asset, SCALE)); self.vol = float(ObjectModel.from_spec(self.spec).hull.volume)

    def run_scene(self, i):
        ph = draw_phys(f"{CTX}:{i}", scale=False); ph["obj"]["scale"] = SCALE; ph = attach_mass(ph, self.a.asset, self.vol); _cur["phys"] = ph
        sc, recs, trajs, stat = super().run_scene(i); sc["phys"] = ph; return sc, recs, trajs, stat


P38.make_rigid_env = make_env_dr; P38.Collector38 = Collector39

if __name__ == "__main__":
    P38.main()
