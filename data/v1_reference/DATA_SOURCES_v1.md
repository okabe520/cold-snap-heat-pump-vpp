# DATA_SOURCES — 数据来源与研究假设

研究整理日：2026-11-13。所有最终输入随项目离线保存，默认运行不访问网络。前一轮资料保留在 `data/original/`，本轮实际使用版本在 `data/processed/` 和 `config/scenarios.json`。这是单一来源说明，不另生成哈希审计清单。

## 1. 天气与ISO-NE负荷

**负荷：Published official figure → digitization → calculation。** 数据年份2026；[ISO New England — Weekly Market Summary, January 19–25, 2026, p15](https://www.iso-ne.com/static-assets/documents/100031/we_2026_01_25_weekly_final.pdf)；[ISO New England — Weekly Market Summary, January 26–February 1, 2026, p15](https://www.iso-ne.com/static-assets/documents/100032/we_2026_02_01_weekly_final.pdf)。两份p15蓝色Actual Load各168点，使用PDF矢量坐标与0–25000纵轴提取，按100MW取整。原始PDF保存为 `data/original/iso_weekly_*.pdf`。搜索期2026-01-24 00:00至2026-02-02 00:00 EST，216小时、211个六小时候选；逐窗口平均而非只取最高单小时。结果为2026-01-25T12:00:00-05:00至2026-01-25T18:00:00-05:00，均值约19783.3MW。结果表 `event_hourly_load.csv`、`window_ranking.csv`、`selected_window.json`。寒潮期选取背景：[ISO-NE NEPOOL Participants Committee, 2026-02-05, p19: nine-day cold period](https://www.iso-ne.com/static-assets/documents/100032/npc-2026-02-05-composite5.pdf)。

工作读数精度约±300MW是研究者给出的图形读取精度提示，不是统计置信区间。相邻窗口均值差小于该精度，不能证明所选窗口为真实原始小时序列的唯一最大值。没有将周报图曲线与遥测峰值、收入级峰值表混拼成更高精度序列。`lambda=L/max(L in selected six hours)`、小时均值每小时保持4段，属于 **Normalization / Resampling**。用系统负荷形状合成测试馈线时序，不能称为真实馈线实测负荷。

**温度：Observed data archive mirror → interpolation。** [Iowa Environmental Mesonet — Boston ASOS/METAR archive, 2026-01-25 to 26](https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=BOS&data=tmpf&data=sknt&year1=2026&month1=1&day1=25&year2=2026&month2=1&day2=27&tz=Etc%2FUTC&format=onlycomma&latlon=yes&elev=no&missing=M&trace=T&direct=no&report_type=3&report_type=4)；站点身份参考[NOAA NCEI — Boston Logan station WBAN 14739](https://www.ncei.noaa.gov/cdo-web/datasets/LCD/stations/WBAN%3A14739/detail)。Boston Logan，BOS/KBOS，WBAN14739；原始字段valid[UTC]、tmpf[°F]、sknt[knots]。本窗口有常规小时与特殊METAR记录，保留真实不规则时间戳，在15分钟中点线性插值：C=(F−32)5/9；m/s=knots×0.5144444444；没有时域外推。`weather_BOS_raw.csv`为原始镜像，`weather_24.csv`保留左右观测和采样时间。原始F在记录间快速变化是档案内容，未为平滑结果删除特殊报告。没有声称这些是实测15分钟观测或已从NOAA取得并复核质控标记。风速保存但不额外进入固定Rao模型。

**太阳：Gridded radiation product → hourly hold → Research Assumption gain conversion。** [NASA POWER Hourly API, SYN1DEG, ALLSKY_SFC_SW_DWN, 2026-01-25, UTC](https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_SW_DWN&community=RE&longitude=-71.0097&latitude=42.3606&start=20260125&end=20260125&format=JSON&time-standard=UTC)；时间标准和小时均值口径见[NASA POWER — Hourly API documentation: time standards and average values](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/)。API v2.10.4，源SYN1DEG，字段ALLSKY_SFC_SW_DWN，单位Wh/m²、time-standard=UTC。2026-01-25 UTC17…22点为89.10、95.28、65.65、39.33、8.30、0 Wh/m²。在一小时上数值等于平均W/m²，每小时复制4段。数据是网格辐射产品，不是Boston气象站辐射传感器观测；原JSON为 `solar_power.json`。

有效太阳得热面积A/B/C=8/10/12m²为 **Research Assumption**，合并窗面积、透射、朝向和遮挡效应；不是实际朝南窗面积。`Qsol=GHI×Aeff/1000`[kWth]，空气/质量分配fs=.5为 **Research Assumption**。本窗口Qsol范围A 0–0.76224、B 0–0.95280、C 0–1.14336kWth。输出 `archetypes.csv`、`hp_performance.csv`，同时影响前馈、基线、背景负荷和全部优化结果。没有把水平辐射直接当作真实立面透射量。

## 2. 配电网

**Standard Test Case。** [MATPOWER — case33bw.m (Baran–Wu 1989 benchmark)](https://raw.githubusercontent.com/MATPOWER/matpower/master/data/case33bw.m)，原始来源Baran & Wu 1989；本项目复用前轮保存快照 `data/original/case33bw.m`。33节点、32闭合支路，常开联络线不投入。原始负荷3715kW、2300kvar，电压12.66kV线电压，10MVA三相总基准。原文件负荷kW/kvar、R/X欧姆；`Zbase=12.66²/10=16.02756Ω`，rpu=R/Zbase，入LinDistFlow时电功率除10000。输出 `buses.csv`、`branch_limits.csv`。

**Research Assumption — capacities and operating limits。** 原case33bw没有真实额定值（rateA=0为未设限）。支路1–2、2–3、3–4、4–5、5–6各6000kVA，其余27支路2600kVA；保持上一轮分档，未按结果调紧。slack=1.00pu，运行电压0.90–1.05pu、平方0.81–1.1025是宽松benchmark边界，不是对真实麻省配网的标准合规声明。无独立入口/共享主变约束。拓扑、阻抗和容量不称为真实新英格兰馈线参数。

**Mathematical Derivation — background。** 保留上一轮180户映射 `houses_180.csv`（90/54/36）不重抽样；按lambda缩放原始节点负荷，然后扣除同窗口实际算出的参与热泵基线P/Q。电热泵PF=.98滞后为 **Research Assumption**，kvar=P[kW]tan(acos.98)；热功率kWth不与电无功kvar混用。背景逐点非负检查，不截零。输出 `bus_loads_24.csv`，各时段重构一致。

## 3. 热泵制造商性能

**Manufacturer Specification。** [Mitsubishi Electric — MSZ-FS18NA-U1 / MUZ-FS18NAH-U1 submittal, form 202401, p1](https://www.mitsubishitechinfo.ca/sites/default/files/SB_MSZ-FS18NA-U1_MUZ-FS18NAH-U1_202401.pdf)，202401版p1，同一室内外机组合：

| Tout °C | 最大电输入kW | 最大供热Btu/h | 最大供热kWth |
|---:|---:|---:|---:|
| −25 | 2.63 | 17100 | 5.0115153 |
| −15 | 3.25 | 23000 | 6.7406346 |
| −8.333333 | 3.82 | 27000 | 7.9129189 |
| 8.333333 | 3.99 | 30000 | 8.7921321 |

转换1Btu/h=0.0002930710701722222kWth；分别线性插值最大电输入与最大供热，再算COP=Qmax/Pmax；不独立插值舍入COP，不混用47°F额定COP。禁止超出−25…8.333333°C外推。来源点CSV为 `hp_source_test_points.csv`，型号文件在线已由前轮查阅，复用其提取点。

**Research Assumption — equivalent equipment scaling。** 保留−15°C最大电输入A/B/C=6.8/5.1/3.7kW，规模因子严格用上述值/3.25（约2.092307692/1.569230769/1.138461538）；最大P与Q同乘该因子。它是等效设备容量，不是三种真实实装型号或分数台装机数。同温度COP在全部平均调制功率上沿用，未独立刻画除霜、部分负荷和启停损失。无电阻备用热，无虚构通用最低调制比。

**Research Assumption — local controller。** alpha=.5；2°C有效比例跨度；k_inst=3.40/2.55/1.85kW/K固定。均非厂家内部控制器辨识值。15分钟平均功率允许0…Pmax，低功率作占空比平均解释。前馈由两状态热平衡总和的稳态供热需求推导：[(20−Tout)/Rao−Qint−Qsol]/COP。太阳全部扣一次，且fs与1−fs在状态扰动中各进入一次；变化的质量储热由真实状态和反馈承担，不假定日间两个温度均为20°C。有效参数严格按HP4/HP5重新计算，输出72行 `hp_performance.csv`。

## 4. 建筑热参数与内部得热

**Research Assumption — supplied course archetypes。** 用户本轮明确固定A/B/C的Rao=2.632/3.571/5，Ram=.45/.40/.35，Ca=.45/.55/.62，Cm=2.2/2.65/3.0（单位K/kW、kWh/K）。人数90/54/36；面积1600/1950/2200ft²。没有原始住宅辨识文献，不能虚构为NREL/ResStock实测参数。状态初值Ta=Tm=20°C是研究假设；日间不声称两状态初始即为太阳稳态。本轮不加历史预热来制造可行性。

**Academic/engineering reference + Research Assumption。** [LBNL Home Energy Saver — Internal Gains](https://hes-documentation.lbl.gov/calculation-methodology/calculation-of-energy-consumption/heating-and-cooling-calculation/internal-gains)：人员显热230Btu/h/person≈67.406346W/person；不把潜热加进显热方程。平均等效人数A/B/C=2/2.5/3，设备照明显热2W/m²均为研究假设，沿用前轮固定扰动。`Qint=.002×area_m²+Nocc×230×0.0002930710701722222`，得A/B/C≈0.432102/0.530838/0.610992kWth。该显热不作为网络电功率再次加入。

**Mathematical Derivation。** 连续2R2C矩阵按R/C、fs=.5计算，dt=.25h作增广矩阵指数精确ZOH；直接复用并数值核对前轮 `building_matrices.json`。Ad无量纲；Bd为K/kWth；Ed第一列无量纲，后两列K/kWth；连续时间以小时为单位。所有物理方程与基线一致。

## 5. DR补偿与经济假设

**Research Assumption。** c_DR=.50USD/kWh，对每户六小时正净削减 max(Ered_i,0)补偿；回补电量抵扣，非逐15分钟正削减支付。仅作单位/量级背景可参考[California PUC — Emergency Load Reduction Program, compensation by reduced kWh](https://www.cpuc.ca.gov/industries-and-topics/electrical-energy/electric-costs/copy-of-demand-response-dr/emergency-load-reduction-program)，该加州项目不提供本研究ISO-NE的精确价格。住户承担电费，VPP目标无总购电费；上层固定奖励排除。

**Research Assumption。** gamma=.25USD/(°C²h)以1°C偏差持续2h等价罚.50美元标定，是政策偏好而非现金补偿或住户愿付价格。敏感性.0625/.25/1；所有状态差用摄氏度。任务比例.02/.05/.10/.15为研究情景，先生成新基线4292.924467kWh，再固定任务kWh；旧夜间不可行性结果不沿用。

## 6. 舒适、终端、算法与超参数

**Research Assumption with health-context reference。** Ta与Tset各18–22.5°C为不同变量的研究边界。18°C可参考[WHO Housing and Health Guidelines (2018) — Low indoor temperatures](https://www.ncbi.nlm.nih.gov/books/NBK535294/)的一般寒季健康背景，不保证所有人群舒适，也不是ASHRAE55统一住宅规定。终端空气采用双边相对基线±5/9°C，恰为1°F；无通用外部依据证明其唯一正确。质量终端默认关闭，可选下界基线−.5°C；默认无设定变化率限制。六小时后回补未计入，不把事件内削减称为全天节能。

**Mathematical Derivation / implementation。** 仿射恒温器、固定COP、线性ZOH、无损LinDistFlow与精确圆容量构成凸QCQP/SOCP；[CVXPY — Solver Features and conic solver support](https://www.cvxpy.org/tutorial/solvers/index.html)。用已安装开源CLARABEL，必要时保留ECOS同模型后备。绝对/相对gap与feasibility设置1e−8，最终另用物理单位复核；求解器optimal是容差内数值最优状态，不是无限精度解析证书。同节点同原型完全对称的住宅可按人数加权精确约化，基于凸平均/Jensen不增加目标，网络节点总负荷不变；网络关闭时可进一步只按三原型约化。输出仍展开180户，原映射不变。保留一次完整180户主模型的数值参照作等价性验证，不生成哈希证明文件。

所有报告外部链接均在此列出；研究假设没有伪装成外部数据。NASA数据和模型时段、单位、参数与实际输入CSV一致。
