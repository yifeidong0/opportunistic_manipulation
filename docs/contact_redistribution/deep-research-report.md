# WVM / Contact-Based Demonstration-to-Constraint 项目深度研究评估

## 执行摘要

**总体判断：这是一个值得继续做、且在 2026 年仍具有发表潜力的研究方向；但真正有竞争力的研究问题，不应是“提出 WVM 表示 + LP + CEM”，而应收缩并强化为：**

> **从一种 embodiment 的接触丰富示范中，提取哪些“任务必要、但 embodiment 可变”的物理约束，并将其重新实现为另一种 embodiment 的不同接触模式序列？**

这个问题比单纯的 hand-to-hand retargeting、trajectory imitation、contact-point matching 或 physics-guided pushing 都更有辨识度。近几年文献正在明显从“复制手部运动”向“保留 object-relative contact、contact topology、force/wrench、environmental constraints、contact modes”转移：DexMV 仍主要做运动翻译；2023 年的 constraint-extraction 工作已经从视觉示范拟合离散接触约束；2025–2026 年的 PhysicsGen、contact-anchored retargeting、ReForce、C2Dex、单示范 constraint-based LfD 等进一步证明，**contact/constraint 是跨 embodiment transfer 的重要信息载体**。但这些工作大多仍把学生 embodiment 设为另一只灵巧手、另一套机械臂或相近接触结构，而不是“多指手 → 平行夹爪 + 桌面/墙壁/工具”的**接触功能重新分配**。这正是你的项目最有潜力的差异化空间。citeturn3academia1turn18academia1turn21academia2turn2academia0turn1academia1

与此同时，2026 年的新工作已经大幅提高了 novelty bar。Contact-Anchored Retargeting 明确主张跨手形态保存接触结构；C2Dex 在 canonical object space 中恢复稳定 object-side contacts；ReForce 把 force-aware retargeting 放到了中心位置；另一项 2026 工作甚至直接将单次示范抽象成一串 environmental constraints，再通过 compliant interaction 执行。也就是说，**“示范中接触比关节轨迹更值得迁移”本身已经不够新**。你的论文必须证明更强的东西：**示范中的某些约束不能简单从目标姿态 + 几何 + 力学重新推导出来，而且这些约束能够帮助一个接触能力完全不同的学生机器人发现新的 contact strategy。** citeturn2academia0turn2academia3turn1academia1turn19academia0

对当前实现的判断可以概括为：

| 维度 | 判断 | 原因 |
|---|---|---|
| 科学问题价值 | **高** | cross-embodiment contact-function transfer 与 extrinsic dexterity 交叉，问题本身重要 |
| 当前 WVM 表示 | **方向正确，但还不完整** | W、V、M 分别对应 wrench、motion constraints、contact modes，是合理抽象；但 M 目前主要是代价/规则，而不是可搜索的 mode-transition structure |
| LP contact screening | **已经有明确价值** | tumble 中大幅缩小候选空间，当前 H1 有很强证据 |
| demonstration information gain | **尚未证明** | Teacher WVM 10/10 对 Task WVM 7/10，但 p=0.11；而 teacher 首次成功反而更晚 |
| CEM + PhysX | **适合作为 prototype，不适合作为最终方法核心** | 能快速验证假设，但高维多阶段 contact search、solver fragility 和局部可行性问题明显 |
| robustness | **当前最大短板** | ±2 mm contact perturbation 与 solver iteration 改变即可使方案失败 |
| mode sequencing | **关键缺失** | yaw/180°/cylinder 的结果已直接说明固定 K + phase penalty 不足 |
| sim-to-real readiness | **低** | solver/batch-size 差异仍明显，尚不能把边缘按压视为物理可靠策略 |
| 发表前景 | **有条件地高** | 若聚焦“demo-derived necessary constraints + embodiment-adaptive mode sequencing + robust contact selection”，很有竞争力；若停留在 WVM+LP+CEM，贡献偏弱 |

当前最扎实的结果其实不是 H2，而是 H1：在 CPU PhysX 的 tumble 实验中，Teacher W+V+M 在 10/10 planner seeds 中找到成功，Task W+V+M 为 7/10，而 goal-only、V、V+M 以及 mirrored teacher 都为 0/10；Teacher 与 goal-only 的单侧 Fisher 检验为 \(p=5\times10^{-6}\)，Task WVM 对 goal-only 为 \(p=0.0015\)。这说明**physics-guided contact proposal 的价值已经相当明确**。但是 Teacher 对 Task 的 10/10 vs 7/10 仅 \(p=0.11\)，held-out 成功均值约 0.18 vs 0.08，且 Teacher 首次成功 rollout 中位数 97、Task 为 63，因此目前不能说 demonstration 明确提高了 sample efficiency。fileciteturn0file5

更重要的是，项目自己已经产生了一个非常有价值的反例：90° yaw 上 goal-only held-out 约 0.53、V 约 0.47，而加入 M/W 后变成 0；180° 在 K=4、64×12 时 goal-only 能做到约 0.44，而 Teacher WVM 仍失败；圆柱 mesh-atlas 端到端可以运行，却是所有方法 0/3。这些不是“坏结果”，反而准确指出了下一步论文应该解决的问题：**约束只有在它表达真正必要的 hybrid-contact structure 时才有帮助；错误或过强的约束会直接删掉可行解。** fileciteturn0file5

因此我的核心建议是：

**保留 WVM 作为 representation/interface；保留 LP 作为 cheap proposal mechanism；降低 CEM 在论文中的中心地位；把下一阶段主要研究投入到“robust contact ranking + contact-mode sequence search + contact-constrained local optimization”。**

推荐的目标系统是：

\[
\boxed{
\text{Demonstration}
\rightarrow
\text{Necessary W/V/M constraints}
\rightarrow
\text{Student-adapted contact hypotheses}
\rightarrow
\text{Mode-sequence search}
\rightarrow
\text{Contact-constrained refinement}
\rightarrow
\text{Risk-aware simulation verification}
}
\]

而不是继续扩张：

\[
\text{WVM}\rightarrow\text{LP top-8}\rightarrow\text{更多 CEM rollouts}.
\]

## 近五到八年的文献图景与方法比较

近年的相关研究大致可以分成四条线。

**第一条是 contact-aware retargeting。** 早期代表如 DexMV 从视频恢复人手/物体姿态并翻译成人形机器人手演示，重点仍偏 kinematics；ContactPose 则建立了 object-contact 与 hand-pose 联合数据。到 2026 年，Contact-Anchored Retargeting、C2Dex、TopoRetarget、ReForce 等已经明确将 object-side contact structure、interaction topology 或 force 作为跨 embodiment transfer 的核心变量。citeturn3academia0turn3academia1turn2academia0turn2academia2turn2academia3turn1academia1

**第二条是 contact-mode / hybrid planning。** CMGMP 的关键思想是自动枚举 environment-object contact modes，再让 sampling-based planner 搜索 mode transitions，而不是预先指定 mode sequence；MPCC/contact-implicit trajectory optimization 则把 sticking/sliding/separation 等互补条件直接放入优化；State-Triggered Constraints 试图在不显式枚举全部组合的情况下激活有用 contact constraints。它们都与当前 WVM 的 M 部分高度相关。citeturn21academia0turn21academia3turn5academia0

**第三条是 demonstration-to-constraint。** Hegeler 等从视觉 pose trajectory 中聚类 contact modes、拟合每个 mode 的 holonomic constraint，再用于在线 contact detection 和执行；Xue 等则利用 demonstration warm-start hierarchical task-and-motion optimization，联合解决 pusher-slider 的 contact configuration 和 face switching。2026 年 Li 与 Brock 更进一步，把单次示范抽象为 environmental-constraint primitives 及其 transitions，而不是模仿精确轨迹。这个方向与 WVM 的科学目标最接近。citeturn19academia1turn5academia3turn19academia0

**第四条是 physics-guided contact proposal / extrinsic dexterity。** 简单夹爪利用桌面、墙壁等外部接触已经被证明可以产生“extrinsic dexterity”；近期工作又开始显式搜索 contact locations、surface regions 或使用 tactile feedback 控制 extrinsic contact modes。Explicit Contact Optimization、SCSP 等尤其值得关注，因为它们都在解决当前 contact atlas + top-k LP 所暴露的“离散 contact placement 过粗”问题。citeturn10academia2turn15academia1turn12academia0turn13academia0

两篇综述也支持这种划分：2024 年 optimization-based TAMP survey 把 contact-rich manipulation 视为典型的 hybrid logic/continuous optimization 问题；2025 年 contact-rich imitation-learning survey 则强调示范方式、接触感知、多模态信号和执行鲁棒性仍是核心挑战。citeturn7academia1turn7academia3

### 关键方法比较

下表优先列原始论文。2025–2026 年部分工作截至 2026 年 10 月仍以作者原始预印本为主要公开版本，因此这里不擅自补写未从主源确认的最终 venue。

| Paper | Year | Problem setting | Representation | Optimization / planning | Use of demonstrations | Robustness evaluation | Main strengths / limitations |
|---|---:|---|---|---|---|---|---|
| [DexMV](https://arxiv.org/abs/2108.05877) citeturn15academia3 | 2021 | Human video → dexterous robot hand | 3D human hand/object pose；translated robot motion | imitation learning / RL | **Yes**，视频 motion translation | sim learning，重点不是接触扰动 | 奠定 video→robot dexterous imitation；但主要解决 kinematic embodiment gap，contact mechanics 不是核心 |
| [CMGMP](https://arxiv.org/abs/2105.14431) citeturn21academia0 | 2021 | 3D quasistatic/quasidynamic dexterous manipulation | **Discrete contact modes + continuous state** | mode-guided sampling-based planning | No | 部分计划在真实 manipulator open-loop 执行 | 与当前缺失的 M sequencing 最相关；可自动产生 mode switches，但模型/组合搜索仍复杂 |
| [Non-prehensile Planar Manipulation via MPCC](https://arxiv.org/abs/2109.13145) citeturn21academia3 | 2021 | planar pushing / non-prehensile manipulation | sticking / sliding / separation through complementarity | trajectory optimization + MPC / MPCC | No | KUKA 硬件实验；比较计算时间与 tracking | 不需手写完整 contact sequence；但 MPCC 数值困难、扩到复杂 3D contact placement 成本高 |
| [Demonstration-guided Optimal Control](https://arxiv.org/abs/2212.12814) citeturn5academia3 | 2022 | long-horizon pusher-slider | contact configurations、face switching、separation modes | hierarchical optimization / TAMP | **Yes**，demo warm-start discrete+continuous search | Franka hardware + disturbances | 极接近“demo helps hybrid contact planning”；但主要是 planar、相近 embodiment |
| [Learning to Grasp the Ungraspable](https://arxiv.org/abs/2211.01500) citeturn16academia0 | 2022 | simple gripper + wall/table extrinsic dexterity | implicit contact behavior in policy | model-free RL + curriculum | No | sim-to-real；object size/density/friction/shape variation；报告 78% physical success | 证明简单 gripper 能借环境获得复杂能力；但 contact structure 不可解释，且数据/训练较重 |
| [Contact-Implicit Planning with STCs](https://arxiv.org/abs/2210.09540) citeturn5academia0 | 2022 | non-prehensile pushing | state-triggered active contact constraints + friction | continuous contact-implicit planning/control | No | simulation + hardware，低精度 tracking 情况下执行 | 避免全部离散 mode 枚举；与 MPCC 相比计算更轻；仍主要 planar |
| [Teaching Contact-Rich Tasks by Constraint Extraction](https://arxiv.org/abs/2303.17481) citeturn21academia1 | 2023 | visual demonstrations → contact-rich task | **contact modes + fitted holonomic kinematic constraints** | clustering + constraint fitting + compliant execution | **Yes** | real cabling/rake tasks；online F/T contact detection | 非常接近 V/M extraction；但没有 wrench-transfer，也没有强 embodiment change |
| [Tactile-Driven Extrinsic Contact Mode Control](https://arxiv.org/abs/2405.18214) citeturn16academia2 | 2024 | grasped object/tool as non-prehensile effector | contact modes、forces、kinematics、friction | gradient-based within-mode optimization + tactile feedback | No | real skills、多种 geometry | 指出 contact mode 内可微优化 + tactile closure 很重要；需要高质量 tactile hardware |
| [H-MaP](https://arxiv.org/abs/2403.10436) citeturn15academia2 | 2024 | sequential manipulation / tool use / dynamic mode switches | object waypoints + informed contact samples + sequential modes | hybrid sequential planner + optimization | No | simulation + real robot，7 tasks | 与你的 180°/tool/multiphase 问题高度相关；hierarchical decomposition 减少维度，但不解决 demo information |
| [Explicit Contact Optimization](https://arxiv.org/abs/2408.15726) citeturn12academia0 | 2024 | whole-body contact-rich manipulation | **continuous explicit surface contact representation** | hierarchical continuous contact + motion optimization | No | 主要关注收敛、规划时间和 feasibility | 对 contact-atlas 离散 patch 是强替代；但当前展示场景与学生 gripper 不完全相同 |
| [Physics-Driven Data Generation](https://arxiv.org/abs/2502.20382) citeturn21academia2 | 2025 | cross-embodiment contact-rich policy data generation | human demo + physics-refined trajectory | kinematic retargeting + trajectory optimization + diffusion policy | **Yes** | cross-embodiment，hardware zero-shot deployment | 很强的相邻工作：证明“demo + physics refinement + policy”路线；但重点是数据生成，不是必要 contact constraints 的信息增益 |
| [From a Single Demonstration to a General Policy](https://arxiv.org/abs/2605.17601) citeturn19academia0 | 2026 | single demo → multi-stage contact-rich tasks | **environmental constraint primitives + transitions** | abstraction + self-exploration + compliant execution | **Yes** | 7 个 real-world tasks，报告 >90% success | 对你的 novelty 压力最大之一：constraint rather than trajectory 已非常明确；你的差异必须来自 cross-embodiment contact redistribution + wrench feasibility |
| [Contact-Anchored Retargeting](https://arxiv.org/abs/2609.24093) citeturn2academia0 | 2026 | human → multiple dexterous robot hands | object-side contact structure + recovered forces | physics refinement + retargeting + residual RL | **Yes** | four hand morphologies + hardware | 强调 contact structure 跨 morphology；但仍主要 hand-to-hand，不是 simple gripper + environment redistribution |
| [ReForce](https://arxiv.org/abs/2608.15560) citeturn1academia1 | 2026 | force-aware dexterous retargeting | desired contact force + kinematic reference | learned residual force tracker | **Yes** | simulation + real force tracking | 证明 force 不应仅做 diagnostic；但需 force-aware execution，且没有重新分配 contact source |
| [SCSP](https://arxiv.org/abs/2605.27972) citeturn13academia0 | 2026 | joint contact-location selection + contact planning | discrete/continuous contact locations | cascaded contact-selection + planning optimization | No | simulation + real tests，含 dynamics/perception noise | 非常直接地指出 contact location 应与 trajectory 联合优化；复杂度高，但可替代固定 atlas + top-8 |

从这个表可以看出，你的 WVM 并不是凭空出现的概念。它实际上把现有文献中三个长期存在、但往往分开研究的要素合并：

\[
W:\ \text{force/wrench feasibility}
\]

\[
V:\ \text{kinematic / velocity constraint manifold}
\]

\[
M:\ \text{discrete contact topology / mode transitions}.
\]

类似思想已经分别存在于 contact-configuration regulation、constraint extraction、MPCC、CMGMP 和 force-aware retargeting 中。特别值得注意的是，Doshi、Taylor 与 Rodriguez 的 contact-configuration regulation 已直接把 contact configuration 描述为决定可用 **wrench and motion constraints** 的结构，并据此控制未知物体。citeturn20academia14

因此，**WVM 这个三字母组合本身不应该作为论文的主要 novelty claim。** 更安全、也更有力量的 claim 是：

> WVM 是一个用于 **cross-embodiment contact redistribution** 的中间接口；创新在于如何区分 demonstration-specific contact realization 与 task-necessary physical constraint，以及如何把后者重新编译成另一 embodiment 的不同 contact-mode sequence。

这与当前方法文档的演进其实已经吻合：项目已经从离散 `drive_rotation/support_weight/...` 标签转向 \(W_{\text{required}},V,M\)，并在 teacher→student adaptation 时用学生自身的 gravity moment 重算 \(\tau_{\min}\)、缩放 drift bound，而不是直接复制 teacher fingertip forces。fileciteturn0file2

## 当前实现与文献的对齐、错位与缺失组件

当前系统已经形成了清楚的 pipeline：

```mermaid
flowchart LR
    D[非抓取 Teacher demonstration]
    T[Task goal + student geometry]
    D --> E[提取 W_demo / V / M]
    E --> A[Teacher → student adaptation]
    T --> A
    A --> W[W_required, V, M]
    W --> C[Contact Atlas]
    C --> L[LP feasibility screen]
    L --> P[Top-k contact proposals]
    P --> CEM[CEM continuous refinement]
    CEM --> PX[PhysX forward simulation]
    PX --> H[Held-out starts / perturbation tests]
```

其中 teacher record 已经包含 object-centric contact point、normal、force、stick/slide 和 phase；WVM 提取区分了 demonstrated wrench 与 student-required wrench；contact atlas 对 box 是 270 个候选，对 mesh 是 surface patches；LP 包括 unilateral passive contact、friction cone、gravity balance、pivot moment、passive-contact resist-only 规则以及 tumble 时的 pad-drag coupling。这已经明显超出简单 heuristic pushing。fileciteturn0file2

**实现方向正确的部分主要有四个。**

第一，**object-centric 而非 hand-centric** 是正确方向。DexCanvas 本身提供了每帧 object-frame contacts 和 physically consistent force profiles，而你的 importer 又把 contact points、forces、stick/slide、make/break 和 table support 统一到 TeacherRecord，这与近年 contact-anchored/object-centric literature 的方向一致。citeturn17academia0turn2academia0turn2academia3 fileciteturn0file4

第二，**把 demonstrated force 与 required physics 分开** 是非常好的设计。DexCanvas 9611 的 95° tumble 是动态 flick；示范中 drive interval 的 fingertip moment 甚至可能是在制动，而起动能量来自之前的 preload。如果直接复制 teacher wrench，物理意义会错。当前 `W_demo` 只保留诊断作用，而 \(W_{\mathrm{required}}\) 用学生的 gravity moment / task dynamics 重新构造，这一点比很多直接 force retargeting 更适合强 embodiment change。fileciteturn0file2 fileciteturn0file5

第三，**LP → expensive physics search 的 coarse-to-fine 架构非常合理。** 在 cube tumble 中修复后的 LP 大约只保留 30/270 个候选，并集中在 far-edge top press；yaw 则保留约 224/270，因此 LP 在 yaw 上天然没有筛选力。这种“筛选器只在 narrow feasible manifold 上有效”的观察非常有研究价值，而且能解释为什么 tumble 得益、yaw 不得益。fileciteturn0file5

第四，**negative results 被保留下来**。yaw 上 M/W 有害、180° Teacher WVM 失败、cylinder 表示能跑通但任务完全失败、GPU batch size 对边缘 press 产生差异，这些结果从科学上比只展示成功视频更重要。fileciteturn0file1 fileciteturn0file5

但与当前最强文献相比，存在以下几个明确的缺口。

**最重要的错位：目前的 \(M\) 不是一个真正的 mode planner。**

现在 M 主要编码“pivot sticks”“至少一个 active driver”“allowed make/break count”等要求，并作为 CEM cost 或限制项使用。它并不显式表示：

\[
m_0
\rightarrow
m_1
\rightarrow
m_2
\rightarrow
\cdots
\]

其中每个 \(m_k\) 是诸如

\[
\{\text{table-stick},\text{jaw-stick}\},
\quad
\{\text{table-pivot},\text{jaw-slide}\},
\quad
\{\text{table-stick},\text{jaw-off}\}
\]

这样的完整 contact mode。

CMGMP 的核心恰恰是**搜索 mode transitions**；MPCC 用 complementarity 让 mode switch 从连续优化中出现；Hegeler 的方法显式学习 constraint transitions；demo-guided optimal control 也处理 separation 和 face switching。citeturn21academia0turn21academia3turn21academia1turn5academia3

这正好解释你当前的两个失败模式：

- yaw 需要 push → release → re-contact，而 “keep active driver” 反而把正确解惩罚掉；
- 180° 需要多个 mode 组合，而固定 K 个独立 push parameters 无法有效发现长时序结构。fileciteturn0file5

**第二个错位：LP 判断的是局部 wrench feasibility，而系统真正需要的是 transition feasibility。**

当前 LP 大体回答：

\[
\exists f_i
\quad\text{s.t.}\quad
Gf+w_g=0,\;
\tau_{\mathrm{pivot}}\ge\tau_{\min},\;
f_i\in\mathcal C_i.
\]

但这并不能回答：

\[
x_k,m_k
\overset{u_k}{\longrightarrow}
x_{k+1},m_{k+1}
\]

是否能够真正建立、维持、再释放。

结果在 ledge case 已非常清楚：LP 可以认为顶部侧推只需很小的力，但真实 PhysX 中 pad friction 会把物体钉住；圆柱上所有 yaw patch 在静态 moment 意义上几乎都“可以”，但侧推的实际结果是滚动，而不是目标 yaw。fileciteturn0file5

**第三个错位：contact atlas 目前是 proposal discretization，而较新的工作正在联合优化 contact placement。**

你的 box 是 270 点，mesh 是 k-means patches。这样适合作为第一版和快速 LP，但对于 far-edge press 来说，±2 mm 就会改变结果，意味着真实可行区域比 atlas cell 还窄。Explicit Contact Optimization 使用连续 surface representation；2026 SCSP 则显式做 contact-location selection 与 trajectory planning 的 cascaded optimization。citeturn12academia0turn13academia0

因此当前：

\[
\text{atlas point}
\rightarrow
\text{LP}
\rightarrow
\text{CEM}
\]

更应该改为：

\[
\text{atlas region}
\rightarrow
\text{robust feasibility}
\rightarrow
\text{continuous local contact optimization}.
\]

**第四个错位：Teacher vs Task 的比较还没有严格证明“示范信息增益”。**

当前 tumble 的 teacher WVM 10/10、task WVM 7/10 很鼓舞，但 teacher 版本和 task 版本在 M、drift bound 等处不同。虽然这正是你希望测试的“信息”，但还需要证明这些信息：

1. 不是手工 extraction rule 偶然给出的 favorable bias；
2. 不是仅靠任务和完整 physics model 也可推导；
3. 不是因为 teacher variant 得到了更适合当前 benchmark 的 proposal distribution。

当前 mirrored teacher 0/10 是不错的 negative control，但它仍偏弱：把 contact side 镜像后，几何上就可能直接变成坏的 press family。一个更强的 control 应该是：

\[
\text{same LP candidates}
+\text{same candidate count}
+\text{same force budget}
\]

但把 teacher M sequence 在**保持局部可行性**的条件下打乱。fileciteturn0file5

换句话说，真正的核心实验应当是：

\[
I(D;S\mid G,\Phi)>0?
\]

其中 \(D\) 是 demonstration，\(S\) 是成功 strategy，\(G\) 是 task goal，\(\Phi\) 是完整 student physics。你需要证明 demonstration 在给定 \(G,\Phi\) 后仍减少不确定性。

**第五个缺失：teacher→student adaptation 现在仍偏 heuristic。**

当前采用学生 gravity moment 重算 \(\tau_{\min}\)、用 teacher dynamic-headroom ratio 构造 \(\tau_{\max}\)、按尺寸缩放 drift bound、重用 M。这是合理工程设计，但论文审稿人很可能会问：

> 为什么这个 quantity 可以跨物体缩放，而那个 quantity 可以原样保留？

目前答案更多是 intuition，而不是 representation-level invariance。fileciteturn0file2

更理想的是把 constraint 分成三类：

\[
C_{\mathrm{task}}
,\qquad
C_{\mathrm{interaction}}
,\qquad
C_{\mathrm{embodiment}}.
\]

例如：

- required final orientation 属于 task；
- “某支撑接触在 balance-point 之前不能滑”属于 interaction；
- finger count、具体 fingertip normal force 属于 teacher embodiment。

只有第二类才是最值得 transfer 的信息。

**第六个缺失：鲁棒性目前不只是“需要改善”，而是会直接威胁论文结论。**

当前一个 CPU-verified tumble plan 在 nominal 下成功约 0.25，但 contact point ±2 mm 都降到 0，solver position iterations ×2 也降到 0；早期 GPU-planned edge presses 在 GPU batch、single GPU scene、CPU PhysX 间同样出现巨大差异。fileciteturn0file5 fileciteturn0file4

这意味着当前成功 region 更接近：

\[
\mathcal R_{\text{success}}
\approx
\text{solver-specific narrow manifold}
\]

而不是可靠的 robotic contact strategy。

这与 recent contact-rich literature 强调 uncertainty-aware planning、tactile correction、robust constraints、physics refinement 的趋势相符。比如 robust nonprehensile transport 已把 parameter uncertainty 直接放入约束，tactile extrinsic-contact control 则通过实时 contact sensing 闭环修正执行。citeturn14academia3turn16academia2

**第七个缺失：当前 CEM 最终承担了太多不同类型的搜索。**

它同时搜索 contact face、position、direction、push distance、effector orientation、elevation，以及多 phase 参数。你的实验已经显示增加 multi-start 反而因搜索 breadth 减少而失败；180° 更明显暴露组合爆炸。fileciteturn0file4

因此 CEM 更合适的角色应降级为：

> 已选定 mode + contact region 后的小规模 continuous refinement。

而不是全局 mode/contact/trajectory planner。

下面的示意更接近我建议的最终架构：

```mermaid
flowchart LR
    D[Teacher demonstration]
    G[Student task + geometry]

    D --> X[Extract candidate constraints]
    G --> A[Task-derived constraints]

    X --> N[Necessity / invariance test]
    A --> N

    N --> W[Student-adapted W / V / M]

    W --> R[Robust contact-region screen]
    R --> MG[Contact-mode graph]

    MG --> S[Beam / A* / MCTS mode-sequence search]
    S --> TO[Contact-constrained local optimization]
    TO --> E[Multi-physics / randomized verification]
    E --> C[Compliant or residual closed-loop controller]

    C --> O[Execution]
```

这与当前架构最大的区别不是换了一个 optimizer，而是**把“在哪里接触”“当前是什么 mode”“下一步 mode 是什么”“mode 内动作怎么优化”分开处理**。

## 可替代或互补的技术路线

下面的建议并不意味着全部实现。事实上，我建议只实现前三项作为论文主线，后面的 learning/sim-to-real 作为增强实验。

| 方法 | 实施步骤 | 必需实验 | 预期收益 | 主要风险 |
|---|---|---|---|---|
| **Robust / risk-aware LP screening** | 对每个 atlas region 而非单一点，在 contact ±2–5 mm、normal、μ、mass/CoM 下重复 LP；计算 worst-case margin、feasibility probability 或 CVaR；按 margin 排序 | nominal LP vs robust LP；±2/5 mm；μ；solver；不同 pad geometry | 最直接解决当前最大漏洞；改动小；很适合作为下一篇 paper 的核心组件 | LP uncertainty robust 不等于 dynamic execution robust；可能过保守 |
| **Contact-mode sequence planner** | 定义 mode node = active/passive contacts + stick/slide/off；LP 判断 node/edge 是否可行；用 beam/A*/MCTS 搜索 sequence；CEM 只优化每个 edge 内参数 | 90° yaw、180° yaw、two-stage tumble；固定 budget 比较 fixed-K CEM | 直接解决 yaw/180°；让 M 从 penalty 变成真正 representation | mode 数量快速增长；必须设计剪枝 |
| **Hybrid symbolic + physics planner** | 上层 symbolic operator 如 `establish_pivot`, `drive_rotation`, `release_driver`, `recontact`；下层用 LP/TO/PhysX 检验；teacher 只提供 operator priors | teacher-guided vs task-guided operator search；same budget | 最能体现“示范给结构、物理给验证”；解释性强 | operator 设计可能被质疑手工化 |
| **Contact-implicit trajectory optimization** | 对选定 contact regions 建 MPCC 或 STC；显式优化 object trajectory、contact forces、robot pose；允许 stick/slide/separation | 替换 CEM local stage；比较 success/compute/force violation | 可以自然发现 mode switch；提供更强 physical consistency | MPCC 数值困难、3D contacts + robot dynamics 计算量大；不建议一开始全局使用 citeturn21academia3turn5academia0 |
| **Bilevel / cascaded contact-selection planning** | 外层选 contact region/mode sequence；内层 solve local physics trajectory；用 inner feasibility/cost 更新 outer search | atlas-top-k vs continuous/cascaded contact placement | 对 ±2 mm edge contact 尤其有价值；与 SCSP/explicit contact optimization 接轨 | 工程量大，outer/inner objective 容易不稳定 citeturn13academia0turn12academia0 |
| **Contact-aware imitation / policy distillation** | 只保留经过 robustness gate 的 planner rollouts；policy 输入 object state + current WVM + active mode；辅助预测 next mode/contact region | trajectory-only policy vs WVM-conditioned policy；unseen object/fixture | 可以测试 WVM 是否真是 reusable representation，而不仅是 planner heuristic | 当前成功轨迹太脆；现在训练很可能学 solver artifact |
| **Residual compliant controller** | planner 给 object/contact reference；residual policy 或 impedance controller只修 position/force；增加 force/tactile observation | open-loop planner vs compliant vs residual；contact offset perturbation | 很可能显著提高 edge contact tolerance；文献已有 force-aware residual 的积极先例 citeturn1academia1turn2academia0 | 可能掩盖 planner 弱点；需严格区分 planning 与 control gain |
| **Domain randomization + simulator ensemble** | planning elite 同时在 CPU/GPU PhysX、不同 solver iterations、friction、contact offset 上评分；优化 mean + lower quantile | single-solver vs ensemble planning；cross-solver transfer | 对当前已确认的 solver artifact 最有针对性 | 计算成本显著增加；若 contact model 本身错误，随机化无法修复 |
| **Hardware / sim-to-real contact calibration** | 先测 pad-object μ、compliance、force vs commanded penetration；再做低速 face push、pivot、edge loading primitives；最后完整任务 | simulation prediction vs measured forces / rotation / mode transitions | 让论文从“仿真 planner”升级为 manipulation research | 当前 edge press 可能直接在真实硬件失败，暴露 contact model 问题 |

其中我最推荐立刻做的是 **robust LP + mode-sequence search**。

一个很实际的 robust score 可以先不做复杂 stochastic programming，而定义：

\[
J_{\mathrm{robust}}(c)
=
\lambda_1
P_{\delta\sim\mathcal U}
[\text{LP feasible}]
+
\lambda_2
\min_{\delta\in\mathcal U} m(c,\delta)
-
\lambda_3
\operatorname{CVaR}_\alpha F(c,\delta).
\]

这里 \(\delta\) 包括：

\[
\Delta p,\quad
\Delta n,\quad
\Delta\mu,\quad
\Delta m,\quad
\Delta \mathrm{COM}.
\]

对每个 candidate 采 16–32 个扰动样本即可作为第一版。真正重要的不是数学形式多复杂，而是**不能再把 nominally feasible 的 2 mm 临界解排在 robust solution 前面**。

对于 M，我建议改成明确的 hybrid state：

\[
M_k=
(
C_k^{\mathrm{active}},
C_k^{\mathrm{passive}},
\sigma_k
),
\]

其中

\[
\sigma_i\in
\{\text{off},\text{stick},\text{slide},\text{pivot}\}.
\]

然后定义 edge：

\[
M_k \xrightarrow{a_k} M_{k+1}
\]

只有同时满足：

- geometry/reachability；
- LP / local dynamic feasibility；
- contact establishment；
- transition guard；
- release/re-contact viability；

才加入 graph。

比如 180° yaw 很可能应该搜索：

\[
\text{table + jaw-stick}
\rightarrow
\text{table + jaw-off}
\rightarrow
\text{table + jaw-stick on new face}
\rightarrow
\text{release}
\]

而不是让四个 CEM push 参数偶然学会这一结构。

这与 CMGMP 和 demo-guided TAMP 的核心思想一致，但你的 novelty 可以来自：**mode priors 不是人工 task primitives，而是由跨 embodiment demonstration 的 constraint abstraction 产生。** citeturn21academia0turn5academia3

关于 learning，我建议继续维持当前的 gate。此前 BC 虽然 frame-wise MSE 很低，但 0/50 closed-loop，随后 BC→PPO 到约 1.48M steps 仍然 0 success；这说明目前 planner trajectories 没有足够 execution margin，不应该靠 RL “修好”一个 contact model problem。fileciteturn0file6

PhysicsGen 与 contact-anchored retargeting 表明“physics refinement → policy learning”这条路线本身合理，但它们的前提都是先得到足够物理一致的轨迹。citeturn21academia2turn2academia0

## 可发表的贡献角度与推荐评估协议

我认为有五种论文故事，其中前两种最值得押注。

**最强方向：Demonstration-derived necessary constraints。**

核心问题不是：

> Teacher WVM 是否比 goal-only 好？

而是：

> 在 task goal、student geometry 和 student physics 都已知的情况下，demonstration 是否还能提供不可约的信息？

可以正式定义：

\[
C_D=C_{\mathrm{necessary}}
\cup C_{\mathrm{incidental}}
\]

并让系统识别：

\[
C_{\mathrm{necessary}}
=
\{c:
\text{去掉 }c\text{ 会显著扩大到失败 strategy}\}.
\]

论文贡献可以叫：

> **Necessary Contact Constraint Transfer Across Embodiments**

这会比“WVM retargeting”更有概念力度。

理想 benchmark 不是当前 easy yaw，而是具有多个 locally feasible contact strategies、但只有少数 globally robust mode sequences 的任务。比如：

- tabletop pivot-turn，其中某个 pivot 必须直到特定角度才释放；
- object stand-up，需要先建立低位支点，再换驱动接触；
- corner extraction，错误的先 push 会把物体锁死；
- wall-assisted tool use，需要特定 make/break ordering；
- same final pose、不同 support geometry，teacher 显示哪一个 environmental constraint 真正关键。

这种 benchmark 才有机会证明：

\[
P(S\mid G,\Phi,D)
>
P(S\mid G,\Phi).
\]

**第二强方向：Cross-embodiment contact redistribution。**

现有大量 retargeting 工作是：

\[
\text{human hand contact}
\rightarrow
\text{robot hand contact}.
\]

你的目标则是：

\[
\text{human finger contact}
\rightarrow
\{\text{jaw},\text{table},\text{wall},\text{tool}\}
\]

甚至：

\[
\text{one teacher contact}
\rightarrow
\text{multiple student contacts}
\]

或

\[
\text{multiple teacher contacts}
\rightarrow
\text{one active + one environmental support}.
\]

这是一个更强的 embodiment gap。Contact-Anchored Retargeting、C2Dex、TopoRetarget 都强化了“保留 contact structure”的趋势，但你的问题反而是：**有时 contact topology 本身也不能直接保留；需要保留的是它施加的任务相关 constraints。** citeturn2academia0turn2academia2turn2academia3

论文可以围绕：

> **Retarget effects, not contacts.**

这可能是整个项目最漂亮的概念。

**第三方向：Robust contact proposal for narrow feasible manifolds。**

你已经有一个非常清晰的 empirical phenomenon：

- yaw：224/270 LP-feasible，physics prior 几乎无价值；
- tumble：约 30/270 feasible，physics prior 极有价值；
- ±2 mm contact shift 会摧毁 nominal plan。fileciteturn0file5

可以把论文问题转成：

> When does physics-guided contact screening improve manipulation planning, and how should feasibility margin be represented?

设计 robust contact atlas：

\[
\mathcal A =
\{(R_j,\rho_j)\}
\]

其中 \(R_j\) 不是单一点，而是一个 surface region，\(\rho_j\) 是在 uncertainty set 下的可行概率/裕度。

这是比较偏 ICRA/IROS 的工程与规划故事，原创性弱于前两项，但成功概率更高。

**第四方向：Demonstration-guided contact-mode sequencing。**

利用 teacher 的 make/break、stick/slide、pivot persistence，只迁移 sequence topology：

\[
M_1\rightarrow M_2\rightarrow M_3
\]

而不迁移：

\[
p_{\mathrm{finger}}(t), f_{\mathrm{finger}}(t).
\]

这个方向和 2023 constraint extraction、2026 single-demo environmental constraints 有明显竞争，因此必须加入“student may realize each teacher mode with completely different contact sources”这一层。citeturn21academia1turn19academia0

**第五方向：Benchmark / falsification framework。**

建立专门区分以下信息来源的 benchmark：

\[
\text{Goal}
\subset
\text{Task Physics}
\subset
\text{Demonstration Constraints}.
\]

每个任务标记：

- goal-only 是否充分；
- quasi-static physics 是否充分；
- mode sequence 是否需要 demonstration；
- dynamic information 是否需要 demonstration；
- teacher/student embodiment gap；
- single-contact / multi-contact；
- same-object / cross-object。

如果做出 15–30 个任务、多个 objects、多个 teacher/student pair，再加完整 negative controls，这本身可以成为很有价值的 benchmark contribution。

### 推荐的实验设计

当前最重要的不是再跑 10 个普通 seed，而是**重新定义统计单位**。

每一个 planner seed 产生一个 plan，而同一个 plan 在 32 个 held-out starts 上执行。因此这 32 个 starts 不能被当成 32 个独立 planner samples。当前 Wilson interval 可以继续作为“该 plan 在 starts 上的描述性区间”，但方法间主统计应以：

\[
\text{planner seed}
\]

或更进一步：

\[
(\text{teacher},\text{object},\text{task},\text{planner seed})
\]

作为独立层级。

推荐主实验至少做 **30 个 paired planner seeds / condition**；如果计算资源允许，50 更稳。不是因为 30 有神奇统计意义，而是因为当前 10/10 vs 7/10 在小样本下仍明显欠功效，而下一轮不应再依赖恰好几个 seed 的全成功/全失败模式。

所有方法必须共享：

- planner seeds；
- held-out starts；
- friction samples；
- object perturbations；
- rollout budget；
- candidate budget；
- simulator settings。

**主比较应预先注册为：**

\[
\boxed{\text{Teacher constraints vs Task constraints}}
\]

不是 Teacher vs Goal-only。Goal-only 是验证 physics prior 的 H1 baseline；真正的 demonstration claim 必须赢 Task constraints。

建议 factorial ablation：

| Candidate prior | V/M | Source | 目的 |
|---|---|---|---|
| none | none | none | Goal-only |
| robust LP | none | Task physics | 纯 physics proposal |
| robust LP | Task VM | Task | Task WVM |
| **完全相同 robust LP candidates** | **Teacher VM** | Teacher | 最干净 H2 |
| same | Feasible-shuffled VM | shuffled teacher | negative control |
| same | Teacher V only | Teacher | V information |
| same | Teacher M only | Teacher | sequence information |
| continuous contact optimization | Teacher VM | Teacher | atlas discretization ablation |

这里最重要的是：

> **Teacher 与 Task comparison 的 candidate set 必须完全相同。**

否则无法确认性能差来自 demonstration semantics 还是 proposal distribution。

当前 mirrored-teacher control 应保留，但再加一个更强的 **feasible shuffled control**：只打乱 mode ordering / pivot persistence，而不把 contact point 镜像到明显错误区域。

### 推荐指标

建议把 primary metrics 限制在少数几个，避免多重比较失控：

\[
\textbf{Planning success per seed}
\]

\[
\textbf{Held-out execution success per selected plan}
\]

\[
\textbf{Rollouts to first valid solution}
\]

\[
\textbf{Robust success under perturbation}.
\]

Secondary metrics 再包括：

- final orientation/position error；
- maximum/95th percentile contact force；
- number of mode transitions；
- unwanted mode transitions；
- LP feasible-set size；
- LP precision/recall against simulation；
- optimization wall time；
- mode-sequence edit distance；
- contact-region margin；
- cross-solver agreement。

对 LP 特别建议测：

\[
\mathrm{Recall}
=
P(\text{LP accepts}\mid\text{physics succeeds})
\]

以及

\[
\mathrm{Precision}
=
P(\text{physics succeeds}\mid\text{LP accepts}),
\]

而不只是当前的 `false_rejection = 0/4`。四个 known-success plans 太少，无法刻画 screen 的真正 classifier quality。fileciteturn0file2

### 推荐统计方法

对于 paired planner seeds 的“是否找到成功方案”，优先使用 **McNemar test** 或 paired bootstrap，而不是把 paired seeds 当独立样本做 Fisher。

对于每个 seed 的 held-out success rate：

\[
s_i^{T}-s_i^{Task}
\]

可以报告：

- paired bootstrap 95% CI；
- Wilcoxon signed-rank 或 sign test；
- mean / median paired effect size。

当物体、任务和 teacher 数量扩展后，推荐 mixed-effects logistic model：

\[
\operatorname{logit}P(Y=1)
=
\beta_0
+
\beta_1\mathrm{Teacher}
+
\beta_2\mathrm{RobustLP}
+
\beta_3\mathrm{ModePlanner}
+
u_{\mathrm{object}}
+
u_{\mathrm{task}}
+
u_{\mathrm{plannerSeed}}.
\]

这样不会把 32 个 starts 误认为 32 个完全独立的算法试验。

多个 ablations 用 Holm correction；但最好明确一个 primary hypothesis，其他都作为 secondary/exploratory。

### 鲁棒性测试矩阵

当前的 ±2 mm、μ±0.1、solver-iterations×2 是很好的开始。fileciteturn0file5

下一版应扩成：

| 类别 | 推荐扰动 |
|---|---|
| Contact geometry | ±1 / 2 / 5 mm；normal ±3° / 5° |
| Object | mass ±20%；CoM shift ±5 mm；dimension ±2–5% |
| Friction | table/pad/wall 独立扰动 |
| Controller | stiffness/damping；1–2 control-step latency |
| Perception | object pose 2–5 mm、1–3° noise |
| Environment | wall/ledge ±3–5 mm |
| Physics | CPU/GPU PhysX；solver iterations；timestep；contact offset |
| Execution | different pad width / radius / compliance |
| Hardware | repeated trials after re-resetting exact same nominal condition |

真正的 robustness metric 不应是 nominal success，而可以定义成：

\[
S_{\mathrm{worst}}
=
\min_{\delta\in\mathcal U}
S(\delta)
\]

或较不保守的：

\[
S_{10\%}
=
Q_{0.1}[S(\delta)].
\]

只要这个指标还接近 0，就不建议进入大规模 policy learning。

## 六到十二个月优先路线图

我建议按“先证明科学问题，再扩系统”的原则推进，而不是同时做 PPO、LLM、tools、vision、hardware。

| 时间 | 核心里程碑 | 工作内容 | 所需资源 | Go / No-Go 条件 | Deliverable |
|---|---|---|---|---|---|
| **第 1–2 月** | Robust contact feasibility | 把 point LP 改成 region/uncertainty LP；建立 ±2/5 mm、μ、mass、solver perturbation suite；LP precision/recall 数据集 | 当前 CPU pool 即可；无需额外 GPU | 至少出现明显优于 nominal ranking 的 robust margin | Robust LP module + benchmark table |
| **第 2–4 月** | Explicit mode graph | 定义 off/stick/slide/pivot；建立 transition guards；beam/A*/MCTS；CEM 只做 edge refinement | CPU simulation；少量 GPU replicate | 90° yaw 不再因 M 而退化；180° 至少稳定发现多阶段方案 | Mode planner + 90°/180° ablation |
| **第 3–5 月** | Clean H2 experiment | Same-object teacher；cross-size teacher；Teacher vs Task 使用完全相同 contact candidates；30–50 paired seeds | CPU cluster | Teacher constraints 在至少两个 task families 出现可重复 paired gain | Main H2 statistical result |
| **第 4–6 月** | Benchmark redesign | 加 pivot-turn、stand-up、corner extraction、tool/environment-assisted tasks；区分 narrow/wide feasible set | simulation assets + automated task generator | 至少 3 种任务表现出不同 information regimes | Benchmark v1 |
| **第 5–7 月** | Continuous/local contact optimization | atlas region 后优化连续 \(p,n,u\)；尝试 MPCC/STC 或 cascaded inner optimization | 较强 CPU；可选 solver/IPOPT/SNOPT/Drake | ±2 mm sensitivity 明显改善 | Contact refinement ablation |
| **第 6–8 月** | Closed-loop robustness | compliant / force controller；可选 residual policy；simulator ensemble selection | 1 GPU + force sensing simulation | nominal→perturbed performance gap至少明显缩小 | Robust execution results |
| **第 7–9 月** | Hardware primitive validation | face push、pivot、edge press、mode switch；校准 friction/compliance | xArm7、F/T 或可读 joint torque，安全 fixture | 单 primitive 在 ±2–5 mm 实际误差下可靠 | Hardware mechanics appendix |
| **第 8–10 月** | Full sim-to-real tasks | 3–5 objects × 2–3 environments；固定测试集 | robot + camera/pose tracking | 核心 task 真实成功率有稳定 margin，不依赖手调单个 seed | Real-robot evaluation |
| **第 9–11 月** | Optional policy distillation | 只蒸馏 robustness gate 通过的 planner rollouts；WVM/mode-conditioned policy | 1–2 GPU | BC 能 closed-loop replay，再做 RL | Learning appendix / second paper seed |
| **第 10–12 月** | Paper freeze | preregistered reruns、统计、失败案例、视频、代码 release | 全部已有资源 | 不再根据 test set 改方法 | RSS/CoRL/ICRA-quality submission package |

```mermaid
gantt
    title WVM / Contact Redistribution 12个月建议路线
    dateFormat  YYYY-MM-DD
    axisFormat  %Y-%m

    section Physics
    Robust LP / uncertainty screen       :a1, 2026-11-01, 60d
    LP precision-recall benchmark        :a2, 2026-12-01, 60d

    section Hybrid planning
    Contact-mode graph                   :b1, 2027-01-01, 75d
    90° / 180° sequence experiments      :b2, 2027-02-01, 75d
    Continuous contact refinement        :b3, 2027-03-15, 75d

    section Scientific evidence
    Teacher vs Task clean H2 study       :c1, 2027-01-15, 100d
    New information-sensitive benchmarks :c2, 2027-03-01, 100d

    section Robustness
    Closed-loop compliant execution      :d1, 2027-04-01, 75d
    Multi-physics verification           :d2, 2027-04-15, 75d

    section Hardware
    Contact primitive calibration        :e1, 2027-05-15, 60d
    Full-task sim-to-real                :e2, 2027-06-15, 75d

    section Publication
    Final preregistered evaluation       :f1, 2027-07-15, 45d
    Paper / code / videos                :f2, 2027-08-15, 60d
```

资源上，不需要立即扩大到大规模 RL 集群。当前审计显示现有代码已经有 CPU PhysX pool、GPU PhysX、guarded jobs、xArm7/UFAC­TORY gripper、YCB assets、contact telemetry，以及相对完整的独立 `contact_redistribution` package；这足以完成前六个月最关键的算法验证。fileciteturn0file0

工具模式和 PPO 都建议继续放在次优先级。当前代码已经验证 YCB tool grasp preflight 和几何执行接口，但实际 tool manipulation 仍不稳定；学习阶段此前 BC/PPO 又没有实现 closed-loop task success。因此在 scientific core 尚未固定前，把算力投入更大的 policy training 不会解决当前最根本的问题。fileciteturn0file2 fileciteturn0file6

**最终研究定位建议如下。**

不要把论文主标题定位成：

> *WVM: Wrench-Velocity-Mode Retargeting for Robot Manipulation*

因为 W、V、M 各自都有强先行工作，而且 2026 年 constraint/contact-aware retargeting 已非常拥挤。citeturn20academia14turn19academia1turn2academia0turn1academia1

更强的定位是：

> **Borrowed Dexterity: Transferring Necessary Contact Constraints Across Embodiments**

或者更技术化：

> **From Dexterous Demonstrations to Alternative Contact Strategies via Embodiment-Adaptive Constraint Transfer**

真正应该证明的三个命题是：

\[
\boxed{
\text{Physics screening reduces search when the feasible contact set is narrow}
}
\]

当前已经有相当强的证据。fileciteturn0file5

\[
\boxed{
\text{Demonstrations reveal necessary interaction constraints not recoverable from goal + student physics alone}
}
\]

当前只有积极迹象，还没有证明。fileciteturn0file5

以及最终最有价值的：

\[
\boxed{
\text{Those constraints can be realized through a different contact topology and a different embodiment}
}
\]

这一条才是项目真正可能区别于 2021–2026 contact-aware retargeting 文献的核心贡献。Contact-Anchored Retargeting、C2Dex、TopoRetarget 等主要问的是“怎样在另一只手上保住 interaction”；你的项目最值得回答的是更困难的：

> **当学生根本没有老师那些手指和接触自由度时，哪些物理关系必须保留，哪些接触可以被桌面、墙壁、夹爪或工具重新承担？** citeturn2academia0turn2academia2turn2academia3

从目前代码和结果看，这个问题**值得继续做，而且实现总体正在正确方向上**。真正需要改变的不是推翻 WVM，而是把 WVM 从“给 CEM 加先验和 penalty 的表示”升级成**hybrid contact planning 的接口**：W 用于筛选和 margin，V 用于定义允许运动 manifold，M 用于生成和搜索 contact-mode transitions；最终再由 robust physics optimization 与 closed-loop contact control 实现。这样才能把当前已经很有价值的 physics-guided proposal 结果，推进成一个具有明确 demonstration-transfer 科学贡献的完整研究故事。