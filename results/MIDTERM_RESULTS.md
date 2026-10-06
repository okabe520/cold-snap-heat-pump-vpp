# MIDTERM RESULTS

当前结果来自 Dummy / placeholder 模型，属于 simplified-model preliminary comparison。High-Fidelity 房屋模型仍由独立工作流开发，尚未接入此优化器。

| Strategy | Heating peak kW/house | Portfolio peak kW/house | Portfolio peak reduction | Heating energy kWh/house | Portfolio energy kWh/house | Comfort RMS C | Max deviation C | Violations | Mean end indoor C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Fixed | 3.353148 | 4.084800 | 0.0000% | 16.288048 | 20.665987 | 0.000000 | 0.000000 | 0 | 21.000000 |
| Simple | 3.099723 | 3.837538 | 6.0532% | 15.246255 | 19.624194 | 0.417855 | 0.484770 | 0 | 20.518277 |
| Rolling MPC | 3.119344 | 3.850996 | 5.7238% | 15.391129 | 19.769068 | 0.415810 | 0.774502 | 0 | 20.641386 |

所有结果为假设住宅组合的每户等效量，不是 ISO-NE 全系统负荷重建。Dummy 下 total heating electric power 等于模型原 HP power；分项、backup、defrost 未建模。

Simple δ=0.485 C，MPC α=0.4，保持既定参数。MPC 相对 Simple 的 portfolio peak reduction 差为 −0.3295 个百分点，只是该简化模型条件下的近似比较，不能据此判定真实住宅中 MPC 优劣。两者 RMS 接近并不表示温度服务完全相同。

Comfort RMS 先按每栋住宅的 24 个执行末端温度计算偏差平方，再按住宅权重聚合并开方。Max deviation 是住宅／执行末端的最大绝对偏差；violations 是存在任何硬约束越界的住宅轨迹数，包含初态。End temperature 是按住宅权重平均的末端室温。

![Weather](figures/01_weather.png)
![Heating electric power](figures/02_heating_power.png)
![Portfolio total](figures/03_portfolio_total.png)
![Indoor comfort](figures/04_indoor_comfort.png)

执行轨迹见 executed_trajectories.csv；聚合与背景见 portfolio_trajectories.csv。只保存实际执行结果，不保存全部预测规划数组。
