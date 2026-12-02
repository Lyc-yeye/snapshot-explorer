# Snapshot Explorer

Windows / macOS / Linux 宇宙学模拟快照查询与绘图工具：IllustrisTNG / Illustris、EAGLE、SIMBA。

[English guide](QUICK_START_EN.md) · 程序右上角可切换中文 / English，数据和当前会话凭据保持不变。

- 离线查快照、红移与最近输出，浏览官方目录，导出快照表。
- TNG 按所选字段读取完整快照，或请求官网直接绘图；EAGLE 参数查询支持完整快照和小样本预览，凭据只保留在当前会话。
- 导入 Excel / CSV / TSV / HDF5，绘制散点、Hexbin、直方图、SFMS、SFRF、恒星质量函数，保存 PNG / PDF / SVG。
- 叠加多份观测表，映射列、误差棒、图例分组、逐点标签和坐标转换；支持任务进度与取消。
- 数据原生单位、样本选择和来源可追溯；不包含原始模拟数据和任何账号。

## 原作者与 AI 协作说明

原始 `snapshot tool_tng_eagle_simba.exe` 由项目作者 **Lyc-yeye** 逐步手工编写完成。原工具的构思、初始功能与手写实现属于作者的原创工作。

本仓库为后续扩展版本，由作者与 **OpenAI Codex** 协作完成。AI 辅助了后续版本的代码实现、公开快照元数据整理、界面与绘图功能扩展、测试和打包、文档编写。原始手写 EXE 不应被描述为 AI 生成；AI 辅助范围限于本次后续扩展工作。功能需求、研究使用和后续维护由作者主导；科学结果仍需使用者独立核验。

## 下载安装

| 系统 | 下载包 | 启动方式 |
|---|---|---|
| Windows x86-64 | `SnapshotExplorer-Windows-x86_64.zip` | 解压后运行 EXE |
| macOS Apple Silicon | `SnapshotExplorer-macOS-arm64.zip` | 解压后将 `.app` 放入 Applications |
| macOS Intel | `SnapshotExplorer-macOS-x86_64.zip` | 解压后将 `.app` 放入 Applications |
| Linux x86-64 | `SnapshotExplorer-Linux-x86_64.tar.gz` | 解压，进入文件夹后运行 `./SnapshotExplorer` |

macOS 在 macOS 15 原生构建并验证；包未经过 Apple 公证。Linux 以 Ubuntu 22.04 / glibc 2.35+ 为目标，需要图形桌面（X11/XWayland）。所有包均附中英文说明及第三方许可，不附账号。

1. 在 [Releases](https://github.com/Lyc-yeye/snapshot-explorer/releases) 下载对应系统和 CPU 架构的包，解压运行，无需安装 Python。右上角选择 English 即可使用英文界面。
2. **查快照**：进入“快照与目录”，选择模拟，输入目标红移 z，点击“寻找最近快照”。目录按钮会打开对应官方页面。
3. **本地画图**：进入“绘图工作台”→“载入 Excel / CSV / HDF5”，选择 X、Y 字段及图形类型，再点击“画图”；用下方工具栏保存图片。多份观测用“叠加观测 Excel / CSV”逐个添加并设置 label。
4. **TNG**：输入自己的 API key → 获取模拟列表 → 选择模拟 → 获取全部快照 → 回到账号页输入 Snapshot 编号 → 选择参数 → 读取所选字段。也可以让官网单次请求直接出图。
5. **EAGLE**：输入自己的数据库用户名、密码，选择模拟和 Snapshot；可从官网获取字段列表。默认读取前 N 项预览，完整统计时勾选“完整快照”。

完整操作与科学口径见 [快速使用说明](QUICK_START.md)。真实账号只用于本机验证，从不随仓库或 EXE 发布。请勿将密码/API key 写入 Issue、截图或提交文件。

## 运行

安装 Python 3.11 或更高版本（需要 tkinter），然后：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## 验证与打包

```powershell
python -m unittest discover -s tests -v
python -m pip install pyinstaller
python -m PyInstaller --clean --noconfirm --onefile --windowed --name SnapshotExplorer --add-data "catalog.json;." --add-data "USAGE_AND_DATA.md;." --add-data "QUICK_START.md;." --add-data "examples;examples" --add-data "THIRD_PARTY_NOTICES.md;." --add-data "THIRD_PARTY_LICENSES;THIRD_PARTY_LICENSES" --exclude-module lxml --collect-all matplotlib app.py
```

以上命令用于 Windows 手动打包。跨平台自动打包执行 `python build_app.py`，Linux 的无显示器 CI 使用 `xvfb-run -a python build_app.py`。它会下载固定版本的 Noto 中文字体、收集依赖许可、原生打包、运行双语界面自检并生成 `bundle/` 中的归档和 SHA256 文件。
可用 `SnapshotExplorer.exe --self-test <绝对报告路径>` 验证打包后的 Tk、绘图、HDF5 与 HTTPS CA 文件。
可以用 `--lang en` 直接启动英文界面；其他系统的可执行文件接受相同参数。
第三方软件许可见 [Third-party notices](THIRD_PARTY_NOTICES.md) 与 `THIRD_PARTY_LICENSES/`；升级依赖时应同步更新许可副本。

## 使用边界

无账号可查询公开快照元数据与目录入口；TNG/EAGLE catalog 内容仍需本人账号。
离线内置官方公开页面列出的 27 个 TNG/Illustris/TNG-Cluster 运行，共 2914 条快照记录；账号页可获取当前账号全部可访问模拟。
运行 `python update_metadata.py` 可从官方公开网页更新快照索引，不需要 API key。
SIMBA 使用公共文件目录，不假设存在与 TNG 一样的账户 API。
当前已核实的 EAGLE HTTPS 端点为 `https://virgodb.cosma.dur.ac.uk:8443/Eagle/`；以官网当前链接为准。
已实测 TNG 登录、查询、空结果、官网直接绘图、TNG100-3 完整字段读取；EAGLE 登录、参数查询、空结果、错误登录、官网字段结构及较小完整快照的三种统计图。
科学统计以官方原生字段和明确的单位换算为基础；TOP N 预览不能用作体积数密度样本。完整快照不代表质量/SFR 分辨率完备。

详见 [数据使用与引用说明](USAGE_AND_DATA.md)。本程序不代表任何模拟项目官方；本项目代码许可不覆盖第三方模拟数据。
