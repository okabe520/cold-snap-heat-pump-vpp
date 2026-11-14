# ISO-NE 寒潮住宅热泵 VPP：Version 2 优化结果

生成日期：2026-11-14。事件保持2026-01-25 12:00–18:00 EST；24个15分钟区间；180户；5%累计净削减。

## 1. 执行摘要

完整180户含网络主问题的CLARABEL状态为 **optimal**。异质基线 **4315.407575 kWh**，固定任务 **215.770379 kWh**，实际净削减 **215.770379 kWh**。实际补偿 **$162.3902**，未加权舒适指标 **204.9350 °C²h**，加权舒适罚 **$92.1227**，总目标 **$254.5129**。

聚合功率最大超基线量为 **-4.55509053e-09 kW**（数值容差1e-5 kW），触帽 **2** 个区间。最低电压 **0.916307 pu**，最大线路利用率 **72.5158%**。本例仍未触发网络安全边界。所有结果是确定性课程模型计算，不是ISO-NE或公用事业公司的真实调度/零售结算记录。

## 2. 三项修改与保持项

1. 把统一线性补偿替换为事件累计正净削减的递增边际支付：c(r)=c0+βr，C(r)=c0r+βr²/2。
2. 仅Tnormal、Rao、Cm按户变化。原90/54/36户、节点映射、Ram、Ca、设备曲线及容量、k_inst、功率因数、内部及太阳得热方法均保留。初始化Ta0=Tm0=Tnormal，控制与基线完全一致；按户重算精确ZOH、前馈与响应系数。
3. 每个15分钟区间增加ΣPcontrol≤ΣPbase，共24个聚合约束；没有逐户P≤Pbase约束。

六小时窗口、Baran–Wu 33节点MATPOWER拓扑和参数、12.66kV/10MVA基准、LinDistFlow、0.90–1.05pu、主干五条6MVA其余27条2.6MVA均不变。无MPC、预测误差、混合整数、峰值目标、额外异质参数或削减比例扫描。

## 3. 证据与数值参数

Tnormal~截断正态N(20,0.5²)限制19–21°C，δR~U(-.15,.15)，δC~U(-.20,.20)，固定种子20261114，三向量独立。RECS/ResStock支持偏好和围护结构存在分布，但不能验证本三类型的这些区间；热容范围的证据更弱。**以上分布形状、幅度、独立性都是透明研究假设，不是新英格兰统计拟合。**选择20°C群体中心延续V1，而非声称全国平均为20°C。

真实[ConnectedSolutions](https://www.nationalgrid.com/us/ma/electric/home/ways-to-save/energy-saving-programs/connectedsolutions)温控器采用报名/年奖励；历史[CPUC住宅ELRP](https://www.cpuc.ca.gov/industries-and-topics/electrical-energy/electric-costs/demand-response-dr/emergency-load-reduction-program)固定1美元/kWh且于2025年末结束。这些不是递增边际合同。[Gao与Lu 2026研究](https://www.mdpi.com/2227-9717/14/2/241)有线性加二次调整成本，支持模型形式先例；不证明美国部署，也不提供本模型数值。各来源年份、转换和证据强度详见[DATA_SOURCES.md](../DATA_SOURCES.md)。

|参数|准确值|标定|
|---|---|---|
|c0|0.50 USD/kWh|延续V1基础价|
|rref|1.198724326 kWh|0.05Ebase/180，先于优化计算|
|cref|1.00 USD/kWh|历史固定能量奖励作为量级锚点；选为边际点是研究设定|
|β|0.417110080 USD/kWh²|(1−.5)/rref|
|γ|0.449521622 USD/(°C²h)|C(rref)/(1°C²×2h)|

参考削减是平均任务量，实际每户分配不同；不是预先假定每户均可提供该量。主问题可行性提供联合可行性证据。旧候选β=.10在约1.2kWh处边际只增约.12美元；采用参考点标定增加.50美元。γ不沿用旧.25，也不是居民支付意愿估计。

|reduction_kWh|marginal_USD_per_kWh|total_USD|
|---|---|---|
|0|0.5|0|
|0.599362|0.75|0.374601|
|1.19872|1|0.899043|
|2.39745|1.5|2.39745|
|3.59617|2|4.49522|

## 4. 数学实现

Ered_i=ΔtΣ(Pbase_i,t−P_i,t)，r_i≥Ered_i且r_i≥0；c0>0、β≥0、γ>0使最优r取max(Ered,0)。目标J=Σ[c0r_i+βr_i²/2]+γΔtΣ(Ta_i,t−Ta_base_i,t)²，舒适项包含状态1…24。仅线性补偿对照β=0。

原热泵关系仍是P=P_bias_eff+k_eff(Tset−Tfree_sensed)，Tfree_sensed=(Ta+Tfree_next)/2，P_bias=[(Tnormal−Tout)/Rao−Qint−Qsol]/COP，den=1+0.5k_inst Bd_air COP，P_bias_eff=P_bias/den，k_eff=k_inst/den；控制变量包含显式Tset，不能将P视为脱离温控命令的自由调度。热输出=COP×P；Qelec=tan(acos(.98))P。

连续模型Ta'=[−(1/Rao+1/Ram)Ta+Tm/Ram+Tout/Rao+Qth+Qint+0.5Qsol]/Ca；Tm'=[(Ta−Tm)/Ram+0.5Qsol]/Cm。每户对包含4个输入列的增广矩阵精确expm(0.25M)。新180套矩阵、24时段响应系数、基线全轨迹均已保存。离散恒等式最大残差6.66e-16。

保留0≤P≤Pmax，18≤Tset≤22.5°C，状态1…24的18≤Ta≤22.5°C，末端|Ta24−Ta_base24|≤5/9°C，原节点P/Q平衡、LinDistFlow电压和视在功率圆约束。没有增加质量节点末端约束、温控斜率、最小调制或裁剪。聚合帽是Σ(P−Pbase)≤0，不限制每户单独相对基线的功率；主例中单户超基线的户时段数量为193。

需求任务固定为新基线5%，不是优化变量。背景P/Q=原节点总参考负荷−新HP基线，重构残差近机器精度、无负值且不裁剪；因此总正常负荷形状保持V1。背景不是重新观测到的非HVAC负荷。

## 5. 求解、复现与数值证据

使用既有Python/CVXPY/CLARABEL环境，凸二次目标+线性物理+二阶锥线路约束。主例显式建模全部180户和全部网络约束，未按类型/节点压缩，耗时225.44s（含求解调用开销），17次迭代。

其他实验先求去除网络不等式的松弛问题，仍显式180户；随后用完整网络逐节点、逐支路检验。若松弛最优解对全部原网络约束可行，则其目标既是原问题下界又由原问题可行解达到，因而在数值容差下也是完整模型最优解；否则自动回退完整SOCP。这个证书不会把不安全结果当成功，也不改变任何网络上限。每个场景summary记录具体方法。最优性仍依赖求解器状态与容差；不把optimal_inaccurate写成精确optimal。

|scenario|solver_status|objective_USD_equivalent|compensation_USD|comfort_metric_C2_h|weighted_comfort_USD_equivalent|baseline_HVAC_kWh|controlled_HVAC_kWh|reduction_kWh|wall_time_s|
|---|---|---|---|---|---|---|---|---|---|
|comparison_homogeneous|optimal|250.18|160.706|199.044|89.4746|4292.92|4078.28|214.646|0.276502|
|comparison_linear|optimal|199.783|107.885|204.435|91.8977|4315.41|4099.64|215.77|0.278057|
|comparison_no_cap|optimal|248.491|162.194|191.976|86.2972|4315.41|4099.64|215.77|0.21517|
|grid_b0.5_g0.5|optimal|181.199|135.138|204.935|46.0614|4315.41|4099.64|215.77|0.273998|
|grid_b0.5_g1|optimal|227.214|135.239|204.606|91.9749|4315.41|4099.64|215.77|0.261638|
|grid_b0.5_g2|optimal|319.154|135.312|204.486|183.842|4315.41|4099.64|215.77|0.267816|
|grid_b1_g0.5|optimal|208.39|162.17|205.639|46.2196|4315.41|4099.64|215.77|0.272642|
|grid_b1_g2|optimal|346.542|162.593|204.606|183.95|4315.41|4099.64|215.77|0.266455|
|grid_b2_g0.5|optimal|262.57|216.102|206.745|46.4681|4315.41|4099.64|215.77|0.261355|
|grid_b2_g1|optimal|308.894|216.455|205.639|92.4393|4315.41|4099.64|215.77|0.261253|
|grid_b2_g2|optimal|401.141|216.895|204.935|184.245|4315.41|4099.64|215.77|0.280756|
|main_5pct|optimal|254.513|162.39|204.935|92.1227|4315.41|4099.64|215.77|225.437|

物理残差在实际状态/控制上重新计算，不只检查偏差变量；包含初始化、控制方程、热平衡、电热转换、节点平衡、功率/温度/末端、任务、聚合帽、网络边界。

|scenario|plant_max_abs_C|controller_max_abs_kW|DR_shortfall_kWh|aggregate_cap_max_violation_kW|voltage_max_violation_pu|branch_max_violation_kVA|validation_pass|
|---|---|---|---|---|---|---|---|
|comparison_homogeneous|1.03029e-13|1.15463e-14|0|0|0|0|True|
|comparison_linear|2.11386e-12|1.77991e-12|0|0|0|0|True|
|comparison_no_cap|1.06581e-14|1.33227e-14|0|0|0|0|True|
|grid_b0.5_g0.5|7.63833e-13|7.16982e-13|0|0|0|0|True|
|grid_b0.5_g1|1.06581e-14|1.24345e-14|0|0|0|0|True|
|grid_b0.5_g2|1.77636e-14|1.33227e-14|0|0|0|0|True|
|grid_b1_g0.5|1.06581e-14|1.24345e-14|0|0|0|0|True|
|grid_b1_g2|1.06581e-14|1.33227e-14|0|0|0|0|True|
|grid_b2_g0.5|1.06581e-14|1.24345e-14|0|0|0|0|True|
|grid_b2_g1|2.13163e-14|1.33227e-14|0|0|0|0|True|
|grid_b2_g2|1.1724e-13|1.05693e-13|0|0|0|0|True|
|main_5pct|1.71951e-12|1.61715e-12|0|0|0|0|True|

## 6. 主例：舒适与户级分配

室温范围18.217616–20.723468°C，相对正常基线最大偏离0.977860°C，平均绝对偏离0.393049°C；末端最大空气温差0.555555556°C，质量节点最大欠温0.631939°C。质量节点无末端恢复要求，不能声称事件后全部储热已恢复。

住户净削减范围0.953527–1.451475kWh，标准差0.122397kWh，边际补偿范围0.897726–1.105425美元/kWh。

|archetype|count|mean_reduction_kWh|std_reduction_kWh|min_reduction_kWh|max_reduction_kWh|mean_baseline_kWh|compensation_USD|comfort_C2_h|
|---|---|---|---|---|---|---|---|---|
|A|90|1.20105|0.11765|0.953527|1.40726|29.8453|81.3803|108.56|
|B|54|1.21098|0.117541|0.961432|1.42462|21.1429|49.3647|60.5607|
|C|36|1.17452|0.141697|0.976541|1.45148|13.545|31.6451|35.8147|

活跃约束计数以1e-5（聚合帽1e-4kW）阈值判断：{'air_lower_bound_count': 0, 'air_upper_bound_count': 0, 'command_lower_bound_count': 1, 'command_upper_bound_count': 0, 'terminal_lower_bound_count': 180, 'terminal_upper_bound_count': 0, 'aggregate_cap_binding_intervals': 2}。温控和温度曲线选各类型净削减最接近中位数的实际住户，没有手挑最明显轨迹。全部180户的15分钟温控、电功率、热功率、室温和质量温度随包提供。

## 7. 经济—舒适敏感性

9格β、γ分别为默认0.5/1/2倍，保持同一异质样本、同一215.770…kWh任务、天气和聚合帽。实际支付与目标中的加权舒适罚分开列，支付包含线性和二次部分。

|beta_multiplier|gamma_multiplier|linear_compensation_USD|quadratic_compensation_USD|compensation_USD|comfort_metric_C2_h|max_air_deviation_C|mean_abs_air_deviation_C|reduction_std_kWh|min_marginal_USD_per_kWh|max_marginal_USD_per_kWh|
|---|---|---|---|---|---|---|---|---|---|---|
|0.5|0.5|107.885|27.2525|135.138|204.935|0.97786|0.393049|0.122397|0.698863|0.802712|
|0.5|1|107.885|27.3537|135.239|204.606|1.02558|0.391527|0.142731|0.691741|0.814232|
|0.5|2|107.885|27.4268|135.312|204.486|1.05803|0.390572|0.155784|0.68737|0.822141|
|1|0.5|107.885|54.2847|162.17|205.639|0.936332|0.395125|0.095469|0.917777|1.07767|
|1|1|107.885|54.505|162.39|204.935|0.97786|0.393049|0.122397|0.897726|1.10542|
|1|2|107.885|54.7074|162.593|204.606|1.02558|0.391527|0.142731|0.883482|1.12846|
|2|0.5|107.885|108.217|216.102|206.745|0.937839|0.397431|0.0664802|1.3818|1.6019|
|2|1|107.885|108.569|216.455|205.639|0.936332|0.395125|0.095469|1.33555|1.65535|
|2|2|107.885|109.01|216.895|204.935|0.97786|0.393049|0.122397|1.29545|1.71085|

固定β、提高γ会更重视偏离基线的平方温差；减小β/γ则更倾向舒适优先分配，增大β/γ更倾向均摊正净削减。**在默认β固定时，γ从0.5倍提高到2倍，舒适指标由205.639188降至204.606123°C²h（约0.502%），支付由162.169935升至162.592556美元。两端策略的最大逐点温控差0.171912°C、RMS差0.025030°C，说明γ确实改变策略，但幅度较小。**没有改变削减任务来放大效果。相对主例，整个9格温控策略最大逐点差为0.187359°C；完整RMS差异见strategy_changes.csv。对β、γ同步等比例放大的对角线，线性支付因正削减任务绑定近似常数，策略基本相同，符合相对权重机制。

图中不同β曲线采用不同支付合同，因此跨β点不是同一固定费率下的Pareto前沿；在同一β内部比较γ更直接。总任务绑定时线性支付仍接近常数，**二次项通过Σr²而依赖分配**，其与舒适罚的相对大小决定变化幅度。

## 8. 异质性与三个独立对照

|scenario|baseline_kWh|task_kWh|actual_payment_USD|comfort_C2_h|common_nonlinear_payment_USD|common_objective_USD|max_aggregate_excess_kW|
|---|---|---|---|---|---|---|---|
|main_5pct|4315.41|215.77|162.39|204.935|162.39|254.513|-4.55509e-09|
|comparison_linear|4315.41|215.77|107.885|204.435|162.933|254.831|-1.81899e-11|
|comparison_no_cap|4315.41|215.77|162.194|191.976|162.194|248.491|43.9399|
|comparison_homogeneous|4292.92|214.646|160.706|199.044|160.706|250.18|-2.79738e-09|

补偿对照共享异质样本、帽和γ，只切换β=0/默认β。原始“实际支付”换了合同，不能仅凭非线性支付更高判断资源配置更贵；表中还用主例同一非线性合同重估所有分配及共同目标。齐次对照只恢复三个类型内共同Tnormal/Rao/Cm，使用自身重算基线和5%任务，β、γ保持主例值。因此该对照包含物理偏好及基线变化，不能把总成本差全部归因于“多样性收益”。功率帽对照使用完全同一异质基线、非线性合同与γ，只去掉24个帽。

齐次/异质的类型内分配离散度如下。齐次对照同类型策略在网络不活跃时基本相同，异质主例存在明确分散，不能把这种分散等同于总成本必然下降。

|scenario|archetype|reduction_mean_kWh|within_type_reduction_std_kWh|normal_temperature_std_C|
|---|---|---|---|---|
|main_5pct|A|1.20105|0.11765|0.456531|
|main_5pct|B|1.21098|0.117541|0.518101|
|main_5pct|C|1.17452|0.141697|0.39523|
|comparison_homogeneous|A|1.19064|0|0|
|comparison_homogeneous|B|1.18952|0|0|
|comparison_homogeneous|C|1.20151|2.25194e-16|0|

类型内参数与分配量的Pearson相关如下。此实现中Cm与削减量的相关性较强且为正；Tnormal的关系较弱，并不意味着偏好在一般条件下不重要。相关性来自共同受约束的优化结果而非行为因果估计；三个参数、基线能量、舒适边界和末端条件可能共同作用。Cm与Rao改变动态、Tnormal改变偏好及余量，不能从一张跨类型散点图推断单一方向的物理规律。

|archetype|parameter|Pearson_correlation|
|---|---|---|
|A|T_normal_C|-0.00803341|
|A|R_ao_K_per_kW|-0.487283|
|A|C_m_kWh_per_K|0.863874|
|B|T_normal_C|0.126192|
|B|R_ao_K_per_kW|-0.288404|
|B|C_m_kWh_per_K|0.926893|
|C|T_normal_C|0.273612|
|C|R_ao_K_per_kW|-0.0938315|
|C|C_m_kWh_per_K|0.980938|

## 9. 聚合功率帽与恢复

不加帽时最大超基线43.939938kW；加帽后-4.55509053e-09kW。最后区间的超基线量分别为43.939938和-4.55509053e-09kW。主例最大削减间隔起点为17.25EST小时，后续聚合功率差收窄；触帽区间索引（0起）为[22, 23]。恢复路径应由温控/室温图及聚合图联合理解；帽禁止事件内的总体超基线恢复，但不禁止单户补热。

相对去帽对照，实际支付变化+0.196069美元，未加权舒适变化+12.959432°C²h，总目标变化+6.021614美元。末端空气约束未放宽，5%任务仍由实际求解状态及残差判定。模型只覆盖18:00前六小时，**不能据帽推断18:00以后没有反弹**，也未仿真事件后恢复。

为避免把“功率回升”等同于“温度恢复”，另以全户平均空气温差达到最负值后首次明显回升定义恢复开始（区间阈值1e-5°C）：

|scenario|mean_air_deficit_trough_state_index|first_recovery_interval_index|first_recovery_start_hour_EST|
|---|---|---|---|
|main_5pct|22|22|17.5|
|comparison_no_cap|23|23|17.75|

## 10. 网络安全

最低电压0.916307pu，相对0.90有0.016307pu余量；最大支路利用率72.515778%，距100%仍有27.4842个百分点。电压/容量违反量见数值表，未人为调整网络制造拥塞。聚合功率下降并不在一般网络中自动保证每条局部支路下降，所以每个场景都按户节点映射重算P/Q与电压。聚合商掌握完整研究馈线参数是本实验输入假设，不是现实数据权限结论。

## 11. 与V1比较

|version|baseline|required|compensation|comfort|min_voltage|max_loading|
|---|---|---|---|---|---|---|
|V1|4292.92|214.646|107.323|187.443|0.916214|72.5929|
|V2|4315.41|215.77|162.39|204.935|0.916307|72.5158|

V1末时段约609.455kW基线对650.711kW控制，即超基线41.256kW。V2用了自己的异质基线，不能将V1的4292.924kWh直接当V2分母。V2同时改了三项机制，整版差异不是单一措施因果效果；应以上面的单项对照解释。原V1文件没有覆盖，包内只带重现V2必需的原数值和V1主例摘要。

## 12. 结论与限制

本次完成且仅完成指定三项实质修改。递增边际支付在固定任务下提供依赖分配的成本，异质RC与偏好产生户级差异，聚合帽抑制事件内总体超基线补热。真实项目资料只提供参数背景和尺度，不能证明这种合同已部署或用户愿意执行全部计算命令。线性主动带热泵近似、等效RC、合成馈线容量、近似负荷形状、无不确定性以及无事件后恢复均限制外推。

来源：[EIA RECS表](https://www.eia.gov/consumption/residential/data/2020/hc/pdf/HC%206.1.pdf)、[ResStock 2025.1](https://natlabrockies.github.io/ResStock.github.io/assets/trd/ResStockTechnicalReferenceGuide_2025_1.pdf)、[NREL热/湿缓冲报告](https://www1.eere.energy.gov/buildings/publications/pdfs/building_america/using_whole_house_field_tests.pdf)、[CEC住宅激励实验](https://www.energy.ca.gov/sites/default/files/2021-05/CEC-500-2021-019-APE.pdf)。完整来源、证据强度和转换见随包DATA_SOURCES.md。

## 图表

![01_aggregate_power.png](../results/figures/01_aggregate_power.png)

![02_cumulative_reduction.png](../results/figures/02_cumulative_reduction.png)

![03_household_reduction.png](../results/figures/03_household_reduction.png)

![04_representative_temperatures.png](../results/figures/04_representative_temperatures.png)

![05_compensation_curve.png](../results/figures/05_compensation_curve.png)

![06_economic_comfort_tradeoff.png](../results/figures/06_economic_comfort_tradeoff.png)

![07_household_parameters.png](../results/figures/07_household_parameters.png)

![08_network_safety.png](../results/figures/08_network_safety.png)
