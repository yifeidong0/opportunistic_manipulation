"""Phase 3.10 corrected-geometry two-graph play (P310): the Phase 3.9 collector (scripts/v39/play39.py = Phase 3.8 arm F, coupled fine /
primitive graphs with fixture-leaning roots, per-scene randomized physics, G39 grasps) unchanged except for the corrected contracts:
OPLAY_OBJ_COLLISION=decomp (asserted) and mass = density x DECOMPOSITION volume (phase310.geom310.attach_mass310). Output in the play38
format (index.json, rec_*.json, sc_*.npz with tick trajectories), so scripts/v38/seg38.py, playvid38.py and wmvid38.py read it unchanged.
Used for the play documentary and the held-out world-model-versus-simulator evaluation of Phase 3.10.
  P39_SCALE=1.07 P39_CTX=<ctx> OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v310/play310.py --arm F ... (play38 flags)"""
import sys

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v39")
import play39 as P39
from opportunistic_play.envs.cube_scene import object_collision_mode
from opportunistic_play.phase310.geom310 import attach_mass310
from opportunistic_play.phase39.dr39 import draw_phys

_BASE38 = P39.Collector39.__mro__[1]                      # the original play38 Collector38 (play39 rebinds P38.Collector38 to Collector39)


class Collector310(P39.Collector39):
    def run_scene(self, i):
        ph = draw_phys(f"{P39.CTX}:{i}", scale=False); ph["obj"]["scale"] = P39.SCALE; ph = attach_mass310(ph, self.a.asset); P39._cur["phys"] = ph
        sc, recs, trajs, stat = _BASE38.run_scene(self, i); sc["phys"] = ph; sc["collision"] = object_collision_mode(); return sc, recs, trajs, stat


P39.P38.Collector38 = Collector310

if __name__ == "__main__":
    assert object_collision_mode() == "decomp", "P310 is corrected-geometry play (OPLAY_OBJ_COLLISION=decomp)"
    P39.P38.main()
