# Geometry-Conditioned Hierarchical Contact Dynamics / 几何条件化的分层接触动力学

*Phase 3.8 — Methodology and validation proposal. This document describes intended work; it does not claim completed implementation or performance gains.*

*Phase 3.8：方法与验证计划。本文描述拟开展的工作，不代表已完成实现或已取得性能提升。*

## Research question / 研究问题

Can a shared geometry-conditioned world model learn reusable contact transitions, then compose them to improve manipulation and tool–grasp selection? Phase 3.7 left three central gaps: macro models lacked explicit tool/object geometry, their training executor differed from deployment, and imagined intermediate states were insufficient for reliable composition. Phase 3.8 addresses these gaps through new physical primitives, diverse interaction data, and a consistent two-level prediction–planning interface.

一个共享的几何条件世界模型，能否学习可复用的接触转移，并通过组合这些转移改善物体操控与工具—抓姿选择？3.7 留下三个关键缺口：宏观模型缺少明确的工具／物体几何输入，训练数据与实际部署使用的执行器不同，多步预测的中间状态不足以可靠衔接后续动作。3.8 将通过新的物理操作基元、多样化交互数据，以及一致的两层预测—规划接口解决这些问题。

## Physical operations and goals / 物理操作与任务目标

The robot holds a rigidly attached tool and manipulates a free object on a table, optionally using one fixture no higher than 10 mm. For face-changing reorientation, the planner chooses between direct table pivoting and establishing support at a low step before rotating. A core primitive pushes the object's upper edge while its opposite lower edge is supported against the step. Additional geometry-valid operations include side/bottom pokes and scoop/wedge/lever insertion where real clearance exists. Feedback regulates contact, verifies the pivot, advances with measured rotation, and controls release and settling. Joint repose first resolves orientation/support, then refines yaw and position.

机器人通过刚性连接的手持工具操控桌面上的自由物体，并可利用一个不超过 10 mm 高的环境支撑结构。对于换支撑面重定向，规划器自主选择直接绕桌面支撑边转动，或先将物体推到低台阶建立支撑，再完成旋转。核心基元之一是：物体一侧的下边缘抵住台阶，工具从相对一侧的上边缘推动，形成绕支点转动。其他操作包括从侧面／底部点推，以及在真实间隙允许时插入、铲入或撬动。执行器利用反馈调节接触、验证支点、按实测转角推进，并控制解除接触与稳定过程。完整位姿调整首先解决朝向与支撑面，再细化 yaw 和位置。

## Diverse play and two linked graphs / 多样化交互与两层关联图

Collection starts from ordinary configurations and validated synthetic roots: different support faces, states near fixtures, partial pivots, edge-balanced configurations, and contact-loss or insertion boundaries. Synthetic initialization is used only to expose local physics; full-task evaluation starts normally and requires the controller to establish useful contacts itself. Branches from these roots populate a fine-state dynamics graph and a contact-primitive graph. The macro graph identifies underlearned physical transitions; the fine graph retrieves compatible states for targeted parameter perturbations. Local continuation, global resets, diverse new roots, and model-error-guided sampling are combined. Every branch, failure, reset, and root ancestry is recorded; resets never become fictitious physical edges.

数据采集既从普通配置开始，也使用经过物理验证的合成根状态，包括不同支撑面、靠近 fixture 的状态、部分旋转、边缘平衡，以及接触丢失或插入的临界状态。合成初始化用于补充局部物理经验；完整任务评测仍从正常状态开始，要求控制器自行建立有用接触。从根状态展开的分支同时构建细粒度动力学图与接触基元图。宏观图识别模型尚未充分掌握的物理转移，细粒度图提供兼容的起始状态，供系统改变动作参数、探索成功和失败边界。采集结合局部继续、全局重置、多样化新根状态和模型误差引导。所有分支、失败、重置及根状态谱系均被记录，重置不被伪装成真实动作边。

## Geometry-conditioned hierarchical prediction / 几何条件化的分层预测

Both L1 and L2 encode object, mounted-tool/gripper, and fixture geometry using permutation-invariant point encoders and local contact features. Metric scale, relative pose, support geometry, and grasp transform are preserved. Learned object/tool identity embeddings are removed. L1 predicts tick-level physical dynamics. L2 predicts milestone and terminal physical states, contact/support transitions, and duration under a parameterized closed-loop primitive. Both models are trained on newly collected data from the same versioned executor used by MPC. L2 endpoints preserve the robot, contact, velocity, and controller information needed to start another primitive, including active-contact handoffs. Models predict physical outcomes; task goals enter planning costs rather than learned success or reward heads.

L1 与 L2 均通过置换不变的点集编码器和局部接触特征，编码物体、安装后的工具／夹爪及 fixture 几何，保留真实尺寸、相对位姿、支撑几何和抓握变换，去除可学习的物体／工具身份 embedding。L1 预测每个控制 tick 的物理动力学；L2 预测参数化闭环基元执行过程中的关键阶段与终止物理状态、接触／支撑转移和持续时间。两层模型均使用重新采集的数据训练，并与 MPC 部署的执行器版本保持一致。L2 终点保留衔接下一基元所需的机器人、接触、速度和控制器信息，允许在保持接触时切换基元。模型学习物理结果，任务目标仅进入规划代价，不训练任务成功率或奖励预测头。

## Hierarchical MPC and configuration selection / 分层 MPC 与配置选择

High-level search uses the contact graph and macro dynamics to compare direct-table, step-assisted, and other feasible routes. It explicitly preserves preparation actions whose immediate goal progress may be unfavorable. Predicted physical hypotheses are propagated across primitives with consistent robot/contact state and uncertainty. L1 refines the first primitive, which is executed with contact feedback before replanning from measurements. An ensemble MLP is the initial predictor; conditional diffusion is compared after the representation and executor contract show useful learning. The frozen inner controller subsequently evaluates tool–grasp configurations for universal, category-specific, and task-adaptive selection.

高层搜索利用接触图与宏观动力学，比较直接桌面 pivot、台阶辅助 pivot 和其他可行路线，并明确保留短期目标进展可能不利的准备动作。跨基元预测维持一致的机器人／接触状态与不确定性，并保留不同物理结果的可能性。L1 细化首个基元，执行器根据接触反馈完成有限动作，再从实测状态重新规划。初期以集成 MLP 为主要预测器；在表示与执行器契约能够支持有效学习之后，再比较条件扩散模型。内层控制器冻结后，用于评估工具—抓姿配置，比较通用固定、类别特定和任务自适应选择。

## Validation and iteration / 验证与持续改进

Recollect and retrain first on a stratified one-third of the full benchmark contexts, not one-third of each axis independently. Validate physical primitives, one-primitive prediction, two-primitive composition, and paired end-to-end control in that order. The decisive comparator is a short-horizon L1 controller with identical new data, geometry, primitives, executor, and compute allowance; frozen historical and longer-horizon L1 controllers are also included. Ablations isolate root diversity, graph guidance, local geometry, contact feedback, macro prediction, preparation coverage, and uncertainty. Proposed development targets are +15 percentage points face-change success and +5 points overall success over matched flat L1, with controlled losses, before complete-benchmark confirmation on protected tests.

首先在完整基准中分层选取约三分之一的配置上下文，重新采集数据并训练模型；不是分别截取每个维度的三分之一。依次验证物理基元、单基元预测、两基元组合，以及配对的完整任务控制。关键对照是使用相同新数据、几何、基元、执行器和计算预算的短时 L1 控制器，同时保留冻结的历史方法与更长时域 L1 对照。消融分别检验根状态多样性、图引导、局部几何、接触反馈、宏观预测、准备动作覆盖和不确定性。拟定开发目标为：相比匹配的单层 L1，换面成功率提高 15 个百分点、整体成功率提高 5 个百分点，并控制物体丢失；达到后再进行完整基准与受保护测试集上的确认。

Execute at least 20 hours of substantive active work and continue controlled improvement beyond that checkpoint. Negative gates trigger diagnosis and revised development experiments. Report complete counts, uncertainty intervals, computation/data cost, and null results. Provide a long chronological video of graph growth with scene-linked nodes and executed-action edges; show world-model predictions and dozens of matched method rollouts, including improvements and regressions. The proposed contribution is the experimentally verified alignment of diverse contact exploration, geometry-conditioned multiscale physical prediction, and executable hierarchical planning. Performance and novelty remain hypotheses until supported by these tests.

执行至少 20 小时的实质性工作，并在此之后继续有对照的改进。未通过门槛时，应诊断原因并设计新的开发实验。完整报告试验数量、不确定性区间、计算／数据成本和负结果。提供按时间展开的长视频，展示每个图节点对应的仿真场景、每条动作边的真实执行，以及世界模型预测和数十组同场景方法对比，包括改进与退化案例。拟议贡献是通过实验验证多样化接触探索、几何条件化多时间尺度物理预测与可执行层级规划之间的协同关系。性能和新颖性仍需上述实验支持。

---

[Execution instructions / 详细执行指令](CLAUDE_INSTRUCTIONS_38.md). Scientific context: [PETS](https://arxiv.org/abs/1805.12114), [HWM](https://arxiv.org/abs/2604.03208), [PlayPolicy](https://arxiv.org/abs/2610.22340), [CMGMP](https://arxiv.org/abs/2105.14431), and [extrinsic contact-mode control](https://arxiv.org/abs/2405.18214). Individual ingredients are prior art; the coordinated method requires controlled evidence. / 各组成技术已有相关研究，协同方法的贡献需由受控实验确立。
