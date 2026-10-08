# SOURCE MAP

全部图片仅读取现有文件；plotting script无model/optimizer导入。输入hash附于文末；展示值复算只做已有结果核对。无新研究指标、无重插值或模拟。H0 expected JSON仅用于已有参考轨迹核对与backup天气校验，不作为核心H5曲线来源。

绘图脚本：[build_midterm_figure_pack.py](../scripts/build_midterm_figure_pack.py)；运行时使用现有本地 Python + NumPy + Matplotlib，无下载、无模型运行。


## Figure 01 — 01_CONTROL_TEMPERATURE_TRAJECTORIES

Source experiment: H5 / frozen Fixed + final comfort-matched comparison

读取文件：[COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json)

筛选 / columns / arrays：record_type=executed_interval, scenario=H5; Fixed from sweep / SimpleMatched and Rolling MPC from matched: strategy, house_id, step, indoor_start_c, indoor_end_c, population_weight; weather.absolute_timestamp_EST

复算与公式：Tin_weighted(k)=sum_i w_i Tin_i(k); boundaries k=0..24. 与已冻结 H5 comparison summary 核对。

解释边界：加权平均Tin不等于comfort RMS；上panel展示20–22 hard bounds，下panel明确放大细节。


## Figure 02 — 02_CONTROL_POWER_TRAJECTORIES

Source experiment: H5 / frozen Fixed + final comfort-matched comparison

读取文件：[COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json)

筛选 / columns / arrays：同上 H5 execution: heating_power_kw, population_weight, step; matched comparison_summary.simple_heating_peak_kw_per_house / rolling_heating_peak_kw_per_house; sweep Fixed summary.heating_peak_kw_per_house; weather.absolute_timestamp_EST

复算与公式：P_HP(t)=sum_i w_i P_i(t); argmax/maximum 标注已有 aggregate peak。15min interval-average power 用 stairs，不插值功率。

解释边界：加权供暖电功率，不是delivered thermal或全ISO负荷。


## Figure 03 — 03_OBJECTIVE_DECOMPOSITION

Source experiment: H5 / frozen Fixed + final comfort-matched comparison

读取文件：[COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json)

筛选 / columns / arrays：H5 executed indoor_end_c, heating_power_kw, population_weight; config.p_ref_kw; matched comparison_summary.simple/rolling_peak_component, simple/rolling_comfort_component, simple/rolling_j_eval; sweep H5 Fixed summary对应分项

复算与公式：Peak=.4 sum_i w_i max_t(P_i)/P_ref_i; Comfort=.6 sum_i w_i mean_24((Tin_i,end-21)/1)^2; J=Peak+Comfort。复算只用于图值核对，Other=0 不绘制。

解释边界：common fixed6h scorer不是每cycle future local planner评分，也不是portfolio peak。


## Figure 04 — 04_PORTFOLIO_PEAK_COMPARISON

Source experiment: H5 / frozen Fixed + final comfort-matched comparison

读取文件：[COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json)

筛选 / columns / arrays：H5 executed.heating_power_kw, population_weight; weather.background_kw_per_house; matched comparison_summary.simple/rolling_portfolio_peak_kw_per_house; sweep H5 Fixed summary.portfolio_peak_kw_per_house。图示 reduction 由已有峰值相对同场景Fixed复算

复算与公式：P_port(t)=P_HP(t)+BG(t); peak=max_t P_port(t); reduction=100(1-P_peak_strategy/P_peak_Fixed)。复算核对已有值。

解释边界：Residential portfolio proxy kW/house，绝不是whole ISO-NE system peak。


## Figure 05 — 05_COMFORT_MATCHED_TIMING_VALUE

Source experiment: COMFORT_MATCHED_TIMING_VALUE_REPORT / H3-H5

读取文件：[COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [COMFORT_MATCHED_TIMING_VALUE_REPORT.md](../research/COMFORT_MATCHED_TIMING_VALUE_REPORT.md)

筛选 / columns / arrays：record_type=comparison_summary; scenario H3,H4,H5; simple_portfolio_peak_kw_per_house; rolling_portfolio_peak_kw_per_house; delta_portfolio_peak_kw_per_house; matching_error_c; Tref_c

复算与公式：直接绘制最终匹配 summary；仅以 Rolling-Simple 差作标签，不搜索或选择 δ。RMS error 全部 <.001 C。

解释边界：Dummy / preliminary；同人口RMS并非同逐屋服务、max deviation或endpoint；非forecast独立因果消融。


## Figure 06 — 06_MATCHED_COMFORT_TEMPERATURE_TIMING

Source experiment: COMFORT_MATCHED_TIMING_VALUE_REPORT / H5

读取文件：[COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv)

筛选 / columns / arrays：H5 executed_interval: strategy=SimpleMatched / Rolling MPC; house_id; step; indoor_start_c; indoor_end_c; weather.cold_minimum_interval_EST

复算与公式：各屋 Tin boundaries 0..24 原样画线；preheat 区域 Tin>21.05 C；冷谷 +5h 对应 03:45 EST。没有新模拟。

解释边界：预热定义Tin>21.05；population RMS匹配不要求每屋RMS一致；只提供机制相容证据。


## Figure 07 — 07_H0_WEATHER_CONTEXT

Source experiment: FROZEN_WEATHER_TRAJECTORY_AUDIT / H0

读取文件：[WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv), [MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json](../data/frozen_inputs.json), [FROZEN_WEATHER_TRAJECTORY_AUDIT.md](../research/FROZEN_WEATHER_TRAJECTORY_AUDIT.md)

筛选 / columns / arrays：scenario=H0; Tout_C, step, absolute_timestamp_EST; frozen_inputs.temperature_c

复算与公式：原 48 点数组完全一致；stairs 表示 held 15min input。24:00 是 coverage boundary，不新增第49个观测值。

解释边界：片段最低不等于真实整夜最低；插值controller inputs，不是15min原始观测。


## Figure 08 — 08_COLD_MINIMUM_TIMING_SWEEP

Source experiment: COLD_MINIMUM_TIMING_SWEEP_REPORT

读取文件：[COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv), [COLD_MINIMUM_TIMING_SWEEP_REPORT.md](../research/COLD_MINIMUM_TIMING_SWEEP_REPORT.md)

筛选 / columns / arrays：summary, strategy=Rolling MPC, rolling_minus_simple_peak_kw; H3,H4,H5,H7,H8,H9 only

复算与公式：ΔPeak=Rolling portfolio maximum-Simple portfolio maximum。仅画已有delta；Simple固定20.515 C，未逐场景comfort-matched；按用户修正删除H0 reference。

解释边界：原Simple=20.515 C，六新场景comfort不匹配；不展示H0。


## Figure 09 — 09_RESIDENTIAL_PLUS_BACKGROUND_LOAD

Source experiment: COMFORT_MATCHED_TIMING_VALUE_REPORT / H5

读取文件：[COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv), [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv)

筛选 / columns / arrays：H5 executed_interval heating_power_kw, population_weight, step; weather.background_kw_per_house, absolute_timestamp_EST; summary simple/rolling_portfolio_peak_absolute_EST

复算与公式：加权聚合 HP，再加既有 BG；与最终 matched summary 核对。BG 不进 controller。Rolling peak BG=.61251907，Simple peak BG=.60571250 kW/house，前者略高。

解释边界：controller不知背景；不能说新峰移到更低背景时段。


## Figure B01 — B01_MPC_OPTIMALITY_AUDIT

Source experiment: FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT / H0

读取文件：[PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv](../research/PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv), [FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md](../research/FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md)

筛选 / columns / arrays：objective_gap, j_mpc_recomputed, j_simple_candidate, objective_tolerance, simple_feasible, mpc_feasible; 96 rows

复算与公式：显示 gap=J_Simple-J_MPC=-objective_gap。检查所有96条candidate feasible 且 objective_gap < -tolerance；只是已有审计汇总。

解释边界：不是全局最优证明，不能推导拼接executed event最优。


## Figure B02 — B02_ROLLING_HORIZON_SCHEMATIC

Source experiment: H0 frozen rolling-horizon specification

读取文件：[MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json), [MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json](../data/frozen_inputs.json), [FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md](../research/FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md)

筛选 / columns / arrays：prediction_steps=24, dt_hours=.25, evaluation_steps=24; metadata window start 12:00; 已审计 12:15 起含窗口外未来

复算与公式：纯示意：forecast end=solve time+6h；fixed evaluation end=18:00。只挑5行示意，不是新仿真或 performance data。

解释边界：纯示意，不能证明窗口外收益已兑现。


## Figure B03 — B03_EVENT_ALIGNED_COMPARISON

Source experiment: FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT / existing event-aligned counterfactual

读取文件：[EVENT_ALIGNED_MPC_COMPARISON.csv](../research/EVENT_ALIGNED_MPC_COMPARISON.csv), [FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md](../research/FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md)

筛选 / columns / arrays：record_type=summary; strategy=Rolling MPC / Event-Aligned MPC; j_eval, comfort_rms_c, portfolio_peak_kw

复算与公式：直接使用已有 summary，未重跑反事实。Same portfolio peak 3.8509962088428873；J .4712997595→.4417156568；RMS .4158097332→.3515549693。

解释边界：已完成的诊断counterfactual，不是新的正式controller或替代freeze结果。


## 输入文件 SHA256


- [COLD_MINIMUM_TIMING_SWEEP.csv](../research/COLD_MINIMUM_TIMING_SWEEP.csv): 70910e411b51f4fe527299d9dec4fddda9676aff5c1f3b8fcaeb738177b6387f

- [WEATHER_PHASE_SWEEP.csv](../research/WEATHER_PHASE_SWEEP.csv): 205c75a06ba5234f62a586989e45fbec7ac7e425e377c8ef32d76c89a6573432

- [COMFORT_MATCHED_TIMING_VALUE.csv](../research/COMFORT_MATCHED_TIMING_VALUE.csv): 4a86756264d21306e6ad8619f956e8503a3143b5853dc0bad930634c0d7f6c85

- [PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv](../research/PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv): b079978688c46da1aa4108f8c212f5026c8ada5d5d6221ca67a0d169e2fe69d9

- [EVENT_ALIGNED_MPC_COMPARISON.csv](../research/EVENT_ALIGNED_MPC_COMPARISON.csv): 381b50ac99c7a0df9d42bb0ab677bb41266643cb7121c8b99b5a4c4c1ccaa4b0

- [FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md](../research/FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md): f0f3b9d1aebf1babe73a863036253be114e0695259d7ceddc3606f9da3801ea2

- [FROZEN_WEATHER_TRAJECTORY_AUDIT.md](../research/FROZEN_WEATHER_TRAJECTORY_AUDIT.md): 1d44be4d2169a2805ab82e8be3a066dba31571b9ead12af53cf57b6468e1d3bf

- [COLD_MINIMUM_TIMING_SWEEP_REPORT.md](../research/COLD_MINIMUM_TIMING_SWEEP_REPORT.md): 0b9ed87de054797e2501add192a702c5cb98764ba59e1f0341acffcb4eb561a5

- [COMFORT_MATCHED_TIMING_VALUE_REPORT.md](../research/COMFORT_MATCHED_TIMING_VALUE_REPORT.md): 025cbf7c1533365ad31e8b246258cbfa6780a744acc4ea80eda69d972d40b880

- [COLD_MINIMUM_DELTA_PEAK.png](../research/COLD_MINIMUM_DELTA_PEAK.png): 0dd6fd2f197d4e5cd5cdc604234e0652c3363f035e73ec78756b03ad60e60fb2

- [COMFORT_MATCHED_H5_TIN.png](../research/COMFORT_MATCHED_H5_TIN.png): 2e04dab9d9154f20c0cbb986505528815435cb7f1827083ceb1bade6bcd45706

- [COMFORT_MATCHED_PORTFOLIO_PEAK.png](../research/COMFORT_MATCHED_PORTFOLIO_PEAK.png): effc15184e069ae520ff8c4656781f197a6f5ee43bd9ae9635a50f502517f6e7

- [WEATHER_TRAJECTORY_12H.png](../research/WEATHER_TRAJECTORY_12H.png): 73b59da2d0aa871714b68609663a540dbd7c2666e8a42287eb7b5292b8c22144

- [MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json](../config/midterm_config.json): db0457194e08e78f1e16a4e834839ef230b04190000e7e50e40522f07cff3d0c

- [MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json](../data/frozen_inputs.json): f0b360d8d552ede980d0a5e08669e172fb36e625dcfdf30a023ae93c586056c4

- [MIDTERM_OPTIMIZER_FREEZE/results/MIDTERM_EXPECTED_RESULTS.json](../results/MIDTERM_EXPECTED_RESULTS.json): 8d367cf80037e6a22c199e5447e7f0e46875b4327ffad34a70fc90f044d70231
