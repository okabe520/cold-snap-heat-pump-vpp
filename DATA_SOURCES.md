# Version 2 数据来源与参数选择

检索日期：2026-11-14。V2只改变补偿曲线、三个住户参数以及逐时段聚合功率上限。原始事件、天气、设备、网络、节点映射与负荷形状来自可执行V1项目；本包的 `data/v1_reference` 保存所需数值和原来源文档 `DATA_SOURCES_v1.md`。不重新选寒潮窗口。下面区分直接来源、推导值和课程研究假设。

## 1. 新参数及证据强度

|参数|定义与单位|曾讨论候选|采用值|依据与证据强度|预期影响|
|---|---|---|---|---|---|
|正常设定温度|Tnormal，°C|U(19,21)|截断正态 TN(20,0.5²;19,21)|RECS/ResStock支持住户偏好分布；本小群体的中心、方差、截断点均为研究假设，定量证据弱|改变正常负荷、起始温度、可利用舒适余量|
|外部热阻|Rao=原类型值×(1+δR)，K/kW|δR~U(-.15,.15)|保留候选±15%|ResStock中相近气候/年代/面积仍用条件渗透分布；没有将这些微观数据拟合为本模型Rao。范围为研究假设，定量弱|改变热损失和自由降温速度|
|内部有效热容|Cm=原类型值×(1+δC)，kWh/K|δC~U(-.20,.20)|保留候选±20%|材料及家具影响显热储能有物理依据；没有本三类型的有效RC热容统计，范围为研究假设，定量弱|改变蓄热与恢复路径|
|基础边际支付c0|USD/kWh|0.50|0.50|为与V1连续而保留，低于历史加州住宅1美元/kWh锚点；非新英格兰实际费率|所有正净削减的线性部分|
|参考削减rref|0.05Ebase/180，kWh|任意固定削减量|由重算基线得出，见config/economic_parameters.json|模型推导，约1.2kWh，相当于每户六小时基线电量的平均5%；主问题求解检验联合可行性，不宣称每户都能提供这一值|为β提供量纲清楚的锚点|
|较高边际支付cref|USD/kWh|未固定|rref处1.00|历史加州住宅ELRP固定支付数量级；把它变成曲线上的边际点是研究选择|限定补偿递增幅度|
|β|(cref-c0)/rref，USD/kWh²|0.10|约0.417，随本次基线准确计算|参考点标定，非真实合同估计；敏感性0.5、1、2倍|抑制过于集中向少数住户分配削减|
|γ|C(rref)/(1°C²×2h)，USD/(°C²h)|0.25|约0.450，准确值见配置|课程权衡标定，无支付意愿实测依据；敏感性0.5、1、2倍|将单户1°C偏离持续2小时与参考补偿作同量级比较|

采用截断正态而非均匀温度分布，是为了让中间偏好占比高、同时避免超出原舒适/命令边界；不是RECS拟合结论。保留20°C中心是控制增量实验的群体中心，不代表全美或麻省平均。三个随机向量独立、固定种子20261114，按原180户顺序只生成一个实现，各场景共享。独立性同样是简化假设；不重抽、不按结果挑样本、不调整住户节点。

所有实际样本存于 `data/processed/heterogeneous/houses_180.csv`。Ram、Ca、设备最大性能、COP、控制器k_inst、得热、太阳方法、功率因数保持类型内相同。Ta0=Tm0=Tnormal；基线命令恒为Tnormal。更新前馈温度参考、180组精确ZOH矩阵和依赖Bd的控制器系数。初始状态不是长时段实际平衡的测量值，太阳和天气变化下基线室温仍可变化。

## 2. 住户偏好与围护结构

**EIA, “Table HC6.1 Space heating in U.S. homes, by housing unit type, 2020”**，2020 RECS，最终表2023年3月。
[官方表](https://www.eia.gov/consumption/residential/data/2020/hc/pdf/HC%206.1.pdf)。有人在家的冬季白天温度分组含≤63、64–66、67–69、70、71–73、≥74°F，说明偏好并非一个共同数值。没有将表后半的相对标准误当作住户占比。19–21°C仅覆盖其中部分区间，因此不能宣称代表全国完整分布。

**NREL/NLR, “ResStock Technical Reference Guide, 2025 Release 1”**，2025。
[官方发布文档](https://natlabrockies.github.io/ResStock.github.io/assets/trd/ResStockTechnicalReferenceGuide_2025_1.pdf)，[数据版本入口](https://natlabrockies.github.io/ResStock.github.io/docs/data.html)。§8.4.5约第135页：供暖设定值基于EIA2020 RECS，依赖气候区、建筑类型、供暖形式及产权状态；选项跨55–80°F，55°F为空置。§8.3.5：渗透率采用LBNL住宅诊断数据库等资料，条件包含气候、面积、年代。这里支持的是相近房屋仍有差异的方法，不能把全存量ACH50跨度直接转换成同类型Rao±15%。本模型把综合围护损失放入单一Rao，未建立从ACH50、墙窗到等效热阻的逐项映射。

## 3. 有效内部热容

**Woods, Winkler, Christensen, Hancock，NREL/TP-5500-62456, “Using Whole-House Field Tests to Empirically Derive Moisture Buffering Model Inputs”**，2014。
[DOE全文](https://www1.eere.energy.gov/buildings/publications/pdfs/building_america/using_whole_house_field_tests.pdf)。引言第1页区分空房轻质墙与有家具重质墙的显热温度响应，说明能量能储存在墙体和家具。本文主要研究湿容量；本项目只用其显热物理说明，**不把湿容量、含水量或湿缓冲倍率换算为Cm**。结构墙/地板是固定材料，家具是可移动内部蓄热，两者都可能进入简化等效热容，但并非所有材料都在六小时内充分参与。±20%是温和的敏感性尺度，非该报告测得分布。

**Lee & Zhang, “Scalable Identification and Control of Residential Heat Pumps: A Minimal Hardware Approach”**，Applied Energy，2021。
[作者研究稿](https://par.nsf.gov/servlets/purl/10304050)，[期刊页面](https://www.sciencedirect.com/science/article/pii/S0306261921000945)。住宅热泵与建筑参数需结合智能温控和电表数据辨识；这支持不能声称180套RC参数已由实际住宅验证。本次没有辨识新RC参数，也不引入论文中的MPC。

## 4. 支付机制：不能混为递增边际补偿

|机制类别|真实资料与年份|对本模型的含义|
|---|---|---|
|固定报名/年参与奖励|[National Grid MA ConnectedSolutions](https://www.nationalgrid.com/us/ma/electric/home/ways-to-save/energy-saving-programs/connectedsolutions)，检索2026：温控器最高100美元报名、20美元/年，约15次、夏季|不是每kWh费率，更不是寒潮热泵事件的逐户二次合同|
|固定能量支付|[CPUC Emergency Load Reduction Program](https://www.cpuc.ca.gov/industries-and-topics/electrical-energy/electric-costs/demand-response-dr/emergency-load-reduction-program)：住宅Power Saver Rewards历史固定1美元/kWh，2025年末终止；非住宅2美元/kWh，ELRP其他组延续至2027|1美元只提供历史能量支付锚点；不能称住宅方案仍在2026实施|
|批发市场/履约支付|[ISO-NE About Demand Resources](https://www.iso-ne.com/markets-operations/markets/demand-resources/about)，[实时市场FAQ](https://www.iso-ne.com/participate/support/faq/rt-market)，现行页面|批发LMP与容量履约按市场规则结算，不是直接给每个家庭C(r)的合同|
|绩效相关奖励|ConnectedSolutions电池按系统/设置和绩效计算；ISO-NE容量Pay for Performance按履约|“绩效相关”不能自动推导出削减越深、同户边际费率越高；也不把美元/kW直接当美元/kWh|
|阶梯支付|本轮资料没有确认与六小时住宅累计削减深度对应的美国实际阶梯合同|不将不同项目奖励档次或不同实验组费率误写成同户阶梯边际支付|
|递增边际补偿|本项目C(r)=c0r+βr²/2；下述研究论文有凸调整成本|这是拟议课程支付函数。没有找到新英格兰已实施的同形住宅合同|

**Gao & Lu, “Coordinated Optimization of Demand Response and Reconfiguration for Distribution Networks with Two-Stage Strategy”**, Processes 14(2),241，2026-01-09。
[原始论文](https://www.mdpi.com/2227-9717/14/2/241)，§2.1式(1)采用线性与二次负荷调整成本；这是研究中的基础补偿与递增边际成本，非美国住宅已部署合同。其成本按时段功率量定义，本项目按事件累计kWh定义，参数单位不同；不抄用其系数、拓扑重构或算法。可为凸成本形式提供研究先例，不能验证本项目β数值或对真实用户意愿的预测。

**Gillan, Zhou & Balandat / UC Berkeley / California Energy Commission, “Reinventing Residential Demand Response, Appendix E: Causal Effect of Short-Term Monetary Incentives and Automation on Residential Electricity Consumption”**, CEC-500-2021-019-APE，2021。
[原始实验报告](https://www.energy.ca.gov/sites/default/files/2021-05/CEC-500-2021-019-APE.pdf)。随机实验结论有约12–14%响应，但所研究的变价激励敏感度小。不同随机组价位不是同一家庭的递增边际合同；也不能据二次曲线推断用户必然愿意接受更深削减。本模型由VPP直接选择已授权命令，不模拟住户接受/拒绝的行为。

## 5. 经济标定和敏感性

rref=0.05Ebase/180先从正常基线计算，cref=1美元/kWh，β=(1−0.5)/rref。C(rref)=0.75rref美元。γ=C(rref)/2，把1°C偏离2h的舒适罚与这笔支付比较；这只是透明的课程权重，不是实测热舒适价值。旧候选β=.10在r≈1.2处只增加约.12美元/kWh边际费率；新标定增加.50，因而更易解释。旧γ=.25不自动沿用。

9格使用β与γ各自默认值的0.5、1、2倍，住户实现及基线完全相同。线性对照用β=0，其余默认参数不变。齐次对照使用V1原类型RC及20°C正常温度重算自己的5%任务，经济系数仍用异质主例确定值，不另行标定。功率帽对照共享异质基线。各削减量的边际和累计支付实数见 `results/tables/compensation_reference.csv`。

## 6. 原有输入的继承边界

V1天气是BOS不规则METAR观测的区间中点线性插值；太阳为NASA POWER网格小时辐射，并非站点实测。热泵为制造商最大制热量与输入功率分别插值、再相除求COP，类型容量比例是研究设定。网络是MATPOWER case33bw而非真实新英格兰馈线；6/2.6 MVA支路上限为原研究假设。ISO负荷形状来自官方周报曲线近似数字化、按本窗口最大值归一化，非原始调度数据；不提升其精度声明。上述精确来源、原文件名与转换在 `data/v1_reference/DATA_SOURCES_v1.md`。新的背景负荷用原总参考节点负荷减去新HP基线，不能被解释为实测非HVAC负荷。

## 7. GitHub发布中的来源文件位置

发布保留既定数值结果，没有重新选窗口、标定或求解。原始天气CSV、NASA JSON、两份ISO周报PDF、MATPOWER源文件及制造商提取点放在[data/original](data/original)。原始来源说明见[DATA_SOURCES_v1.md](data/v1_reference/DATA_SOURCES_v1.md)：其中描述的是V1的数据处理过程与旧文件位置，不能把其旧公共温度、线性支付、γ或削减比例扫描当作V2配置。历史窗口提取与排名表现在保存在[data/v1_reference](data/v1_reference)，仅作来源证据，V2执行不会重新选择窗口。

V2运行所需的固定输入在[data/processed](data/processed)，以户级CSV、矩阵JSON、HP系数及baseline.npz为准；实际参数在[经济配置](config/economic_parameters.json)和[场景配置](config/scenarios.json)。历史MPC数据与程序仍由Git标签[midterm-final](https://github.com/okabe520/cold-snap-heat-pump-vpp/tree/midterm-final)保留，不与V2的BOS/ISO/NASA输入混用。
