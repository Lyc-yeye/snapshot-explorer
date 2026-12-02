# Snapshot Explorer v0.3.0

下载 Release 中对应 Windows、macOS Apple Silicon、macOS Intel 或 Linux x86-64 的包，解压运行，无需安装 Python。macOS 包未经过 Apple 公证；Linux 需要图形桌面和 glibc 2.35+。右上角可切换中文 / English，也可用 `--lang en` 启动英文界面。[完整英文说明](QUICK_START_EN.md)。原始工具由 Lyc-yeye 手工编写，后续扩展由作者与 OpenAI Codex 协作开发。

## 官网数据查询

- TNG：注册自己的账号，在用户设置查看 API key；在“账号与在线查询”输入 key，获取模拟列表、快照，再选择所需 X/Y 参数。
- TNG 默认按字段下载：每个不同字段一次请求，返回整个快照的对应列，不逐个遍历星系详情。总质量按官网 h 转为 Msun；SFR 保留 Msun/yr。恒星/气体质量可能来自同一个六分量字段，因此整字段包含其他粒子类型的分量。
- TNG“官网直接绘图”：仅请求官网生成的图片，不下载每个星系。这个模式没有本地数值坐标，叠加观测请改用字段下载模式。
- TNG 的 API 会跳转到官方数据节点签名 URL；程序只允许已核实的 HTTPS 官方数据域名，并在跨域前移除 API-key/认证头。
- EAGLE：输入自己的数据库账号，默认 HTTPS 入口为 `https://virgodb.cosma.dur.ac.uk:8443/Eagle/`。点击“从官网读取字段”，选择参数后查询。
- EAGLE 默认取恒星质量最高的前 N 项；需要数密度统计时勾选“完整快照”，此时不设 TOP 截断，并排除 Spurious 对象。
- 底部显示任务进度，可以取消。取消会停止后续请求和当前数据接收；若服务器尚未返回响应，须等待当前响应或超时，不会把半份数据拿来绘图。

凭据只在当前会话中使用。可用“从本地私密文件载入凭据”读入本机 TXT/JSON；不要将这些文件放进仓库或发到 Issue。EXE 没有附带任何账号、cookie、API key 或原始模拟 catalog。

## 用自己的 Excel / CSV

支持 `.xlsx`、CSV、TSV、HDF5。旧 `.xls` 请先另存为 `.xlsx`。Excel 可选工作表，首行必须是非空且不重复的列名。公式列须先在 Excel 中计算并保存，否则未缓存的公式结果可能为空。

“载入 Excel / CSV / HDF5”设置主要数据；“叠加观测 Excel / CSV”可反复添加不同研究的数据，在列映射窗口设置：

- X、Y 数值列；数据集图例名称。
- X/Y 下、上误差列，数值为非负的误差长度，不是上下界坐标。只选一侧时视为输入坐标中的对称误差；坐标转换后会精确转换两侧边界。
- 可选图例分组列，如不同文献、红移或样本；最多 30 组。
- 可选逐点标签列，如对象名或编号；最多标注 200 个点。
- 颜色、marker、是否连线；可移除已添加的观测。

`examples/observation_overlay_demo.csv` 是纯合成的操作示例，不是实际观测文献或科学结果。可将同样的列放进 Excel。

## SFMS

X 选择恒星质量，Y 选择 SFR，然后选择 SFMS。

1. 如果列里已经是 log10(M/Msun)、log10(SFR/[Msun/yr])，分别勾选“X/Y 已是 log10”；否则输入原始量到物理单位的乘数。
2. 选择质量 bin 宽度和每 bin 最小数量；可选固定 log10(sSFR/yr^-1) 下限。默认不自动施加星形成筛选，曲线明确标注 no SF cut。
3. 显示每个质量 bin 的 log SFR 中位数及 16–84 百分位。阴影是对象分布范围，不是中位数的置信区间。
4. 对数统计排除非正 SFR/质量，原始导出仍保留零值。

## SFRF / 恒星质量函数

SFRF 使用 Y 中的 SFR 列，恒星质量函数使用 X 中的恒星质量列。

输入共动体积 cMpc³ 和 dex bin 宽度，确认数据覆盖所声明的完整体积。已知的在线 TOP N 预览会被程序拒绝用于数密度统计。TNG 官方盒长 / h 和 EAGLE 运行盒长会自动填入体积；自有数据的体积、权重及完备性须自行核实。

计算 `phi = N / (V × bin_width_dex)`，误差条为 `sqrt(N)/(V × bin_width_dex)` 的 Poisson 近似；低计数并非精确置信区间。输出 CSV 保留零计数 bin，显示时不把零数密度放到对数轴。

完整体积覆盖不等于质量/SFR 分辨率完备，也不等于观测样本完备。本版本不自动做 1/Vmax 加权、完备性修正、IMF/孔径/SFR 时间尺度统一或宇宙方差估计。若需要这些修正，先完成相应科学处理再导入结果/叠加数据。

## 观测值已取对数时怎么叠加

- SFMS 图的坐标本身是 log10 数值。Excel 中若已是 logM、logSFR，转换选 `as plotted`；若仍是原始 M、SFR，选 `linear to log10`。
- SFRF / 质量函数：横坐标为 log10 数值，纵坐标数据是线性 phi、使用对数刻度显示。若 Excel 保存 log_phi，Y 转换选 `log10 to linear`；若已是 phi，选 `as plotted`。
- 普通散点图的 log X / log Y 仅改变轴刻度，不改变原始数据。Excel 若存 log10 值，需要选择 `log10 to linear`，才能与原始物理量对齐。

图下方工具栏可保存 PNG/PDF/SVG；“导出统计结果”同时输出每个 bin 的数值及来源/单位/筛选/观测列映射 JSON。请在科研使用前核对模拟与观测的单位、h、IMF、孔径、SFR 定义、红移和样本选择。
