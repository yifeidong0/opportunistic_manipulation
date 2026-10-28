**The falsifiable claim:** for a fixed set of tabletop tasks that a multi-finger hand solves, a parallel gripper plus at most one rigid tool and two passive fixtures solves a task *if and only if* three conditions hold:
1. Every contact role the hand used (support, pivot, drive, guide, hold in the air) can be held by the gripper, the tool or a fixture with a feasible contact wrench.
2. The resulting contact modes are connected by transitions through passively stable resting states.
3. No phase needs two independently controlled contacts at once.

The claim is falsified by a task that meets all three conditions and still fails in held-out physics, or by a success that breaks one of them.

**The broader vision** is not the claim tested here. It is that successful dexterous demonstrations can be translated into physically different contact strategies for simpler robots: a hand's intrinsic dexterity (actuated fingers) replaced by extrinsic dexterity (environment contacts, tools, sequences).

**Terms:**
- **Contact role:** what a contact does for the object.
- **Resting state:** the object at rest on its supports with no robot contact.
- **Resource level:** what the student has: gripper only, + fixtures, one tool, tool + fixtures, tool changes.

**The five working hypotheses** (each tested in Current evidence):
- **H1.** The hand's contact roles can be reassigned to passive contacts or tools without losing feasibility, but at a robustness cost.
- **H2.** Sequential operations through passively stable intermediate states can replace simultaneous multi-finger control.
- **H3.** What a gripper can do depends on whether its feasible contact modes are connected by reachable transitions, not on the modes alone.
- **H4.** Passive constraints lower the sensing, feedback and control precision a given robustness needs.
- **H5.** The reproducible fraction of tasks grows with tool and fixture resources, but some task classes stay out of reach because they need simultaneous control, an inaccessible contact, or an unreachable transition.
