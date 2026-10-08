# FINAL MPC OPTIMALITY AND FAIRNESS AUDIT

审计日期：2026-10-07。研究事件时间统一为2026-01-25 EST / UTC−05:00。AUDIT ONLY：Phase 1通过后才执行Phase 2。仅新增本报告与两个指定CSV；没有新图、没有改动封存代码/结果或GitHub快照。

## 核心结论

**VERDICT D: OPTIMIZER PASSES — MULTIPLE EVALUATION EFFECTS MATTER.**

- **Phase 1 PASS**：96个constant-Simple候选全部可行；96个MPC计划的独立重算objective全部更低；失败0。
- **Simple在population统一fixed-event objective上更好这一前提不成立**：Simple 0.472789629，Rolling 0.471299760。Rolling低0.001489870。但逐住宅A/B是Simple较低，C/D是Rolling较低。
- Simple仅在**coincident portfolio peak**上更低：3.837537873 vs 3.850996209 kW/house。该研究者指标不同于MPC的own-house normalized peak + comfort目标。
- 固定终点反事实使J_eval降至0.441715657，但peak component、heating peak和portfolio peak均与Original Rolling相同。**Horizon影响温度轨迹和event评分，却没有解释/消除本例Simple的峰值优势。**
- 没有explicit terminal term；不能声称窗口内损失已由窗口外realized收益补偿。未进行12h replay。

“PASS”严格指击败指定可行candidate，不是SLSQP全局最优证明。本轮未用Dummy physics解释差异。

## 1. 真正的冻结数学问题

代码依据：MIDTERM_OPTIMIZER_FREEZE/runtime/dynamic_optimizer.py的optimize_trajectory及DynamicMPCController.plan、
objective_math.py、dynamic_rollout.py、dynamic_runner.py、config/midterm_config.json。
以下直接来自实现，不根据报告猜测。

每个住宅i、每个cycle k有**24个连续heating setpoint与1个epigraph z，共25个decision variables**。
从该轮真实current state，以同一prediction model预测24个15min interval；horizon为[current,current+6h]，只执行首动作。

$$
J_{i,k}=0.4\frac{z}{P_{ref,i}}
+0.6\frac{1}{24}\sum_{h=1}^{24}
\left(\frac{T_{i,k+h}-21^\circ C}{1^\circ C}\right)^2.
$$

P_ref为每住宅冻结Fixed在原6h的peak：
A=5.119625621526763，B=3.5197426147996493，
C=2.079847908745247，D=2.6933751119068936 kW。每轮不更新。
**无energy term、terminal term、ramp/其他penalty**；alpha=.4，comfort权重=.6，没有额外lambda。

Constraints：
- 19≤u_h≤23°C；z≥0；z≥predicted total heating electric power_h。
- 20≤Tin≤22°C，包含initial observation及24个end boundaries。
- 无ramp constraint、无额外terminal constraint。
- HVAC固定ON；cooling setpoint固定26°C，Dummy忽略；无直接compressor/power-limit decision。
- 距20/22边界≤1e−10°C时，仅initial observation按冻结规则作机器尺度校正，不改opaque state或physical output。

Solver：SciPy SLSQP；ftol=1e−9，maxiter=600，未指定jac，沿用库默认数值差分。
每轮control初始化为constant21°C，z0为从该轮current state执行此guess的最大功率；
**无warm start**。返回guard要求success且minimum slack≥−1e−6。
冻结DummyState的完整state只有temperature_c；审计仍通过clone/model step使用完整state。

## 2. Comfort cost与RMS的关系

Optimizer内部未加权comfort cost：

$$C_{i,k}=\frac1{24}\sum_{h=1}^{24}((T_{i,k+h}-21)/1)^2.$$

Reported fixed-6h population RMS（comfort_metrics.py）：

$$R_{eval}=\sqrt{\sum_i w_i\frac1{24}\sum_{h=1}^{24}(T_{i,h}-21)^2},\quad w_i=.25.$$

前者是dimensionless mean square，取moving future prediction；后者是°C RMS，取实际固定窗口、再跨住宅加权平方开根。
它们不等于同一个数。但**同轨迹、同窗口、同权重**时，weighted comfort cost=(R_eval/1°C)^2。
平方与开根是单调转换，不能单独导致该条件下的舒适排名反转。人口平均室温的RMS也不能代替上述指标。

## 3. Simple 20.515°C的来源

读取历史封存comfort_selection.json、parameter_grid.json、comfort_matching.py、run_matched_comparison.py。
δ=.485°C，Tref=21−δ=**20.515°C**，本轮不重新选取。

原target是Rolling在固定6h内的realized population RMS=0.415809733243°C；
selected Simple RMS=0.417854995193°C，error=.002045261950°C<预设.005°C。
粗网格δ∈[0,1]、间隔.05°C；粗中心.5°C；中心±.05°C细扫、间隔.005°C；
复用重复值，共39个候选。
仅在hard-comfort-feasible候选中最小化绝对RMS误差；并列选更小δ。
**Peak/energy不进入selection**。这是研究者事后离线匹配，不是在线控制器调参。

## 4. Phase 1：相同状态下的独立审计

Compact Freeze只保留executed结果；full plans取自现有封存
cold_snap_interface_demo/matched_results/mpc/{A,B,C,D}/predictions.npz、executed.npz、objectives.json。
没有重跑Original Rolling optimizer。
历史pure-peak regression的all_predictions/cycle_audit属于不同目标，**不拿它们替代alpha=.4计划**。

已确认：
1. 历史executed controls/Tin/power与Freeze的MIDTERM_EXPECTED_RESULTS.json完全一致，最大差异0。
2. 各cycle weather与冻结48-step tape对应slice完全一致；plan起点与真实executed current state对齐。
3. 保存plan的first action与executed action完全一致。
4. 以冻结model逐步step重新rollout保存整条plan，Tin/power最大差异0。
5. 新旧目标、constraints、baseline initialization数学一致。

独立evaluator不使用solver objective cache：从同一cloned current MPC state运行两条轨迹、手工按完整公式计算components。
Simple全部24个u=20.515；z取candidate实际peak。
MPC采用返回的z评分真实decision vector，并另算tight-peak版本；
二者MPC objective最大差异1.13314e−10，判定不受影响。

Feasibility tolerance：各物理约束按1e−6°C/kW。
**Objective tolerance：absolute 1e−6，dimensionless**。
gap=J_MPC−J_SimpleCandidate；gap<−tol为better，|gap|≤tol为equal，gap>tol为worse。

| House | Cycles | Simple feasible | MPC better | Equal | Worse |
|---|---:|---:|---:|---:|---:|
| A |24|24|24|0|0|
| B |24|24|24|0|0|
| C |24|24|24|0|0|
| D |24|24|24|0|0|
| Total |96|96|96|0|0|

所有MPC计划同样可行。gap∈[−0.168022307565,−0.070302589126]。
最小优势：C，cycle23，17:45，
J_MPC=.268410270821，J_SimpleCandidate=.338712859948，仍优.070302589126。

所有termination message为“Optimization terminated successfully”；iterations37–78；
重算minimum constraint slack最低−5.89188e−10，在容差内。
原记录**未单独保存success Boolean**：CSV将raw flag标NOT_SAVED；按返回guard推断success=True，未伪造原始字段。
每轮initial objective以constant21°C guess独立重算；saved final与recomputed一致。
没有violating cycle，未分类失败原因、修改或修复优化器。

首轮component直接展示了peak与comfort的取舍：

| House | MPC peak term | MPC comfort term | MPC J | Simple peak term | Simple comfort term | Simple J |
|---|---|---|---|---|---|---|
| A | 0.384037323 | 0.003984731 | 0.388022055 | 0.379267686 | 0.116423163 | 0.495690849 |
| B | 0.371763586 | 0.009013775 | 0.380777360 | 0.368899078 | 0.104739200 | 0.473638278 |
| C | 0.338947999 | 0.021127584 | 0.360075584 | 0.351476719 | 0.093145149 | 0.444621869 |
| D | 0.375495568 | 0.008240235 | 0.383735803 | 0.372468322 | 0.104739200 | 0.477207522 |

**Phase 1 PASS**。全部96行详细值见PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv。

## 5. Phase 2：固定6h统一objective

严格使用12:00–18:00、24个interval/end temperatures。先按住宅自己的P_ref评分，再按冻结weight加权：

$$
J_{eval}=\sum_i w_i\left[.4\frac{\max_{t\in eval}P_i(t)}{P_{ref,i}}
+.6\frac1{24}\sum_{t\in eval}((T_i(t)-21)/1)^2\right].
$$

它是post-hoc scorer，不给controller人口/background信息。
不把coincident aggregate peak或background偷换进目标。
“Other=0”表示没有这些objective项，不表示实际耗电为0。

| Strategy | Weighted peak term | Weighted comfort term | Other term | J_eval | Portfolio peak kW/house | RMS °C |
|---|---|---|---|---|---|---|
| Fixed | 0.400000000 | 0.000000000 | 0.000000000 | 0.400000000 | 4.084800174 | 0.000000000 |
| Simple | 0.368027951 | 0.104761678 | 0.000000000 | 0.472789629 | 3.837537873 | 0.417854995 |
| Old Finite | 0.307058270 | 0.266244867 | 0.000000000 | 0.573303137 | 3.398323545 | 0.666139208 |
| Rolling MPC | 0.367561119 | 0.103738641 | 0.000000000 | 0.471299760 | 3.850996209 | 0.415809733 |
| Event-Aligned MPC | 0.367561119 | 0.074154538 | 0.000000000 | 0.441715657 | 3.850996209 | 0.351554969 |

请求的既有Simple/OldFinite/Rolling三者中**Rolling最低**；加入反事实后Event-Aligned最低。
若同时计入Fixed，**Fixed=.4低于所有closed-loop策略**，该结果同样保留。
这说明逐轮通过candidate检查不保证固定事件整体胜过Fixed。

| House | Simple J | Rolling J | Rolling − Simple | Event-Aligned J |
|---|---|---|---|---|
| A | 0.495690849 | 0.506882421 | +0.011191573 | 0.448935464 |
| B | 0.473638278 | 0.486312785 | +0.012674507 | 0.446634465 |
| C | 0.444621869 | 0.427270259 | -0.017351610 | 0.430562160 |
| D | 0.477207522 | 0.464733573 | -0.012473949 | 0.440730539 |

Rolling−Simple加权components：
peak=−.000466832210，comfort=−.001023037649，total=−.001489869859。
各住宅归一化maxima的加权和与max(weighted power sum + background)不是同一个函数，
所以统一objective与portfolio peak排名可以不同。

Simple portfolio peak在13:45–14:00；Rolling在12:00–12:15。
Simple peak低.013458335479 kW/house。
Heating aggregate peak：Simple3.099723214，Rolling3.119343849，差.019620635474 kW/house。

## 6. Moving horizon与旧Finite限制

四住宅所有cycles共享以下时间关系：

| Cycle (0-based) | Start EST | Prediction end EST | Steps inside eval | Steps outside eval |
|---|---|---|---|---|
| 0 | 12:00 | 18:00 | 24 | 0 |
| 1 | 12:15 | 18:15 | 23 | 1 |
| 2 | 12:30 | 18:30 | 22 | 2 |
| 3 | 12:45 | 18:45 | 21 | 3 |
| 4 | 13:00 | 19:00 | 20 | 4 |
| 5 | 13:15 | 19:15 | 19 | 5 |
| 6 | 13:30 | 19:30 | 18 | 6 |
| 7 | 13:45 | 19:45 | 17 | 7 |
| 8 | 14:00 | 20:00 | 16 | 8 |
| 9 | 14:15 | 20:15 | 15 | 9 |
| 10 | 14:30 | 20:30 | 14 | 10 |
| 11 | 14:45 | 20:45 | 13 | 11 |
| 12 | 15:00 | 21:00 | 12 | 12 |
| 13 | 15:15 | 21:15 | 11 | 13 |
| 14 | 15:30 | 21:30 | 10 | 14 |
| 15 | 15:45 | 21:45 | 9 | 15 |
| 16 | 16:00 | 22:00 | 8 | 16 |
| 17 | 16:15 | 22:15 | 7 | 17 |
| 18 | 16:30 | 22:30 | 6 | 18 |
| 19 | 16:45 | 22:45 | 5 | 19 |
| 20 | 17:00 | 23:00 | 4 | 20 |
| 21 | 17:15 | 23:15 | 3 | 21 |
| 22 | 17:30 | 23:30 | 2 | 22 |
| 23 | 17:45 | 23:45 | 1 | 23 |

从cycle1、12:15开始包含18:00后；最后一次17:45预测到23:45。
原Rolling没有shortened forecast。

Old Finite取**同一真实事件**的system_results/local_{id}.npz，
不取早期synthetic population experiment。其baseline与当前Fixed完全一致；
用当前冻结model重放保存动作得到完全相同Tin/power。
源码链：run_system_evaluation_demo.py→population_runner.py→optimizer.optimize_peak。

| Dimension | Old Finite | Rolling |
|---|---|---|
| Objective | raw z kW，pure peak，无comfort/P_ref | normalized peak + squared comfort |
| Execution | 一次24-step计划全部执行 | 每轮24-step、只执行首步 |
| Model/weather/initial state | 与当前模型、评价weather、21°C初态一致 | 相同 |
| Bounds / solver | 同comfort/control bounds、SLSQP ftol/maxiter | 相同 |
| Initialization | constant21°C+baseline peak，一次 | 同guess，每轮重建 |
| API / observation | legacy封装 | Dynamic Adapter；机器尺度initial-boundary规则 |
| Ramp / terminal constraint | 无 | 无 |

因此Old Finite不是“只差horizon”的clean benchmark，不能将其较低peak都归因于event alignment。

## 7. 最小event-aligned反事实与动作证据

仅在Phase 1 PASS后执行。使用冻结optimize_trajectory(...,rolling=True)，
same model、objective definition、weights、constraints、SLSQP、initialization。
**唯一干预：prediction end≤18:00**，horizon24,23,…,1。objective均值按实际forecast length；
这沿用原定义，并未另改权重。没有新增past-peak/累计cost项。
自身闭环state从21°C开始。原代码和结果不变；没有12h replay。

96次反事实求解均通过guard，minimum slack最低−6.41919e−10。
首轮与Original forecast/state完全相同，**四户首动作差异0**。
Simple仍是.485 setback；未重新匹配反事实的RMS，所以此表不是新的comfort-matched对照。

为排除“两条闭环state不同”的混淆，在原Rolling的15:00、16:00、17:00、17:45 current state上，
额外做16个same-state fixed-end probe，除预测终点外全部条件一致：

| EST | House | Same current Tin | Rolling u0 | Fixed-end u0 | Δu0 °C |
|---|---|---|---|---|---|
| 15:00 | A | 20.336580 | 20.034000 | 20.273224 | 0.239225 |
| 16:00 | A | 20.334135 | 20.605634 | 20.844084 | 0.238450 |
| 17:00 | A | 20.576238 | 20.719933 | 20.962677 | 0.242744 |
| 17:45 | A | 20.663644 | 20.699066 | 20.841837 | 0.142771 |
| 15:00 | B | 20.397286 | 20.127557 | 20.296020 | 0.168463 |
| 16:00 | B | 20.386943 | 20.620460 | 20.825502 | 0.205043 |
| 17:00 | B | 20.547981 | 20.689717 | 20.933864 | 0.244146 |
| 17:45 | B | 20.615080 | 20.671413 | 19.767147 | -0.904266 |
| 15:00 | C | 20.511605 | 20.307363 | 20.397878 | 0.090515 |
| 16:00 | C | 20.491633 | 20.630935 | 20.749571 | 0.118636 |
| 17:00 | C | 20.570564 | 20.669244 | 20.482164 | -0.187080 |
| 17:45 | C | 20.609779 | 20.665754 | 19.571034 | -1.094720 |
| 15:00 | D | 20.483555 | 20.257492 | 20.388619 | 0.131127 |
| 16:00 | D | 20.464014 | 20.638625 | 20.799259 | 0.160634 |
| 17:00 | D | 20.586314 | 20.695946 | 20.852161 | 0.156215 |
| 17:45 | D | 20.638357 | 20.683497 | 19.274884 | -1.408613 |

16个probe动作全部不同，最大绝对差1.408613°C。
这是forecast-end intervention改变window内action的直接证据；
干预也缩短了平均范围，不能把它单独归因到一个future weather point或terminal reward。

闭环对比：
- J .471299760→.441715657，改善.029584102689。
- peak contribution完全不变；comfort contribution .103738641→.074154538。
- heating/portfolio peaks完全不变，仍发生在首区间；Simple峰值优势**未消除**。
- 首轮保存的完整6h plan在相同scorer下J=.378152700304，
  comfort contribution=.010591581332，RMS≈.132863°C；
  Original realized拼接轨迹J更高.093147059224，peak contribution却相同。
  fixed-end receding也未复现首轮whole-event plan的评分。

原因边界：每次重算只惩罚新的future peak，不保留已经实现的event peak。
后续动作可能为降低未来peak支付comfort代价，却不能降低已经发生的首轮peak。
这个结构加上moving horizon解释“每轮candidate dominance≠拼接轨迹global event最优”。
这里有代码与plan/execution差值支持，但不把差值拆成未经验证的唯一因果比例。

EVENT_ALIGNED_MPC_COMPARISON.csv含5条population summary、20条house summary、
96条反事实cycle、16条same-state probe，共137行数据。

## 8. 温度时序与comfort matching

下表仅展示weighted Tin。真正RMS仍逐住宅平方加权，不从此平均温度表计算。

| Boundary EST | Simple weighted Tin °C | Rolling weighted Tin °C |
|---|---|---|
| 12:00 | 21.000000 | 21.000000 |
| 13:00 | 20.709787 | 20.878061 |
| 14:00 | 20.596418 | 20.711911 |
| 15:00 | 20.550182 | 20.432257 |
| 15:30 | 20.538371 | 20.358885 |
| 16:00 | 20.530621 | 20.419181 |
| 17:00 | 20.522090 | 20.570274 |
| 18:00 | 20.518277 | 20.641386 |

Rolling在13/14点比Simple暖，中段更深，15:30均值最低20.358885°C，
随后恢复到20.641386°C。Simple逐步接近20.515，最终均值20.518277。
应称“先较暖、中段更深setback、后段recovery”，不能称整个前半段early deeper setback。
最大单住宅偏离Rolling .774502 vs Simple .484770°C；近似RMS不是相同温度服务。

Comfort matching **PARTIAL吸收**：原Rolling后段recovery对fixed6h RMS的影响已经进入target，
selection因此不能被忽略。原Simple与Rolling的weighted comfort term仅差.001023037649。
但RMS匹配不匹配时序、逐户服务、最大偏离或终态；网格匹配也不是精确相等。
没有重选counterfactual δ，不能报horizon对matching setpoint的净因果量。

## 9. 机制判定与不能支持的解释

| Mechanism | Verdict / evidence |
|---|---|
| A Moving-horizon / peak definition | 成立：planner只有future own-house peak；过去event peak不带入，新旧峰值指标也不同。 |
| B Terminal / post-window value | 仅通过未来温度/功率隐含；无explicit terminal term。same-state probes支持终点影响，不独立计价terminal value。 |
| C Comfort mismatch | 窗口/预测vs执行不同；同窗口square/RMS单调，不能单独解释反转。 |
| D Receding trajectory非global event-optimal | 支持：首轮完整plan .378153 vs realized Rolling .471300，fixed-end receding .441716。 |
| E Evaluation截断未来收益 | 18:00截断事实成立；18:00后realized净收益没有验证，不能称已兑现。 |
| F Combination | 最终选择：不同peak指标决定所称Simple优势；moving/receding影响舒适与event评分。 |

不能说：global optimum已证明；Simple人口总J更优；Rolling逐户都更优；
窗口外回暖导致本例更高peak（首轮无窗口外且fixed-end同peak）；
窗口内损失必由未来收益补偿；forecast独立净价值或真实住宅收益已验证。
不以Dummy physics作主解释。

## 10. 最终十问与停止

1. Simple candidate可行？**YES，96/96**。
2. 每轮J_MPC≤J_Simple？**YES，96/96严格更低**，tol1e−6。
3. 失败cycles？**0**。
4. Optimizer正常？**通过指定minimum-candidate检验**，不是global最优认证。
5. common fixed6h谁最低？既有三者Rolling；加入反事实Event-Aligned；若含Fixed则Fixed。
6. 包含window外future？**YES，12:15起**。
7. 改变window内action？**YES，16/16 same-state probes有差异**，限定为forecast-end干预。
8. matching吸收部分效应？**PARTIAL**，吸收整体RMS，未吸收时序/逐户服务。
9. event-aligned改变结论？**改善J/comfort，不改变peak排名**。
10. Simple>Rolling的原因？本例必须限定为**聚合peak**：controller目标不是该科研指标。
    Horizon/replanning影响common J，但反事实不支持它是本例peak差距的主因。

Does Rolling sacrifice fixed-window performance for outside value? **PARTIAL**：
fixed-end改善J，但未证明原损失换得窗口外净收益；原Rolling在common J上仍略优于Simple。
Does comfort matching absorb part of that effect? **PARTIAL**。

对Freeze、历史interface项目及私有GitHub本地快照的1685个原有非Git/指定缓存文件，
反事实前后逐文件SHA256一致。未修改原结果、参数、目标、初始化、weather、solver，
未修优化器、重选Simple、接surrogate/EnergyPlus或12h replay。
**STOP：YES。**
