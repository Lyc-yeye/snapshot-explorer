跨平台双语预览版 v0.3.0：

- 新增 macOS Apple Silicon、macOS Intel 与 Linux x86-64 原生包，保留 Windows x86-64。
- 增加中文 / English 界面切换与英文帮助；切换不清空数据或当前会话凭据。
- 捆绑 Noto 中文字体及许可，适配各系统字体；对应平台原生执行核心测试、双语界面和打包后自检。
- macOS 包未 Apple 公证；Linux 需要图形桌面，目标为 glibc 2.35+ / Ubuntu 22.04+。

**原作者与 AI 协作说明**：原始 `snapshot tool_tng_eagle_simba.exe` 由 **Lyc-yeye** 逐步手工编写；本次后续扩展版本由作者与 **OpenAI Codex** 协作完成，AI 辅助了代码扩展、公开元数据整理、绘图界面、测试打包和文档。原始手写 EXE 不属于本次 AI 辅助开发范围。

- TNG 改为按所选字段读取完整快照；增加官网直接出图，修正官方签名下载跳转处理，跨域前移除 API-key。
- EAGLE 更新到实际验证通过的 HTTPS 入口，支持官网字段结构、参数选择和完整快照查询。
- 增加任务进度、取消、Excel 工作表导入、多份观测叠加、误差棒、图例分组和点标签。
- 增加 SFMS、SFRF、恒星质量函数与统计 CSV/来源导出；明确 log10/原始值、体积、单位和样本完整性。
- 保留 27 个 TNG/Illustris/TNG-Cluster 运行的 2914 条快照记录和 EAGLE/SIMBA 时间表。

下载对应系统和 CPU 架构的包，解压运行，无需安装 Python。英文帮助见 QUICK_START_EN.md；程序右上角可选 English。

已实测 TNG 登录/查询/空结果、官网绘图及 TNG100-3 完整快照按列读取；EAGLE 登录/查询/空结果/错误登录、字段结构、较小完整快照的三种统计图。每位用户的权限和服务可达性仍由官网决定。真实账号仅在本机使用，不含在源码、EXE、ZIP 或日志中。

完整体积不等于分辨率完备；不自动处理观测权重、完备性修正、宇宙方差、IMF、孔径或 SFR 时间尺度。SFMS 百分位是群体散布，Poisson 误差为 sqrt(N) 近似。操作步骤与科学口径见 QUICK_START.md。Release 不包含原始模拟数据库。
