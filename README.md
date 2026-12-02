# Snapshot Explorer

Windows 宇宙学模拟快照查询与绘图工具：IllustrisTNG / Illustris、EAGLE、SIMBA。

- 离线查快照、红移与最近输出，浏览官方目录，导出快照表。
- TNG API key / EAGLE 数据库账号查询有限星系样本，凭据只保留在当前会话。
- 读取本地 CSV / HDF5 catalog，绘制散点、Hexbin、直方图，保存 PNG / PDF / SVG。
- 数据原生单位、样本选择和来源可追溯；不包含原始模拟数据和任何账号。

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
python -m PyInstaller --clean --noconfirm --onefile --windowed --name SnapshotExplorer --add-data "catalog.json;." --add-data "USAGE_AND_DATA.md;." --add-data "THIRD_PARTY_NOTICES.md;." --add-data "THIRD_PARTY_LICENSES;THIRD_PARTY_LICENSES" --collect-all matplotlib app.py
```

输出在 `dist/SnapshotExplorer.exe`。GitHub Actions 同样构建 Windows EXE，供下载。
可用 `SnapshotExplorer.exe --self-test <绝对报告路径>` 验证打包后的 Tk、绘图、HDF5 与 HTTPS CA 文件。
第三方软件许可见 [Third-party notices](THIRD_PARTY_NOTICES.md) 与 `THIRD_PARTY_LICENSES/`；升级依赖时应同步更新许可副本。

## 使用边界

无账号可查询公开快照元数据与目录入口；TNG/EAGLE catalog 内容仍需本人账号。
离线内置官方公开页面列出的 27 个 TNG/Illustris/TNG-Cluster 运行，共 2914 条快照记录；账号页可获取当前账号全部可访问模拟。
运行 `python update_metadata.py` 可从官方公开网页更新快照索引，不需要 API key。
SIMBA 使用公共文件目录，不假设存在与 TNG 一样的账户 API。
EAGLE HTTPS 端点可能迁移或不可达，无法访问时从官方网页导出 CSV 后本地绘图。
在线读取的是按恒星质量降序截取的有限样本，不能直接当作总体统计样本。
没有真实账号的认证链路目前只经过模拟响应测试，未宣称通过真实账号端到端验证。

详见 [数据使用与引用说明](USAGE_AND_DATA.md)。本程序不代表任何模拟项目官方；本项目代码许可不覆盖第三方模拟数据。
