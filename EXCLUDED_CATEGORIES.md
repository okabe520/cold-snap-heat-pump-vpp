> Historical original-freeze document. For final scope and reproduction, see [README](README.md) and [final report](MIDTERM_FINAL_ARCHIVE_REPORT.md).

# EXCLUDED CATEGORIES

- 完整历史增量版本和重复输出目录。
- 旧 finite-horizon、旧 controller／optimizer 入口和其他旧接口版本。
- Alpha sweep、initial-temperature sweep、Simple 参数匹配候选目录。
- 全部历史 regression snapshots、旧 test logs、旧冻结 manifests。
- 重复天气副本、原始大文件和原来源缓存；当前只保留运行必要的加工输入及来源元数据。
- 多轮重复图、历史长报告、Python 核心中的长篇报告文案。
- 所有候选／完整 rolling prediction arrays、调试 JSON 和中间 NPZ。
- 旧 ZIP、Python 环境、第三方 package 本体、临时文件、缓存、__pycache__。
- 外部 OpenStudio／EnergyPlus／HPXML、high-fidelity dataset 和真实 surrogate。

原开发文件没有删除。本包保留少量原模型与指标模块，是因为当前 Adapter／指标运行确实依赖它们。
