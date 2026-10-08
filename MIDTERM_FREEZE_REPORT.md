> Historical original-freeze document. For final scope and reproduction, see [README](README.md) and [final report](MIDTERM_FINAL_ARCHIVE_REPORT.md).

# MIDTERM FREEZE REPORT

**完成状态：READY。** 仅做 packaging、dependency extraction 与当前正式结果 regression。原工作区未删除、旧版未覆盖，算法、求解器、物理、参数、天气和背景均未更改。

## 规模

| 范围 | 文件数 | 未压缩大小 |
|---|---:|---:|
| 原完整开发工作区（创建封存目录前，含本机 dependency/cache） | 8123 | 388,720,038 bytes / 370.71 MiB |
| 其中最新版 Interface 源目录 | 1568 | 30,256,446 bytes / 28.85 MiB |
| 本期中封存目录（含封存清单） | 57 | 461,762 bytes / 0.440 MiB |

统计口径：归档文件逻辑字节数，不是磁盘 allocation；ZIP 大小由交付时另行报告。没有把虚拟环境和源缓存复制进包。

## 保留与排除

21 个逐字节抽取的运行／接口／物理支持模块，加上一个不改函数体的纯结果映射、单入口和结果呈现工具。原 Dummy model／controls／simulation 是当前 Adapter 实际依赖，并非旧优化器。

配置一份；天气／背景加工输入一份；正式三策略执行 CSV、聚合 CSV、统一摘要、回归 fixture 和四张图；最小文档与七项核心测试。完整清单见 KEEP_LIST.md。

排除旧版本树、旧优化入口、扫描／匹配候选、历史 regression／manifest／report／plots／ZIP、完整预测规划数组、原始大数据和缓存。类别见 EXCLUDED_CATEGORIES.md。没有复制高保真模型或数据。

## 主入口与结果

`python run_midterm_demo.py` 一次运行 Fixed、Simple、Rolling MPC、被动住宅聚合、背景评价、结果输出和自动冻结比较。首次仅需按 README 安装三个直接依赖。所有运行输入都在本目录；无需历史脚本。

| Strategy | Heating peak kW/house | Portfolio peak kW/house | Portfolio peak reduction | Comfort RMS C |
|---|---:|---:|---:|---:|
| Fixed | 3.353148 | 4.084800 | 0.0000% | 0.000000 |
| Simple | 3.099723 | 3.837538 | 6.0532% | 0.417855 |
| Rolling MPC | 3.119344 | 3.850996 | 5.7238% | 0.415810 |

能耗、最大偏差、违规、末端温度与其他统一字段见 results/MIDTERM_RESULTS_SUMMARY.csv。执行轨迹见 results/executed_trajectories.csv。

此比较是 simplified-model preliminary result。MPC 相对 Simple 的近似峰值削减差仍为 −0.3295 个百分点；未重新选 α／δ，不作真实物理或普遍控制器优劣结论。

## 验收

- 七项核心测试：PASS。完整三策略回归由主入口实际计算，无缓存结果替代求解。
- Clean copy：只复制封存目录到全新位置，从该位置运行主入口并生成结果，PASS。
- 摘要 69 个字段、45 组执行／聚合数组：PASS，最大绝对差 0，容差 1e−6。
- 运行时 import/open/load 审计：没有历史项目读取或未分类外部文件依赖；标准 Python、安装包、字体资源属于环境依赖。可选字体／pyc 缓存探测单独记录，不是必需输入。
- 单入口、当前运行模块、输入、模板、fixture 与 clean copy 字节一致。四张图已检查。
- 原 Interface 源目录 1567 个已封存文件哈希不变；21 个复制模块与源字节一致。

证据见 verification/DEPENDENCY_AUDIT.json、MIDTERM_REGRESSION.json、CORE_TESTS.json、PACKAGING_VERIFICATION.json 与 CLEAN_RUN.log。

## 外部路径与边界

**不存在外部开发项目路径依赖。** SOURCE_PROVENANCE.md 不包含个人工作区路径。没有复制环境；新电脑仍需按 README 安装依赖。本次在相同已安装 Python 环境中验证了独立目录运行，未另行下载／安装一套环境。

当前物理仍为 Dummy；高保真分支独立开发，未来通过 DynamicHouseModel／surrogate Adapter 接入。包内未连接真实 surrogate。

封存校验见 MIDTERM_FREEZE_SHA256.json。封存后的快速独立检查只在对话中进行，不继续修改成果。

## Private repository packaging update

唯一启动修复：入口在任何 Matplotlib 导入前把 MPLCONFIGDIR 固定到项目 .cache/matplotlib；缓存加入 .gitignore。依赖审计保持启用，仅将包内缓存标识为可选资源。算法、参数、processed numeric inputs、expected results 不变。GitHub README 已独立重写，个人路径及来源 URL 的公开示例 API 参数已移除，数据来源保留。最新验收见 verification/ARCHIVE_AUDIT.json；原始 57 文件规模为本次源快照，当前 Git 文件清单以 KEEP_LIST.md 为准。

Private archive acceptance: **READY**. Default entry tested without MPLCONFIGDIR; clean-copy and repository-root core suites PASS. Frozen 69 fields / 45 arrays remain max diff 0. Privacy scan PASS; expected fixture, configuration, numeric inputs and algorithm/model modules unchanged. Matplotlib caches and local run logs are untracked. No repository has been made public.
