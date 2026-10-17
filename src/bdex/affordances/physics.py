"""Physics-aware grounding: how much contact force (or torque) a candidate can transmit from the jaws to B before the
tool slips or twists in the grasp, and how much it needs. Pure numpy; quasi-static, conservative, stated assumptions.

Grasp model (two flat pads, soft-finger contacts). Per pad: normal force N; pad contact patch half-sizes a_x (along
the TCP x axis) and a_z (along the approach); friction mu_g between pad and tool (PhysX average of the two materials).
The grasp resists, at the TCP and in the TCP frame (y = jaw axis):
  tangential force in the pad plane (x, z)   |F_xz| <= 2 mu_g N
  torsion about the jaw axis (y)             |tau_y| <= 2 * (2/3) mu_g N r_eff,   r_eff = sqrt(a_x a_z)
  tilt about the pad-plane axes (x, z)       |tau_x| <= 2 N a_z,  |tau_z| <= 2 N a_x   (pressure moves to a pad edge)
A unit contact force along d applied at point c produces the wrench (d, (c - g) x d) at the grasp point g. The
transmissible force is the largest f with f * wrench inside all limits. A groove engagement transmits a couple: the
transmissible torque is the largest tau about the vertical axis within the same limits.

Demand (what moving B needs, quasi-static, from B's mass and friction; jams and impacts are NOT modelled, which is
why the transmissible force itself is also used as a robustness score):
  translate B         F_need = mu_Bf m g
  turn B in a recess  tau_need = mu_Bf m g r_avg (r_avg = 0.4 * half diagonal of B)
  lift one edge       F_need = 0.5 m g
  press-and-drag      feasible only if mu_tB > mu_Bf; needed press N_p = mu_Bf m g / (mu_tB - mu_Bf)
"""

from __future__ import annotations

import numpy as np

G = 9.81
DEFAULT_MU = 0.3           # PhysX default material (table, fixtures without their own material)
PAD_MU = 2.0               # xArm Gripper pad material in the agent (D-02)
GRIP_N = 70.0              # N per finger at a ~50 mm opening (4 N m knuckle limit; ccom-dev S1 measurement)
PAD_AX, PAD_AZ = 0.008, 0.010
SAFETY = 1.5


def mu_pair(a: float, b: float) -> float:
    return 0.5 * (a + b)    # PhysX average combine mode


def grasp_limits(tool_mu: float, handle_half_width: float | None = None):
    mu_g = mu_pair(PAD_MU, tool_mu)
    ax = PAD_AX if handle_half_width is None else min(PAD_AX, max(0.0015, handle_half_width))
    r_eff = np.sqrt(ax * PAD_AZ)
    return dict(F_xz=2 * mu_g * GRIP_N, tau_y=2 * (2 / 3) * mu_g * GRIP_N * r_eff, tau_x=2 * GRIP_N * PAD_AZ,
                tau_z=2 * GRIP_N * ax)


def transmissible_force(T_world_tcp: np.ndarray, c_w: np.ndarray, d_w: np.ndarray, lim: dict) -> tuple[float, str]:
    """Largest contact force along d_w at c_w the grasp can hold, and the limiting mode."""
    R = T_world_tcp[:3, :3]
    g = T_world_tcp[:3, 3]
    d = R.T @ d_w
    tau = R.T @ np.cross(c_w - g, d_w)
    caps = {}
    fxz = np.hypot(d[0], d[2])
    caps["slip"] = lim["F_xz"] / max(fxz, 1e-9)
    caps["twist"] = lim["tau_y"] / max(abs(tau[1]), 1e-9)
    caps["tilt_x"] = lim["tau_x"] / max(abs(tau[0]), 1e-9)
    caps["tilt_z"] = lim["tau_z"] / max(abs(tau[2]), 1e-9)
    k = min(caps, key=caps.get)
    return float(caps[k]), k


def transmissible_torque_vertical(T_world_tcp: np.ndarray, lim: dict) -> tuple[float, str]:
    """Largest couple about the world vertical axis (groove engagement) the grasp can hold."""
    R = T_world_tcp[:3, :3]
    t = R.T @ np.array([0, 0, 1.0])
    caps = {"twist": lim["tau_y"] / max(abs(t[1]), 1e-9), "tilt_x": lim["tau_x"] / max(abs(t[0]), 1e-9),
            "tilt_z": lim["tau_z"] / max(abs(t[2]), 1e-9)}
    k = min(caps, key=caps.get)
    return float(caps[k]), k


def demand(mode: str, phys: dict, motion: str = "translate") -> float:
    m, mu_bf = phys["mass"], mu_pair(phys["mu_B"], phys.get("mu_floor", DEFAULT_MU))
    if mode == "slot" or motion == "rotate":
        return SAFETY * mu_bf * m * G * 0.4 * phys.get("half_diag", 0.07)
    if mode == "under":
        return SAFETY * 0.5 * m * G
    return SAFETY * mu_bf * m * G


def press_feasibility(tool_mu: float, phys: dict) -> tuple[bool, float]:
    mu_tb = mu_pair(tool_mu, phys["mu_B"])
    mu_bf = mu_pair(phys["mu_B"], phys.get("mu_floor", DEFAULT_MU))
    if mu_tb <= mu_bf:
        return False, float("inf")
    return True, float(mu_bf * phys["mass"] * G / (mu_tb - mu_bf))


def physics_features(mode: str, T_world_tcp: np.ndarray, c_w: np.ndarray, d_w: np.ndarray, tool, phys: dict,
                     motion: str = "translate") -> dict:
    hw = None
    try:
        hb = tool.params.get("handle_box", 0)
        if hb is not None:
            hw = float(tool.shape.boxes[hb].half[1])
    except (AttributeError, IndexError):
        pass
    lim = grasp_limits(tool.friction, hw)
    need = demand(mode, phys, motion)
    if mode == "slot":
        cap, lim_k = transmissible_torque_vertical(T_world_tcp, lim)
        return dict(phys_cap=cap, phys_need=need, phys_margin=cap / max(need, 1e-9), phys_limit=lim_k,
                    phys_cap_log=float(np.log10(max(cap, 1e-6))))
    if mode == "press":
        ok, n_need = press_feasibility(tool.friction, phys)
        cap, lim_k = transmissible_force(T_world_tcp, c_w, np.array([0, 0, -1.0]), lim)
        margin = (cap / max(n_need, 1e-9)) if ok else 0.0
        return dict(phys_cap=cap, phys_need=n_need if ok else 1e6, phys_margin=margin, phys_limit="friction" if not ok else lim_k,
                    phys_cap_log=float(np.log10(max(cap, 1e-6))))
    cap, lim_k = transmissible_force(T_world_tcp, c_w, d_w, lim)
    return dict(phys_cap=cap, phys_need=need, phys_margin=cap / max(need, 1e-9), phys_limit=lim_k,
                phys_cap_log=float(np.log10(max(cap, 1e-6))))
