> **2026-10-27 08:45.** In use now: DexCanvas 9611 (tumble), 82452 (cylinder pick-swing-place), 94789 (bowl drag and tilt) and one own human video
> (ball turn, `video/inhand-reorient.mp4`). The video showed what a monocular teacher gives: a reliable object rotation, coarse contacts, no forces.

# Teacher data beyond DexCanvas — survey for non-prehensile, table-top demonstrations (2026-10-25 23:30)

## What the pipeline needs from a demonstration
`wvm.py: extract_wvm` consumes a `TeacherRecord`: object pose + twist at ≥ 30 Hz, object geometry (mesh or box), hand–object contacts per
frame (which finger, where on the object, and *if available* the force), and a phase segmentation. The three transferred quantities need
different inputs:
- **W_required** needs only the object's motion and geometry (gravity moment about the pivot, I·α from the twist). Measured contact forces are
  used for W_demo (diagnostic) and for calibrating τ_max; they are *not* required.
- **V** needs only the object twist.
- **M** needs the contact schedule: which contacts exist when, which one sticks (pivot) and which drives. Contacts can be derived from hand–object
  proximity (MANO vertices within ~5 mm of the object surface), as several benchmarks already do for ARCTIC / HOT3D / TACO / OakInk2.
So any dataset with **hand pose + object pose + object mesh** is usable; forces are a bonus. What DexCanvas lacks is not forces but
*non-prehensile table-top actions*: of 2130 scanned trajectories, 3 rotate an object by > 45° while keeping it on the table.

## Candidates
| dataset | hands / objects | contacts | non-prehensile table-top content | usable here | notes |
|---|---|---|---|---|---|
| **DexCanvas** (current) | MANO replay in sim, 22 objects | measured forces (sim) | almost none (3 / 2130) | yes, used | grasp-and-lift dominated; labels are grasp types |
| **ARCTIC** (CVPR 2023) | MoCap MANO, articulated objects, bimanual | per-vertex contact labels | articulated manipulation (open / close), mostly held in the air | partly: contact schedules for M; objects are articulated, not free | registration required |
| **HOT3D** (Meta 2024) | MANO in world frame, 33 rigid objects, multi-view | derivable from proximity | kitchen/office tabletop handling; some sliding / placing | yes for kinematic teachers; needs a scan for on-table rotations | large; rigid objects with meshes |
| **TACO** (CVPR 2024) | bimanual tool use, 196 tools × 20 verbs | annotations | tool-on-object actions (stir, brush, cut): long-horizon, multi-contact | yes for tool-mediated teachers (object as effector) | best fit for the "grasped tool" student mode |
| **OakInk2** (CVPR 2024) | bimanual, long-horizon, 75 objects | per-vertex contact | long-horizon tabletop tasks incl. non-prehensile sub-steps | yes, for multi-phase teachers | affordance/primitive labels help segmentation |
| **GigaHands** (CVPR 2025) | 56 h, 183 objects, bimanual | contact masks | daily activities, mixed | maybe | huge; needs filtering |
| **EgoDex** (Apple 2025) | 829 h egocentric, 25 joints/hand, 194 tasks | none; **no object poses** | tasks like flipping pages, unscrewing | **no** without object tracking | hand-only labels |
| **DexNoMa / GD2P** (2025–26) | simulated dexterous hands pushing / pulling 2.3k objects, 1.3 M hand poses | from simulation | **exactly non-prehensile pushing / pulling** | yes as a *synthetic* teacher source (like our synthetic yaw teacher, but with hands) | release pending on the project page |
| **DexMove** (ICLR 2026) | human tactile demos + sim for tabletop push / rotate | tactile | push and rotate on a table | yes if released; small | method paper |
| **VTDexManip** (ICLR 2025) | 2032 sequences, 182 objects, visuo-tactile glove | tactile | daily tasks, grasp-heavy | marginal | tactile only, no object pose stated |
| **EgoForce / FACT** (2026) | 2k h, bimanual force gloves | force | 1k tasks, unknown share of pushing | check task list | largest force dataset |
| **TactiDex**, **DexViTac**, **HRDexDB** | tactile human demos / paired robot grasps | tactile | grasp-centric | no | – |

## Recommendation
1. **HOT3D and OakInk2 for kinematic non-prehensile teachers**: scan for sequences where a rigid object rotates > 45° or translates > 10 cm
   while its lowest point stays within 2 cm of the support; derive contacts from MANO–mesh proximity; forces unknown (`f_known = False`, W_demo
   skipped, W_required from motion). The importer only needs a loader (`dexcanvas_import.dexcanvas_record` is the template).
2. **TACO for tool-mediated teachers**: a human using a tool on an object is the direct analogue of the student's grasped-tool mode; the
   tool becomes the active contact and the object's motion gives V and W_required.
3. **DexNoMa / GD2P as a synthetic pushing teacher** when it is released: it covers 2.3k objects with dexterous-hand pushes and would give the
   cylinder and other non-box objects a demonstration.
4. Keep DexCanvas for the tumbles (its forces made the W_demo diagnostics possible).
Sources: ARCTIC https://arxiv.org/abs/2204.13662 · HOT3D https://facebookresearch.github.io/hot3d · TACO https://taco2024.github.io ·
OakInk2 https://oakink.net/v2 · GigaHands https://ivl.cs.brown.edu/research/gigahands · EgoDex https://github.com/apple/ml-egodex ·
DexNoMa / GD2P https://arxiv.org/abs/2509.18455 · DexMove (ICLR 2026) · VTDexManip (ICLR 2025) · EgoForce / FACT https://arxiv.org/abs/2610.19155 ·
TactiDex https://arxiv.org/abs/2607.09190 · DexViTac https://arxiv.org/abs/2603.17851 · HRDexDB https://arxiv.org/abs/2604.14944

## Checked 2026-10-26 09:00
- **OakInk2** (Hugging Face `kelvin34501/OakInk-v2`, CC-BY-SA-4.0, not gated; 627 sequences, annotations 36.7 GB as per-sequence pickles,
  object meshes 16 MB, task programs 4 MB). Downloaded only `program.tar` and `object_raw.tar` to `/home/yif/datasets/oakink2`. Its 2 841
  language-labelled segments contain non-prehensile verbs only for "push in the drawer" (36, articulated) and "flip open / close the cap of the
  toothpaste tube" (22, articulated); no rigid object is pushed, pivoted, tipped or slid on the table. Not a source of table-top reorientation
  teachers; the drawer pushes could serve a different (articulated) task. Annotations are pickles: read them only with a whitelist unpickler.
- **HOT3D**: full set needs registration and licence review on the project site (links expire after 14 days); HOT3D-Clips is on Hugging Face.
  Needs the user to register.
- Conclusion: in the three datasets checked (DexCanvas 2 130 trajectories scanned, OakInk2 2 841 segments, EgoDex without object poses), human
  non-prehensile table-top reorientation is essentially absent. Options: (a) record a small set of our own pushing / pivoting demonstrations
  (hand tracking + object tracking), (b) use a synthetic dexterous pushing source (DexNoMa / GD2P) as the teacher, (c) keep the three DexCanvas
  cube2 demonstrations and state the limitation.
