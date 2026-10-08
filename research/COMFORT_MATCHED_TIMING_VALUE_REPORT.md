# COMFORT-MATCHED TIMING VALUE REPORT

日期：2026-10-07。时间均为 EST（UTC−05:00）。本轮只计算 H3 / H4 / H5 的 constant Simple setback search；所有 Rolling MPC 执行轨迹和指标直接读取上一轮数据，没有重新求解或修改 MPC。

## 核心结论

**Verdict A — TIMING VALUE CONFIRMED AT MATCHED COMFORT。** 三个场景的 population weighted fixed-6h RMS 都成功匹配（最大绝对误差 0.000215°C，低于 0.001°C）。在此操作性定义下，Rolling 在三个场景均取得更低的 portfolio peak、HP aggregate peak 和统一 J；其供暖能耗略低，没有以多耗能换峰值改善。

Rolling−SimpleMatched portfolio peak 分别为 **−0.10356 / −0.11644 / −0.12387 kW/house**；HP aggregate peak 分别为 **−0.10898 / −0.12128 / −0.12785 kW/house**。本组三个窗口的峰值优势随 H3→H5 增强；仅适用于这些已选窗口，不能据此改写上一轮包含 H7–H9 的非单调结论。

## 1. 固定来源与选择程序

- 天气、背景、绝对时间戳：直接读取 WEATHER_PHASE_SWEEP.csv 的 H3/H4/H5 原有 48 点数组。没有重新插值、平移、归一化或联网。
- Rolling：直接读取 COLD_MINIMUM_TIMING_SWEEP.csv 的 24 个执行 interval × 4 屋；复算指标与原 summary 一致。仅使用 H3/H4/H5，不重跑 H0 或 H7/H8/H9。
- 继续使用冻结 Dummy runtime、四个 archetype、population weights、初始 Tin=21°C、15min dt、6h evaluation，以及原各屋 P_ref。背景只在事后 portfolio 评价加入，controller 不知背景。
- Simple 定义始终为每屋全 6h 的同一个 Tref=21−δ；无 forecast、weather response、time variation 或 preheat/recovery scheduling。这里的离线 RMS calibration 不改变恒定控制策略。
- 搜索先用既有可行 δ=0 和 δ=0.485°C 包围目标，11 个等间距 coarse 点确认可行性与 RMS 单调；再在包围 target 的相邻区间以 δ step=0.001°C 细扫。每场景 59 个唯一 candidate，共 177 个 constant-Simple population simulations；无 optimizer 调用。
- Candidate 只有数值有限且全部 initial/end-boundary Tin 满足 20≤Tin≤22°C 才参与选择。本轮所有 177 个 candidate 均可行。
- 选择规则：最小 |RMS_simple−RMS_Rolling|，若完全同误差则取较小 δ。搜索记录不计算 portfolio peak、aggregate peak、J 或 energy；三组选定 δ 先写入独立 selection 记录冻结，然后才评价上述指标。峰值绝不参与选择。

匹配定义完全沿用前次：RMS = sqrt[Σ_i w_i mean_24 (Tin_i,end−21°C)²]。使用每屋 24 个 interval end boundaries，不含 initial boundary；不是先取 weighted Tin 再计算 RMS。目标 tolerance ≤0.0025°C，本轮采用更严的 ≤0.001°C。

| 场景 | δ °C | 恒定 Tref °C | Rolling RMS °C | SimpleMatched RMS °C | signed error °C | 通过 |
| --- | --- | --- | --- | --- | --- | --- |
| H3 | 0.0935 | 20.9065 | 0.08061243 | 0.08055555 | -0.00005688 | PASS |
| H4 | 0.0665 | 20.9335 | 0.05742171 | 0.05729352 | -0.00012819 | PASS |
| H5 | 0.0545 | 20.9455 | 0.04716963 | 0.04695484 | -0.00021479 | PASS |

误差为 Simple−Rolling；本轮三组 Simple 的 RMS 均略小于 Rolling，因此 Simple 并未获得更大的 RMS 偏离预算。没有为最后小数位继续增加搜索。

## 2. 核心结果表

功率为 kW/house；温度 RMS 为 °C。所有 Δ 定义为 Rolling−SimpleMatched。

| Scenario | Rolling RMS | Matched Simple RMS | Matched Tref | Rolling portfolio peak | Simple portfolio peak | ΔPeak | Rolling HP peak | Simple HP peak | ΔHP Peak | ΔJ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H3 | 0.080612 | 0.080556 | 20.9065 | 4.079871 | 4.183427 | -0.103556 | 3.468736 | 3.577715 | -0.108979 | -0.013342 |
| H4 | 0.057422 | 0.057294 | 20.9335 | 4.076096 | 4.192533 | -0.116438 | 3.465542 | 3.586821 | -0.121279 | -0.015034 |
| H5 | 0.047170 | 0.046955 | 20.9455 | 4.071738 | 4.195604 | -0.123866 | 3.462038 | 3.589891 | -0.127853 | -0.015922 |

![Matched portfolio peaks](COMFORT_MATCHED_PORTFOLIO_PEAK.png)

## 3. 统一 objective 的来源

沿用原固定 6h evaluator：J_eval = Σ_i w_i [0.4 max_t(P_i)/P_ref,i + 0.6 mean_24((Tin_i,end−21)/1°C)²]。原冻结各屋 P_ref 不变，无 energy 或 terminal term，背景不进入 J。own-house peak component 与 coincident portfolio peak 是不同指标，不能混称。

| 场景 | Simple J | Rolling J | Simple peak component | Rolling peak component | Simple comfort component | Rolling comfort component | Δpeak component | Δcomfort component |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H3 | 0.42987298 | 0.41653138 | 0.42597946 | 0.41263236 | 0.00389352 | 0.00389902 | -0.01334710 | +0.00000550 |
| H4 | 0.42924565 | 0.41421149 | 0.42727613 | 0.41223314 | 0.00196953 | 0.00197835 | -0.01504299 | +0.00000882 |
| H5 | 0.42903650 | 0.41311492 | 0.42771365 | 0.41177994 | 0.00132285 | 0.00133498 | -0.01593371 | +0.00001213 |

匹配后 Δcomfort component 仅约 +0.00000550 / +0.00000882 / +0.00001213，略不利于 Rolling；ΔJ 的负值来自 own-house peak component 改善，而不是上一轮的大幅 comfort 差。

## 4. 能耗与峰值时序

供暖电能为 6h kWh/house；能耗不是选定 δ 或本轮胜负的判据。

| 场景 | Simple heating energy | Rolling heating energy | Δenergy | 变化 % |
| --- | --- | --- | --- | --- |
| H3 | 20.785280 | 20.690598 | -0.094683 | -0.4555% |
| H4 | 20.726532 | 20.664108 | -0.062424 | -0.3012% |
| H5 | 20.570289 | 20.556395 | -0.013894 | -0.0675% |

Rolling 能耗低约 0.456% / 0.301% / 0.068%，没有显著增加能耗换峰值收益；这些是本 6h 窗口数值，不是全年或完整寒潮能效结论。

| 场景 | Fixed portfolio peak EST | Matched Simple portfolio peak EST | Rolling portfolio peak EST | 冷谷 EST | Simple HP peak EST | Rolling HP peak EST |
| --- | --- | --- | --- | --- | --- | --- |
| H3 | 01-25 03:45 | 01-25 03:45 | 01-25 01:45 | 01-25 03:45 | 01-25 03:45 | 01-25 02:15 |
| H4 | 01-25 03:45 | 01-25 03:45 | 01-25 01:45 | 01-25 03:45 | 01-25 03:45 | 01-25 02:30 |
| H5 | 01-25 03:45 | 01-25 03:45 | 01-25 01:45 | 01-25 03:45 | 01-25 03:45 | 01-25 02:30 |

三组 Rolling portfolio peak 都从 Matched Simple / Fixed 的 03:45 冷谷附近提前到 01:45；HP aggregate peak 则在 02:15 或 02:30，不能与 portfolio peak 时刻混淆。

**并没有移到更低背景负荷时段。** Simple 在 03:45 的背景是 0.60571250 kW/house；Rolling 在 01:45 的背景是 0.61251907 kW/house，反而高 **0.00680658 kW/house**。可以对两种方案各自 portfolio argmax 作数值分解：

Δportfolio maxima = [HP_R(at Rolling peak)−HP_S(at Simple peak)] + [BG(at Rolling peak)−BG(at Simple peak)]。

该分解是两个不同峰值时刻的恒等式，不是同一时刻反事实，也不是严格因果分解。

| 场景 | HP 差：各自 portfolio peak 时刻 | Background 差：各自 peak 时刻 | 合计 Δportfolio peak |
| --- | --- | --- | --- |
| H3 | -0.11036307 | +0.00680658 | -0.10355650 |
| H4 | -0.12324431 | +0.00680658 | -0.11643773 |
| H5 | -0.13067270 | +0.00680658 | -0.12386612 |

所以本轮额外收益有明确的住宅侧功率时序 / 削峰成分；background coincidence 略抵消收益，并非制造收益。aggregate HP peak 与 own-house normalized peak component 也都改善，local / aggregate / portfolio 没有相反的胜负结论。

## 5. Same comfort amount, different timing

Rolling 实际逐屋 Tin >21.05°C 的 mild preheat 沿用上一轮定义，三组均出现：H3 / H4 最大 21.07092°C，H5 最大 21.08784°C；SimpleMatched 三组最大 Tin=21°C，均无预热或 overshoot。Simple 近似持续轻微 setback；Rolling 在冷谷前升温，再允许较晚的偏离，使用同样总体 RMS 的不同时间分布。

下图显示 H5 的四屋完整 end-boundary trajectory；逐屋显示避免 weighted mean 掩盖局部预热。人口 RMS 匹配不要求每屋 RMS、单个时刻温度或最大偏离相等。

![H5 matched Tin trajectories](COMFORT_MATCHED_H5_TIN.png)

| 场景 | Simple max |Tin−21| °C | Rolling max |Tin−21| °C | Simple weighted endpoint °C | Rolling weighted endpoint °C |
| --- | --- | --- | --- | --- |
| H3 | 0.093456 | 0.177119 | 20.907132 | 20.843647 |
| H4 | 0.066468 | 0.130283 | 20.933949 | 20.888470 |
| H5 | 0.054474 | 0.105874 | 20.945868 | 20.923344 |

Rolling 的最大偏离更大，终点温度更低，尽管总体 RMS 匹配且全部满足 hard comfort。这是温度偏离的时间分布差异，也是解释边界：不能把“相同 population RMS”扩写为每位住户、每个时刻、最大偏离或终点服务水平完全一致。没有 terminal matching 或窗口外 replay，不能声称已计算 event 后 recovery 的代价。

## 6. 最终回答与期中安全表述

1. **三组是否 comfort-match？YES。** 全部达到 ≤0.001°C；所有 candidate 和选定 Simple 数值正常、20–22°C hard comfort 可行。
2. **同 RMS 下 Rolling 是否降低 portfolio peak？YES，H3/H4/H5 均如此。**
3. **是否降低 HP aggregate peak？YES，三个场景均如此。**
4. **预热 / timing 是否产生可测的额外价值？YES，按本轮操作性定义。** 在近似相同 RMS 下，time-varying Rolling 比每场景单独匹配的 constant Simple 降峰约 0.104–0.124 kW/house；不是仅与 21°C Fixed 比较。
5. **主要机制是什么？** 结果与冷谷前 mild preheat、随后释放温度偏离预算、分散住宅侧功率峰相容。背景时序没有提供更低负荷的帮助，能耗没有增加；不能仅靠轨迹观察把 forecast、preheat、其他 time-varying 动作的贡献分别归因。
6. **期中能否说“Forecast-based timing adds value beyond constant setback”？YES，必须限定为本组三个 frozen Dummy 窗口、matched population fixed-6h RMS 的 preliminary evidence。** 这不是 forecast-information ablation：没有证明收益只能来自预测而非其他时变控制机制，也不是 MPC 全局最优、真实 HVAC 外推或全年收益证据。

**Midterm-safe conclusion：** 在这三个冷谷位于 6h 评价窗口内的 frozen Dummy 场景，Rolling 在相同人口加权 RMS 舒适预算下，相比恒定 setback 同时降低住宅侧和 portfolio 峰值，提供 timing value 的初步证据。优势随 H3→H5 增强，但不推广至其他最低温位置；舒适预算只匹配总体 RMS，最大偏离和终点并未匹配。

**Verdict A — TIMING VALUE CONFIRMED AT MATCHED COMFORT。**

## 7. 交付与保留检查

COMFORT_MATCHED_TIMING_VALUE.csv 使用 record_type 区分：3 行 comparison_summary、177 行 search_candidate（只记录舒适搜索）、576 行 executed_interval（3×2策略×4屋×24点）。包含未舍入的 δ / Tref / matching error、全部主要指标与分项、逐屋 Tin / Tref / power，供核对温度时序；Rolling 行来自已有记录。

只生成两张图：COMFORT_MATCHED_PORTFOLIO_PEAK.png、COMFORT_MATCHED_H5_TIN.png。选择记录在计算峰值前冻结，selection SHA256 记录在 CSV，避免用峰值反选 δ。

冻结 manifest 的 56 个 payload 校验通过；执行前后包括 Freeze、既有 timing sweep、fairness report 及本地 GitHub archive payload 在内的 125 个文件 SHA256 保持一致。Rolling 指标由已有轨迹独立复算并与原 summary 核对，没有任何新 MPC 求解。

输入文件 SHA256：


- COLD_MINIMUM_TIMING_SWEEP.csv: 70910e411b51f4fe527299d9dec4fddda9676aff5c1f3b8fcaeb738177b6387f

- WEATHER_PHASE_SWEEP.csv: 205c75a06ba5234f62a586989e45fbec7ac7e425e377c8ef32d76c89a6573432


**STOP EXPERIMENTS: YES。** 本轮结束，不调 MPC、不扩大天气、不扫权重、不增加 scenario、不接真实模型；后续转入期中 PPT。
