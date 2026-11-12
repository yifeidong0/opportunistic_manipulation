# Dual-Graph Play for Hierarchical Tool-Conditioned World Models / 基于双层图引导交互的分层工具条件世界模型

*Phase 3.7: One-page methodology and validation proposal. This document describes a prospective method, not experimental results.*  
*Phase 3.7：一页式方法与验证计划。本文描述拟议方案，不代表已取得的实验结果。*

## Research Question / 研究问题

Can a shared physical world model learn how held tools and environmental contacts transform object state, then support manipulation and tool–grasp selection without task-specific success supervision? We study opportunistic manipulation: a simple gripper uses its currently held object as an end-effector and may exploit a low environmental fixture. The immediate benchmark covers repositioning, reorientation, and joint repose. Candidate configurations may use different grasp poses, but the selected tool–gripper attachment remains rigid during execution. Evaluation scenes contain either no fixture or one fixture no higher than 10 mm.

一个共享的物理世界模型，能否学习手持工具与环境接触如何改变目标物体的状态，并在不使用任务特定成功标签进行监督的情况下，支持物体操控与工具—抓握位姿选择？我们研究机会式操控（opportunistic manipulation）：简单夹爪将当前持有的物体作为末端执行器，并可借助低矮的环境支撑结构（fixture）完成操作。当前基准涵盖重定位、重定向以及位置与姿态的联合调整。不同候选配置可以采用不同抓握位姿，但选定后，工具与夹爪在执行期间保持刚性连接；场景中不设置 fixture，或使用高度不超过 10 mm 的 fixture。

## Method / 方法

**Two linked exploration graphs.** Goal-free interaction populates a fine dynamics graph whose nodes are physically reached states and whose edges are executed short-horizon transitions. A contact-primitive graph abstracts these trajectories into support/contact configurations connected by complete manipulation segments. Each macro edge retains its underlying trajectory, context, and uncertainty. Data collection resets to compatible archived states selected to complement fine-state diversity and under-covered contact transitions, including sliding–pivot boundaries and contact loss. Successful physical transitions and matched failures are both retained. The contact abstraction is physically defined, whereas its transition distributions are learned rather than supplied as a fixed task sequence.

**相互关联的两层探索图。** 不以特定任务目标为导向的交互数据，用于构建细粒度动力学图，其节点为实际到达的物理状态，边为实际执行的短时状态转移。接触基元图则将这些轨迹抽象为支撑／接触配置，以完整操作片段连接不同配置。每条宏观边均保留对应的底层轨迹、场景条件与不确定性。数据采集从兼容的已存档状态重置，兼顾细粒度状态多样性与覆盖不足的接触转移，包括滑动—绕支点转动的边界和接触丢失。成功的物理转移与匹配的失败轨迹均被保留。接触抽象依据物理定义建立，而转移分布通过学习获得，并非预先指定固定的任务操作序列。

**Two temporal scales of physical prediction.** Both model levels condition on object/tool geometry, the tool-to-gripper transform, fixture geometry and pose, and observed physical history. The short-horizon model predicts state changes under control commands. The macro model predicts milestone states, terminal physical state, duration, and contact transitions under a parameterized closed-loop primitive. Its terminal representation preserves the robot and tool state required to compose the next primitive. Neither level predicts benchmark success or learns a task reward. We compare probabilistic ensemble multilayer perceptrons (MLPs), motivated by [PETS](https://arxiv.org/abs/1805.12114), with conditional diffusion dynamics inspired by [PlayPolicy](https://arxiv.org/abs/2610.22340) and [D-MPC](https://arxiv.org/abs/2410.05364). Shared data and action proposals separate predictor quality from action-generation quality. Ensemble disagreement is distinguished from diffusion-sample diversity; the latter alone does not represent epistemic uncertainty.

**两个时间尺度的物理预测。** 两层模型均以物体／工具几何、工具相对夹爪的变换、fixture 几何与位姿，以及已观测的物理状态历史为条件。短时模型预测控制指令引起的状态变化；宏观模型预测执行参数化闭环操作基元后的关键阶段状态、终止物理状态、持续时间及接触转移。宏观终止状态保留衔接下一基元所需的机器人与工具状态。两层模型均不预测基准任务是否成功，也不学习任务奖励。我们比较受 [PETS](https://arxiv.org/abs/1805.12114) 启发的概率集成多层感知机（MLP），与受 [PlayPolicy](https://arxiv.org/abs/2610.22340) 和 [D-MPC](https://arxiv.org/abs/2410.05364) 启发的条件扩散动力学模型。比较时使用相同数据和候选动作，以区分预测质量与动作生成质量的影响。同时区分集成成员间的预测分歧与扩散采样多样性；后者本身不能代表认知不确定性。

**Hierarchical planning with contact feedback.** A bounded graph search composes macro predictions over primitive sequences; short-horizon prediction and geometric/kinematic checks then refine the first operation. The cost evaluates sampled physical goal error, elapsed time, constraint violations, and calibrated risk. During execution, measured contact and object motion drive feedback with bounded force regulation, pivot verification, contact recovery, release, and settling. The system replans after observed transitions or deviations. The final task goal enters only the planning cost. The same frozen model and controller score candidate tool–grasp configurations for task-adaptive selection, or aggregate development-task performance to choose category-specific and universal fixed configurations.

**结合接触反馈的分层规划。** 在有限搜索预算内，图搜索组合多个操作基元的宏观预测，再通过短时预测与几何／运动学检查细化首个操作。代价函数评估采样物理轨迹的目标误差、耗时、约束违反及经校准的风险。执行阶段根据实测接触与物体运动进行反馈控制，并在预设限值和预算内完成力调节、支点验证、恢复接触、解除接触与稳定等待；观测到状态转移或执行偏差后重新规划。最终任务目标仅进入规划代价。同一套冻结的模型与控制器用于评估候选工具—抓握配置，实现任务自适应选择；也可汇总开发集任务表现，确定面向特定物体类别或跨类别通用的固定配置。

## Technical Contribution and Relationship to Prior Work / 技术贡献与相关工作的关系

Reward-free temporal hierarchy has been established by work such as [HWM](https://arxiv.org/abs/2604.03208), while contact-guided planning and feedback have been studied in [CMGMP](https://arxiv.org/abs/2105.14431) and [extrinsic contact-mode control](https://arxiv.org/abs/2405.18214). Our proposed contribution is the **explicit alignment of these ideas with dual-graph data acquisition and shared tool-conditioned physical dynamics**: gaps in macro-level knowledge identify fine-scale reset states, and the two learned temporal levels jointly guide execution and configuration selection. This is a testable contribution hypothesis; it does not claim that the individual components are themselves new.

无奖励监督的时间层级建模已有 [HWM](https://arxiv.org/abs/2604.03208) 等工作；接触引导规划与反馈控制也已有 [CMGMP](https://arxiv.org/abs/2105.14431) 和[基于外在接触模式的控制](https://arxiv.org/abs/2405.18214)等研究。我们拟议的贡献在于，**将这些机制与双层图数据采集、共享的工具条件物理动力学显式对应起来**：利用宏观层面尚未充分掌握的转移确定细粒度重置状态，再由两个时间尺度的学习模型共同指导执行和配置选择。这是一项需要实验验证的贡献假设，并不声称其中各个组成模块本身都是新的。

## Validation Plan / 验证计划

Validation begins with physical-integrity, snapshot-restoration, and interruption/resume tests. We then compare prediction, uncertainty calibration, two-primitive composition, and candidate ranking on identical held-out candidate sets. Next, paired small-scale control experiments cover six tools, four grasp poses per tool, six target categories, and fixture/no-fixture conditions: 288 configurations, with task and random-seed counts declared separately. Evaluation expands to the largest valid tool/object library only after the method achieves predeclared development gains without unacceptable safety degradation or broad-task regression.

首先验证物理一致性、状态快照恢复与中断续跑。在相同的留出候选集上，比较预测精度、不确定性校准、两基元串联预测及候选排序能力。随后开展配对的小规模控制实验：6 种工具、每种工具 4 个抓握位姿、6 类目标物体，以及有／无 fixture 两种条件，共 288 个配置；任务数与随机种子数另行明确。只有在开发集上达到预先规定的增益，且安全性和整体任务表现没有不可接受的退化时，才扩展至最大的有效工具／物体库。

Controls include the frozen Phase 3.6 method, matched-data flat ensemble MPC, a contact-feedback-only improvement, longer-horizon flat MPC, a generic temporal hierarchy without the contact graph, and matched diffusion prediction. Global resets, dual-graph resets, and uncertainty mechanisms are ablated separately. We compare bare gripper versus held tool and fixture versus no-fixture conditions, followed by universal, category-specific, and adaptive tool–grasp selection under a frozen inner controller. Report stable success, physical mode transitions, ranking regret, object loss, data and compute cost, and paired uncertainty intervals. Preserve lineage-disjoint splits and untouched tests; publish counted successes and failures with synchronized videos and resumable provenance. New task families and transfer to real-world sensing remain future validation.

对照包括冻结的 Phase 3.6 方法、使用匹配数据的单层集成世界模型 MPC、仅增加接触反馈的版本、更长预测时域的单层 MPC、不含接触图的通用时间层级模型，以及匹配条件下的扩散预测模型。分别消融全局状态重置与双层图引导重置，以及不确定性机制。比较裸夹爪／持工具、有／无 fixture 的条件，再使用冻结的内层控制器比较通用固定、类别特定及自适应工具—抓握选择。报告稳定成功率、物理模式转移、排序后悔值、物体丢失情况、数据与计算成本，以及配对比较的不确定性区间。按轨迹来源及分支谱系隔离数据划分，保留未经调参使用的测试集；发布纳入统计的成功与失败案例、同步视频及支持续跑的溯源记录。新任务与真实世界传感条件下的迁移仍需后续验证。

---

[Detailed execution instructions / 详细执行指令](CLAUDE_INSTRUCTIONS_37.md). This page describes the proposed method; implementation status and result claims should be updated only after experimental verification.  
本页描述拟议方法；仅在完成实验核验后，才能更新实现状态与结果主张。
