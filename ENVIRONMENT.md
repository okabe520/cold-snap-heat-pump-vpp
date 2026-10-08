> Historical original-freeze document. For final scope and reproduction, see [README](README.md) and [final report](MIDTERM_FINAL_ARCHIVE_REPORT.md).

# ENVIRONMENT

验收使用 Python 3.12.14，NumPy 2.5.3，SciPy 1.18.1，Matplotlib 3.11.2。requirements.txt 只列三项直接依赖；其传递依赖由 pip 自动安装。没有复制任何 Python 环境或 package。

完整复现使用同一版本。不同平台／数值库可能引入机器精度差异，结果采用绝对容差 1e−6 核验。精确依赖版本代表本次已验证环境，不是承诺任意环境一致。

README 提供独立虚拟环境命令。数据已内置；仿真、结果核验与绘图均不调用网络服务。Matplotlib 使用无窗口 Agg 后端，首次运行可能创建正常字体缓存。
