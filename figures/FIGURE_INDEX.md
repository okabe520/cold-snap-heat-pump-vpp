# MIDTERM OPTIMIZATION FIGURE PACK

仅汇总/重画现有结果；无新实验、无模型/controller/参数变更、无MPC运行。按用户修正以H5作核心，H0仅保留backup。所有时间用EST，所有住宅负荷用kW/house。PNG便于PPT插入，SVG可缩放编辑（DejaVu Sans字体；缺字体时需替换）。

## 叙事与推荐

核心4张：01 → 02 → 03 → 04（同一个H5、同一Comfort-Matched Simple）。完整6张：01 → 02 → 03 → 04 → 05 → 06（05扩展至H3/H4/H5，06回到H5逐屋timing）。08 / 09 为敏感性及portfolio构成补充。07 / B01 / B02 / B03仅供backup或Q&A。

Figure01/02/03/04/06/09使用H5 Matched Simple=20.9455°C；Figure05使用已冻结各场景matched常量。Figure08原始Simple恒定20.515°C，不是同comfort对照。不要在不同场景/服务水平间直接比较绝对峰值。07 H0只作早期reference，不放主讲。

## 不建议放入主讲六图

- 08：未逐场景comfort-match，容易被误读为纯预测净价值；补充敏感性时必须说明这一点。
- B01：candidate-dominance审计不是global-optimality证明。
- B02：时间示意，不是实验收益图。
- B03：counterfactual diagnostic，不是新的正式控制策略。
- 旧版debug/原报告图不与本套并列使用，避免色彩、措辞和服务水平重复混用。


## Figure 01

Filename: [01_CONTROL_TEMPERATURE_TRAJECTORIES.png](MAIN/01_CONTROL_TEMPERATURE_TRAJECTORIES.png) · [SVG](MAIN/01_CONTROL_TEMPERATURE_TRAJECTORIES.svg)

Purpose: 不同策略如何使用温度自由度？

Recommended slide: Slide 1 / Control behavior

Source experiment: H5 / frozen Fixed + final comfort-matched comparison

Source data file: [COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json)

Whether reused or redrawn: Redrawn from existing data

Reason: 用户指定H3-H5作核心，选H5同comfort对照；加入full-bounds + detail视图使微小timing差异可见。

Main message: H5中Fixed保持21，Matched Simple持续轻微setback，Rolling使用升温与后段偏离。

Caveat: 加权平均Tin不等于comfort RMS；上panel展示20–22 hard bounds，下panel明确放大细节。

![Figure 01](MAIN/01_CONTROL_TEMPERATURE_TRAJECTORIES.png)


## Figure 02

Filename: [02_CONTROL_POWER_TRAJECTORIES.png](MAIN/02_CONTROL_POWER_TRAJECTORIES.png) · [SVG](MAIN/02_CONTROL_POWER_TRAJECTORIES.svg)

Purpose: 温度行为怎样改变供暖功率？

Recommended slide: Slide 2 / Power consequence

Source experiment: H5 / frozen Fixed + final comfort-matched comparison

Source data file: [COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json)

Whether reused or redrawn: Redrawn from existing data

Reason: 改用H5并配套Figure01，重做peak位置与大小标记。

Main message: 同一H5与同一matched对照，Rolling住宅侧峰值降低并改变峰值时序。

Caveat: 加权供暖电功率，不是delivered thermal或全ISO负荷。

![Figure 02](MAIN/02_CONTROL_POWER_TRAJECTORIES.png)


## Figure 03

Filename: [03_OBJECTIVE_DECOMPOSITION.png](MAIN/03_OBJECTIVE_DECOMPOSITION.png) · [SVG](MAIN/03_OBJECTIVE_DECOMPOSITION.svg)

Purpose: 总J差异来自peak还是comfort？

Recommended slide: Slide 3 / Objective trade-off

Source experiment: H5 / frozen Fixed + final comfort-matched comparison

Source data file: [COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json)

Whether reused or redrawn: Redrawn from existing data

Reason: 改用H5 final matched Simple，补同场景Fixed；小comfort项不人为放大。

Main message: H5匹配后，Rolling J优势主要来自peak component，comfort项近似相同。

Caveat: common fixed6h scorer不是每cycle future local planner评分，也不是portfolio peak。

![Figure 03](MAIN/03_OBJECTIVE_DECOMPOSITION.png)


## Figure 04

Filename: [04_PORTFOLIO_PEAK_COMPARISON.png](MAIN/04_PORTFOLIO_PEAK_COMPARISON.png) · [SVG](MAIN/04_PORTFOLIO_PEAK_COMPARISON.svg)

Purpose: 最终portfolio peak怎样变化？

Recommended slide: Slide 4 / Portfolio outcome

Source experiment: H5 / frozen Fixed + final comfort-matched comparison

Source data file: [COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json)

Whether reused or redrawn: Redrawn from existing data

Reason: 按用户修正使用H5同comfort结果，三策略bar从0开始。

Main message: H5 Rolling低于Fixed和Matched Simple；核心比较统一同一场景。

Caveat: Residential portfolio proxy kW/house，绝不是whole ISO-NE system peak。

![Figure 04](MAIN/04_PORTFOLIO_PEAK_COMPARISON.png)


## Figure 05

Filename: [05_COMFORT_MATCHED_TIMING_VALUE.png](MAIN/05_COMFORT_MATCHED_TIMING_VALUE.png) · [SVG](MAIN/05_COMFORT_MATCHED_TIMING_VALUE.svg)

Purpose: 相同comfort预算下是否还有timing value？

Recommended slide: Slide 5 / Fair comparison

Source experiment: COMFORT_MATCHED_TIMING_VALUE_REPORT / H3-H5

Source data file: [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [COMFORT_MATCHED_TIMING_VALUE_REPORT.md](../research/COMFORT_MATCHED_TIMING_VALUE_REPORT.md)

Whether reused or redrawn: Redrawn from existing data

Reason: 原paired peak图可读，但缺少图内<.001C matching声明，补充标注并统一字体。

Main message: H3/H4/H5在matched RMS下Rolling均降低portfolio peak。

Caveat: Dummy / preliminary；同人口RMS并非同逐屋服务、max deviation或endpoint；非forecast独立因果消融。

![Figure 05](MAIN/05_COMFORT_MATCHED_TIMING_VALUE.png)


## Figure 06

Filename: [06_MATCHED_COMFORT_TEMPERATURE_TIMING.png](MAIN/06_MATCHED_COMFORT_TEMPERATURE_TIMING.png) · [SVG](MAIN/06_MATCHED_COMFORT_TEMPERATURE_TIMING.svg)

Purpose: 相同RMS为何可以产生不同功率结果？

Recommended slide: Slide 6 / Timing mechanism

Source experiment: COMFORT_MATCHED_TIMING_VALUE_REPORT / H5

Source data file: [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv)

Whether reused or redrawn: Redrawn from existing data

Reason: 原图缺少明确mild-preheat区域，增加阈值区域和冷谷标注。

Main message: H5逐屋显示冷谷前mild preheat和随后偏离，与constant轻微setback不同。

Caveat: 预热定义Tin>21.05；population RMS匹配不要求每屋RMS一致；只提供机制相容证据。

![Figure 06](MAIN/06_MATCHED_COMFORT_TEMPERATURE_TIMING.png)


## Figure 07

Filename: [07_H0_WEATHER_CONTEXT.png](BACKUP/07_H0_WEATHER_CONTEXT.png) · [SVG](BACKUP/07_H0_WEATHER_CONTEXT.svg)

Purpose: 早期H0天气是什么？

Recommended slide: Backup / Early reference weather

Source experiment: FROZEN_WEATHER_TRAJECTORY_AUDIT / H0

Source data file: [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json](../data/frozen_inputs.json), [FROZEN_WEATHER_TRAJECTORY_AUDIT.md](../research/FROZEN_WEATHER_TRAJECTORY_AUDIT.md)

Whether reused or redrawn: Redrawn from existing data

Reason: 原图较多source metadata，主讲精简，来源放SOURCE_MAP。 按用户修正移到BACKUP。

Main message: 原H0从片段最冷点开始回暖，仅供早期reference背景说明。

Caveat: 片段最低不等于真实整夜最低；插值controller inputs，不是15min原始观测。

![Figure 07](BACKUP/07_H0_WEATHER_CONTEXT.png)


## Figure 08

Filename: [08_COLD_MINIMUM_TIMING_SWEEP.png](MAIN/08_COLD_MINIMUM_TIMING_SWEEP.png) · [SVG](MAIN/08_COLD_MINIMUM_TIMING_SWEEP.svg)

Purpose: 峰值收益是否随cold-minimum位置单调？

Recommended slide: Supplement / Prediction timing sensitivity

Source experiment: COLD_MINIMUM_TIMING_SWEEP_REPORT

Source data file: [COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COLD_MINIMUM_TIMING_SWEEP_REPORT.md](../research/COLD_MINIMUM_TIMING_SWEEP_REPORT.md)

Whether reused or redrawn: Redrawn from existing data

Reason: 原PNG本可复用，但按用户修正移除H0灰色reference点后重画，只留六个真实夜间sweep场景。

Main message: H3-H5 Rolling peak更低，H7-H9 Simple更低：非单调。

Caveat: 原Simple=20.515 C，六新场景comfort不匹配；不展示H0。

![Figure 08](MAIN/08_COLD_MINIMUM_TIMING_SWEEP.png)


## Figure 09

Filename: [09_RESIDENTIAL_PLUS_BACKGROUND_LOAD.png](MAIN/09_RESIDENTIAL_PLUS_BACKGROUND_LOAD.png) · [SVG](MAIN/09_RESIDENTIAL_PLUS_BACKGROUND_LOAD.svg)

Purpose: 住宅和background怎样共同形成peak？

Recommended slide: Supplement / Portfolio composition

Source experiment: COMFORT_MATCHED_TIMING_VALUE_REPORT / H5

Source data file: [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv)

Whether reused or redrawn: Redrawn from existing data

Reason: 两panel分开住宅负荷与portfolio，加显示shared BG避免六条线挤同panel。

Main message: H5住宅侧峰值改善，即使Rolling peak时刻background略高。

Caveat: controller不知背景；不能说新峰移到更低背景时段。

![Figure 09](MAIN/09_RESIDENTIAL_PLUS_BACKGROUND_LOAD.png)


## Figure B01

Filename: [B01_MPC_OPTIMALITY_AUDIT.png](BACKUP/B01_MPC_OPTIMALITY_AUDIT.png) · [SVG](BACKUP/B01_MPC_OPTIMALITY_AUDIT.svg)

Purpose: 本例solver是否击败指定可行candidate？

Recommended slide: Q&A / Solver check

Source experiment: FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT / H0

Source data file: [PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv](../research/PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv), [FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md](../research/FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md)

Whether reused or redrawn: Redrawn from existing data

Reason: 将96条CSV已有gap汇总为histogram，不画96根柱。

Main message: 96/96 frozen plans击败可行constant-Simple candidate。

Caveat: 不是全局最优证明，不能推导拼接executed event最优。

![Figure B01](BACKUP/B01_MPC_OPTIMALITY_AUDIT.png)


## Figure B02

Filename: [B02_ROLLING_HORIZON_SCHEMATIC.png](BACKUP/B02_ROLLING_HORIZON_SCHEMATIC.png) · [SVG](BACKUP/B02_ROLLING_HORIZON_SCHEMATIC.svg)

Purpose: rolling forecast和固定评价窗有何差别？

Recommended slide: Q&A / Horizon semantics

Source experiment: H0 frozen rolling-horizon specification

Source data file: [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json), [MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json](../data/frozen_inputs.json), [FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md](../research/FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md)

Whether reused or redrawn: New schematic (no experiment)

Reason: 新建presentation schematic；无模拟数据。

Main message: 12:15起forecast包含18:00之后，evaluation始终止于18:00。

Caveat: 纯示意，不能证明窗口外收益已兑现。

![Figure B02](BACKUP/B02_ROLLING_HORIZON_SCHEMATIC.png)


## Figure B03

Filename: [B03_EVENT_ALIGNED_COMPARISON.png](BACKUP/B03_EVENT_ALIGNED_COMPARISON.png) · [SVG](BACKUP/B03_EVENT_ALIGNED_COMPARISON.svg)

Purpose: 固定forecast终点改变了什么？

Recommended slide: Q&A / Fairness diagnostic

Source experiment: FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT / existing event-aligned counterfactual

Source data file: [EVENT_ALIGNED_MPC_COMPARISON.csv](../research/EVENT_ALIGNED_MPC_COMPARISON.csv), [FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md](../research/FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md)

Whether reused or redrawn: Redrawn from existing data

Reason: 原反事实只有report/CSV，整理为三个简洁指标panel。

Main message: 已有event-aligned反事实改善RMS/J，但portfolio peak不变。

Caveat: 已完成的诊断counterfactual，不是新的正式controller或替代freeze结果。

![Figure B03](BACKUP/B03_EVENT_ALIGNED_COMPARISON.png)


## 保留检查

读取的冻结/历史/本地GitHub archive等 37 个原文件执行前后SHA256一致。No missing data。8张MAIN、4张BACKUP，每张PNG+SVG；11张现有数据重绘，B02纯示意。均因用户修正的展示场景/参考范围或具体标注要求重新整理，没有新增实验。STOP: YES。
