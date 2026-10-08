# FROZEN WEATHER TRAJECTORY AUDIT

审计日期：2026-10-07。天气时钟为2026-01-25 EST（UTC−05:00）。
仅检查封存天气；未联网、未重新插值、未运行house model/MPC、未重算objective。

## 最重要结论

**12:00–18:00是从所选窗口最冷起点逐步回暖、15点附近显著加快回暖的6小时片段，不是进入更严重寒冷，也不是先冷后暖。**
48点全部非递减（升温或平台）；18:00–24:00继续回暖，没有新的冷谷。
这不证明12:00是整个cold snap的绝对最低点，只说明所选片段的形态。

## 权威输入、变量与时间语义

直接读取 MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json 的temperature_c，48个最终15min输入。
midterm_support.load_current→dummy_adapter.temperature_weather直接将它变为weather tape；
dynamic_runner每轮传入tape[k:k+24]。只阅读代码，未运行入口。

Dummy实际仅使用**outdoor_temperature / Tout（°C）**：
dummy_adapter.step和native_rollout都只传这一字段给house_model，
house_model以当前Tout计算热损失与COP。
没有wind、solar、RH、DNI/DHI或其他实际天气量。Future surrogate合同不能作为当前使用证据。

精确核对：
- Freeze数组与历史matched_results/frozen_weather.json主数组及extended_weather.temperature_c完全一致。
- matched_results/mpc/{A,B,C,D}/predictions.npz内四户24轮，共96个weather_c切片，
  全部与对应冻结tape[k:k+24]完全一致，最大差异0。
- 采用alpha=.4主比较保存forecast，没有使用另一目标的历史forecast代替。

完整tape为48个区间，覆盖[2026-01-25 12:00,2026-01-26 00:00)。
CSV的timestamp_EST为**interval start**，step为0–47；
inside_evaluation_window为step<24，另附interval_end_EST与sample_midpoint_EST。
原输入在区间midpoint（start+7min30sec）插值得到，作为该15min区间天气近似。

因此“12:00 Tout”指12:00–12:15区间输入，不是12:00瞬时实测；
“18:00 Tout”指扩展段第一个区间输入，不是evaluation最后一个值。
48点全部保留在 [FROZEN_WEATHER_TRAJECTORY.csv](FROZEN_WEATHER_TRAJECTORY.csv)，未重新采样或舍弃。

## 关键温度节点

| 项目 | 最终controller input |
|---|---|
| 12:00 Tout | −13.1875°C（12:00–12:15，中点12:07:30） |
| Evaluation最低 | −13.1875°C，12:00区间 |
| Evaluation最高 | −4.4000°C，17:00/17:15/17:30/17:45四个区间并列 |
| 18:00前最后区间17:45 | −4.4000°C |
| 18:00 Tout | −4.2875°C（18:00–18:15，中点18:07:30） |
| 18:00–24:00最低 | −4.2875°C，18:00区间 |
| 18:00–24:00最高 | −1.7125°C，23:45区间 |
| 23:45 Tout | −1.7125°C（23:45–24:00，中点23:52:30） |

正式24点从−13.1875升至−4.4°C，增温8.7875°C。
若比较12:00输入与18:00输入则为8.9°C，但后者包含forecast-only首点，不能混写为正式24点变化。
扩展24点从−4.2875升至−1.7125°C，增温2.575°C。
两段均为**回暖、夹有平台**；全部仍低于0°C，但低于0不等于继续变冷。

## 主要趋势变化（不是方向反转）

没有内部严格局部冷谷/暖峰，没有降温→回暖或回暖→降温。
最冷/最暖分别是数组两端，不能称为内部局部极值。

- 12:00–12:45缓慢回暖，13:00–13:45约−12.8°C平台。
- 14:00–14:45小幅回暖，14:45–15:45明显加快（−12.215→−5.18°C），之后趋缓。
- 17:00–17:45约−4.4°C平台，18:00后继续回暖。
- 20:00–21:45约−2.8°C平台，22:00后继续回暖。

只标上述主要形态，不将微小15min插值坡度变化视为新天气事件。

## 每轮未来6h与代表性solve

cycle k=0,…,23的输入严格为tape[k:k+24]，共24个interval；
开始时间12:00+15k分钟，预测结束时间为开始+6h。
下面“Last input”是最后一个区间值，不是horizon-end的瞬时Tout。

| Solve EST | Horizon end | First Tout °C | Min °C | Max °C | Last input °C | Last input start | Trend |
|---|---|---|---|---|---|---|---|
| 12:00 | 18:00 | -13.1875 | -13.1875 | -4.4000 | -4.4000 | 17:45 | 回暖/持平 |
| 15:00 | 21:00 | -10.5800 | -10.5800 | -2.8000 | -2.8000 | 20:45 | 回暖/持平 |
| 16:00 | 22:00 | -4.8650 | -4.8650 | -2.8000 | -2.8000 | 21:45 | 回暖/持平 |
| 17:00 | 23:00 | -4.4000 | -4.4000 | -2.2150 | -2.2150 | 22:45 | 回暖/持平 |
| 17:45 | 23:45 | -4.4000 | -4.4000 | -1.8375 | -1.8375 | 23:30 | 回暖/持平 |

最后17:45 solve覆盖[17:45,23:45)，最后输入来自23:30–23:45，值−1.8375°C。
**完整tape到24:00，但所有正式solve最多使用step46；step47（23:45–24:00，−1.7125°C）未被这些solve使用。**
12h数组覆盖与最后solve实际forecast coverage需区别。

## 18:00之后是什么天气？

**全部更暖，没有新的冷谷**：extension minimum −4.2875°C >
evaluation maximum −4.4°C，所以每个extension输入都比任何evaluation输入更暖。
较宽的原始观测context还保存24:00之后的点，其中01:54出现低温；
该点不在48点输入，也不在任何正式Rolling forecast内，不能用它描述本轮controller所见天气。

## 与late Tin recovery的定性关系

**YES — consistent in direction；cannot infer causality。**

既有weighted Tin在15:30约20.359°C，17:00约20.570°C，18:00约20.641°C。
15:30 solve看到的24点为−6.98→−2.8°C（覆盖15:30–21:30），非递减；
17:00、17:45未来6h同样继续回暖或持平。
因此Tin recovery发生时，未来天气方向也是回暖，不是继续变冷。
这与recovery方向一致，但仅凭此不能证明天气导致控制动作或Tin recovery。
“为即将到来的更严重寒冷而预热”与这个冻结forecast的形态不一致；不据此重新解释objective或开展因果研究。

## 天气来源与观测/插值区分

- Station：**Boston Logan / USW00014739**，单站proxy，不是区域平均。
- Dataset：**NOAA NCEI Local Climatological Data v2，2026年度站点CSV**。
- 研究日期：2026-01-25；12h覆盖结束为2026-01-26 00:00 EST。
- 已读metadata/source manifest中的URL（仅引用，未联网）：
  https://www.ncei.noaa.gov/oa/local-climatological-data/v2/access/2026/LCD_USW00014739_2026.csv
- Manifest：cold_snap_interface_demo/system_data/source_manifest.json。
  缓存snapshot_date_utc=2026-10-05；
  NOAA原始缓存SHA256=88669da6a4574c01ddbf7aecfe701c618f9c8d62aad09719049b6fc19f76e330。
  Freeze的packaging_sources.json指向matched_results/frozen_weather.json。
- 原始输入字段：**FM-15 regular hourly observation的HourlyDryBulbTemperature，°C**。
  FM-15是报告类型名，不表示15min分辨率；保存观测通常在每小时:54。
  冻结处理将LCD local-standard-time按EST / UTC−05:00解释。
- 原处理：既有小时观测线性插值到48个quarter-hour midpoints，要求观测包围整段、无外推。
  本轮只读处理代码/metadata，未重新执行extended_weather()或prepare()。
- 例如原实测context：14:54 −12.2°C，15:54 −5.0°C，16:54 −4.4°C；
  小时观测已经回暖，中间15min值是此前插值结果，不是新的实测记录。
- 最终数组证据文件SHA256：
  f4279cb0bb5444a2f154a678fadab66b32fe590f3a285403a9d3a58a2aef6196。

## 唯一图与验证

![WEATHER_TRAJECTORY_12H](WEATHER_TRAJECTORY_12H.png)

阶梯线显示48个held区间输入，未新增插值；
阴影区分12:00–18:00 evaluation与18:00–24:00 forecast-only extension，
明确标出12:00、18:00、24:00（次日00:00）。
已检查图片：轴、单位、分界、曲线、标注和来源注释可读，无重叠遮挡。

CSV重读验证48行、24个evaluation标记，Tout逐值等于冻结数组；
96个forecast切片逐值匹配。
Freeze既有SHA256 manifest中全部56个payload文件仍匹配。
未修改既有代码、天气、模型、控制器或结果，没有联网、重新插值、MPC运行或objective计算。
**STOP：YES。**
