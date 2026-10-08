# Model Interface Contract — v1

本契约只定义优化侧接口，不声称已获得、访问或验证另一台电脑的 OpenStudio / EnergyPlus 模型。设计依据是用户提供的模型审计结论。

## 1. 分工和入口

标准代码：dynamic_contract.py、dynamic_rollout.py、dynamic_optimizer.py、dynamic_controllers.py、dynamic_runner.py。
Dummy 接线：dummy_adapter.py 与 interface_current_config.py。未来替换接线和 Adapter，不把房屋公式写进优化器。

DynamicHouseModel 提供：

```python
capabilities: ModelCapabilities
clone_state(state) -> opaque_state
observe(state) -> Observation
step(state, ControlAction, WeatherFeatures) -> ModelOutput
```

初态由 `InitialStateProvider.provide(model)` 提供。优化器直接接收完整 initial_state/current_state，不根据室温重建。
当前 SLSQP、6h horizon、15min控制、温度带和舒适数学定义保持原样。

## 2. State 和 Observation

state 可以是向量、dataclass、字典、latent state 或 history state；state_dimension 可以为已知正整数或 None。核心不检查其元素、类型或维度。

clone_state 必须复制全部影响预测的动态状态。不可变状态允许安全共享；可变数组/容器必须独立。状态可以在 step 内就地更新，但输入属于该次 rollout。
step 不得把未包含在 state 中的动态历史隐藏在模型实例内部，否则候选轨迹会相互污染。此义务需要模型团队单独验证；声明 capability 不能替代验证。

Observation.indoor_temperature 是可观测室温（°C），不是全部热状态。初始边界的 heating_electric_power 默认为 None，因为尚未产生当前区间平均功率。
Observation.diagnostics 为可选测量/诊断，不保证完整热状态可观测。

预测模型与执行模型必须使用兼容的 state 表示。本轮同模型、同参数并检查预测首步与实际首步一致；未来不同预测器需要显式状态映射/估计，不能直接传不兼容的 latent vector。

## 3. ControlAction 与配置

| 字段 | 单位/类型 | 当前模式 | 当前值/范围 |
|---|---|---|---|
| heating_setpoint | °C | OPTIMIZED | 19–23，原 T_ref 边界 |
| hvac_available | bool | FIXED | True，即 ON/1 |
| cooling_setpoint | °C | FIXED | 26°C，由 Dummy 忽略 |
| power_limit | 预留配置项 | UNSUPPORTED | 不进入 Action/优化向量 |
| compressor_command | 预留配置项 | UNSUPPORTED | 不进入 Action/优化向量 |

ControlAction 仅包含 heating_setpoint、hvac_available、cooling_setpoint。直接功率和压缩机命令没有物理能力，因此不伪装成可执行字段。
FieldMode 支持 optimized、fixed、disabled、unsupported。配置控制向量仅打包 OPTIMIZED 连续字段；当前向量维数严格为1。
availability 不允许成为优化变量，本轮不引入混合整数求解器。Dummy 只接受 ON，OFF 明确抛 UnsupportedCapability。
26°C 是本轮固定且不生效的冬季制冷配置，为全部供暖候选保留有效双设定顺序；接真实模型时由模型团队确认并配置适当固定值。

ModelCapabilities.required_control_fields 防止把真实模型必需的制冷设定标成 disabled；supported_control_fields 表示实际可变控制，fixed_only_control_fields 表示只能固定接受的值，ignored_control_fields 明确哪些字段不生效。
不能用“字段存在”推断模型真的支持 availability OFF、直接功率或压缩机控制。

## 4. WeatherFeatures / WeatherForecast

WeatherFeatures 有 feature_names、values、units 三个等长元组，名称唯一且值有限。模型按名字取值，不按列序猜意义。
WeatherForecast 是 H 个 WeatherFeatures 和显式 timestep_hours，可表达 H×n_features；同一预测中的名称/单位 schema 一致。

| 常用名字 | 标准单位 |
|---|---|
| outdoor_temperature | degC |
| wind_speed | m/s |
| solar_direct / solar_diffuse | W/m2 |
| relative_humidity | 1，无量纲0–1；百分数须由Adapter转换 |
| 其他天气 | 必须在 capability 中声明名称和标准单位 |

当前 temperature_weather 将冻结温度轨迹包装成一列 degC；Dummy只需要 outdoor_temperature。
Capabilities也检查上述已知天气和控制字段的标准单位，不能将°F/mph伪装为内部标准声明。其他特征须由Adapter归一到声明的SI单位。
真实模型可以要求 wind/solar/humidity 等。Runner 在首步前验证完整实际轨迹和全部滚动预测切片是否提供 required features；缺失、单位不符、时间步不符明确报错。
无需的额外特征可由 Adapter 忽略；本轮没有给 Dummy 添加风、太阳或湿度物理。

## 5. ModelOutput 与功率口径

| 核心字段 | 含义 |
|---|---|
| next_state | 完整下一状态，不透明 |
| indoor_temperature | 本区间末边界室温，°C |
| heating_electric_power | 本区间平均总空间供暖电功率，kW |
| diagnostics | 可选分项/诊断映射 |

标准目标是 max heating_electric_power。能量按该功率乘区间小时求和；舒适只读室温。预测功率不是优化器自行指定的控制量。
P_ref在真实接入时也必须按总空间供暖电力口径标定，不能使用仅compressor峰值或直接照搬当前Dummy参考值。当前冻结参考值保持原样，因为Dummy总量等于旧功率。

未来真实总供暖电力至少包含 HP、供暖风机、backup、backup fan。diagnostics 可提供：

```text
hp_electric_power       kW
fan_electric_power      kW
backup_electric_power   kW
backup_fan_electric_power kW
delivered_heating_power kW thermal
effective_cop           dimensionless
```

capabilities.optional_outputs 和 optional_output_units 描述可用诊断；核心不依赖这些分项。
四个电功率分项全部提供时 ModelOutput 检查非负且总和等于 total；只提供部分分项时不推断缺失项为0。
Dummy 总输出严格等于原 heat_pump_power，diagnostics={}，breakdown/COP/backup capabilities 为 false。没有假造风机、backup 或新的 COP 诊断。
这里COP/backup相关flag表示是否向接口提供相应诊断，不表示模型内部必然没有COP关系或该物理过程；Dummy原有COP公式仍保持原样。

旧文档、旧 CSV 与冻结 SystemResult 中的 HP 名称保留为历史兼容标签。新计算核心使用标准总供暖功率；standard_system 的 heating_baseline/heating_smart/portfolio_baseline/portfolio_smart 提供正确标准命名。interface_compatibility 只在对照旧指标时转换名称。

## 6. Units 与时间语义

内部温度°C，电功率kW，能量kWh，时间hours；dt=.25h。Adapter负责原生°F、W等转换，核心不猜单位。
ControlAction_t 在 [t,t+dt) 保持。heating_electric_power_t 是该区间平均值，不是瞬时样本。
indoor_temperature 输出对应 t+dt；trajectory 包含初边界，温度长度H+1、功率长度H。
对于end_boundary输出，室温必须与observe(next_state)一致；Runner按既定数值容差检查，不修改state或输出来消除差异。

Capabilities 能声明 end_boundary 或 interval_average 温度语义。当前硬约束以边界温度定义，因此当前优化器拒绝仅有 interval_average 温度的模型，要求 Adapter 提供正确边界室温；不会静默把平均值当作边界。
检查离散边界不能自动证明任意真实模型的子步舒适约束；模型团队需提供子步验证说明。
冻结 MPC 初始观测距20/22°C≤1e−10°C时保留原机器精度归一化，状态和所有step输出不修改。数值可行性容差仍1e−6°C。

## 7. Initialization 与估计插口

DummyInitialStateProvider 从原模型创建简化初态；ExternalInitialState 用模型clone复制外部完整状态。
StateEstimator.estimate(history,model) 的 history 含 past observations、controls、weather。IdentityStateEstimator 只复制已经提供的state，不声称能从室温推断墙体/latent state。
当前不实现 warm-up、历史重建、latent estimator 或真实 surrogate。

## 8. Rollout 与批量能力

```python
rollout(model, initial_state, control_trajectory, weather_forecast, control_config)
```

返回 controls、states、indoor_temperature、heating_electric_power、diagnostics。每个候选从独立初态复制开始；optimizer只生成候选控制轨迹。
默认rollout保留H+1个完整状态；优化器内部候选评估使用record_states=False，只省略状态轨迹副本，不省略动态状态递推。最终解仍保存完整状态。整条控制矩阵先一次性检查shape/有限值/边界，再解码动作，数值与逐动作检查一致。
模型可以声明 supports_batch_rollout 并提供兼容 batch_rollout；否则按候选逐个调用相同rollout。当前未改变优化器调用方式，也没有批量求解器或并行控制。
可选supports_native_rollout为候选提供原生加速路径，仍返回标准温度/总供暖功率数组并验证shape/有限值。Dummy通过冻结simulation engine实现该路径，状态初值明确传入，不重写物理。最终完整状态轨迹仍通过统一one-step执行保存。没有该能力的模型使用逐步默认路径。

## 9. Error Handling

- ContractError：缺特征、单位/schema/时间步错误、非有限值、非法输出、控制范围/双设定错误。
- UnsupportedCapability：不支持的控制启用、缺clone能力、平均温度无法满足边界约束等。
- RuntimeError：SLSQP失败或slack低于既定容差。
- 实际硬舒适违规、独立模型工厂复用、不同人口时间网格、错误background单位/尺度明确失败。

禁止修正物理输出、补造天气、用0代替未知诊断或静默截断预测。外部模型还须检查训练域/有效运行域，并提供清晰的域外失败策略。

## 10. 执行与兼容边界

Fixed/Simple/MPC共享 execute_house 的同一plant.step。MPC独立预测未来24步，只执行首步；其他控制器不接收未来预测。
每个住宅有独立plant、predictive model、provider、配置和参数闭包；全部本地执行后才被动聚合并加入background。
新模型接入使用 dynamic_runner/dynamic_optimizer 标准路径。Dummy 内部模型与指标兼容模块仅服务 Adapter／统计边界，不是可替换真实模型的主接口。
