**Status (running at the time of this snapshot):** the extended-library comparison is in progress. The tables below fill in as screens and full runs finish.

**What changed.** The design library now has 14 tools instead of 5:
- the five built-in effectors;
- nine scanned YCB objects mounted rigidly on the wrist: spatula, fork, spoon, knife, flat screwdriver, hammer, adjustable wrench, skillet, plate.

The six new scans (fork, spoon, knife, screwdriver, hammer, wrench) get collision geometry from convex hulls of ~1.3 cm slices along their principal axis (`scripts/gct/build_ycb_tools.py generic`). Their mount is derived from the geometry alone (`bdex.gct.effectors._auto_mount`):
- the handle is the thinner end, gripped 3 cm inside it;
- the functional end points away from the wrist;
- the thinnest direction of the functional end faces up.

The LLM gets a description measured from each mesh: reach, width, thickness, the far end's size, and mass, plus the YCB name in the named variant. The proposers on this library are Qwen2.5-7B (geometry-only / named), Qwen3-4B-Thinking (thinking cut at 1000 tokens), and uniform random draws, each with 3 screened designs per task as before.
