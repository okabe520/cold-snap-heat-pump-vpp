> Historical original-freeze document. For final scope and reproduction, see [README](README.md) and [final report](MIDTERM_FINAL_ARCHIVE_REPORT.md).

# MIDTERM TECHNICAL STATUS

| 状态 | 当前内容 |
|---|---|
| Implemented | 标准 DynamicHouseModel、ControlAction、WeatherFeatures、ModelOutput、ModelCapabilities；opaque state、观察与初态 Provider；标准 rollout、Dummy Adapter；Fixed／Simple／MPC shared execution；独立住宅、被动聚合、背景评价 |
| Validated | 源版本的接口与冻结回归已验收；本包以七项核心测试、唯一入口 clean run、正式三策略指标／执行数组回归验收。具体结果见 verification/ |
| Frozen | 15 min、24 步预测、24 步评价、α=.4、δ=.485、21°C 初态／偏好、20–22°C 舒适、19–23°C 控制边界、HVAC ON、cooling 26°C、四种住宅及权重／采用率、自身 P_ref、天气与背景 |
| Placeholder | Dummy 热动力学、设备功率与 COP、住宅类型参数；温度单状态、当前天气单特征。接口能容纳更多维度，但当前运行没有启用 |
| Not connected | EnergyPlus／OpenStudio／HPXML、真实动态 surrogate、真实隐状态历史初始化、真实设备分项和预测误差 |
| Future replacement | 替换模型 Adapter、对应 Provider 和输入配置；保持优化核心与执行接口。真实模型需满足当前时间／状态契约，否则需明确额外适配 |

标准目标字段为总供暖电功率。原 `house_model`、`controls`、`simulation` 是 Dummy Adapter 实际依赖；`comfort_metrics`、`system_metrics` 和 `interface_compatibility` 只是保持既有指标语义。没有复制旧优化器、历史控制器入口或实验目录。

可选 batch/native rollout、设备诊断、StateEstimator 与 availability 接口保留；当前仅启用已有 Dummy native rollout 加速候选评估。没有新增优化变量或求解行为。
