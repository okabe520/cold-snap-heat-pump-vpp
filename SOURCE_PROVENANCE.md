# SOURCE PROVENANCE

本仓库仅来源于本地 MIDTERM_OPTIMIZER_FREEZE。完整开发历史在本地单独保留，不属于仓库内容。

当前来源：`outputs/cold_snap_interface_demo`，已经验收并封存的 Optimization-Side Interface Refactor 阶段。本包只抽取当前运行链和正式结果，未修改源项目。

| 类别 | 来源与处理 |
|---|---|
| 标准运行模块 | DynamicHouseModel 契约、动态控制器／MPC／rollout／runner、Dummy Adapter／Provider、具体住宅接线与 future surrogate contract，逐字节复制到 runtime/ |
| 必要支持模块 | 原 Dummy model／controls／simulation，人口配置、被动聚合、背景构造、system／comfort 指标及标准评价视图，逐字节复制；不是旧优化器 |
| 结果行映射 | 仅从 matched_comparison.py 抽取纯 comparison_row 函数，函数体不变；未复制其历史回归功能 |
| 正式结果 | interface_results/matched_Fixed、matched_Simple、matched_MPC 的标准执行数组和指标；与 latest_comparison_regression.json 一致 |
| 唯一输入 | 从 matched_results/frozen_weather.json 提取完整 48 点天气、必要背景值及精简来源元数据；从 comfort_results/references_and_weather.json 提取冻结自身 P_ref |
| 本包新增 | 单入口、结果导出／四张图、独立报告模板、七项核心测试、简洁期中文档、运行时 dependency audit；不改变优化公式或物理 |

`verification/packaging_sources.json` 保存源规模、复制模块 SHA256 和抽取函数 SHA256。`verification/DEPENDENCY_AUDIT.json` 记录 clean run 实际加载模块与本包读取文件。

个人绝对路径已移除；运行不依赖原工作区。接口文档只压缩／整理展示用说明；源项目完整历史文档保留原样。

没有复制高保真房屋文件、数据、诊断或分析结果。
