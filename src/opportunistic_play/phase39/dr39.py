"""Phase 3.9 domain randomization (declared ranges, PLAN_39.md §2). A trial or play scene carries `phys`:
  {"obj": {"density", "mass", "mu", "scale", "name"}, "table_mu", "tool_mu", "fixture_mu"}
drawn from an independent hash stream. The simulator gets the randomized values; planners and models get only the *nominal* object
(same asset and scale, Phase 3.8 nominal mass = 300 kg/m^3 x hull volume, default friction), so no randomized physical parameter reaches
the controller. PhysX averages the two materials' friction per contact pair (default combine mode); ranges are per material."""
import hashlib

import numpy as np

RANGES = dict(density=(150.0, 1000.0), obj_mu=(0.35, 0.90), table_mu=(0.40, 0.80), tool_mu=(0.40, 0.90), fixture_mu=(0.35, 0.90), scale=(0.85, 1.15))
DR39_VERSION = "dr39_v1"


def rng_of(key):
    return np.random.default_rng(int(hashlib.sha256(key.encode()).hexdigest(), 16) % 2 ** 32)


def draw_phys(key, scale=True):
    """Randomized physics for one trial / scene; mass is filled in by attach_mass once the scaled hull volume is known."""
    r = rng_of(key + ":phys"); lo, hi = RANGES["density"]
    dens = float(np.exp(r.uniform(np.log(lo), np.log(hi)))); s = float(r.uniform(*RANGES["scale"])) if scale else 1.0
    return dict(version=DR39_VERSION, obj=dict(density=round(dens, 1), mu=round(float(r.uniform(*RANGES["obj_mu"])), 3), scale=round(s, 3)),
                table_mu=round(float(r.uniform(*RANGES["table_mu"])), 3), tool_mu=round(float(r.uniform(*RANGES["tool_mu"])), 3), fixture_mu=round(float(r.uniform(*RANGES["fixture_mu"])), 3))


def obj_name(asset, scale):
    return asset if abs(float(scale) - 1.0) < 1e-9 else f"{asset}@s{float(scale):.3f}"


def attach_mass(phys, asset, hull_volume):
    """mass = density x hull volume of the (scaled) object; name unique per scale (hull caches are keyed by name)."""
    o = dict(phys["obj"]); o["mass"] = round(float(o["density"]) * float(hull_volume), 5); o["name"] = obj_name(asset, o["scale"]); return dict(phys, obj=o)


def sim_spec(base_spec, phys):
    """Object spec for the simulator (randomized)."""
    if not phys:
        return base_spec
    o = phys["obj"]; return dict(base_spec, mass=o["mass"], mu=o["mu"], scale=o["scale"], name=o["name"])


def nominal_spec(base_spec, phys):
    """Object spec for planners and models: same geometry (asset, scale, name), nominal mass and friction."""
    if not phys:
        return base_spec
    o = phys["obj"]; return dict(base_spec, scale=o["scale"], name=o["name"])


def env_kw(phys):
    return {} if not phys else dict(table_mu=float(phys["table_mu"]), tool_mu=float(phys["tool_mu"]))
