# 结果总结（contact-redistribution 分支）

更新：2026-10-25 03:30 CET（DexCanvas + 翻转任务进行中，见 §10；英文详细日志 `RESULTS_DEXCANVAS.md`）。方法见 `METHOD.md`，运行方式见 `README.md`，交接见 `HANDOFF.md`。
结果网页：https://claude.ai/artifact/RudUPfmNgajjzfmUYr7F18（v20，由 `scripts/contact_redistribution/build_page.py` 生成）。
所有数字都是仿真里**测量**出来的（held-out = 32 个未见过的起始位姿 + held-out 摩擦系数，phase 边界闭环），不是 planner 自己声称的。

两套流水线，网页上分开列：
- **v2**（2026-10-24 起，`results/contact_redistribution/plans/`）：工具执行器修复 + geometric screen。cuboid_01 spatula 在集群 CPU 进程池上跑，
  其余在本地 PC 的 RTX 3080（GPU PhysX）上跑。夹爪路径代码不变，所以 v1/v2 的 jaw 数字可直接比较。
- **v1**（2026-10-23，`plans_gpu_workstation/`）：工作站 GPU，工具修复之前。只保留作参考。

## 1. 任务与 Gate 1
- 长方体（cuboid_01 12×10×6 cm；cuboid_02 15×9.5×4.5 cm）立在桌上，旁边一面墙（y = 0.17 m，高 10 cm）。
  xArm7 + UFACTORY 平行夹爪把它绕 z 转 +90°（扩展 +180°），落回 8 cm goal region、直立、静止、机器人不接触、保持 0.5 s。
- Gate 1 通过：可用 jaw opening 8.9 cm < 所有底面边长，grasp attempt 压在顶面上（121 N）抬不起来；
  oracle straight push（可行性参考）6 cm 推程转 10.5°、接触力 1.6 N。

## 2. Teacher（Gate 2）
- 两段真实俯拍视频（白色 adapter 330 帧 / +327°，7 个旋转 phase；黑色 power bank 692 帧 / +362°，13 个旋转 phase）：
  MediaPipe 跟手指，颜色分割 / CSRT + 纹理旋转跟顶面。尺度来自手模型（±40 %），**力、接触高度、手掌底面全部 unknown**。
- 合成 multifinger teacher（LP 准静态接触力）每个 cuboid 一个，另有 180° 版本（`synthetic_cuboid_0{1,2}_180`）；
  是唯一带力信息的 teacher，也是 §3–4 所有 planner 结果的输入；真实视频 teacher 的结果见 §6。
- Phase inference 对标注噪声（0–30 px）不敏感：1 个旋转 phase、Δyaw 87.2° 不变。

## 3. Planner 主结果：90° 旋转，K = 2，每个 method/graph 同预算 64 × 6 rollouts

held-out 成功率（Wilson 95 % 区间见网页）。"graph" 是物理选出的 contact graph。

| 设定 | functional | goal-only | trajectory-only | direct contact |
|---|---|---|---|---|
| c01 jaw v2 | 0.81（jaw+table；wall graph 0.66） | **0.88** | **0.88** | 0.00 |
| c01 jaw v1 | 0.78（jaw+table；wall graph 0.34） | **0.88** | 0.84 | 0.00 |
| c02 jaw v2 | **0.31**（jaw+table+wall；fail 0.50；no-wall graph 0.00） | 0.06 | 0.25 | 0.00 |
| c02 jaw v1 | **0.62**（jaw+table+wall；no-wall graph 0.00） | 0.22 | 0.22 | 0.00 |
| c01 spoon v2 | **0.31**（spoon+table+wall；no-wall graph 0.00） | 0.00 | – | – |
| c01 knife v2 | 0.00（knife+table；wall graph 0.00） | **0.47**（knife+table，fail 0.34） | – | – |
| c01 spatula v2 | 0.00（spatula+table+wall，中位 yaw 误差 20.8°，25 % ≤ 5°） | 0.00（74°） | – | – |
| c02 spatula v2 | 0.00（spatula+table，52°） | 0.00（77°） | – | – |

- **v1/v2 的 jaw 一致**：c01 两次都是 functional ≈ 0.8、goal-only 0.88，确认工具修复没有改变夹爪路径。
  c02 的 functional 从 0.62 掉到 0.31 且 fail 0.50（最大接触力 239 N）：同一设定下 wall-graph plan 对种子敏感，不是稳定的 margin。
- **Gate 3 仍通过**：planner 在不预先指定 wall phase 的情况下自动选出 +wall graph（c02 jaw、c01 spoon）。
- **direct contact retargeting 全部 0.00**：把指尖位置搬到夹爪上不可行，这是用 function 而不是 position 的理由（但它是弱 baseline）。
- **工具**：spoon 是第一个成功的工具（0.31，靠墙）；knife 只有 goal-only 成功（0.47，不用墙，functional 被 wall prior 带偏）；
  spatula 两个 cuboid 都是 0。c01 spatula 的 trace 显示第二个 phase 顶着墙把 yaw 转到 0°，但沿墙滑了 ~8 cm，出了 goal region，
  即失败原因是推程/漂移，不再是几何。

## 4. 预算匹配对照（goal-only，12 次迭代 = 768 rollouts ≈ functional 搜 2 个 graph 的总预算）

| 设定 | goal-only 6 iters | goal-only 12 iters | functional（2 graphs） |
|---|---|---|---|
| c01 jaw | 0.88 | **0.16** | 0.81 |
| c02 jaw | 0.06 | **0.41**（91 % 的 start 用到墙） | 0.31 |

- c02：预算匹配后 goal-only 自己发现了墙并超过 functional。**在 90° 任务上，演示的贡献是计算量而不是信息**。
- c01 的 0.16 暴露了 planner 的一个缺陷：CEM 里每个 plan 只在**一个**起始位姿上 rollout 打分，前 6 次迭代与 6-iter 跑完全相同，
  第 8–11 次迭代找到了单一起点上 cost 更低（0.092 vs 0.173）但泛化更差的 plan。下一步改成 elite 在多个起点上评估后再采纳。

## 5. Tool 选择（agent + physics preflight）
- 规则式 tool agent 和 heuristic 各给 5 个 YCB 候选；grasp preflight：spatula / spoon / knife 通过（pad 力 66–72 N，retention slip 0，settle 旋转 3–8°），
  两把 screwdriver 被拒（掉出夹爪，settle 旋转 62° / 139°）。
- v1 工具跑不动的原因（几何，已修）：工具朝向固定使 TCP 离接触点 27 cm 超出 reach；第二 phase 把 spatula 压到墙顶撬出夹爪；
  刀面前缘高于 cuboid。v2：每 phase 加 tool yaw ψ（投影到 12 个可行候选）、高度带内的真实 lead、过墙过渡高度、geometric screen（墙盒 + 0.70 m reach）。
- 修复后：工具会转 cuboid 了（见 §3），spoon 成功，spatula 仍 0。c01 spatula 的三个变体都没救回来：

| c01 spatula 变体 | functional | goal-only | 备注 |
|---|---|---|---|
| 基线 K = 2 | 0.00（中位 yaw 误差 20.8°） | 0.00 | 第二 phase 顶墙转到 0° 但沿墙滑 8 cm |
| K = 3 | 0.06（wall graph，fail 0.44） | 0.03（fail 0.47） | 多一次推只增加失败 |
| 推程 ≤ 8 cm | 0.00（82°） | 0.00（90°，几乎不转） | 去掉漂移也去掉了力矩 |
| K = 3 + 推程 ≤ 8 cm | 0.00 | 0.00 | – |

  结论：spatula 的问题是推的**方向**（沿墙分量）而不是长度或次数；下一步应在 cost 里直接惩罚沿墙位移，或让第二 phase 的方向绑定墙法线。

## 6. Ablations 与真实视频 teacher

| 90°, jaw | functional | goal-only |
|---|---|---|
| c01 无墙 | **0.94** | 0.81 |
| c02 无墙 | 0.31 | **0.59** |

- **无墙比有墙还好**：c02 goal-only 无墙 0.59 > 有墙（预算匹配）0.41；functional 两种设定都是 0.31。墙对这个 cuboid 不是必要的，
  它只是多了一个 planner 觉得划算但失败更多的 graph。c01 无墙 functional 0.94 是全表最高。
- 真实视频 teacher（`_real1/_real2`，无力信息）：

| 设定 | functional | trajectory-only | direct contact | 推断出的 function 集 |
|---|---|---|---|---|
| c01, video_01（0.94–3.04 s，+91°） | 0.47（只有 wall graph 可选） | **0.84** | 0.00 | maintain_pivot 0.77、release 0.76、drive 0.23 |
| c02, video_02（9.35–14.89 s，+90°） | 0.00（wall graph 9° 但漂 8 cm） | 0.19 | 0.00（从未碰到物体） | drive 0.23、release 0.66、support 0.14 |

  视频里没有力，所以 function 集要么缺 resist_translation、要么置信度都很低；video_01 推出 maintain_pivot 迫使 functional 只能用 wall graph（c01 上较差的那个）。
  视频能稳定传递的只有 yaw 轨迹（trajectory-only 0.84 与合成 teacher 持平）。
- corner / K = 1 / enumerator 没有重跑。

## 7. Learning（Gate 5，已暂停）
- Demos：functional plan 12/23 episode 计入（9 train / 3 val），358 个 reset-bank 快照。
- BC：train MSE 0.0014，val 0.0017；闭环 0/50 held-out（转 25–35° 后停住）。
- PPO variant B（BC → PPO，sparse reward）：0 / 250k / 500k / 1M 步均 0.00，1.48 M 步停止。A/C/D 未跑。
- 结论不变：BC 都不能复现演示时不扩大 PPO；只在 planner 有 margin 后再回来。

## 8. 对研究问题的现状判断
- 90° 任务：goal-only 在预算匹配后不输于 functional（c01 0.88 vs 0.81；c02 0.41 vs 0.31）。演示的接触功能信息在这个任务族上**没有**显出价值。
- 180°（K = 3，三次推）两个 cuboid 两种方法全部 0.00：functional 用 table graph 转到 62–65 %、goal-only 53–56 %，wall graph 更差（fail 0.72 / 0.16）。
  当前预算下谁都做不完，所以复杂度轴还分不出差距；在把 CEM 改成多起点评估之前，180° 不能回答研究问题。
- 无墙 ablation 进一步削弱"墙是必要的 passive source"这一说法（§6）。目前能如实报告的贡献是 planner + 物理验证，不是演示。
- 比"转 90°"更能体现 pipeline 的任务（未实现）：把扁物体立起来（支撑从桌面换到墙边、推高时保持 pivot）、从墙角取物（功能顺序有关）、高物体靠低位阻挡才不倒。

## 9. 队列状态
`jobs/cr_plans_v2.txt`（13 项）和 `jobs/cr_tools_v2.txt`（3 项）2026-10-24 21:18 全部跑完（RTX 3080，每项 7–30 min），日志 `results/logs/cr2_*.log`，
结果已 `git add -f` 到 `results/contact_redistribution/plans/`。下一步见 `HANDOFF.md`。


## 10. 2026-10-25 自主会话：DexCanvas 数据集 + 翻转（orientation）任务
- **数据集**（Step 1）：Dex-GEM/DexCanvas（HF，ODbL）111,857 条右手轨迹，每帧接触带**物体系接触点 + 世界系法向力**（已验证：力指向物体内部，
  R p_obj + t = p_world 误差 0）。没有魔方；下载 12 个 shard（1.1 GB：banana、cube1/2、cuboid2、powerdrill、scissor、bowl）。扫描 1,275 条：
  绝大多数是举起 + 手内旋转（中位抬高 20 cm）；桌面上的大角度重定向只有 cube2 的两条 **翻滚**（traj_00009610/9611，绕水平轴 90°，几乎不抬起）。
- **物体系接触表示**（Step 2）：已有 schema 直接可用（p_obj、n_obj 来自 mesh 最近面、f_obj 已知、手指身份、stick/slide）；新增通用 phase 分析
  （任意旋转轴、make/break 事件、drive/resist/support/pivot/release）。`results/dexcanvas/<traj>/`：record、phases、timeline.png、overlay.mp4。
- **关键发现**：人翻滚立方体不是水平推侧面，而是**按下顶面远端边缘**（力仰角 −75°~−89°，3–5.5 N），再把倾斜的边向前推。离散标签 drive_rotation
  装不下这个信息，力的方向（wrench）才装得下 —— GPT 的"功能应是 wrench 集合"在数据上得到证实。
- **数据集级统计**（698 个旋转 phase，175 条轨迹，7 类物体）：每个旋转 phase 中位 10–15°、3 根手指接触、1 根驱动、约一半接触样本在滑动、
  只有 6–29% 的旋转绕竖直轴 —— 人是靠许多小的"滑-再抓"步骤重定向，不是一次干净的推。
- **学生侧泛化**（Step 3）：目标 `flip:<axis>:<deg>`（绕体轴翻 90°，成功 = 姿态测地误差 ≤ 10°）；6 个面在**世界系**里建接触几何（翻过去之后同样适用），
  顶面可从上方**按压**，新增推方向仰角参数 `elev`；ledge（1.5 cm 高的墙）；物体 cube_dc1（8.7 cm）、bar_dc2（15×5×2.7 cm 扁条）。
  成功判定现在排除 > 80 N 的冲击（v1/v2 有些"成功"其实是 187–239 N 的撞击）。
- **不规则物体**（contact atlas）："面"变成 mesh 表面 patch 的类别变量：采样 4000 点 + 法向，k-means 成 24 个 patch，按静止姿态分成可推/可按/不可用，
  每个 patch 跑同一个 wrench 筛选。banana 扁而宽，单点按压翻不动；电钻需要 839 N（可按的 patch 离翻转边太远）；cube2 0.8 N、bowl 3.8 N 可行。
- **两种先验**：`functional_wrench`（老师测得的驱动 wrench，相对翻转方向表达后映射到学生）和 `wrench_informed`（**不用示范**，只用箱体 + 目标做
  准静态 wrench 筛选：哪个接触族能以最小力启动绕远端底边的翻转，并考虑夹爪 pad 的几何约束）。
- **翻滚结果**（v3c 干净重跑：柔顺臂 + 40 N 力限；GPU 验证，32 个 held-out 起点）：
  | 设定 | wrench_informed（table / +ledge graph） | functional_wrench | functional / task-informed / goal-only / trajectory / direct |
  |---|---|---|---|
  | cube + ledge K=1 | **0.44 / 0.47** | 0.00 | 全部 0.00 |
  | cube 平桌 K=1 | **0.38** | 0.00 | 全部 0.00 |
  | bar（立起来）+ ledge K=1 | 0.16 / **0.72**（中位误差 4.5°） | 0.03 | 全部 0.00 |
  | cube + ledge K=2 | 0.16 / **0.59** | 0.00 | 全部 0.00 |
  | cube 朝机器人翻 K=1 | 0.22 / 0.25 | 0.00 | 全部 0.00 |
  成功的 plan 都没碰 ledge（两个 graph 的差别是采样方差）。
  **重要警告（08:40）**：这些数字来自 planner 优化时所用的 32 env GPU PhysX 批次。同一 plan 用 1 个 GPU env 重放、或在 32 个 CPU PhysX 起点上复验，
  大多失败：bar 的 plan 32/8/1 env → 0.72/0.63/0.25；CPU 复验 cube+ledge 0.00、cube 平桌 0.06、bar 0.00、cube K=2 0.00，只有"朝机器人翻"0.75（GPU 0.25）。
  边缘按压是临界接触，结果随求解器配置变化。网页表格里 GPU 数字旁边并列 CPU 复验；现在 tumble 的诚实状态是"物理先验在规划仿真器里找到了正确的接触族并翻动了物体，
  跨求解器的鲁棒性还没有"。
  一路上发现并修掉的东西：机械臂默认 PD 太硬（每毫米约 40 N，竖直按压一步就超 80 N）→ 翻转任务用柔顺增益（1e3/1e2，慢按压稳定在 7 N）；
  推/按 waypoint 加 40 N 力限；pad 的接触带从 TCP 向上延伸，所以"抬着推"一厘米内就脱离边缘。CPU PhysX 复现 GPU 规划的按压：32 个起点 0.25（GPU 0.53）。
- **多起点 CEM**：把种群拆成 16 个 plan × 4 起点（同预算）→ 转 90° 任务 goal-only 从 0.88 掉到 0.00，搜索广度更重要；改为 elite 再评分（每轮最好的 16 个
  再跑 3 个起点取均值）。
- **当前结论**：在翻滚任务上，示范贡献的是**接触族**（按顶面远端边缘），而一个 40 行的准静态筛选不用示范就能给出同样的接触族和正确的方向；
  示范里测到的力方向（朝物体中心、几乎竖直的"弹"）对刚性 pad 反而是错的。与转 90° 任务（goal-only 不需要任何先验）正好相反。
- **规划笔记（未实现，仅思考）**：planner 作为特权信息数据生成器 → 用成功 rollout（点云/位姿、TCP、phase 索引 → 动作）蒸馏到 diffusion / transformer 策略，
  保留 phase/graph 作为辅助目标；agent 进一步介入：从老师旋转子 phase 数定 K、按优先级提出 graph 并说明理由、按老师 wrench 方向提出每个 phase 的推法族。
- 多起点 CEM 检查完成（见上）；v3c 五个设定全部跑完，网页 v34。下一步见 `HANDOFF.md`。

## 11. 2026-10-25 下午：(W, V, M) 约束迁移阶段（新网页 https://claude.ai/artifact/9fa8YZJc8KcD8X68VL6i6e，英文记录 `RESULTS_WVM.md`）
- **研究问题**：从人手示范提取的物体中心接触约束 (W, V, M) 能否让简单末端更快找到物理可行策略、并跨物体/环境泛化。H1 物理可行性引导（约束筛选减少仿真搜索）；
  H2 示范迁移（示范提供任务 + 物理推不出的信息）。臂：goal_only；task 来源的 V / V+M / W+V+M；teacher 来源的三层；shuffled（镜像）teacher。
- **P0 提取是否物理正确**：枢轴 = 盒子最低边；W_required 的 τ_onset = 枢轴重力矩，drive 区间含 Iα（可为负 = 重力驱动、手指制动）；V 按单位归一化；
  合成转动老师悬空 τ≈0（学生所需力矩是任务量）；DexCanvas 9610/9611 的 onset 力向下、过平衡点后制动——与运动学和测得的力一致。
- **P1 LP 松弛可靠性**：被动接触只能抵抗（力矩 ≤ 0）、转动任务排除桌面切向力、宽主动锥（μ_pad 3.0）；已知成功 plan 误删 0/4。
  翻滚筛选有选择性（270 个候选留 30 个，全是远端顶面按压）；转动几乎不筛（224/270）——转动容易启动，W 对转动没有信息，H1 只能来自 V/M。
- **P2 第一轮（CPU 翻滚）**：只有从 LP 候选起步的 W+V+M 臂找到翻滚（seed 1 held-out 0.28，第 29 个 rollout 首次成功；首个 CPU 规划 + CPU 验证的翻滚）；
  V、V+M 层只加代价项、起点和 goal-only 一样，192 个 rollout 内找不到。teacher 臂全 0 的原因是 bug：老师的 W_required 原样拷贝（τ_min = 0，位移界在老师 5.2 cm 尺度），
  LP 把 0.4 N 的侧推排在按压前面。第二个 bug 影响所有臂：LP 的力矩目标多减了一次重力矩。**修复**：LP 目标 = τ_min；翻滚中侧推加 pad 摩擦拖拽项
  （被推的边上升时 pad 把物体往下拖，之前实测顶面水平推被 32 N 压死）；老师 spec **适配到学生物体**（τ_min 用学生重力矩，τ_max 用老师动态余量比例，位移界按尺寸缩放，V/M 保留）。
  修复后 cube 的 task 与 teacher 筛选一致（30/270），误删仍 0/4。
- **转 90°（墙）回归**：第一轮所有臂 0（中位 61–67°）。CPU 诊断（goal-only 64×6）：带 40 N 力限找到的 plan held-out 0.12，不带力限 0.91 —— 力限在墙反力上升时截断推进，
  CEM 收敛到脆弱 plan。**决定**：力限只用于翻转目标；转动不限力。干净的第二轮 P2c 用 64×6。
- **扰动鲁棒性**（seed-1 翻滚 plan，16 个 CPU 起点）：名义 0.25；接触点 ±2 mm → 0；摩擦 ±0.1 → 0.25；求解器迭代 ×2 → 0。平 pad 的边缘按压只在 2 mm 窗口内成立，
  窗口由接触求解器决定——这是边缘按压策略的性质，不是先验的性质，如实报告。
- **队列**：P2c 全部改在 CPU 池跑（翻滚 8 臂 192 rollouts 7 分钟，GPU 批 32 需要 32 分钟），GPU 第二轮作为第二求解器复现（tag `_p2cg`）；P3 圆柱（mesh atlas，24 patch）接在 GPU 队列后。
- **演示视频 v2**：左 = DexCanvas 9611 运动学回放（MANO URDF、逐指接触点与测得力箭头、物体轨迹），右 = 学生（xArm7 平行夹爪，CPU PhysX，held-out 起点），
  同相机相对位姿，phase 对齐（loading/drive/release ↔ approach/push/retreat），慢放，底栏三量：绕任务轴的旋转、枢轴力矩/所需起动力矩（W_required 带）、接触重分配。
  已上网页 §6；180° 版本等 P2c 的 180° 结果（左侧用 DexCanvas 9596 的在手转动）。
- **P2c 干净轮结果（CPU 规划 + CPU 验证，16:00 前）**：
  翻滚（cube）：只有从 LP 候选起步的两条 W+V+M 臂翻得动；teacher 版 3/3 个种子在规划中找到成功（held-out 0.12），task 版 1/3（0.07）；
  goal-only、V、V+M、镜像 teacher 全部 18 个 seed-arm 为 0 → H1 成立（候选集 = 往哪推），H2 有迹象（3/3 对 1/3）但 n=3 不显著。
  立 bar：同方向、更弱（teacher W+V+M 2/3 种子，held-out 0.04）。
  转 90°（墙，pop 64）：goal-only 0.97 / 0.22，V 层 0.53 / 0.25，V+M 与 W+V+M 为 0 → 转动这种"容易启动"的任务不需要 wrench 筛选，
  为它写的 M/W 项只会删掉可行 plan；先前从悬空老师复制的 2 cm 位移界把所有约束臂都归零（seed 0，单独保留为记录），已改为 ≥ 6 cm。
  转 180°：所有臂 0（goal-only 也 0，中位误差 119°），已排一个更大预算的尝试（K=4，64×12）。
  **解读**：迁移在物理可行集窄的地方有效（翻滚需要远端边缘按压 + 枢轴不滑），在可行集宽的地方无效甚至有害（推转）。
- **扰动鲁棒性**：teacher 种子 0 的按压 plan 在 5 种扰动中保住 4 种，task 种子 1 的保住 3 种；平 pad 边缘按压窗口约 2 mm。
- **演示视频 v3**（网页 §6，五段）：相机放在老师手的对侧（物体不被遮挡），两侧都画接触点 + 力箭头（长度 ∝ 力，学生侧来自求解器接触点）、
  枢轴边；任务/物体/环境各异：翻滚（平桌）、转 90°（开放桌面、角落、单墙、5.2 cm 老师立方 → 8.7 cm 立方和 12 cm 长方体）。180° 等有成功结果再加。
- **主结果（翻滚，5 个种子，每臂 192 rollouts，CPU，18:55）**：teacher W+V+M 在 5/5 个种子中规划期找到成功，held-out 0.17 [0.09, 0.35]；
  task W+V+M 2/5、0.06；goal-only、V、V+M（两种来源）、镜像 teacher 在 30/30 个 seed-arm 中为 0。Fisher：teacher 对 goal-only p = 0.004（H1 成立），
  teacher 对 task p = 0.08（H2 有支持但未到 0.05）；镜像 teacher 0/5 说明增益来自信息而不是额外的代价项。
  转 90°（5 种子）：goal-only 0.53、V 0.47、V+M 与 W+V+M 全 0（H1/H2 在转动上不成立，且 M/W 有害）。转 180°：5 种子 8 臂无一成功（K=3，64×6），更大预算的尝试在跑。
  圆柱（mesh atlas，GPU）：流水线跑通，三臂暂无成功（seed 0、1），CPU 复现已排队。
- **最终数字（翻滚，10 个种子，20:40）**：teacher W+V+M 10/10 个种子在规划中找到成功、held-out 0.18 [0.09, 0.35]；task W+V+M 7/10、0.08；
  其余六条臂 60/60 个 seed-arm 为 0。Fisher 对 goal-only：teacher p = 5×10⁻⁶，task p = 0.0015 → **H1 成立**；teacher 对 task p = 0.11，
  逐种子 held-out teacher > task 7 次、< 2 次、平 1 次（符号检验 p ≈ 0.09）→ **与 H2 一致但 10 个种子不显著**（按此效应量约需 20 个种子）；
  镜像 teacher 0/10 说明增益不是来自多出的代价项。GPU 复现（转 90°，3 种子）与 CPU 同序。演示视频六段（翻滚 ×2、转 90° ×3、转 180° 基线）已上网页 v15。
- **20 个种子（21:35）**：teacher W+V+M 18/20 种子找到成功、held-out 0.14；task W+V+M 15/20、0.06；goal-only 与镜像 teacher 0/20。
  对 goal-only 的 Fisher p = 2×10⁻⁹ / 4×10⁻⁷（H1）；teacher 对 task：规划期"找到成功"的种子数 18 对 15，p = 0.20（不显著）；
  但**逐种子配对的 held-out 成功率 teacher 在 19 个非平局种子中赢 15 个，符号检验 p = 0.010**，均值差 +0.08 → H2 在 held-out 指标上成立、
  在规划期指标上不成立，两句都写在网页上。老师改为桌面非抓取示范（9625 的食指-拇指枢轴转动），同尺寸对照（5.2 cm 学生立方）在跑。
- **同物体对照（老师自己的 5.2 cm、0.08 kg 立方做学生物体，5 种子，21:52）**：task W+V+M 5/5 找到按压、held-out 0.06；teacher W+V+M 4/5、0.03；
  镜像 1/5；goal-only 有一个种子找到 0.69 的 plan。轻小立方用 pad 摩擦侧推就能翻，可行集宽，示范约束的增益消失；
  8.7 cm、0.30 kg 大立方只有远端按压可行，约束在那里才有用（配对 p = 0.01）。跨尺寸结果不是"分布内优势"，而是"学生物体更难时约束才起作用"。
- **换成桌面非抓取老师（9625 枢轴转动）后的转 90°（5 种子，22:36）**：teacher W+V+M held-out 从 0.00 升到 0.29（合成悬空老师 0.00、任务描述 0.00），
  V+M 0.17，V = goal-only 0.53，镜像 0.01。另外发现一个评估伪影：W 约束让 plan 推得更轻更慢，200 步的时限在物体静止、机器人退开之前就截断了
  ——两个 W+V+M 的"0"在 320 步下 32/32 成功。所有转动臂正在用 320 步重新评估，200 步表保留为协议结果。
- **320 步时限下的转 90°（同一批 plan、同一批起点，23:05）**：goal-only 0.85；桌面老师 9625 的 W+V+M **0.96 [0.84, 0.99]**（5 个种子 0.97/1.00/0.81/1.00/1.00）；
  任务描述的 W+V+M 0.00；镜像 9625 0.38；V+M 0.39。结论：在转动任务上，非抓取示范携带任务描述给不出的信息（0.96 对 0.00），之前的"转动负结果"
  来自悬空老师 + 过短时限。两种时限都报告，200 步表保留为注册协议。

## 12. 2026-10-26 夜间自主会话：一条示范 → 多种学生策略；网页改为流程叙事
- 网页（v26）重排为：§1 一条示范 → 多种策略（两段"老师在左、学生网格在右"的合成视频：翻滚老师 9611 → 平桌按压 / 靠台阶 / 长条翻侧 / 任务版；
  转动老师 9625 → 开放桌面 / 靠墙 / 角落 / 握刀 / 握勺 / 180° 基线），每对的完整并排片段；§2 方法流程（示范 → W/V/M → 学生候选接触 + LP 筛选图
  → 物理中搜索 → 执行，含每个物体/夹具的候选图谱图、CEM 曲线、接触重分配时间线）；§3 结论四条 + 所有表格折叠；§4 数据与下一步。
- 新脚本：`process_figures.py`（候选图谱 + LP 判定 + 所选接触 + 枢轴边 + 夹具；mesh 圆柱也支持）、`compose_grid.py`（合成网格视频）、
  `pipeline_figure.py`（流程示意图）、`demo_video.py` 加接触时间线图、工具接触、相机规则。
- 数据调研 `DATASET_ALTERNATIVES.md`：DexCanvas 2130 条里只有 3 条是桌面非抓取转动；推荐 HOT3D / OakInk2（运动学老师，接触由手-网格邻近推出）、
  TACO（工具中介的老师）、DexNoMa/GD2P（合成的灵巧手推动数据）；流水线只需要手位姿 + 物体位姿 + 网格，力是可选的。
- 扫描实验（CPU 队列）：翻滚老师 × {台阶、墙、角落、铲、刀、勺} 与转动老师 × {开放桌面、角落、铲/刀/勺+墙}，各 3 种子；随后"按接触族平衡的 LP 先验"
  （每个 (种类, 面) 族取最优两个候选）看夹具是否改变策略；再接两次翻滚（180°）的多阶段任务。目前：台阶 0.00/0.06，墙 0，角落 0，工具翻滚 0
  （刀的 plan 在规划起点翻动了但 held-out 为 0；铲的按压超时）；握刀/握勺 + 墙的转动用早先的工具模式 plan 在 CPU 上复现成功，已入网格视频。
- **夜间后半段（02:00–03:10）**：转动老师的扫描完成：夹爪在开放桌面 / 角落 / 墙上示范约束臂 ≥ goal-only（角落 1.00 对 0.66–0.88），
  但握工具时示范约束臂 9/9 种子为 0 而 goal-only 有 5 个成功——候选接触与接触模式是为 pad 写的，不迁移到工具；工具片段用 goal-only plan（CPU 验证）。
  按接触族平衡的先验：所有 plan 仍是顶面按压，只在台阶上有帮助（0.41/0.22/0.03）。两次连续翻滚（180°）：3 种子全 0。
  **E1（鲁棒 LP 排序）负结果**：10 种子 held-out 0.09 对标称 0.18，8/10 种子更差——"pad 落在面内"的代理把按压推离了边缘，而边缘正是有效之处。
  柔顺诊断：臂刚度 ×0.5 / ×0.25 让最好的按压全部失败（12 个条件全 0）→ D 必须是力控加载，不是降刚度。
  页面按 CLAUDE.md 新标准改为由 `REPORT.md` 生成（8 节：结论 → 问题 → 证据 → 相关工作 → 替代方法 → 推荐 → 决定性实验 → 行动计划），左侧目录，v32。
- **E3（04:15，转 90°，老师 9625，规划与评估都在 320 步，10 种子）**：goal-only 0.88；示范约束 0.83；任务描述约束 0.38；镜像 0.29。
  示范约束对任务描述约束 8/10 种子更好（p = 0.055），对 goal-only 无差异（p = 0.50）。之前"0.96 对 0.85"是 200 步搜索 + 320 步重评带来的偏差；
  结论改为：转动任务上示范比任务描述多带信息，但目标本身已经够用。
- **E4（05:05）**：第二条桌面翻滚示范（9610）在同样 20 个种子上：示范约束 0.145、18/20 找到按压、镜像 0/20；对任务描述约束 12 胜 4 负（p = 0.038），
  与 9611 无差异（10 胜 9 负）。H2 在翻滚上用第二条示范复现。工具诊断：示范约束臂把第一推锚在 LP 最便宜的面 0（0.2 N），9/9 从不碰墙、峰值力 2–12 N；
  能成功的 goal-only plan 把面 3 推向墙、力 18–68 N——按最小 LP 力排序会选出纸面可行、物理无效的接触（与 E1 同一教训）。所有队列已空。

## 13. 2026-10-26 上午：夹具接触力可视化 + 借助挡块的外在灵巧翻滚

- **视频里标出夹具接触力**：`demo_video.py` 逐帧读取 CPU 接触，物体与墙 / 角墙 / 台阶 / 挡块的接触画成绿色箭头并写出 `<clip>.json`。
  逐帧检查发现：只有 goal-only 的"靠墙转动"（≤ 13 N）、示范约束的铲子转动、goal-only 的勺子转动（≤ 35 N）真的碰墙；
  示范约束的靠墙转动、角落转动、180°、刀、台阶翻滚、角落翻滚 **从未碰到夹具**——旧说明有误，已改正，网格视频重新合成。
- **挡块场景**（`cube_stop.yaml`：方块翻倒方向一侧 4.5 mm 处一条 5 × 5 mm 挡块）。直接扫描：在对面高处推、推 13–15 cm、向上 0.15–0.4 rad，
  三个起点都能让方块绕挡块翻倒（挡块受力 6–14 N）。规划器起初找不到，两个原因：LP 把侧推一律建模为把物体往下拖（只对水平推成立），
  使该推法族全部不可行 → `--lp-rising-push`；"按族"先验共用一个高斯，侧推被按压的高度和方向采样 → `--wvm-prior mixture`（每族独立高斯）。
- **E6 结果（5 种子，每臂 192 次规划 rollout，32 个 held-out 起点）**：要求夹具接触时，示范约束 0.64、任务描述约束 0.13、goal-only 0.48；
  不要求时示范 0.71、任务 0.38。示范约束在 10 个种子中 9 个选择"推向挡块"，任务约束 6 个；配对 7 胜 1 负（p = 0.07）。
  挡块让所有臂都更容易（goal-only 在平桌上 0/20，这里 0.48），但示范仍更可靠地选中外在枢轴策略。最好的 plan（0.97）已渲染进翻滚网格。
  另加 10 个种子（5–14）排在队列最前。
- 内存：5 个规划池并行时 oomd 杀了 5 个作业，已合并为单一主队列（最多 2 个并行），被杀的作业重新排队。
- **E6 扩展到每个变体 15 个种子（12:15）**：要求夹具接触时示范约束 0.71、任务描述约束 0.21、goal-only 0.59；不要求时示范 0.72、任务 0.21。
  示范约束 30 次中 29 次选择"推向挡块"，任务约束 18 次；配对 25 胜 2 负（p = 6 × 10⁻⁶）。对 goal-only 10 胜 5 负（p = 0.30，不显著）。
  结论：有挡块时，示范比任务描述多带信息且显著；挡块本身让问题变容易，示范对"只给目标"没有显著优势。
