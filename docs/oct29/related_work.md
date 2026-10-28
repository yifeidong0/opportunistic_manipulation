# Related work: when can intrinsic dexterity be replaced by extrinsic dexterity?

*2026-10-29. Branch `contact-redistribution`, contact-role transfer (CRT) stage with student design and boundary sweeps.
Every paper below was checked by exact title in search results and on its arXiv abstract page, DOI or publisher /
proceedings page on 2026-10-28. Descriptions come from abstracts and proceedings pages, not full-text reads. The
"overlap" and "limitation" columns are author inference. Project numbers are measured simulation results from
`docs/oct28/CRT_method_and_results.md` (seed 0, single runs per cell); the design and boundary-sweep results of this week
are not reported here.*

Terms: **intrinsic dexterity** is dexterity from the hand's own actuated fingers; **extrinsic dexterity** is dexterity
from resources outside the hand: gravity, environment contacts, arm motion and tools (Chavan-Dafle et al. 2014). A
**contact role** is what a contact does for the object: support, pivot, drive, guide or hold in the air. A **contact
mode** is the sticking / sliding / separating state of every contact.

## 1. Conclusion

The closest prior work is Hou, Jia & Mason (2020, shared grasping), which already states H1 in planar, quasi-static
form (environment contacts take over hand contacts and the most robust contact mode is chosen), and HiDex (Cheng et al.
2024), which plans environment contact modes and robot contacts jointly across seven hand configurations. Wu et al.
(2024) and Li & Brock (2026) transfer one demonstration as a sequence of extrinsic contacts or environmental-constraint
primitives but keep the demonstrator's embodiment, while contact-based retargeting (Lakshmipathy et al. 2022; Yang et
al. 2026; Huang et al. 2026) moves human contacts to other robot hands or arm links, never to fixtures or tools. For the
new design step, VLMgineer (Gao et al. 2026) already has a vision-language model propose tool geometry and actions that
simulation refines and checks, so a physics-verified LLM proposer is not new on its own. The novelty threat is
therefore high for every component; what survives is narrower: a multi-finger teacher's contact roles reassigned to a
gripper, tools and *designed* passive fixtures, with measured boundaries of where the substitution holds and which task
classes stay out of reach. That claim is only as strong as the boundary maps, and the teacher-information comparison so
far shows the teacher helping only as a ranking prior under a tight search budget (one seed).

## 2. Comparison matrix

Clusters: **A** extrinsic dexterity and shared grasping · **B** contact-mode planning · **C** retargeting human
demonstrations / cross-embodiment · **D** tool and environment co-design · **E** language models proposing designs or
plans checked in simulation · **F** sequential manipulation, pivoting and regrasping with the environment.

| # | paper (first author, year) | venue | method | overlap with this project | limitation relative to this project | link |
|---|---|---|---|---|---|---|
| A1 | Chavan-Dafle, 2014: *Extrinsic Dexterity: In-Hand Manipulation with External Forces* | ICRA 2014 | 12 hand-scripted, open-loop regrasp actions that use gravity, external contacts and dynamic arm motion; over 1200 trials on 3 objects | Defines intrinsic vs extrinsic dexterity, the split in our research question; a simple gripper gains capability from the environment | Regrasps only (the object stays in the hand); primitives are hand-designed; no demonstration; no account of which tasks stay out of reach | [CMU RI](https://www.ri.cmu.edu/publications/extrinsic-dexterity-in-hand-manipulation-with-external-forces) |
| A2 | Eppner, 2015: *Exploitation of environmental constraints in human and robotic grasping* | IJRR 34(7) | Analysis of human grasps plus robot experiments with several hands; surfaces, edges and walls exploited through motion in contact | Environmental constraints counteract state uncertainty, and humans use them more under perceptual uncertainty: prior support for H4; maps human strategies onto robots | Grasping only; one strategy per constraint type; no reassignment from a multi-finger demonstration; no failure boundary | [DOI](https://doi.org/10.1177/0278364914559753) (publisher blocks scripts), [open access](https://depositonce.tu-berlin.de/items/ec161341-6477-4b57-927f-43fb98fa3942) |
| A3 | Hou, 2020: *Manipulation with Shared Grasping* | RSS 2020 | Object held by hand and environment contacts together; enumerates every feasible contact mode, computes controls, picks the most robust; planar, quasi-static, Coulomb friction | **Closest to H1:** fewer hand contacts are needed because environment contacts take their place; a robustness margin decides, like our robust selection | Planar; no demonstration; environment geometry is given, not designed; no tools | [arXiv 2006.02996](https://arxiv.org/abs/2006.02996) |
| A4 | Zhou, 2022: *Learning to Grasp the Ungraspable with Emergent Extrinsic Dexterity* | CoRL 2022 | Model-free RL; a parallel gripper pushes a too-wide object against a wall, rotates it and grasps it; zero-shot sim-to-real, 78 % | Same task class as our oversized box (A1–A2) with a wall or stop, same gripper type | Contact structure is implicit (no roles); per-task training; wall placed by hand; no teacher | [arXiv 2211.01500](https://arxiv.org/abs/2211.01500) |
| A5 | Wu, 2024: *One-Shot Transfer of Long-Horizon Extrinsic Manipulation Through Contact Retargeting* | arXiv | One demonstration prescribes a primitive sequence (push, pull, pivot, grasp); contact requirements become state constraints, IK finds intermediate goals in the new scene; 80.5 % on hardware, 4 tasks, 10 objects, 6 environment configurations | **Threat:** demonstration → sequence of extrinsic contacts → new scene; their finding that contact retargeting is what makes primitives compose parallels our role allocation | Demonstration and robot use the same arm-gripper system; primitives hand-designed; the environment varies but is not designed; no dexterous-hand teacher | [arXiv 2404.07468](https://arxiv.org/abs/2404.07468) |
| B1 | Aceituno-Cabezas, 2020: *A Global Quasi-Dynamic Model for Contact-Trajectory Optimization in Manipulation* | RSS 2020 | Mixed-integer convex contact-trajectory optimisation with alternating sticking contacts; global optimality and infeasibility detection | Decides which contacts stick when, i.e. role allocation; infeasibility certificates are what an H5 boundary needs | Simplified environment geometry; no demonstration; no tool or fixture choice | [RSS proceedings](https://roboticsproceedings.org/rss16/p047.html) |
| B2 | Cheng, 2022: *Contact Mode Guided Motion Planning for Quasidynamic Dexterous Manipulation in 3D* (CMGMP) | ICRA 2022 | RRT whose extensions follow automatically enumerated contact modes; quasi-static and quasi-dynamic 3D; 14 tasks; open-loop real-robot checks | **Threat on the planner:** our transition search + wrench LP is a coarser version of the same idea; H3's mode connectivity is what the tree explores | No demonstration; effector and environment fixed per task; no comparison across resources | [arXiv 2105.14431](https://arxiv.org/abs/2105.14431) |
| B3 | Pang, 2023: *Global Planning for Contact-Rich Manipulation via Local Smoothing of Quasi-dynamic Contact Models* | T-RO 2023 | Smoothed, differentiable quasi-dynamic contact model inside a sampling-based global planner; results comparable to RL at far lower compute | Alternative to our discrete transition search and to CEM in physics | No demonstration; no tool or fixture choice | [arXiv 2206.10787](https://arxiv.org/abs/2206.10787) |
| B4 | Cheng, 2024: *Enhancing Dexterity in Robotic Manipulation via Hierarchical Contact Exploration* (HiDex) | RA-L 2024 | MCTS over (1) object motion and environment contact modes, (2) robot contacts, (3) path evaluation and control; in-hand and extrinsic; 7 hand configurations, 15 scenarios, 8 tasks on 2 robots | **Closest planner:** plans environment and robot contacts jointly across hand configurations, the setting of H1, H3 and H5 | No demonstration; environment is not designed; the abstract reports no resource-vs-coverage boundary | [arXiv 2307.00383](https://arxiv.org/abs/2307.00383) |
| C1 | Qin, 2022: *DexMV: Imitation Learning for Dexterous Manipulation from Human Videos* | ECCV 2022 | Human video → 3D hand and object poses → retargeted demonstrations for a multi-finger robot hand in simulation → imitation + RL | Human-hand teacher in simulation, as ours | Target is another multi-finger hand: contacts copied, not reassigned; no environment or tool roles | [arXiv 2108.05877](https://arxiv.org/abs/2108.05877) |
| C2 | Lakshmipathy, 2022: *Contact Transfer: A Direct, User-Driven Method for Human to Robot Transfer of Grasps and Manipulations* | ICRA 2022 | Transfers grasps and in-hand manipulation sequences through contact areas; no training, no assumption on hand morphology | Contact-level rather than joint-level transfer, the representation we also use | Hand → hand; contacts stay on the manipulator; no environment, tools or re-sequencing | [arXiv 2110.15532](https://arxiv.org/abs/2110.15532) |
| C3 | Mandi, 2025: *DexMachina: Functional Retargeting for Bimanual Dexterous Manipulation* | ICML 2026 | RL tracks object states from human hand-object demonstrations, helped by virtual object controllers that decay; benchmark over several hands for a functional comparison of hardware designs | "Track the object, not the hand" is our goal / trajectory arm; the hardware comparison is a precedent for H5 | Dexterous hands only; no environment or tool substitution; tracking cannot work where the robot cannot move the object the hand's way (our A3) | [arXiv 2505.24853](https://arxiv.org/abs/2505.24853) |
| C4 | Yang (Lujie), 2025: *Physics-Driven Data Generation for Contact-Rich Manipulation via Trajectory Optimization* | arXiv | A few VR human demonstrations → optimisation-based retargeting + trajectory optimisation to other embodiments and physics → diffusion policies; zero-shot on bimanual iiwa arms | Physically consistent retargeting of contact-rich demonstrations to a different body (floating hand → bimanual arms) | Target bodies can still reproduce the demonstrated contacts; no reassignment to fixtures or tools; no feasibility boundary | [arXiv 2502.20382](https://arxiv.org/abs/2502.20382) |
| C5 | Lum, 2025: *Crossing the Human-Robot Embodiment Gap with Sim-to-Real RL using One Human Demonstration* | CoRL 2025 | One RGB-D human video → object pose trajectory as an embodiment-agnostic reward + pre-manipulation hand pose → RL in simulation → real robot | Object-centric reward is our goal / trajectory teacher information; includes non-prehensile and multi-step tasks | Dexterous robot; assumes the demonstrated object motion is reachable; no environment substitution | [arXiv 2504.12609](https://arxiv.org/abs/2504.12609) |
| C6 | Yang (Zihao), 2026: *Dexterous Robot Manipulation from Human Demonstrations via Contact-Anchored Retargeting and Residual Policy Learning* | arXiv (tech. report) | A simulated human hand refines mocap into contacts and forces; a hand-shape-agnostic contact objective maps them to four robot hands; residual RL | Physics-refined human teacher whose contacts transfer across morphologies, close to our MANO physics teacher + role abstraction | Hand → hand only; contacts go to robot fingers, never to the environment or tools | [arXiv 2609.24093](https://arxiv.org/abs/2609.24093) |
| C7 | Li (Xing), 2026: *From a Single Demonstration to a General Policy for Contact-Rich Manipulation* | arXiv | One demonstration abstracted into environmental-constraint primitives (constraint types and transitions); exploration, targeted human corrections, compliant execution; 7 real multi-stage tasks, > 90 % | **Threat:** same thesis as H2: what transfers from a demonstration is the sequence of environmental constraints and their transitions, not the trajectory | Same embodiment (no hand → gripper substitution); no tool or fixture design | [arXiv 2605.17601](https://arxiv.org/abs/2605.17601) |
| C8 | Huang (Bo-Ruei), 2026: *Beyond the End-Effector: Learning Whole-Arm Contact Manipulation from Human Demonstrations* | arXiv | Robot-agnostic contact trajectory from 10 bare-hand human demonstrations; a quasi-static surface-contact optimiser picks which arm link and point make each contact; 78 % vs 33 % for a link-pose baseline | **Threat (Oct 2026):** a human contact reassigned by optimisation to a different robot body part, which is role reassignment within the robot | Reassignment only to the robot's own links; no fixtures or tools; no feasibility boundary | [arXiv 2610.17802](https://arxiv.org/abs/2610.17802) |
| D1 | Li (Mengxi), 2023: *Learning Tool Morphology for Contact-Rich Manipulation Tasks with Differentiable Simulation* | ICRA 2023 | Differentiable simulation optimises tool shape from a task objective only; continual learning over task variations; rope winding, **box flipping**, scooping; real-robot tests | Tool as a replacement effector for box flipping (our A2) | Continuous shape design for one task at a time; no fixtures; no demonstration; no comparison with a dexterous hand | [arXiv 2211.02201](https://arxiv.org/abs/2211.02201) |
| D2 | Liu (Ziang), 2023: *Learning to Design and Use Tools for Robotic Manipulation* | CoRL 2023 | A designer policy outputs a tool per task goal; a design-conditioned controller uses it; real robot | Joint choice of "which tool" and "how to use it" | Learned per task family; no environment fixtures; no teacher | [arXiv 2311.00754](https://arxiv.org/abs/2311.00754) |
| D3 | Guo, 2024: *Learning to Design 3D Printable Adaptations on Everyday Objects for Robot Manipulation* | ICRA 2024 | Designs 3D-printable add-ons for hard-to-handle objects; design and control as a dual MDP; Franka validation | Changing the world instead of the robot so a simple gripper succeeds, the nearest thing to fixture design we found | Adaptations are attached to the object, not passive fixtures in the scene; no demonstration | [NSF PAR](https://par.nsf.gov/biblio/10521415) |
| E1 | Xu (Mengdi), 2023: *Creative Robot Tool Use with Large Language Models* (RoboTool) | arXiv | LLM Analyzer → Planner → Calculator → Coder writes Python for creative tool use under implicit physical constraints | An LLM decides how objects serve as tools, the job of our LLM proposer | LLM output runs directly; no physics verification loop; no fixture design | [arXiv 2310.13065](https://arxiv.org/abs/2310.13065) |
| E2 | Wang (Yufei), 2024: *RoboGen: Towards Unleashing Infinite Data for Automated Robot Learning via Generative Simulation* | ICML 2024 | Foundation models propose tasks, generate simulated scenes and supervision; propose-generate-learn loop | Model-generated scenes with the simulator as judge | Generates tasks for training data, not designs that make a fixed hard task feasible | [arXiv 2311.01455](https://arxiv.org/abs/2311.01455) |
| E3 | Goldberg, 2024: *Blox-Net: Generative Design-for-Robot-Assembly Using VLM Supervision, Physics Simulation, and a Robot with Reset* | arXiv (ICRA 2025 camera-ready on the authors' lab site) | GPT-4o proposes block designs and picks one; physics-simulation perturbations refine it for constructability; a robot assembles it | Same loop structure as our design step: a language model proposes, physics refines and verifies | Designs a structure from a text prompt; no manipulation strategy; no demonstration | [arXiv 2409.17126](https://arxiv.org/abs/2409.17126) |
| E4 | Gao, 2026: *VLMgineer: Vision Language Models as Robotic Toolsmiths* | ICLR 2026 | A VLM writes tool geometry and action plans; evolutionary search in simulation refines both; 12-task RoboToolBench; beats human-specified designs; real-robot transfer | **Closest to our design step (a):** a model proposes the tool and its use, simulation decides | Free-form tool geometry, not fixture placement; no demonstration or contact roles; a large VLM, not a local 8B model | [arXiv 2507.12644](https://arxiv.org/abs/2507.12644) |
| E5 | Çiçek, 2026: *CoRAL: Contact-Rich Adaptive LLM-based Control for Robotic Manipulation* | RSS 2026 | The LLM writes cost functions for MPPI; VLM priors on mass and friction + online identification; includes flipping objects against walls through extrinsic contacts | LLM in the loop of a sampling planner (like our CEM) on extrinsic contact-rich tasks | The LLM shapes costs, not the tool or environment; no demonstration | [arXiv 2605.02600](https://arxiv.org/abs/2605.02600) |
| F1 | Hou, 2018: *Fast Planning for 3D Any-Pose-Reorienting using Pivoting* | ICRA 2018 | Reorients 3D objects on a table with a two-finger gripper by pivoting and compliant rolling on the support; fewer contact changes than pick-and-place | Sequential reorientation through table-supported pivots, as in our tip and flip tasks, with the table in the support role | The gripper must grasp the object; no oversized objects, tools or fixtures; no demonstration | [CMU RI](https://www.ri.cmu.edu/publications/fast-planning-3d-pose-reorienting-using-pivoting) |
| F2 | Toussaint, 2018: *Differentiable Physics and Stable Modes for Tool-Use and Manipulation Planning* | RSS 2018 | Logic-geometric programming: task-and-motion planning with stable kinematic modes and differentiable impulse-exchange primitives; physical puzzles with tools; compared with human behaviour | Sequential tool use through stable modes (H2); the mode sequence is what our transition search builds | No simulator check of robustness; no demonstration-to-robot transfer; no fixture design | [RSS proceedings](https://www.roboticsproceedings.org/rss14/p44.html) |
| F3 | Chavan-Dafle, 2018: *Regrasping by Fixtureless Fixturing* | CASE 2018 | Push the grasped object against an environment contact so it is held while the fingers slide; pushes robust to inertia, grip force and friction uncertainty; sampling-based tree of reachable grasps | The environment acts as a temporary finger inside a sequence (H1 + H2) | In-hand regrasps only; no demonstration; environment features given | [arXiv 1809.08522](https://arxiv.org/abs/1809.08522) |

Also checked but left out for length: SCSP, simultaneous contact selection and planning (Zhang 2026,
[arXiv 2605.27972](https://arxiv.org/abs/2605.27972)); CoMET, GPU-parallel contact-mode evaluation (Li & Chalvatzaki
2026, [arXiv 2609.21803](https://arxiv.org/abs/2609.21803)); BiNoMaP, bimanual non-prehensile primitives from human
video for parallel grippers (Zhou & Jia 2025, [arXiv 2509.21256](https://arxiv.org/abs/2509.21256)); ExDex, a
dexterous hand using extrinsic dexterity (Wang 2025, [arXiv 2503.23120](https://arxiv.org/abs/2503.23120));
Tool-as-Interface (Chen 2025, [arXiv 2504.04612](https://arxiv.org/abs/2504.04612)); Text2Robot (Ringel 2024,
[arXiv 2406.19963](https://arxiv.org/abs/2406.19963)).

## 3. What this project adds, and what it does not

### Hypotheses against the literature

Conclusion: H1 and H2 are established in principle. H3 is implicit in every contact-mode planner. Only H5, and H1 in
its "from a multi-finger teacher, to fixtures and tools" form, can be contributions. Even those need the boundary maps
to land.

| hypothesis | already established? | closest papers | what would be new here | project evidence so far |
|---|---|---|---|---|
| H1 roles reassignable at a robustness cost | Yes in principle, for hand → environment | A1, A3, F3 | Reassignment *from a multi-finger teacher* to a gripper, tools and fixtures under one planner, with the robustness cost measured | Box tip 0/12 on the open table → 12/12 with a stop; success 0.68 → 0.33 at friction ×0.6 (fragile) |
| H2 sequential with stable intermediates replaces simultaneous control | Yes for pivoting, regrasping and stable-mode planning | F1, F2, A5, C7 | A paired comparison with a simultaneous multi-finger teacher on the same goal; tool changes inside one plan | Tile: spatula → hook 10/12 (one seed) where every single effector fails |
| H3 connectivity, not feasible modes, limits dexterity | Implicit: planners search mode graphs | B2, B4, B1 | Only if connectivity is measured and predicts success better than feasible-mode counts across resource sets | Not measured |
| H4 passive constraints lower the needed precision | Qualitative support for grasping | A2, F3 | A controlled sweep of sensing / actuation noise with and without fixtures | Untested; the friction result points the other way for stop-based plans |
| H5 resource-dependent boundary, some classes stay out of reach | Partly: function-based hardware comparison | C3, B4 | Resources = fixtures and tools for one gripper; boundaries over object and environment parameters | Sweeps started this week; plate flip, ball stairs and the wall students at 0 so far (planner and controller limits, not yet boundaries) |

### A. Extrinsic dexterity and shared grasping

The capability is not new. Shared grasping (A3) already trades hand contacts for environment contacts and picks the
most robust mode, and Zhou & Held (A4) solve the oversized box against a wall with the same gripper type. This project
adds a dexterous teacher as the source of the roles, several kinds of resource (stops, walls, rails, three tools) under
one planner, and tasks where only a *sequence* of resources works. It adds no hardware evidence, and its fixture-based
plans are less robust to friction than the extrinsic-dexterity literature's open-loop successes would suggest.

### B. Contact-mode planning

Our planner is engineering on top of this cluster, not a contribution. The resting-state graph with one contact per
action is coarser than CMGMP (B2) or HiDex (B4), and it cannot express the plate's mid-action contact switch. The
defensible use is the planner as a *measuring instrument*: the same search run across resource sets to map feasibility
(H3, H5). HiDex already compares hand configurations this way, so only the fixture and tool axis is new.

### C. Retargeting human demonstrations and cross-embodiment transfer

Every paper found keeps the contact on the robot (fingers, hand, arm links) or keeps the embodiment. Object-centric
retargeting (C3, C5) is our goal / trajectory arm, and by construction it cannot help where the robot cannot move the
object the way the hand did (our in-air box turn). We add reassignment of contacts to non-robot bodies and a measured
test of which teacher information helps. That test's answer is weak so far: subgoals +26 and the physics arm +21 of
144 held-out starts over goal only at a one-candidate budget, nothing at the default budget, one seed. Our teachers are scripted MANO
hands in simulation, not recorded human behaviour, so C1, C5 and C8 are ahead on real human data.

### D. Tool and environment co-design

Tool design by optimisation or learning exists (D1 includes box flipping; D2 learns designer and user policies).
Changing the world rather than the robot exists as object adaptations (D3). We did not find a paper that places passive
scene fixtures (stops, walls, rails) for a manipulation task from roles derived from a demonstration; that is our step
(a). It is a small discrete design space (one effector from five, 0–2 parametric fixtures), much simpler than D1–D2's
shape design, and it does not design tool geometry at all.

### E. Language models proposing designs or plans checked in simulation

The loop "a language model proposes, physics verifies" is established (E2, E3, E4). VLMgineer (E4) does it for tools
and actions together. Our LLM proposer is a component, not a contribution. Its value is only what it adds over the
random and rule proposers at an equal verification budget. A local Qwen3-8B is weaker than the GPT-4o-class models in
E3–E4, so neither a win nor a loss transfers to their setting without saying so.

### F. Sequential vs simultaneous manipulation, pivoting and regrasping

Sequential manipulation through stable intermediate states has long been standard (F1, F2, F3; also A5, C7). We add
the explicit pairing: the same goal reached by a simultaneous multi-finger teacher and by a sequential student, plus
tool changes inside one plan. We have not yet measured the time or robustness cost of the sequential replacement beyond
one friction perturbation.

## 4. Unresolved questions and disagreements

- **Is "contact role" new, or a relabelling?** Support, pivot and drive map onto contact modes plus wrench direction.
  Shared grasping (A3), CMGMP (B2) and HiDex (B4) already plan which body supplies which contact. The role vocabulary
  earns its place only if it transfers across embodiments better than raw contact modes, which is untested.
- **H3 may be true by definition.** Every mode-graph planner already treats reachability as the limit. H3 becomes a
  finding only if a connectivity measure, computed before planning, predicts the boundary maps.
- **H4 against our own data.** Eppner et al. (A2) report that environmental constraints absorb uncertainty. Our
  stop-based plans lose half their success at friction ×0.6. Both can be true (precision vs parameter robustness), but
  the project has not separated them.
- **Does the teacher matter at all?** Wu et al. (A5) and Li & Brock (C7) treat the demonstration's contact structure as
  the key. Our measured value of the teacher is a ranking prior that disappears at the default budget. A reviewer can
  argue that the design + planner pipeline would work as well with the goal alone.
- **Fixture design may exist outside robotics venues.** Our searches found passive-gripper design (Kodnongbua 2022,
  *Computational Design of Passive Grippers*, ACM TOG, [arXiv 2306.03174](https://arxiv.org/abs/2306.03174)) and
  household fixtures (Mei 2024, *FabHacks: Transform Everyday Objects into Functional Fixtures*,
  [arXiv 2401.15279](https://arxiv.org/abs/2401.15279)), not task-driven fixture placement for manipulation. Manufacturing fixture-design
  literature was not searched; absence of evidence is not novelty.
- **Comparison fairness.** Our tasks are chosen so a gripper cannot solve them alone, and fixtures sit in a parametric
  family we wrote. Papers in A and D choose tasks the other way. Boundary maps are only as general as these families.
- **Simulation only.** Every project number is PhysX simulation with normal-force contact reporting. Most papers in
  A, C and D show hardware. The two planned real-robot checks (stop tip, staged-stop flip) have not started.
