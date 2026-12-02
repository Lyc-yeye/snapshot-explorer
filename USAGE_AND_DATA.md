# Snapshot Explorer：数据来源与使用说明

本工具是独立的本地桌面客户端，不代表模拟项目官方。

## 无账号模式
可查询内置快照编号、红移、最近红移快照、官方数据入口并导出快照表。
TNG/Illustris 内置网页表来自官方公开页面列出的 27 个运行（含 TNG-Cluster、不同分辨率与 Dark 版本），共 2914 条快照记录，采集于 2026-12-02。
EAGLE 标准 29 个输出时刻来自数据发布文献，红移为近似值。
SIMBA 包含官方页面列出的 8 个运行和 outputs.txt 的 152 项时间表；000 是初始化时刻。
时间表中的某一项不保证对应粒子文件或 catalog 已公开，须检查实际目录。
没有账号不代表能直接读取 TNG/EAGLE 的 catalog 内容；这些服务仍要求本人注册。

## 有账号模式
TNG 使用 API key（从自己账号的用户设置获取），不是网页登录密码。
点击获取模拟列表 → 选择运行 → 获取全部快照 → 选择 snapshot 与 X/Y 参数 → 按字段读取完整快照。不逐个遍历星系详情。
也可以点击官网直接绘图，由服务器返回图片；需要叠加观测时使用字段模式获取数值数据。
EAGLE 使用本人数据库用户名和密码，仅接受官方域名 HTTPS 服务。
当前已核实入口为 https://virgodb.cosma.dur.ac.uk:8443/Eagle/ 。支持从官网读取数值字段；可读取前 N 项预览或完整快照。
EAGLE 入口迁移或不可达时，从官方数据库网页导出 CSV 后在本工具绘图。
程序不会降级到 HTTP 发送密码，不保存密码/API key/cookie，也没有云端代理。
SIMBA 不使用 TNG/EAGLE 账号；从官方公共目录取得 CAESAR catalog 后本地载入。

## 画图与科学解释
支持 Excel .xlsx、CSV、TSV 与 HDF5；Excel 可选工作表。HDF5 字段显示完整路径，最多 200 万行/列；TNG 直接字段下载不受此本地导入行数限制。
可选择 X/Y、线性/对数坐标、散点图、二维计数图或直方图。
Matplotlib 工具栏可缩放、移动和保存 PNG、PDF、SVG。
数值保留原生单位，不自动跨模拟统一口径。请先核对 h、孔径、质量定义和 SFR 时间尺度。
TNG mass_stars 为 10^10 Msun/h；若要换成 Msun，需要乘 10^10 并除以该运行的 h。
TNG mass_log_msun 是总 subhalo 质量的对数，不是恒星质量。
EAGLE MassType_Star 为 Msun，StarFormationRate 为 Msun/yr。
EAGLE 的前 N 项预览不能用于总体 SFRF/质量函数；TNG 字段模式与 EAGLE 完整快照模式可用于明确体积的计数，但仍须核对分辨率完备性。
SFMS 显示质量 bin 内 log SFR 的中位数及 16–84 百分位；默认不做星形成筛选，可指定固定 sSFR 阈值。SFRF/质量函数为 N/(V Δdex)，附 sqrt(N) Poisson 近似误差。
Excel/CSV 可叠加观测、误差棒、图例分组与点标签；必须明确原始值与 log10 值的坐标转换。详见仓库 QUICK_START.md。
对数坐标排除非正值；绘图会报告排除数量；原始导出数据保留这些值。
导出在线样本时会附带来源 JSON，包含运行、快照、筛选、单位、查询，但不含凭据。
散点图最多显示 100,000 点；十六进制计数图和导出使用所有已载入有效对象。

## 发布与数据权利核查（2026-12-02）
公开自己有权发布的客户端代码与本工具构建产物，是当前可行的发布范围。
GitHub 要求上传者拥有内容权利并遵守第三方许可：
https://docs.github.com/en/site-policy/github-terms/github-terms-of-service
官方提供程序化接口，支持以自己的账号查询、提取和绘图：
https://www.tng-project.org/data/docs/api/
https://astro.dur.ac.uk/ICC/Eagle/database.php
https://virgodb.dur.ac.uk/
http://simba.roe.ac.uk/
这并不构成对任意原始数据再分发的授权；本仓库只附少量事实性快照索引与来源，不分发粒子快照或星系 catalog，不分享账号。
EAGLE/VirgoDB 说明各数据库有各自使用/致谢条件；实际使用须遵守登录后 credits/acknowledgments。
本次没有确认覆盖全部项目/数据产品的统一再分发许可，不应据此宣称“所有数据库都可以开源”。
若将来准备在 GitHub 镜像原始数据或商用服务，需要另行核对对应数据产品的明确许可。

## 引用
TNG：Nelson et al. 2019 数据发布论文及所使用模拟的 introductory papers；补充数据需附对应文献。
https://www.tng-project.org/data/docs/background/
EAGLE：Schaye et al. 2015、Crain et al. 2015、McAlpine et al. 2016（catalog）；粒子数据另见官网链接的 particle data release paper。
https://arxiv.org/abs/1510.01320
https://astro.dur.ac.uk/ICC/Eagle/database.php
SIMBA：Davé et al. 2019；SIMBA-C 或反馈变体需额外引用对应发布文献。
http://simba.roe.ac.uk/

程序代码许可与第三方数据权利分开。本项目未复制/打包 eagleSqlTools（GPL-3.0）代码；使用独立实现的只读查询。

## 原作者与 AI 协作
原始 snapshot tool_tng_eagle_simba.exe 由 Lyc-yeye 逐步手工编写；本次后续扩展由作者与 OpenAI Codex 协作完成。AI 辅助实现、公开元数据整理、绘图、测试打包与文档。原始手写 EXE 不属于本次 AI 辅助开发范围。
