"""Shared reward terms and the success predicate for the basketball-step task (pure tensor functions).

Exact equations, signs and weights: experiments/basketball_step/reward_spec.md. All functions are batched over envs.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch

G = 9.81


@dataclass(frozen=True)
class Geom:
    x_edge: float
    H: float
    R: float
    y_t: float
    x_t: float          # ball-center target x
    clear: float        # corner waypoint height above H + R

    @property
    def target(self):
        return (self.x_t, self.y_t, self.H + self.R)

    @property
    def corner(self):
        """C-space corner of the riser inflated by the ball radius (ball center must pass above it)."""
        return (self.x_edge - self.R, self.H + self.R + self.clear)

    @property
    def d0(self) -> float:
        """Path length from the nominal start (ball resting at the riser, gap 0) used to normalize Phi_goal."""
        cx, cz = self.corner
        return float(((cz - self.R) ** 2) ** 0.5 + (self.x_t - cx))


def path_distance(p: torch.Tensor, g: Geom) -> torch.Tensor:
    """Geodesic ball-center distance to the target around the riser corner (x-z plane) plus |y - y_t|.

    The riser inflated by R is the region {x >= x_edge - R, z <= H + R}. Below the platform level the straight line to
    the target is blocked, so the shortest path goes over the corner C; at or above that level (or once the center is
    over the platform) it is the straight line. Continuous at z = H + R.
    """
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    tx, ty, tz = g.target
    cx, cz = g.corner
    direct = torch.sqrt((x - tx) ** 2 + (z - tz) ** 2)
    via = torch.sqrt((x - cx) ** 2 + (z - cz) ** 2) + float(((cx - tx) ** 2 + (cz - tz) ** 2) ** 0.5)
    blocked = (z < cz) & (x < g.x_edge)
    return torch.where(blocked, via, direct) + (y - ty).abs()


def phi_goal(p: torch.Tensor, g: Geom) -> torch.Tensor:
    return 1.0 - path_distance(p, g) / g.d0


def phi_height(p: torch.Tensor, g: Geom) -> torch.Tensor:
    return ((p[..., 2] - g.R) / g.H).clamp(0.0, 1.0)


def landed_now(p, v, w, f_step, f_tool, f_grip, g: Geom, s: dict, mass: float) -> dict:
    """Instantaneous success conditions 1-5 (the episode succeeds after `hold_time` of consecutive truth)."""
    mg = mass * G
    c1 = p[..., 0] >= g.x_edge + g.R + s["delta"]
    c2 = ((p[..., 2] - g.R) - g.H).abs() <= s["z_tol"]
    c3 = (torch.linalg.norm(v, dim=-1) < s["v_max"]) & (torch.linalg.norm(w, dim=-1) < s["w_max"])
    c4 = f_step[..., 2] >= s["min_platform_support"] * mg
    c5 = (torch.linalg.norm(f_tool, dim=-1) < s["max_robot_tool_force"] * mg) & \
         (torch.linalg.norm(f_grip, dim=-1) < s["max_robot_tool_force"] * mg)
    return dict(c1_over=c1, c2_level=c2, c3_still=c3, c4_platform=c4, c5_free=c5, landed=c1 & c2 & c3 & c4 & c5)


def pbrs(phi_next: torch.Tensor, phi_now: torch.Tensor, gamma: float) -> torch.Tensor:
    """Potential-based shaping F = gamma * Phi(s') - Phi(s) (Ng et al. 1999)."""
    return gamma * phi_next - phi_now


def total_reward(terms: dict, w: dict) -> torch.Tensor:
    return (w["goal"] * terms["goal"] + w["lift"] * terms["lift"] + w["contact"] * terms["contact"]
            + w["success"] * terms["success"] - w["collision"] * terms["collision"] - w["drop"] * terms["drop"]
            - w["action"] * terms["action"] - w["time"])
