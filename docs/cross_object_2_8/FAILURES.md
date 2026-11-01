# Phase 2.8 failure analysis

Written for a robotics PhD student deciding what to fix next. Numbers are from the post-fix dev suite unless marked otherwise.

## Failure types, largest first

| Type | Evidence | Status |
|---|---|---|
| Rolling objects leave the table | Cups in lying poses: PhysX has no rolling resistance, so a light touch sends them to the +-0.42 m limit. Even simulator ranking gets 0/4 on one cups yaw 180 cell | Not solved. Physics was not changed after the freeze. Sealed set has no cups, but it has a large can |
| Thin tools | Fork 18/36 against apple 27/36 with the outcome model; simulator ranking 23/36 against 33/36 | Partly a proposal problem: small contact patch, pressing forces up to 250 N |
| Flat objects that need a tilt (corrected 2026-11-01: 2/48 at start 0 is one goal per object repeated over 8 tools; the same six objects reach 12/24 on starts 2 and 3, with the time fixes on) | Side pushes cannot tip them, friction lets the object slide first. Rising pushes against the step work when the object is near the step and the tip direction points at it | Not solved in general: needs a yaw, then a push to the step, then a tip, which depth-2 chaining did not find |
| Yaw 180 out of time | Steady progress of 10-20 deg per decision, 8 decisions in 300 ticks | Improved by episodic memory |
| Tips that pass through the goal | Oracle reorient 18 successes, part of them not held | Reported as the held rate |

## Negative results kept

| Tried | Result |
|---|---|
| Closed-loop servo on arcs | Oracle 16/24, more lost objects; off |
| Contact speed 0.12-0.3 | Oracle 13/24 vs 27/36; off |
| Tilt-weighted error | Oracle 25/36 vs 27/36; off |
| Depth-2 chaining over the outcome model | 30/54, no gain; replaced the score in almost every decision |
| Library candidates with their predicted bonus | 32/72 vs 43/72 without; selected most often at 1-7 deg gain |
| 64 candidates | 10/24, no gain |
| Quasi-static contact model as input | Accurate on gentle side pushes, no gain in decision regret |
| Tree boosting, listwise ranking loss | Same regret as the plain outcome model |
| Risk-neutral scoring, stronger memory trust | 38/72 and 40/72 vs 42/72 |

## Post-freeze exploration on training objects

Handwritten yaw, push to the step, rising push (`tilt_plan`, labelled variant, off in the frozen method): tried on two trials of flat objects, both failed. Yaw contacts shift the object by several centimetres, so it leaves the span of the step, and the approach push turns it again; the 300-tick budget runs out. Two trials are a smoke test, not a measurement.
