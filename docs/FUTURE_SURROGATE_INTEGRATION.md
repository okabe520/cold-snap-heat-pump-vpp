# Future Surrogate Integration

优化侧当前没有另一台电脑的模型文件，没有训练surrogate，也没有集成EnergyPlus。
本说明依据用户提供的审计结论；不把接口Mock当作真实房屋验证。

## 接入路径

```mermaid
flowchart TD
  HF[另一台电脑：OpenStudio HPXML / EnergyPlus] --> DATA[动态数据与验证]
  DATA --> SUR[已验证的动态Surrogate]
  SUR --> AD[Surrogate Adapter]
  AD --> IF[DynamicHouseModel Contract]
  IF --> CTRL[Fixed / Simple / Rolling MPC]
  CTRL --> LOCAL[独立住宅执行]
  LOCAL --> AGG[Passive Aggregation]
  AGG --> EVAL[研究者加入Background并评价]
```

完整EnergyPlus run当前不具备已验证的任意state checkpoint/clone/restore，因此不能仅把run函数改名step就接入MPC。
未来需要的是优化兼容的动态surrogate；EnergyPlus负责数据与物理验证，模型团队无需实现SLSQP。

## External Model Deliverables：最小7项

1. **模型实现/权重与Adapter**：observe、clone_state、step，依赖和版本说明。
2. **完整初态构造方法**：provider，或有历史输入定义的state estimator。
3. **所需天气特征**：名称、单位、采样/区间含义。
4. **支持的控制字段**：供暖、固定制冷、availability能力；不虚构功率/压缩机直接命令。
5. **输出映射**：区间平均总供暖电功率与末边界室温，可选分项。
6. **单位/时间步元数据**：15min、输入/输出单位与温度时间语义。
7. **验证说明**：训练域、独立验证误差、长rollout稳定性、clone隔离、功率分项口径、初态历史来源。

对方不需要实现优化器、人口聚合、background评价或优化结果图。

## 最少需要新增什么

新增一个实现标准协议的 Adapter（可参照 surrogate_contract.py 的抽象边界），一个 InitialStateProvider 和模型配置/工厂。
如果模型原生state已可直接提供，ExternalInitialState即可；如果需要历史估计，单独实现 StateEstimator，不向MPC泄漏latent维度或各分量含义。

```python
house = HouseInstance(
    house_id="external-house",
    config=existing_15min_config,
    plant_factory=external_adapter_factory,
    predictive_factory=external_adapter_factory,
    initial_state_provider=external_state_provider,
    control_config=external_control_configuration,
    population_weight=1.0,
    p_ref_kw=fixed_validated_reference,
)
# 同一接线运行三策略；MPC core不需要知道surrogate公式。
```

双方唯一共享的是 MODEL_INTERFACE_CONTRACT.md。优化侧不知道surrogate内部公式；模型侧不知道求解器内部实现。

## 冬季第一版配置

- heating_setpoint：唯一优化变量，边界由真实模型验证后另行配置；本次Dummy边界不改变。
- hvac_available：FIXED True；无需混合整数优化。
- cooling_setpoint：FIXED、有效双设定值，由真实模型团队确认，不能照搬Dummy的占位26°C。
- power_limit、compressor_command：UNSUPPORTED。
- required_weather_features：按实际surrogate声明，不补造缺失特征。
- objective：heating_electric_power，包括可用的供暖电力分项，而非仅compressor。
固定P_ref必须与同一总供暖电功率口径一致，由真实模型的Fixed基准标定；不能直接沿用Dummy或compressor-only参考值。

## 接入前必须验证

固定供暖、简单setback、MPC三种控制必须调用同一已验证model.step，才能比较策略。
检验同一初态与输入轨迹的确定性、任意候选状态复制隔离、多步误差累积、15min时间语义、单位转换、边界舒适与有效输入域。
当前runner验证预测首步与执行首步一致。若未来有意使用不同plant/predictor，应先设计状态映射与误差验收策略；不要直接删除该检查来掩盖不一致。

连续SLSQP能调用黑盒模型不等于能稳定优化任意surrogate。含离散切换、非平滑cycling、随机性或梯度噪声时，需要另行评估求解行为。当前只保证接口插入能力，没有认证真实模型的优化效果。

可选batch能力与诊断分项均非第一版强制交付。没有分项时总供暖功率仍必须正确，分项不得填假0。
真实模型的历史初始化仍未实现；状态接口只留下插口，不解决真实状态估计问题。
