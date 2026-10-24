# 结果总结（contact-redistribution 分支）

更新：2026-10-24 21:20 CEST（本地 PC 队列全部跑完）。方法见 `METHOD.md`，运行方式见 `README.md`，交接见 `HANDOFF.md`。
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
