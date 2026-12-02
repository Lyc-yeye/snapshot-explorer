"""In-memory UI language switching; data, labels and credentials are untouched."""
import re
import tkinter as tk
from tkinter import messagebox as native_messages
from types import SimpleNamespace
import weakref

LANGUAGE='zh'
_variables=weakref.WeakValueDictionary()
EN={
 '宇宙学模拟查询与绘图':'Cosmological simulation browser and plotting',
 '离线模式：浏览公开快照表，或载入本地 catalog 绘图。':'Offline: browse snapshot metadata or load a local catalog.',
 '快照与目录':'Snapshots & catalogs','账号与在线查询':'Accounts & queries','绘图工作台':'Plotting workspace','数据来源与使用说明':'Sources & help',
 '官方数据直连 · 本地分析':'Official data access · Local analysis','取消任务':'Cancel task','模拟 / 分辨率':'Simulation / resolution','目标 z':'Target z',
 '寻找最近快照':'Find nearest snapshot','打开官方 Catalog / 数据入口':'Official catalog / data portal','打开官方粒子快照入口':'Official particle snapshots',
 '导出快照表 CSV':'Export snapshot CSV','官方字段与单位说明':'Official fields & units',
 '凭据只在本机当前会话内使用；不保存密码、密钥或 cookie。关闭程序后重新输入。':'Credentials remain in this session only. Passwords, keys and cookies are not saved.',
 'IllustrisTNG / Illustris · 官方 API key':'IllustrisTNG / Illustris · Personal API key','EAGLE · 数据库账号':'EAGLE · Database account',
 '获取模拟列表':'List simulations','获取全部快照':'List snapshots','读取所选字段 → 绘图':'Read selected fields → Plot','所需 X / Y 参数':'Requested X / Y fields',
 '官网直接绘图（单次请求）':'Server-side plot (one request)','字段模式：每个所需字段一次请求，不逐个遍历星系。':'Field mode: one request per field, not per galaxy.',
 '用户名':'Username','密码':'Password','HTTPS 入口':'HTTPS endpoint','读取星系样本 → 绘图':'Read galaxy sample → Plot','完整快照（统计用）':'Full snapshot (statistics)',
 '查询参数':'Query fields','从官网读取字段':'Fetch official fields',
 '完整快照不设 TOP 截断，数密度仍需核对质量完备性；凭据只发给官网 HTTPS 服务。':'Full snapshots have no TOP truncation. Check mass completeness before density estimates. Credentials go only to official HTTPS services.',
 'EAGLE 预览条数（1–10000）':'EAGLE preview rows (1–10000)','清空所有凭据':'Clear credentials','从本地私密文件载入凭据':'Load local credential file',
 'TNG 字段下载返回完整快照的所选列；EAGLE 默认仅取前 N 项，勾选完整快照后才解除截断。':'TNG returns selected columns for the full snapshot. EAGLE previews are limited to N rows unless Full snapshot is selected.',
 '输入框凭据已清空；已开始的网络请求会完成。':'Credential fields cleared. An already-started request may still finish.',
 '凭据已载入当前会话；不会写入项目、日志或导出数据。':'Credentials loaded into this session; excluded from project files, logs and exports.',
 '载入失败':'Load failed','无法解析私密凭据文件；请检查格式。':'Unable to parse the credential file. Check its format.',
 '正在查询':'Query running','请等待当前任务完成。':'Please wait for the current task to finish.',
 '正在读取官方服务/本地文件，请稍候……':'Reading the official service / local file…',
 '正在取消；等待当前网络响应结束，不再开始下一项请求。':'Cancelling: waiting for the current response; no further requests will start.',
 '任务已取消，未完成数据已丢弃。':'Task cancelled. Incomplete data discarded.',
 '操作失败；可以检查输入并重试。':'Operation failed. Check the input and retry.','操作失败':'Operation failed',
 '读取失败，请检查文件格式、字段或网络。':'Read failed. Check the file format, fields or network.','处理失败':'Processing failed',
 '输入错误':'Invalid input','保存失败':'Save failed','请检查目标路径和权限。':'Check the destination path and permissions.',
 '快照表已导出。来源见程序说明页。':'Snapshot table exported. Sources are listed in Help.',
 'TNG API（当前会话）':'TNG API (current session)','实时快照列表；属性由官方服务返回':'Live snapshot list; properties supplied by the official service',
 '该模拟未返回快照。':'No snapshots were returned for this simulation.','官网没有返回字段。':'The service returned no fields.',
 '该快照/筛选未返回对象。':'No objects were returned for this snapshot / selection.',
 'TNG 官方参数图':'TNG server-side plot','官网图由服务器直接生成；观测叠加请使用字段模式。':'The server generates this image. Use field mode to overlay observations.',
 '官网直接绘图':'Generate server plot',
 '官网图已返回。若要叠加观测，请改用字段下载模式获取数值坐标。':'Server plot received. To overlay observations, download the numerical fields instead.',
 '载入 Excel / CSV / HDF5':'Load Excel / CSV / HDF5','导出查询 CSV + 来源 JSON':'Export data CSV + source JSON','导出统计结果':'Export statistics','画图':'Plot',
 'SFMS / SFRF / 质量函数：X 选质量，Y 选 SFR；统计使用物理单位':'SFMS / SFRF / mass function: X = stellar mass, Y = SFR; use physical units',
 'X 已是 log10':'X is already log10','Y 已是 log10':'Y is already log10','质量→Msun 系数':'Mass → Msun factor','SFR→Msun/yr 系数':'SFR → Msun/yr factor',
 'SFMS 每 bin 最少数':'SFMS min. count / bin','可选 log sSFR >':'Optional log sSFR >','体积 [cMpc³]':'Volume [cMpc³]','确认完整体积样本':'Confirm full-volume sample',
 '叠加观测 Excel / CSV':'Overlay observed Excel / CSV','移除选中观测':'Remove selected overlay',
 '可映射误差棒、图例分组和逐点标签；坐标转换需明确选择。':'Map errors, legend groups and point labels; choose coordinate conversions explicitly.',
 '选择本地文件，或使用自己的账号读取在线样本。HDF5 显示完整字段路径；数值使用原生单位。':'Load a local file or query using your account. HDF5 fields retain full paths and native units.',
 '选择 Excel 工作表':'Select Excel worksheet','选择保存数据的工作表（首行须为列名）':'Choose the data worksheet; the first row must contain column names.','载入':'Load',
 '需要数值坐标':'Numerical coordinates required','官网图是图片。请先载入数值数据并画图，再叠加观测。':'The server result is an image. Load numerical data and plot it before adding observations.',
 '观测表中没有数值列。':'The observation table contains no numerical columns.','观测列映射与标签':'Observation columns & labels',
 '误差列填非负误差长度；原始值/log10 的转换与当前图坐标须匹配。':'Errors must be nonnegative lengths, not bounds. Match linear/log10 conversions to the current plot.',
 'X 列':'X column','Y 列':'Y column','X 下误差':'X lower error','X 上误差':'X upper error','Y 下误差':'Y lower error','Y 上误差':'Y upper error',
 '图例分组列':'Legend group column','逐点标签列':'Point-label column','X 坐标转换':'X conversion','Y 坐标转换':'Y conversion',
 '图例名称':'Legend label','颜色 / marker':'Color / marker','连线':'Connect points','加入当前图':'Add to plot',
 '未找到数值字段。':'No numerical fields found.','绘图失败':'Plot failed','请先载入数据。':'Load data first.','X 无有效数据。':'X has no valid values.',
 '此统计图的 X 必须选择恒星质量字段。请先读取对应参数。':'X must be stellar mass for this statistic. Read that field first.',
 '此统计图的 Y 必须选择 SFR 字段。请先读取对应参数。':'Y must be SFR for this statistic. Read that field first.',
 '尚无统计':'No statistics yet','请先绘制 SFMS、SFRF 或质量函数。':'Plot SFMS, SFRF or a mass function first.',
 '已导出统计数值和处理口径说明。':'Statistics and processing metadata exported.',
 '官网图片':'Server image','此模式只返回图片，不能导出原始数值。请改用字段模式。':'This mode returns an image, not numerical data. Use field mode to export values.',
 '没有数据':'No data','字段长度不同':'Unequal column lengths','HDF5 含不同对象类型，请先裁剪成等长 catalog。':'HDF5 contains different object populations. Select an equal-length catalog first.',
 '已导出数值表及来源 JSON；凭据不在导出内容中。':'Data and source JSON exported. Credentials are excluded.',
 '任务已取消；未完成的数据不会用于绘图。':'Task cancelled. Incomplete data will not be plotted.',
 '拒绝向非官方 API 地址发送密钥。':'Refusing to send a key to a non-official API address.','请先输入自己的 TNG API key。':'Enter your own TNG API key first.',
 '无效模拟名称。':'Invalid simulation name.','请选择支持的参数。':'Select supported fields.',
 '无法核实官方盒长和 h，停止自动单位换算。':'Official box size / h could not be verified; automatic unit conversion stopped.',
 '官方字段长度不一致，不能按对象对齐。':'Official field lengths differ; objects cannot be aligned.',
 '不支持的官网绘图参数。':'Unsupported server-plot quantity.','请先输入 API key。':'Enter an API key first.','请选择受支持的 EAGLE 模拟。':'Select a supported EAGLE run.',
 '无效字段名。':'Invalid field name.','EAGLE 查询未成功，请检查账号、表名和服务状态。':'EAGLE query failed. Check the account, table and service status.',
 'EAGLE 返回缺少字段定义。':'EAGLE response lacks field definitions.','EAGLE 只接受官方域名下的 HTTPS /Eagle/ 地址。':'Only official EAGLE HTTPS /Eagle/ endpoints are accepted.',
 '请输入自己的 EAGLE 用户名与密码。':'Enter your own EAGLE username and password.','不支持的模拟。':'Unsupported simulation.',
 '只接受官方 EAGLE HTTPS 地址。':'Only official EAGLE HTTPS endpoints are accepted.','请输入自己的数据库账号。':'Enter your own database credentials.',
 '无法读取官方字段列表。':'Unable to read the official field list.','CSV 超过 128 MiB，请先裁剪所需字段。':'The table exceeds 128 MiB. Select the necessary fields first.',
 'X/Y 字段长度不同，请选择同一对象类型的字段。':'X/Y lengths differ. Choose fields from the same object population.',
 '筛选后无有效数据；对数坐标要求数值大于零。':'No valid data after filtering; logarithmic axes require positive values.',
 '红移必须是非负有限数。':'Redshift must be finite and nonnegative.','官网重定向次数过多，请稍后重试。':'Too many official redirects. Retry later.',
 '连接失败或超时，请检查网络与官方服务状态。':'Connection failed or timed out. Check the network and official service.',
 '官方 API 未返回 JSON。':'The official API did not return JSON.','EAGLE 返回字段数量不一致。':'EAGLE returned inconsistent column counts.',
 '没有找到可绘图的一维数值字段（每列最多 200 万行）。':'No plottable 1-D numerical fields found (maximum 2 million rows per column).',
 '首行必须包含非空且不重复的列名。':'The first row must contain nonempty, unique column names.',
 '重定向缺少有效目标地址。':'Redirect lacks a valid destination.','拒绝向其他站点或非 HTTPS 地址转发凭据。':'Refusing to forward credentials to another site or a non-HTTPS address.',
 '认证失败或无访问权限，请检查自己的账号/API key。':'Authentication failed or access denied. Check your account / API key.',
 '请求过多，请稍后重试。':'Too many requests. Retry later.','响应超过大小上限，请缩小查询或使用官方直接绘图。':'Response exceeds the size limit. Reduce the query or use server-side plotting.',
 '官方字段文件的结构与预期不符。':'Unexpected official field-file structure.','EAGLE 返回包含非数值或错误信息。':'EAGLE returned nonnumeric data or an error.',
 '表格为空。':'The table is empty.','表格超过 200 万行。':'The table exceeds 2 million rows.','接收字节':'Bytes received',
 '数值列合计超过 256 MiB，请先裁剪所需字段。':'Numerical columns exceed 256 MiB in total. Select only the necessary fields.',
 '单位换算系数必须为正有限数。':'Unit conversion factors must be finite and positive.','bin 宽度须在 0.02–2 dex 之间。':'Bin width must be between 0.02 and 2 dex.',
 '没有可用的正值/对数值。':'No valid positive / logarithmic values.','分箱数过多，请检查数值与单位。':'Too many bins. Check the values and units.',
 '质量与 SFR 列长度不同。':'Mass and SFR columns have different lengths.','筛选后没有可用对象。':'No objects remain after selection.',
 '每 bin 最小数量必须大于零。':'Minimum count per bin must be positive.','所有 bin 均少于最小数量，请调宽 bin 或调低最小数量。':'Every bin is below the minimum count. Widen bins or reduce the minimum.',
 '数密度需要完整体积样本，不能使用截断的前 N 项样本。':'Number densities require a complete volume sample, not a truncated top-N preview.',
 '请输入正的共动体积 [cMpc³]。':'Enter a positive comoving volume [cMpc³].','sSFR 阈值必须有限。':'The sSFR threshold must be finite.',
 '观测 X、Y 列长度不一致。':'Observation X/Y columns have different lengths.','观测数据在所选坐标下无有效点。':'No valid observation points in the selected coordinates.',
 '图例分组超过 30 个，请不要将每个对象的 ID 设为分组。':'More than 30 legend groups. Do not use a unique object ID as a group.',
 '误差列应填写非负误差长度，不是上下界坐标。':'Error columns must contain nonnegative lengths, not lower/upper coordinates.',
 '逐点标注最多 200 个点，请改用图例分组或减少数据。':'At most 200 points can be annotated. Use legend groups or reduce the data.',
 '官方公开网页快照表，采集于 ':'Official public snapshot table, retrieved ',
 '；红移/时间为网页显示精度。实际数据访问需要本人账号。':'; redshifts/times use website precision. Data access requires your own account.',
 'EAGLE 标准 29 输出时刻，z 为近似表值；实际可用表/粒子文件以账号权限与官方目录为准。':'EAGLE standard 29 output epochs; approximate redshifts. Tables / particle files depend on the official release and your permissions.',
 '官方 outputs.txt 时间表（含初始化输出 000）；不代表每个运行每个输出均可下载，以对应目录文件为准。SIMBA 公共目录无需账号。':'Official outputs.txt schedule, including initial output 000. Availability varies by run; check its directory. Public SIMBA directories need no account.',
 '  |  来源：':'  |  Source: ','最近快照 ':'Nearest snapshot ', '；超出表格范围时返回边界快照。':'; values outside the table return the nearest boundary snapshot.',
 '官方 API 返回 ':'Official API returned ',' 个可访问模拟。':' accessible simulations.','已加载 ':'Loaded ',' 个实时快照，可在快照页查询。':' live snapshots; browse them in Snapshots.',
 '官网确认 ':'Official schema contains ',' 个字段；请选择数值型字段。':' fields; select numerical columns.',
 '已载入 ':'Loaded ',' 个数值字段。按“画图”生成图像，工具栏保存 PNG/PDF/SVG。':' numerical fields. Click Plot; save PNG/PDF/SVG with the toolbar.',
 ' 个对象/bin；排除 ':' objects/bins; filtered ',' 个无效/未通过筛选值；叠加 ':' invalid/unselected values; overlaid ',
 ' 个观测点。单位、孔径与样本选择须核对。':' observed points. Check units, apertures and sample selection.',
 '官方服务返回 HTTP ':'Official service returned HTTP ','数值必须在 ':'Value must be between ',' 之间。':'.','字段 ':'Field ',
}


def translate(text):
    text=str(text)
    if LANGUAGE!='en':return text
    if text in EN:return EN[text]
    for original,english in sorted(EN.items(),key=lambda item:len(item[0]),reverse=True):
        if original in text:text=text.replace(original,english)
    return text.replace('，',', ').replace('；','; ').replace('。','.')


def set_language(language):
    global LANGUAGE
    LANGUAGE='en' if language=='en' else 'zh'
    for variable in list(_variables.values()):variable.refresh()


class DisplayVar(tk.StringVar):
    def __init__(self,*args,value='',**kwargs):
        self.original=value
        super().__init__(*args,value=translate(value),**kwargs)
        _variables[id(self)]=self
    def set(self,value):
        self.original=value
        super().set(translate(value))
    def refresh(self):super().set(translate(self.original))


messagebox=SimpleNamespace(
    showerror=lambda title,message,**kw:native_messages.showerror(translate(title),translate(message),**kw),
    showinfo=lambda title,message,**kw:native_messages.showinfo(translate(title),translate(message),**kw),
)
