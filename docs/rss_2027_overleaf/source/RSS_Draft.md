Title: 
Contact-rich Manipulation with Everyday Objects as Temporary End-effectors

Introduction:
Dexterous robotic manipulation often relies on increasingly articulated hands that coordinate multiple active contacts. Yet the physical effects required by many manipulation tasks—support, rotation, stabilization, and constrained motion—need not be generated exclusively by independently actuated fingers. [Hypothesis] A simple gripper may obtain these capabilities by exploiting contact with surrounding surfaces or by grasping objects that temporarily serve as alternative end-effectors (referred to tools in the following).
This motivates our main research question: can a simple parallel-jaw gripper achieve contact-rich manipulation tasks, such as object reorientation, comparable to multifinger hands, by holding everyday objects as tools or resorting to surrounding surfaces like table surface, fixture, and edge? 
To answer the question, we propose /method, a cross-category learned dynamics model for contact-rich manipulation using held everyday objects, conditioned on the geometry and grasp pose of the tools. The model is trained from rich goal-free interaction/play data between various tools and target objects, collected through a demonstration-free, graph-guided strategy. Our contributions are as follows

Contributions:
Contact-rich tool-assisted manipulation benchmark leveraging extrinsic dexterity (environment constraints for pivoting, toppling, etc)
Tool-conditioned cross-category DiT (learned dynamics model) trained on play data with diverse contact transitions
Learned dynamics for downstream planning given a specific tool and tool grasp-pose, as well as the selection (co-optimization) of tool category, tool grasp-pose and fixture layout. 
The 3rd contribution corresponds to two examples in human everyday life: 
Manipulate on a whim with a hand already holding something else, therefore using the held object as a tool for manipulation opportunistically. [This is underdiscussed in the literature (?)]
Purposeful creative tool use (using everyday objects for a purpose other than their original default use), like using an umbrella for object retrieval deep under sofa. [Related work in creative use of everyday objects as tool]

Hypothesis:
Our central hypothesis is that the learned model can enable goal-conditioned MPC planners to achieve long-horizon contact-rich manipulation tasks such as reorientation, for diverse in-domain or unseen objects and tools. More specifically, the hypothesis can be decomposed into 3 folds:
Tools and environment constraints expand the possible contact modes available to a simple gripper, enabling pivoting, stabilization and support-face changes beyond bare-gripper manipulation.
Graph-guided interaction provides sufficient coverage of rare contact transitions to learn task-agnostic, geometry-conditioned dynamics that generalize across tools and target objects.
The algorithm pipeline enables long-horizon contact-rich manipulation planning, supporting the selection of effective task-specific or task-agnostic tools.

Problem formulation:

```latex
\section{Problem Formulation}
\label{sec:problem}

We consider target objects $\mathcal{O}=\{o_i\}_{i=1}^{N}$ and everyday
objects $\mathcal{T}=\{\tau_j\}_{j=1}^{M}$ that may serve as tools.  A
parallel-jaw gripper holds $\tau_j$ at a grasp $g\in\mathcal{G}_j$, which
defines a rigid tool-to-end-effector transform
${}^{E}\mathbf{T}_{\tau_j}(g)\in SE(3)$.  The grasp may vary across episodes
but is fixed within an episode.  Passive environmental supports
$\mathcal{S}$ comprise the tabletop, table edge, and fixtures.  An episode
specifies one target object, an initial pose $\mathbf{X}^{o}_0$, and a goal
pose $\mathbf{X}^{o}_{G}\in SE(3)$.

At time $t$, the robot observes a partial RGB-D point cloud $\mathcal{P}_t$
and proprioception $\mathbf{q}_t$; occluded geometry and contact modes remain
latent.  Given the observation history, goal, and configuration
$c=(\tau_j,g,s)$ with $s\in\mathcal{S}$, it selects an end-effector action
$a_t$.  Let
$\mathcal{C}=\{(\tau_j,g,s)\mid g\in\mathcal{G}_j,\ s\in\mathcal{S}\}$
denote the feasible configurations.  A configuration may be given, as when an
object is already held, or selected from $\mathcal{C}$.

For the terminal pose
$\mathbf{X}^{o}_H(A,c)=(\mathbf{p}_H,\mathbf{R}_H)$ induced by
$A=(a_0,\ldots,a_{H-1})$, we define the terminal cost
\begin{equation}
\begin{aligned}
\mathcal{J}(A,c)={}&
\lambda_p\|\mathbf{p}_H-\mathbf{p}_G\|_2
+\lambda_R d_{SO(3)}(\mathbf{R}_H,\mathbf{R}_G)\\
&+\lambda_S C_{\mathrm{safe}}(A,c).
\end{aligned}
\label{eq:terminal_cost}
\end{equation}
The two task settings are then
\begin{subequations}
\label{eq:planning_objectives}
\begin{align}
A_c^\star
&=\arg\min_{A\in\mathcal{A}^{H}}
\mathbb{E}\!\left[\mathcal{J}(A,c)\right],
\label{eq:conditioned_objective}\\
(c^\star,A^\star)
&=\arg\min_{\substack{c\in\mathcal{C}\\A\in\mathcal{A}^{H}}}
\mathbb{E}\!\left[\mathcal{J}(A,c)\right].
\label{eq:joint_objective}
\end{align}
\end{subequations}
Equation~\eqref{eq:conditioned_objective} plans actions for a given tool
configuration, whereas Eq.~\eqref{eq:joint_objective} jointly selects the
configuration and action sequence.  Here $d_{SO(3)}$ is geodesic rotation
error, and $C_{\mathrm{safe}}$ penalizes object loss, workspace violations,
and unsafe contact.  We assume calibrated sensing, rigid bodies, and no
regrasping or in-gripper tool slip.
```

Method:
Overview 

Play data with rich contact transitions

Learning cross-category dynamics model 
Multi-mask diffusion / Ensemble MLP training

Planning and tool selection

Evaluation:
Baseline:
Ablation: physically tool grasp and frozen tool grasp
Preliminary results:

Remaining problem:
Sim-to-real plan:
Rare mode transitions: Goal-free play contains abundant pushing but few complete sequences of contact establishment, stable pivoting, rotation and release.
WM 从 play data 训练，但 MPC 会访问连续决策后产生的新状态。这些状态不一定被 play data 充分覆盖。




Reference:
PLAY DATA COLLECTION:
PlayPolicy: Dexterity from Supervised Play
DSP 的优势是：play behavior 从少量人类操作中学得，不需要手工定义 contact primitives，多指操作. ours 的优势是：no need demonstrations, 工具、物体和 fixture 几何-conditioned (cross-task and -embodiment), more challenging
PlayWorld
ours与它的共同理念是：
  - 失败不是需要删除的脏数据，而是动力学模型需要学习的重要部分；
  - goal-free／task-diverse play 比成功 demonstration 更适合训练世界模型；
  - 数据覆盖质量比单纯扩大轨迹数量更重要。
  区别在于：
  - PlayWorld 用 VLM/VLA 产生语义任务多样性；ours 用 geometry primitives 和 graph 产生接触状态转换多样性；
  - PlayWorld 预测多视角视频；W36 预测结构化物体状态、接触概率和力代理；
  - PlayWorld 更通用，但训练代价很高；W36 更窄，但能显式条件化工具几何、抓姿和低矮 fixture，并用于候选工具选择。
OmniReset
 - OmniReset：直接初始化到多样状态；
  - W36：从真实可达状态出发，通过接触动作产生新状态，再 restore 做分支比较。

CREATIVE TOOL USE

GROW2: Grounding Which and Where for Robot Tool Use

VLM/3D grounding + hand-crafted key poses + RRT

hand-designed, task-conditioned geometric pose constraints, with some sampling—not key poses directly generated by the VLM or a learned motion policy.

Tactile-Driven Non-Prehensile Object Manipulation via Extrinsic Contact Mode Control

studies manipulating an external object using another object held by a gripper, under contact-mode and force constraints. Its experiments focus on known planar geometries, quasi-static interactions, and tactile sensing.


EXTRINSIC DEXTERITY

Extrinsic Dexterity: In-Hand Manipulation with External Forces

Manipulation with Shared Grasping
