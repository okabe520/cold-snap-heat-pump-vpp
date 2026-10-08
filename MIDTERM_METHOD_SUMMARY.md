> Historical original-freeze document. For final scope and reproduction, see [README](README.md) and [final report](MIDTERM_FINAL_ARCHIVE_REPORT.md).

# MIDTERM METHOD SUMMARY

**研究问题。** 极端寒潮下，自主住宅热泵控制器能否利用用户允许的 comfort flexibility 和滚动天气预测降低短时住宅峰值，并在无中央协调条件下形成 passive aggregate peak reduction？

**控制结构。** Fixed 21°C、Simple 20.515°C 与 Rolling MPC 通过同一 DynamicHouseModel／Dummy Adapter 和住宅执行流程运行。每栋住宅独立优化；没有中央优化、价格或需求响应。当前优化量仅为 heating setpoint，availability 固定 ON，cooling 固定并被 Dummy 忽略。

**时间与信息边界。** 控制周期 15 min，预测 6 h，每轮重新规划并仅执行首个 15 min。冻结评价窗口为 2026-01-25 12:00–18:00 EST；天气输入延伸到午夜，确保末轮有完整预测。控制器只知道自身状态、舒适偏好、控制限制与天气预测，不知道评价终点、背景、其他住宅或系统峰值。

**舒适与目标。** 偏好温度 21°C，硬包络 20–22°C，T_ref 限制 19–23°C。当前目标为 α·z/P_ref + (1−α)·mean[(T_pred,end−21°C)/1°C]²，其中 z 包络预测总供暖电功率，α=0.4。P_ref 为每种住宅自身 Fixed 基线峰值；能耗是报告指标，不在此目标中。无新增终端、ramp 或二元约束；求解器保持 SLSQP。

**聚合与背景。** 四类假设住宅各占 25%，智能采用率均为 100%。只有各住宅执行结束后才按同一时间网格加权聚合。研究者随后添加冻结背景：区域负荷提供归一化形状，RECS 非供暖用电提供每户量级。输出是住宅组合的每户等效功率与电能，不是区域总需求重建。

**模型角色。** 当前一阶 Dummy 热模型与简化设备响应只用于演示优化框架。热参数、住宅类型和 COP 为 placeholder。Boston Logan 代理观测以插值形成区间天气，并作为回顾性完美预测；当前没有预测误差实验。

**未来高保真接入。** High-Fidelity building model 与 Optimization Demo 分离开发。未来外部模型团队交付已验证的动态 surrogate、完整初态方法及输入输出契约，通过 DynamicHouseModel／Adapter 接入。完整 EnergyPlus run 不能直接替代此 step 接口。

**当前初步结果。** Simple 的 portfolio peak reduction 为 6.0532%，MPC 为 5.7238%；近似增量 −0.3295 个百分点。舒适 RMS 分别约 0.4179°C、0.4158°C。这里只保留简化模型 preliminary comparison，不将历史比较包装为最终科学结论；RMS 接近也不表示相同温度服务。

**主要限制。** 尚无真实房屋校准、真实 surrogate、设备分项、backup／defrost 动态及模型误差验证。接口 readiness 不等于物理或实际优化性能验证；真实模型的初始化、克隆纯度、时间语义和非平滑求解行为仍需验证。
