**Conclusion: offering the proposers nine scanned YCB tools did not produce a single better student. The language models mostly kept choosing the built-in tools, and the YCB designs they or the random draws proposed almost never passed physics validation.**

**What changed.** The design library grew from 5 to 14 tools:
- the five built-in effectors;
- nine scanned YCB objects mounted rigidly on the wrist: spatula, fork, spoon, knife, flat screwdriver, hammer, adjustable wrench, skillet, plate.

How the six new scans (fork, spoon, knife, screwdriver, hammer, wrench) were set up:
- **Collision geometry:** convex hulls of ~1.3 cm slices along their principal axis (`scripts/gct/build_ycb_tools.py generic`).
- **Mount**, derived from the geometry alone (`bdex.gct.effectors._auto_mount`): the handle is the thinner end, gripped 3 cm inside it; the functional end points away from the wrist; the thinnest direction of the functional end faces up.
- **Description given to the LLMs:** measured from each mesh (reach, width, thickness, the far end's size, mass), plus the YCB name in the named variant.

**Proposers and budget:**
- Qwen2.5-7B, geometry only / named;
- Qwen3-4B-Thinking, thinking cut at 1000 tokens. Only 9 of 14 replies exist: the run crashed with a CUDA "unspecified launch failure", and after the PC's suspend the GPU was unavailable;
- uniform random draws over all 14 tools.

As before: 3 screened designs per task, and the best-screened one planned in full.

**How often a YCB tool was chosen** (screened designs):
- Qwen2.5: 8 of 42 (the YCB spatula 5, plate 2, skillet 1);
- Qwen3-4B: 9 of 27 (spoon 3, hammer 2, skillet 2, knife 1, screwdriver 1);
- random: 17 of 21.

With names shown, Qwen2.5 picked the YCB spatula more often; Qwen3 picked the spoon. Both still preferred the built-in push-only gripper and spatula.

**What physics said:**
- YCB designs were LP-feasible on several tasks: the YCB spatula on the box flip and the ball; skillet, hammer and fork on the box tip; the hammer on the box turn; the wrench on the tile.
- Only **one** passed transition validation (skillet + stop on the box tip, a random draw), and its full run got **0/12**.
- Every full-run success on the extended library used a built-in tool: spatula + wall on the box flip 6/12 (Qwen2.5 geometry only), and push + stop on the box tip and turn 4/12. The push + stop runs reached the goal in 12/12 starts but lost 8 on force above 80 N. Their stop sits 2 mm away; the hand-made design's sits 1 mm away and gets 36/36 over 3 seeds.
- At an equal budget the larger library did *worse* than the base one: Qwen2.5 solved 0–1 tasks instead of 0–2, and random 0 instead of 1.

**Why, as far as the data shows (author inference):**
- The scanned tools are short (17–19 cm for the cutlery) and have rounded, thick working ends: 0.9–1.9 cm, against the procedural spatula's 8 mm plate offset 2.5 cm below its shaft.
- The YCB spatula and plate have thin ends, but their blades are tilted and curved relative to the mount, so the edge does not lie flat on the table to slide under an object.
- More choice mainly added designs that the screen rejects.

A real tool search would need either mounts optimised per tool (an angle, a grasp point), or designs that also choose how the tool is held.
