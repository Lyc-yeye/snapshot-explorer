首个 Windows 预览版：

**原作者与 AI 协作说明**：原始 `snapshot tool_tng_eagle_simba.exe` 由 **Lyc-yeye** 逐步手工编写；本次后续扩展版本由作者与 **OpenAI Codex** 协作完成，AI 辅助了代码扩展、公开元数据整理、绘图界面、测试打包和文档。原始手写 EXE 不属于本次 AI 辅助开发范围。

- 27 个 TNG/Illustris/TNG-Cluster 运行的 2914 条公开快照记录，以及 EAGLE、SIMBA 时间表、最近红移查询与官方数据入口。
- TNG API key 与 EAGLE 数据库账号查询接口；凭据只保留在内存。
- 本地 CSV / HDF5 catalog 的散点图、Hexbin、直方图与 PNG/PDF/SVG 导出。
- 查询数据导出包含运行、快照、单位与筛选来源说明。

下载 `SnapshotExplorer.exe` 后直接运行，无需安装 Python。

已验证：核心自动测试、真实 Tk 窗口绘图检查。在线认证接口经过模拟响应测试，尚未使用真实 TNG/EAGLE 账号进行端到端验证。EAGLE 端点可达性取决于官方服务；失败时可从官方网页导出 CSV 后本地绘图。

在线前 N 个最高恒星质量对象为有限样本，不能用于总体 SFRF/质量函数。模拟数据按各项目条款使用并引用；Release 不包含原始模拟数据库。
