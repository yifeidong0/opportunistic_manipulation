# 结果总结（contact-redistribution 分支）

更新：2026-10-24。方法见 `METHOD.md`，运行方式见 `README.md`，交接见 `HANDOFF.md`。
所有数字都是仿真里**测量**出来的（`envs/cube_contact_transfer.py: evaluate`），不是 planner 自己声称的。
两套数据来源：工作站 GPU PhysX（2026-10-23 之前，保存在 `results/contact_redistribution/plans_gpu_workstation/`）
和 Arrhenius 集群登录节点 CPU PhysX 进程池（2026-10-24 起，`results/contact_redistribution/plans/`，队列仍在跑）。

## 1. 任务与 Gate 1（任务有效性）
- 任务：长方体（cuboid_01 12×10×6 cm，0.25 kg；cuboid_02 15×9.5×4.5 cm，0.28 kg）立在桌上、旁边一面墙（y = 0.17 m，高 10 cm），
  xArm7 + UFACTORY 平行夹爪把它绕 z 转 +90°（扩展任务 +180°），落回 8 cm 的 goal region 内、直立、静止、机器人不接触、保持 0.5 s。
- Gate 1 通过：可用 jaw opening 实测 8.9 cm < 所有底面边长，grasp attempt 只是压在顶面上、抬不起来（0 lift）；
  oracle straight push（只作可行性参考，不是方法）6 cm 推程转 10.5°、接触力 1.6 N。

## 2. Teacher（Gate 2）
- T1 真实俯拍视频两段（`assets/human_videos/reorient_1.mp4` 白色 adapter，`reorient_2.mp4` 黑色 power bank）：
  MediaPipe hand landmarker 跟手指，颜色分割 / CSRT + 纹理旋转 跟物体顶面；输出 `teacher_record.json`、`contact_tracks.*`、overlay.mp4。
  尺度来自手模型（±40 %），**力、接触高度、手掌底面全部标为 unknown**。
- T0 合成 multifinger teacher（LP 求准静态接触力，8 面 friction cone），全部标 synthetic；用于带力信息的 phase inference 和 180° 任务。
- Phase inference 对两类 record 都能给出 rotation phase 和 function 标签（support_weight / drive_rotation / resist_translation /
  maintain_pivot / stabilize_orientation / permit_slip_release），每条带 evidence 和 confidence。对标注噪声（±6 px）的 sensitivity 测试：phase 数和 Δyaw 不变。

## 3. Planner 主结果（Gate 3/4，工作站 GPU，held-out = 32 个未见过的起始位姿，每个 method/graph 同预算 64 × 6 rollouts）

| cuboid | functional | goal-only | trajectory-only | direct contact | 结论 |
|---|---|---|---|---|---|
| 01 | 0.78（jaw+table；wall graph 0.34） | **0.88** | 0.84 | 0.00 | teacher 的接触信息**没有**带来价值 |
| 02 | **0.62**（jaw+table+wall；no-wall graph 0.00） | 0.22 | 0.22 | 0.00 | wall 作为 passive source 必要；但 functional 用了 2 个 graph = 2× 预算，需要 budget-matched 对照（已排队：`_goal2x`） |

- Gate 3 通过：planner 在**不预先指定** wall phase 的情况下自动选出 jaw+table+wall graph 并执行成功（cuboid_02）。
- direct contact retargeting 在两个 cuboid 上都是 0：把人手指尖位置直接搬过来在 jaw 上不可行（kinematic mismatch），这正是要用 function 而不是 position 的理由。
- 诚实结论（Gate 4）：在 cuboid_01 这种简单的 90° 任务上，纯搜索的 goal-only 同样好甚至更好；接触功能信息只有在搜索更难（cuboid_02 需要墙）时才显出作用，而且尚未排除预算差异。
  这就是为什么下一步要做 budget-matched 对照和更复杂任务（180°，K = 3），见 §7。

## 4. Tool mode（agent 选 YCB 工具 + 环境）
- Tool agent（规则式，无 API）和 heuristic 各给出 5 个候选；physics grasp preflight 验证：spatula / spoon / knife 通过（pad 力 > 0.5 N，slip < 1 cm、< 5°），
  两把 screwdriver 被拒（掉出夹爪）。
- 工作站上的 planner 结果：cuboid_01 + spatula functional **0.09**（tool+table），其余工具未跑完 —— 即"工具全都转不动"。
- 2026-10-24 诊断（集群，单 env 追踪）找到两个确定的原因，都是几何，不是物理：
  1. 工具朝向被固定（手柄垂直于推的方向），TCP 离接触点 27 cm，很多 push 超出 xArm7 reach；
  2. 第二个 phase 把 TCP 放到墙后面、再下降，把 spatula 压到墙顶上撬出夹爪（slip 从 7° 跳到 29° → `tool_dropped`）；
     过渡高度 10 cm 也让刀面（TCP 下 3.2 cm）刮过 10 cm 高的墙。另外 lead 没考虑高度，刀面前缘高于 cuboid 顶面，推程大半没有接触。
- 修复（已实现，`executor.py`）：每个 phase 增加 tool yaw 参数 ψ；lead 由工具 vertex 在 cuboid 高度带内沿推方向的真实延伸算出；
  过渡高度 = 墙高 + tip + 3 cm；执行前做 geometric screen（工具/夹爪顶点与墙的盒相交、reach ≤ 0.66 m），被拒 phase 跳过并计数。
- 修复后首个集群结果（cuboid_01 + spatula，进行中）：functional tool+table+wall 的 best held-out yaw error 从 ~80° 降到 **39.8°**，goal-only 49.7°，
  但 success 仍为 0.00 —— 工具模式还没解决，下一步见 §7。

## 5. Ablations（工作站，部分）
- no wall / corner / K = 1 / enumerator proposer：在工作站排队时未全部完成，集群队列里重新排了 no-wall（两个 cuboid）；完成后由 `build_page.py` 自动填表。
- 真实视频 teacher 驱动的 planner（`_real1/_real2`）：已排队。

## 6. Learning（Gate 5，工作站 GPU，已暂停）
- Demos：从 functional plan 收集，12/23 episode 计入（9 train / 3 val），358 个 reset-bank 快照。
- BC：train MSE 0.0014，val 0.0017；闭环 **0/50** held-out、**0/5** 自己的起点（转 25–35° 后停住 = compounding error）。
- PPO variant B（BC → PPO，sparse reward）：0 / 250k / 500k / 1M 步均为 **0.00**（策略收敛到不动），1.48 M 步停止。A/C/D 未跑。
- 结论：按 PLAN §9.5，BC 都不能复现演示时不应扩大 PPO；且集群无可用 GPU 仿真（见 HANDOFF），PPO 只能回本地 PC 做。

## 7. 正在跑 / 下一步（集群队列 `jobs/cr_cluster_queue.sh`，日志 `results/logs/cr_*.log`）
1. 工具：cuboid_01 spatula → jaw 全 4 方法 → spoon → knife → cuboid_02 jaw/spatula（有视频）。
2. 预算匹配：goal-only 2× iterations（`_goal2x`）。
3. 更复杂任务：180° yaw，K = 3，对应 180° 合成 teacher（`_180`）—— 用来检验"接触功能信息的价值是否随任务复杂度增大"。
4. 真实 teacher（`_real1/_real2`）、no-wall ablation。
5. 之后：根据工具模式的新失败原因继续修（当前怀疑：工具推时 20 N 力上限 / 刀面与 cuboid 的接触高度），把过程图和数学放到结果网页。
