# BACKGROUND LOAD PROVENANCE AUDIT

审计日期：2026-10-07。本轮只读取现有缓存、source manifest、code、冻结数据与两份 RECS PDF；无联网、补数据、模型运行或实验修改。

## ① 时间是否匹配？

**结论：现有代码与冻结数组内部匹配；原始时间语义仍有 ASSUMPTION / UNRESOLVED。不能仅凭本地证据把“真实时间绝对对齐”标为无条件已证明。**

准确 EIA v2 API endpoint：

https://api.eia.gov/v2/electricity/rto/region-data/data/

缓存 request 与 manifest 一致的参数：frequency=hourly；data=[value]；facets.respondent=[ISNE]；facets.type=[D]；start=2026-01-23T05；end=2026-02-11T05；sort=period ascending；length=5000。缓存 apiVersion=2.1.14。其 description 明确为 Form EIA-930 / Hourly Electric Grid Monitor 的 balancing-authority hourly data。**缓存没有独立 series_id 字段，不能从现有材料认证某个旧版字符串 series ID；本审计以 endpoint + facets + frequency 唯一描述所用序列。**

原缓存共457行：2026-01-23T05（value=14208）至2026-02-11T05（value=14825），snapshot_date_utc=2026-10-05。原 value-units 实际是 megawatthours，不是直接标注 MW；代码将每小时 MWh 除以1h解释为 hourly-average MW，数值不变。

prepare_system_data.py 的具体实现：

1. 对无时区后缀的 EIA period 直接附加 UTC：replace(tzinfo=UTC)。
2. astimezone(EST) 转固定 UTC−05:00。
3. 把 period 解释为 hour-ending，再减1h得到 interval start。
4. 筛选 EST hour-end 满足 2026-01-23 00:00 < t ≤ 2026-02-11 00:00，保留456个完整事件小时；不是457行全部作为该事件使用。

即代码采用 t_start,EST = attach_UTC(period) − 5h − 1h。原H0窗口对应如下；每个小时值保持到下一个小时，重复到四个15min interval。

| 原 EIA period（代码按 UTC hour-end） | EST hour-end | 使用的 EST interval | 原 value MWh / 1h = MW | Background kW/house |
|---|---|---|---:|---:|
| 2026-01-25T18 | 01-25 13:00 | 01-25 12:00–13:00 | 20101 | 0.7316523593 |
| 2026-01-25T19 | 01-25 14:00 | 01-25 13:00–14:00 | 20279 | 0.7381313465 |
| 2026-01-25T20 | 01-25 15:00 | 01-25 14:00–15:00 | 20190 | 0.7348918529 |
| 2026-01-25T21 | 01-25 16:00 | 01-25 15:00–16:00 | 19855 | 0.7226982536 |
| 2026-01-25T22 | 01-25 17:00 | 01-25 16:00–17:00 | 19856 | 0.7227346524 |
| 2026-01-25T23 | 01-25 18:00 | 01-25 17:00–18:00 | 19996 | 0.7278304849 |

NOAA 原缓存的 station=USW00014739、NAME=BOSTON, MA US；DATE 同样没有时区后缀。代码把这些 DATE 直接附加 EST，metadata 也明确写 weather_time_assumption。例：2026-01-25T11:54:00 / 12:54:00 为 −13.3 / −12.8°C；原H0 12:00 interval 的天气在12:07:30 midpoint插值得到 −13.1875°C。夜间原观测最低为01-25 03:54的−14.4°C；H3–H9 共用的最低输入 interval 为01-25 03:45。

H0：01-25 12:00–18:00，extended tape 到01-26 00:00。H3：01-25 00:45–06:45；H4：01-24 23:45–01-25 05:45；H5：01-24 22:45–01-25 04:45。本轮逐行核对 WEATHER_PHASE_SWEEP.csv 全部336个点（含H7/H8/H9）使用的原EIA hourly value：原MW与缓存查表最大差为0；按冻结公式复算背景也一致。跨午夜日期已随绝对时间保留，没有把不同日期的相同钟点混接。

**证据边界：** EIA JSON 只给 dateFormat 和 hourly frequency，没有声明 UTC / hour-ending；NOAA CSV 没有逐行 timezone 字段。UTC hour-ending 与 NOAA local-standard-time 的解释可从现有代码/metadata证明“被采用”，但项目自己的注释不能替代官方时间字段规范的独立证据。现有 metadata 记录 NOAA documentation URL，却未保存该规范正文；本轮未补下载。因此没有发现代码内错位，但原始两源的物理时间对齐仍依赖这两项时间解释，标记 **ASSUMPTION；独立规范验证 UNRESOLVED**。

## ② 区域是否确实匹配 ISO-NE？

**YES / PROVEN（针对所用 EIA demand 序列身份）。** 457条缓存数据全部同时给出 respondent=ISNE、respondent-name=ISO New England、type=D、type-name=Demand；manifest查询也明确过滤ISNE。不是其他BA或全美/其他region误用。

但这是 ISO New England 的总 Demand 时间形状，不是 residential-only、non-heating-only 或 Boston municipal load。Boston Logan 原缓存 station 确认是 Boston；用单站代表整个区域天气是 **ASSUMPTION**。RECS 的 New England 是 Census division，不能从这两份住宅统计表推导与电网服务区/研究住宅群逐户边界完全一致；该映射也是近似，而不影响 EIA 序列本身确实是 ISNE 的结论。EIA Demand 不等于每一份 ISO recap 的同口径数值；此前报告的97MW差异没有在本轮重新解释或调值。

## ③ Scaling 是否有清楚、可辩护的数据依据？

**PARTIAL：数值及公式可追溯，作为 Demo 代理尺度可辩护；不能作为2026年该日真实非供暖背景曲线已获验证。**

本轮逐份核对两份原缓存PDF第4页（含表格视觉核对）：

| 来源 | 年份 / release | 行 / 列 | 使用值 |
|---|---|---|---:|
| RECS Table CE8.1.M.2020 | 2020 / May 2025 | New England / January total site electricity | 3.7 billion kWh |
| RECS Table CE8.2.M.2020 | 2020 / May 2025 | New England / January space-heating electricity | 0.8 billion kWh |
| 两表 | 同上 | New England / Number of housing units | 5.88 million |

住宅数量口径是 primary occupied housing units；不是人口数、不是2026年ISO-NE客户数、不是热泵户数。表注排除vacant、seasonal、second homes、military housing、group quarters；space heating包含primary及secondary heating。代码没有另行使用人口、2026住宅数量、HP adoption count或真实研究群N。两表数值以印刷精度硬编码在prepare_system_data.py，冻结metadata保存了相同值。

第一步：住宅非空间供暖1月平均尺度。

S = [(3.7−0.8) × 10^9 kWh] / [(5.88 × 10^6 housing units) × (31 × 24 h)]

  = 2.9 × 10^9 / (5.88 × 10^6 × 744)

  = **0.6628995684295225 kW/house**。

报告的0.6628995684是上述结果的舍入。它不是EIA MW除以住宅数，也不是拟合优化结果得到的系数；多位小数不表示原统计估计具有同样精度。

第二步：区域需求仅提供无量纲时间形状。

L_h = raw hourly MWh / 1h （MW）；μ = (1/24) Σ_h L_h，在代码解释下取2026-01-25 EST完整24h。

本轮原缓存复算：**μ = 18212.125 MW**，与冻结值一致。

第三步：冻结背景定义。

**P_BG,q = [L_hour_containing(q) / 18212.125 MW] × 0.6628995684295225 kW/house**。

原H0每个小时重复4次；新sweep按真实absolute_timestamp_EST所属小时取同一个L_h（窗口可能从:45开始）。H3–H9继续使用同一冻结Jan25分母与S，不按各窗口日期或6h均值重新归一化。例：H0 12:00为20101/18212.125×S = 0.7316523593486115 kW/house。

最后：P_portfolio,q = Σ_i w_i P_HP,i,q + P_BG,q，其中冻结archetype weights之和为1，因而是 population-average kW/house；没有自动乘5.88million把结果扩成整个ISO-NE。5.88million只用于推导S。背景在聚合后加入，controller不知道它。

**ASSUMPTIONS / limits：**

- 把2020 RECS New England一月平均非供暖尺度移植到2026极端日，没有人口增长、用电结构变化或该日户均负荷校准；仅是有来源的approximation。
- 假定总ISNE Demand的归一化形状可代表住宅非空间供暖用电。它实际混合住宅/商业/工业及电供暖影响；没有从原曲线真正扣除HP，只从RECS幅度基准扣掉空间供暖。因此形状中仍残留供暖信号。
- 减去全部住宅空间供暖后再叠加Dummy HP，假定所表示住宅空间供暖由Demo HP承担；不是已测得的真实设备组合。RECS site electricity还包括on-site PV，而EIA BA Demand的口径不由该RECS表证明等同。
- 从rounded survey月总量及住宅数推得尺度，有统计/舍入不确定性；小时均值保持为15min曲线不能恢复真实15min背景峰值。

所以可使用“**ISNE demand-shaped, RECS-scaled residential background proxy**”，不能使用“2026该日实测住宅非供暖背景”或据此直接声称whole ISO-NE system peak reduction。

### 本次证据与保留

- [EIA/NOAA/RECS source manifest](../data/source_cache/source_manifest.json)
- [EIA raw cache](../data/source_cache/raw/eia_load.json)
- [RECS total原表](../data/source_cache/raw/recs_january_total.pdf)
- [RECS heating原表](../data/source_cache/raw/recs_january_heating.pdf)
- [时间和RECS准备代码](../data/provenance_code/prepare_system_data.py)
- [冻结背景转换](../runtime/background_load.py)
- [冻结metadata](../data/frozen_inputs.json)
- [绝对时间weather/background tape](WEATHER_PHASE_SWEEP.csv)

原source manifest的4份raw snapshot SHA256均通过核对；EIA cache SHA256：d6ed539adc9b7e3448249c79a75e740a9376a869a17d519daa35b8347c4521b0。没有重新联网或修改任何实验/结果。

**STOP: YES**
