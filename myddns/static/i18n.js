const I18N_MAP = {
  'Logs': {
    'en': 'Logs',
    'zh-cn': '日志'
  },
  'Save': {
    'en': 'Save',
    'zh-cn': '保存'
  },
  'Config:': {
    'en': 'Config:',
    'zh-cn': '配置切换:'
  },
  'Add': {
    'en': 'Add',
    'zh-cn': '添加'
  },
  'Rename': {
    'en': 'Rename',
    'zh-cn': '重命名'
  },
  'RenameHelp': {
    'en': 'Enter a new name:',
    'zh-cn': '输入新名称：'
  },
  'Delete': {
    'en': 'Delete',
    'zh-cn': '删除'
  },
  'DNS Provider': {
    'en': 'DNS Provider',
    'zh-cn': 'DNS服务商'
  },
  'Create AccessKey': {
    'en': 'Create AccessKey',
    'zh-cn': '创建 AccessKey'
  },
  'Auto': {
    'en': 'Auto',
    'zh-cn': '自动'
  },
  '1s': {
    'en': '1s',
    'zh-cn': '1秒'
  },
  '5s': {
    'en': '5s',
    'zh-cn': '5秒'
  },
  '10s': {
    'en': '10s',
    'zh-cn': '10秒'
  },
  '1m': {
    'en': '1m',
    'zh-cn': '1分钟'
  },
  '2m': {
    'en': '2m',
    'zh-cn': '2分钟'
  },
  '10m': {
    'en': '10m',
    'zh-cn': '10分钟'
  },
  '30m': {
    'en': '30m',
    'zh-cn': '30分钟'
  },
  '1h': {
    'en': '1h',
    'zh-cn': '1小时'
  },
  'ttlHelp': {
    'en': 'You can modify it if the account supports a smaller TTL. The TTL will only be updated when the IP changes',
    'zh-cn': '如账号支持更小的 TTL, 可修改。IP 有变化时才会更新TTL'
  },
  'Enabled': {
    'en': 'Enabled',
    'zh-cn': '是否启用'
  },
  'Get IP method': {
    'en': 'Get IP method',
    'zh-cn': '获取 IP 方式'
  },
  'By api': {
    'en': 'By api',
    'zh-cn': '通过接口获取'
  },
  'By network card': {
    'en': 'By network card',
    'zh-cn': '通过网卡获取'
  },
  'By command': {
    'en': 'By command',
    'zh-cn': '通过命令获取'
  },
  'Expand': {
    'en': 'Expand',
    'zh-cn': '展开'
  },
  'Collapse': {
    'en': 'Collapse',
    'zh-cn': '收起'
  },
  'domainsHelp': {
    'en': `
      Enter one domain per line.
      If the domain is unregistrable, manually separate it into a subdomain and a root domain by using a colon. e.g. <code>www:domain.example.com</code><br />

      Support for custom parameters
    `,
    'zh-cn': `
      每行一个域名。
      如果域名不可注册，请使用冒号手动将其分为子域名和根域名。如 <code>www:domain.example.com</code><br />
      支持自定义参数
    `
  },
  'Regular exp.': {
    'en': 'Regular exp.',
    'zh-cn': '匹配正则表达式'
  },
  'regHelp': {
    'en': 'You can use @1 to specify the first IPv6 address, @2 to specify the second IPv6 address... You can also use regular expressions to match the specified IPv6 address, leave it blank to disable it',
    'zh-cn': '可使用 @1 指定第一个IPv6地址, @2 指定第二个IPv6地址... 也可使用正则表达式匹配指定的IPv6地址, 留空则不启用'
  },
  'Others': {
    'en': 'Others',
    'zh-cn': '其他'
  },
  'Deny from WAN': {
    'en': 'Deny from WAN',
    'zh-cn': '禁止公网访问'
  },
  'NotAllowWanAccessHelp': {
    'en': 'Enable to deny access from the public network',
    'zh-cn': '启用后禁止从公网访问此页面'
  },
  'Username': {
    'en': 'Username',
    'zh-cn': '用户名'
  },
  'accountHelp': {
    'en': 'Username/Password is required',
    'zh-cn': '必须输入用户名/密码'
  },
  'passwordHelp': {
    'en': 'If you need to change the password, please enter it here',
    'zh-cn': '如需修改密码，请在此处输入新密码'
  },
  'Password': {
    'en': 'Password',
    'zh-cn': '密码'
  },
  'WebhookURLHelp': {
    'en': `
      Support variables #{ipv4Addr}, #{ipv4Result},
      #{ipv4Domains}, #{ipv6Addr}, #{ipv6Result}, #{ipv6Domains}, #{timestamp}
    `,
    'zh-cn': `
      支持的变量 #{ipv4Addr}, #{ipv4Result}, #{ipv4Domains}, #{ipv6Addr}, #{ipv6Result}, #{ipv6Domains}, #{timestamp}
    `
  },
  'WebhookRequestBodyHelp': {
    'en': 'If RequestBody is empty, it is a GET request, otherwise it is a POST request. Supported variables are the same as above',
    'zh-cn': '如果 RequestBody 为空, 则为 GET 请求, 否则为 POST 请求。支持的变量同上'
  },
  'WebhookHeadersHelp': {
    'en': 'One header per line, such as: Authorization: Bearer API_KEY',
    'zh-cn': '一行一个Header, 如: Authorization: Bearer API_KEY'
  },
  'Try it': {
    'en': 'Try it',
    'zh-cn': '模拟测试Webhook'
  },
  'Clear': {
    'en': 'Clear',
    'zh-cn': '清空'
  },
  'OK': {
    'en': 'OK',
    'zh-cn': '确定'
  },
  'languageSelectTooltip': {
    'en': 'Select language',
    'zh-cn': '选择语言'
  },
  "Ipv4UrlHelp": {
    'en': "Endpoints are tried in listed order until one returns a valid IPv4 address. Click Probe to check each endpoint.",
    'zh-cn': "按列表顺序依次尝试，取第一个可用的公网 IPv4；点「探测」可逐个验证接口是否可用。"
  },
  "Ipv6UrlHelp": {
    'en': "Endpoints are tried in listed order until one returns a valid IPv6 address. Click Probe to check each endpoint.",
    'zh-cn': "按列表顺序依次尝试，取第一个可用的公网 IPv6；点「探测」可逐个验证接口是否可用。"
  },
  "Ipv4NetInterfaceHelp": {
    'en': "Get IPv4 address through network card",
    'zh-cn': "通过网卡获取IPv4"
  },
  "Ipv6NetInterfaceHelp": {
    'en': "If you do not specify a matching regular expression, the first IPv6 address will be used by default",
    'zh-cn': "如不指定匹配正则表达式，将默认使用第一个 IPv6 地址"
  },
  "Ipv4CmdHelp": {
    'en': "Get IPv4 through command, only use the first matching IPv4 address of standard output(stdout). Such as: ip -4 addr show eth1",
    'zh-cn': `
      通过命令获取IPv4, 仅使用标准输出(stdout)的第一个匹配的 IPv4 地址。如: ip -4 addr show eth1
      
    `
  },
  "Ipv6CmdHelp": {
    'en': "Get IPv6 through command, only use the first matching IPv6 address of standard output(stdout). Such as: ip -6 addr show eth1",
    'zh-cn': `
      通过命令获取IPv6, 仅使用标准输出(stdout)的第一个匹配的 IPv6 地址。如: ip -6 addr show eth1
      
    `
  },
  "NetInterfaceEmptyHelp": {
    'en': '<span style="color: red">No available network card found</span>',
    'zh-cn': '<span style="color: red">没有找到可用的网卡</span>'
  },
  "Http Interface": {
    'en': 'Http Interface',
    'zh-cn': 'HTTP 请求网卡'
  },
  "Default": {
    'en': 'Default',
    'zh-cn': '默认'
  },
  "HttpInterfaceHelp": {
    'en': 'Bind HTTP requests to a specific network interface (similar to curl --interface). Leave empty to use the default.',
    'zh-cn': '发送 HTTP 请求时绑定指定网卡（类似 curl --interface）。留空则使用默认网卡。'
  },
  "Login": {
    'en': 'Login',
    'zh-cn': '登录'
  },
  "LoginInit": {
    'en': 'Login and configure as an administrator account',
    'zh-cn': '登录并配置为管理员账号'
  },
  "Logout": {
    'en': 'Logout',
    'zh-cn': '注销'
  },
  "webhookTestTooltip": {
    'en': 'Send a fake data to the Webhook URL immediately to test if the Webhook is working properly',
    'zh-cn': '立即发送一条假数据到Webhook URL，用于测试Webhook是否正常工作'
  },
  "themeTooltip": {
    'en': 'Click: Switch theme<br>Long press: Restore auto mode',
    'zh-cn': '单击：切换明暗主题<br>长按：恢复自动跟随系统'
  },
  "extParamHelp": {
    'en': 'Optional. If you are using a Vercel Team account, please fill in the Team ID',
    'zh-cn': '可选项，如果您使用的是 Vercel 团队账户，请填写团队 ID'
  },
  /* ---- MYDDNS extensions: navigation / sections ---- */
  'NavSettings': { 'en': 'Settings', 'zh-cn': '配置' },
  'NavDashboard': { 'en': 'Dashboard', 'zh-cn': '仪表盘' },
  'LoginSubtitle': { 'en': 'Dynamic DNS management', 'zh-cn': '动态域名解析管理' },
  'SideNavTitle': { 'en': 'SECTIONS', 'zh-cn': '配置导航' },
  'Public IP Probe': { 'en': 'Public IP Probe', 'zh-cn': '公网IP探测' },
  'Security': { 'en': 'Security', 'zh-cn': '安全设置' },
  'Webhook': { 'en': 'Webhook', 'zh-cn': 'Webhook' },
  'ConfigTitle': { 'en': 'DDNS Settings', 'zh-cn': 'DDNS 配置' },
  'ConfigSubtitle': { 'en': 'Manage DNS providers, IP detection and webhooks', 'zh-cn': '管理域名解析服务商、IP 获取方式与通知回调' },
  /* ---- IPv4 / IPv6 合并区块、页签、开关与探测点 ---- */
  'PublicIpBlock': { 'en': 'Public IP (IPv4 / IPv6)', 'zh-cn': '公网 IP（IPv4 / IPv6）' },
  'On': { 'en': 'On', 'zh-cn': '开启' },
  'Off': { 'en': 'Off', 'zh-cn': '关闭' },
  'EnableHelp': { 'en': 'When off, this address family is not updated for this config', 'zh-cn': '关闭后，本配置不再更新该地址族的解析记录' },
  'IpOn': { 'en': 'On', 'zh-cn': '已开启' },
  'IpOff': { 'en': 'Off', 'zh-cn': '已关闭' },
  'ByApiHint': { 'en': 'Read the IP from public API endpoints; each endpoint can be probed', 'zh-cn': '从公网接口读取 IP，下方可逐个探测接口是否可用' },
  'ByNicHint': { 'en': 'Read the address directly from a local network card', 'zh-cn': '直接读取本机网卡地址，不经过公网接口' },
  'ByCmdHint': { 'en': 'Run a command and parse the IP from its output', 'zh-cn': '执行自定义命令，并从输出中解析 IP' },
  'ProbePoints': { 'en': 'Probe points', 'zh-cn': '探测点' },
  'ProbeAll': { 'en': 'Probe all', 'zh-cn': '全部探测' },
  'AddedProbes': { 'en': 'Added probe points', 'zh-cn': '已加入的探测点' },
  'CatalogProbes': { 'en': 'Available probe points', 'zh-cn': '可选探测点' },
  'CatalogHint': { 'en': 'Probe to test, Add to use', 'zh-cn': '点「探测」测可用性，点「添加」加入' },
  'Added': { 'en': 'Added', 'zh-cn': '已加入' },
  'CustomProbePh': { 'en': 'Custom endpoint, e.g. https://api.ip138.com/ip/?datatype=text&token=YOUR_TOKEN', 'zh-cn': '自定义接口，如 https://api.ip138.com/ip/?datatype=text&token=你的token' },
  'ProbeEmpty': { 'en': 'No probe point yet. Pick one from the list below and click Add.', 'zh-cn': '暂无探测点，在下方可选探测点里点「添加」加入' },
  'Probe': { 'en': 'Probe', 'zh-cn': '探测' },
  'Probing': { 'en': 'Probing…', 'zh-cn': '探测中…' },
  'Untested': { 'en': 'Untested', 'zh-cn': '未探测' },
  'Available': { 'en': 'Available', 'zh-cn': '可用' },
  'Unavailable': { 'en': 'Unavailable', 'zh-cn': '不可用' },
  'ProbeFailed': { 'en': 'Probe failed', 'zh-cn': '探测失败' },
  'ErrTimeout': { 'en': 'Timed out', 'zh-cn': '连接超时' },
  'ErrRefused': { 'en': 'Connection refused', 'zh-cn': '连接被拒绝' },
  'ErrDns': { 'en': 'DNS lookup failed', 'zh-cn': '域名解析失败' },
  'ErrTls': { 'en': 'TLS handshake failed', 'zh-cn': 'TLS 握手失败' },
  'ErrHttp': { 'en': 'HTTP error', 'zh-cn': 'HTTP 状态异常' },
  'ErrNoIp': { 'en': 'No valid IP in response', 'zh-cn': '返回内容无有效 IP' },
  'ErrOther': { 'en': 'Request failed', 'zh-cn': '请求失败' },
  /* ---- dashboard ---- */
  'DashboardTitle': { 'en': 'Dashboard', 'zh-cn': '仪表盘' },
  'DashboardSubtitle': { 'en': 'Probes, provider switches and admin operations', 'zh-cn': '服务探测、服务商切换与管理员操作一览' },
  'AutoRefresh': { 'en': 'Auto refresh every 10s', 'zh-cn': '每 10 秒自动刷新' },
  'KpiProbes': { 'en': 'Probe runs', 'zh-cn': '服务探测次数' },
  'KpiSuccess': { 'en': 'Updates OK', 'zh-cn': '更新成功' },
  'KpiFailed': { 'en': 'Updates failed', 'zh-cn': '更新失败' },
  'KpiSwitches': { 'en': 'Provider switches', 'zh-cn': '服务切换次数' },
  'KpiProvider': { 'en': 'Current provider', 'zh-cn': '当前服务商' },
  'KpiIp': { 'en': 'Current IPv4 / IPv6', 'zh-cn': '当前 IPv4 / IPv6' },
  'ProbeTrend': { 'en': 'Probe trend', 'zh-cn': '服务探测趋势' },
  'ProbeTrendDesc': { 'en': 'Last 60 probe runs (success / failed / unchanged)', 'zh-cn': '最近 60 次探测的域名更新结果（成功 / 失败 / 未改变）' },
  'ResultShare': { 'en': 'Result share', 'zh-cn': '探测结果占比' },
  'ResultShareDesc': { 'en': 'Distribution of all domain update results', 'zh-cn': '全部探测中域名更新结果分布' },
  'ProviderDist': { 'en': 'Provider distribution', 'zh-cn': '服务商探测分布' },
  'ProviderDistDesc': { 'en': 'Probe runs per DNS provider (top 8)', 'zh-cn': '各 DNS 服务商的探测次数（前 8 名）' },
  'SwitchTimeline': { 'en': 'Switch timeline', 'zh-cn': '服务切换时间线' },
  'SwitchTimelineDesc': { 'en': 'Provider changes recorded on config save', 'zh-cn': '保存配置时服务商发生变更的记录' },
  'AuditLogs': { 'en': 'Admin audit logs', 'zh-cn': '管理员操作日志' },
  'ClearAudit': { 'en': 'Clear logs', 'zh-cn': '清空日志' },
  'ThTime': { 'en': 'Time', 'zh-cn': '时间' },
  'ThUser': { 'en': 'User', 'zh-cn': '用户' },
  'ThAction': { 'en': 'Action', 'zh-cn': '操作' },
  'ThIp': { 'en': 'Source IP', 'zh-cn': '来源 IP' },
  'ThDetail': { 'en': 'Detail', 'zh-cn': '详情' },
  'Success': { 'en': 'Success', 'zh-cn': '成功' },
  'Failed': { 'en': 'Failed', 'zh-cn': '失败' },
  'Unchanged': { 'en': 'Unchanged', 'zh-cn': '未改变' },
  'TotalUpdates': { 'en': 'total updates', 'zh-cn': '更新总次数' },
  'EmptyProbes': { 'en': 'No probe data yet. Probing starts after saving a config.', 'zh-cn': '暂无探测数据，保存配置后将自动开始探测' },
  'EmptyData': { 'en': 'No data', 'zh-cn': '暂无数据' },
  'EmptySwitches': { 'en': 'No provider switches yet', 'zh-cn': '暂无服务切换记录' },
  'EmptyAudits': { 'en': 'No audit logs', 'zh-cn': '暂无操作日志' },
  'ConfirmClearAudit': { 'en': 'Clear all admin audit logs?', 'zh-cn': '确定清空管理员操作日志？' },
  'WanDenied': { 'en': 'Public network access is denied', 'zh-cn': '禁止从公网访问' },
  /* ---- audit action keys (stored in myddns_stats.json) ---- */
  'audit.locked': { 'en': 'Login locked', 'zh-cn': '登录锁定' },
  'audit.init_account': { 'en': 'Account initialized', 'zh-cn': '初始化账户' },
  'audit.login_success': { 'en': 'Login success', 'zh-cn': '登录成功' },
  'audit.login_failed': { 'en': 'Login failed', 'zh-cn': '登录失败' },
  'audit.logout': { 'en': 'Logout', 'zh-cn': '退出登录' },
  'audit.clear_log': { 'en': 'Runtime logs cleared', 'zh-cn': '清空运行日志' },
  'audit.set_lang': { 'en': 'Language changed', 'zh-cn': '修改语言' },
  'audit.webhook_test': { 'en': 'Webhook tested', 'zh-cn': '测试Webhook' },
  'audit.clear_audit': { 'en': 'Audit logs cleared', 'zh-cn': '清空操作日志' },
  'audit.save_config': { 'en': 'Config saved', 'zh-cn': '保存配置' },
  'audit.too_many_failures': { 'en': 'Too many failures', 'zh-cn': '失败次数过多' },
  'audit.bad_credentials': { 'en': 'Wrong username or password', 'zh-cn': '用户名或密码错误' },
  /* ---- dns page redesign ---- */
  'DnsCurrentLabel': { 'en': 'Current', 'zh-cn': '当前服务商' },
  'DnsPickTitle': { 'en': 'Choose provider', 'zh-cn': '选择服务商' },
  'DnsSearchPh': { 'en': 'Search provider name', 'zh-cn': '搜索服务商名称' },
  'DnsSearchHint': { 'en': 'Filter by Chinese or English keyword', 'zh-cn': '支持中英文关键字筛选' },
  'DnsCredTitle': { 'en': 'Provider & credentials', 'zh-cn': '服务商与认证信息' },
  'DnsCredHint': { 'en': 'Field meaning follows the selected provider', 'zh-cn': '字段含义随所选服务商自动变化' },
  'ProviderLabel': { 'en': 'DNS provider', 'zh-cn': 'DNS 服务商' },
  'DnsConnTitle': { 'en': 'Resolve options', 'zh-cn': '解析参数' },
  'DnsConnHint': { 'en': 'Record TTL and request source', 'zh-cn': '记录生效时间与请求出口' },
  'ConfListTitle': { 'en': 'Added configs', 'zh-cn': '已添加的配置' },
  'ConfCountUnit': { 'en': 'total', 'zh-cn': '个' },
  'ConfCreated': { 'en': 'Added', 'zh-cn': '添加' },
  'ConfUpdated': { 'en': 'Modified', 'zh-cn': '修改' },
  'TimeUnknown': { 'en': 'unknown', 'zh-cn': '未知' },
  'NotSet': { 'en': 'not set', 'zh-cn': '未选择' },
  'Cancel': { 'en': 'Cancel', 'zh-cn': '取消' },
  'DnsPickHint': { 'en': 'Pick a provider, then fill its credentials', 'zh-cn': '选择服务商后填写对应凭据' },
  'DnsPickHintDraft': { 'en': 'New config: pick a provider, the fields below follow it', 'zh-cn': '新配置：先选服务商，下面的字段随它变化' },
  'DnsPickHintLocked': { 'en': 'Added config keeps its provider; add a new config to use another one', 'zh-cn': '已添加的配置不改服务商；要换服务商请「添加」新配置' },
  'ConfDraft': { 'en': 'Unsaved', 'zh-cn': '待保存' },
  'UpdateLogs': { 'en': 'Dynamic DNS update records', 'zh-cn': '动态更新记录' },
  'EmptyUpdateLogs': { 'en': 'No records for this filter yet, records are written after each probe', 'zh-cn': '当前筛选下暂无记录，每轮探测后自动写入' },
  'ClearUpdateLog': { 'en': 'Clear records', 'zh-cn': '清空记录' },
  'ConfirmClearUpdateLog': { 'en': 'Clear all update records?', 'zh-cn': '确定清空全部更新记录？' },
  'UlChanged': { 'en': 'Changes only', 'zh-cn': '仅看变化' },
  'UlAll': { 'en': 'All records', 'zh-cn': '全部记录' },
  'UlAllProviders': { 'en': 'All providers', 'zh-cn': '全部服务商' },
  'ThConfig': { 'en': 'Config', 'zh-cn': '配置' },
  'ThProvider': { 'en': 'Provider', 'zh-cn': '服务商' },
  'ThType': { 'en': 'Type', 'zh-cn': '类型' },
  'ThDomain': { 'en': 'Domain', 'zh-cn': '域名' },
  'ThStatus': { 'en': 'Result', 'zh-cn': '结果' },
  'ThIpAddr': { 'en': 'IP', 'zh-cn': 'IP' },
  'ChangePasswordTitle': { 'en': 'Change password', 'zh-cn': '修改密码' },
  'ChangePasswordHint': { 'en': 'Verify the current password first; this is independent from saving config', 'zh-cn': '修改密码需先验证当前密码，与保存配置互不影响' },
  'CurrentPassword': { 'en': 'Current password', 'zh-cn': '当前密码' },
  'NewPassword': { 'en': 'New password', 'zh-cn': '新密码' },
  'ConfirmNewPassword': { 'en': 'Confirm new password', 'zh-cn': '确认新密码' },
  'ChangePasswordBtn': { 'en': 'Change password', 'zh-cn': '修改密码' },
  'ChangePasswordOk': { 'en': 'Password changed successfully', 'zh-cn': '密码已修改成功' },
  'AuditNosClear': { 'en': 'Audit trail, cannot be deleted', 'zh-cn': '审计留痕，不可删除' },
  'audit.change_password': { 'en': 'Change password', 'zh-cn': '修改密码' },
  'audit.change_password_failed': { 'en': 'Change password failed', 'zh-cn': '修改密码失败' },
  'audit.clear_audit_blocked': { 'en': 'Clear audit logs rejected', 'zh-cn': '尝试清空操作日志(已拒绝)' },
  'audit.bad_old_password': { 'en': 'Wrong current password', 'zh-cn': '当前密码不正确' },
  'ThCost': { 'en': 'Duration', 'zh-cn': '耗时' },
  'audit.clear_update_log': { 'en': 'clear update records', 'zh-cn': '清空更新记录' },
  'DnsDomainsTitle': { 'en': 'Domains to update', 'zh-cn': '动态更新域名' },
  'DnsDomainsHint': { 'en': 'Only domains listed here are updated when IP changes', 'zh-cn': 'IP 变化时只更新这里列出的域名' },
  'DomainsV4Label': { 'en': 'IPv4 domains', 'zh-cn': 'IPv4 域名' },
  'DomainsV6Label': { 'en': 'IPv6 domains', 'zh-cn': 'IPv6 域名' },
  'Cst.alidns.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://ram.console.aliyun.com/manage/ak?spm=5176.12818093.nav-right.dak.488716d0mHaMgg\'>Create AccessKey</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://ram.console.aliyun.com/manage/ak?spm=5176.12818093.nav-right.dak.488716d0mHaMgg\'>创建 AccessKey</a>'
  },
  'Cst.alidns.name': {
    'en': 'Aliyun',
    'zh-cn': '阿里云'
  },
  'Cst.aliesa.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://ram.console.aliyun.com/manage/ak?spm=5176.12818093.nav-right.dak.488716d0mHaMgg\'>Create AccessKey</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://ram.console.aliyun.com/manage/ak?spm=5176.12818093.nav-right.dak.488716d0mHaMgg\'>创建 AccessKey</a>'
  },
  'Cst.aliesa.name': {
    'en': 'Aliyun ESA',
    'zh-cn': '阿里云 ESA'
  },
  'Cst.baiducloud.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://console.bce.baidu.com/iam/?_=1651763238057#/iam/accesslist\'>Create AccessKey</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://console.bce.baidu.com/iam/?_=1651763238057#/iam/accesslist\'>创建 AccessKey</a>'
  },
  'Cst.baiducloud.name': {
    'en': 'Baidu',
    'zh-cn': '百度云'
  },
  'Cst.callback.helpHtml': {
    'en': 'Callback Support variables #{ip}, #{domain}, #{recordType}, #{ttl}',
    'zh-cn': '自定义回调 支持的变量 #{ip}, #{domain}, #{recordType}, #{ttl}'
  },
  'Cst.callback.name': {
    'en': 'Callback',
    'zh-cn': 'Callback'
  },
  'Cst.cloudflare.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://dash.cloudflare.com/profile/api-tokens\'>Create Token -> Edit Zone DNS (Use template)</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://dash.cloudflare.com/profile/api-tokens\'>创建令牌 -> 编辑区域 DNS (使用模板)</a>'
  },
  'Cst.cloudflare.name': {
    'en': 'Cloudflare',
    'zh-cn': 'Cloudflare'
  },
  'Cst.cloudns.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://www.cloudns.net/wiki/article/42/\'>Create API user</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://www.cloudns.net/wiki/article/42/\'>创建 API 用户</a>'
  },
  'Cst.cloudns.name': {
    'en': 'ClouDNS',
    'zh-cn': 'ClouDNS'
  },
  'Cst.desec.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://desec.io/tokens\'>Create Token</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://desec.io/tokens\'>创建令牌</a>'
  },
  'Cst.desec.name': {
    'en': 'deSEC',
    'zh-cn': 'deSEC'
  },
  'Cst.dnsla.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://console.dns.la/login?aksk=1\'>Create AccessKey</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://console.dns.la/login?aksk=1\'>创建 AccessKey</a>'
  },
  'Cst.dnsla.name': {
    'en': 'Dnsla',
    'zh-cn': 'Dnsla'
  },
  'Cst.dnspod.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://console.dnspod.cn/account/token/token\'>Create Token</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://console.dnspod.cn/account/token/token\'>创建 DNSPod Token</a>'
  },
  'Cst.dnspod.name': {
    'en': 'DnsPod',
    'zh-cn': 'DnsPod'
  },
  'Cst.dynadot.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://www.dynadot.com/community/help/question/enable-DDNS\'>How to get started</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://www.dynadot.com/community/help/question/enable-DDNS\'>开启Dynadot动态域名解析</a>'
  },
  'Cst.dynadot.name': {
    'en': 'Dynadot',
    'zh-cn': 'Dynadot'
  },
  'Cst.dynv6.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://dynv6.com/keys\'>Create Token</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://dynv6.com/keys\'>创建令牌</a>'
  },
  'Cst.dynv6.name': {
    'en': 'Dynv6',
    'zh-cn': 'Dynv6'
  },
  'Cst.edgeone.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://console.cloud.tencent.com/cam/capi\'>Create AccessKey</a><br/>Origin group mode: append <code>?GroupId=origin-xxx</code> or <code>?OriginGroupName=your-group</code> to the domain entry.',
    'zh-cn': '<a target=\'_blank\' href=\'https://console.cloud.tencent.com/cam/capi\'>创建腾讯云 API 密钥</a><br/>源站组模式：在域名后追加 <code>?GroupId=origin-xxx</code> 或 <code>?OriginGroupName=your-group</code>。'
  },
  'Cst.edgeone.name': {
    'en': 'Edgeone',
    'zh-cn': 'Edgeone'
  },
  'Cst.eranet.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://help.eranet.com/domain/resolve/20260407170013/\'>AccessKeySecret</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://help.eranet.com/domain/resolve/20260407170013/\'>获取 AccessKeySecret</a>'
  },
  'Cst.eranet.name': {
    'en': 'Eranet',
    'zh-cn': 'Eranet'
  },
  'Cst.gcore.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://portal.gcore.com/accounts/profile/api-tokens/create\'>Create API Token</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://portal.gcore.com/accounts/profile/api-tokens/create\'>创建 API Token</a>'
  },
  'Cst.gcore.name': {
    'en': 'Gcore',
    'zh-cn': 'Gcore'
  },
  'Cst.godaddy.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://developer.godaddy.com/keys\'>Create a Personal Access Token</a><br/><span>Requires scopes: domains.domain:read and domains.dns:update. The v1 Key/Secret (sso-key) no longer works.</span>',
    'zh-cn': '<a target=\'_blank\' href=\'https://developer.godaddy.com/keys\'>创建 Personal Access Token</a><br/><span>需要 scopes：domains.domain:read 和 domains.dns:update。v1 Key/Secret (sso-key) 已不再可用。</span>'
  },
  'Cst.godaddy.name': {
    'en': 'GoDaddy',
    'zh-cn': 'GoDaddy'
  },
  'Cst.huaweicloud.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://console.huaweicloud.com/iam/?locale=zh-cn#/mine/accessKey\'>Create</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://console.huaweicloud.com/iam/?locale=zh-cn#/mine/accessKey\'>新增访问密钥</a>'
  },
  'Cst.huaweicloud.name': {
    'en': 'Huawei',
    'zh-cn': '华为云'
  },
  'Cst.name_com.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://www.name.com/zh-cn/account/settings/api\'>name.com Create API Token</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://www.name.com/zh-cn/account/settings/api\'>name.com 创建 API Token</a>'
  },
  'Cst.name_com.name': {
    'en': 'name.com',
    'zh-cn': 'name.com'
  },
  'Cst.namecheap.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://www.namecheap.com/support/knowledgebase/article.aspx/36/11/how-do-i-start-using-dynamic-dns/\'>How to get started</a> <span style=\'color: red\'>Namecheap DDNS does not support updating IPv6</span>',
    'zh-cn': '<a target=\'_blank\' href=\'https://www.namecheap.com/support/knowledgebase/article.aspx/36/11/how-do-i-start-using-dynamic-dns/\'>开启namecheap动态域名解析</a> <span style=\'color: red\'>Namecheap DDNS 不支持更新 IPv6</span>'
  },
  'Cst.namecheap.name': {
    'en': 'Namecheap',
    'zh-cn': 'Namecheap'
  },
  'Cst.namesilo.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://www.namesilo.com/account/api-manager\'>How to get started</a> <b>Please note that the TTL of namesilo is at least 1 hour</b>',
    'zh-cn': '<a target=\'_blank\' href=\'https://www.namesilo.com/account/api-manager\'>开启namesilo动态域名解析</a> <b>请注意namesilo的TTL最低1小时</b>'
  },
  'Cst.namesilo.name': {
    'en': 'NameSilo',
    'zh-cn': 'NameSilo'
  },
  'Cst.nowcn.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://help.now.cn/domain/resolve/20250703105121/\'>AccessKeySecret</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://help.now.cn/domain/resolve/20250703105121/\'>获取 AccessKeySecret</a>'
  },
  'Cst.nowcn.name': {
    'en': 'Nowcn',
    'zh-cn': '时代互联'
  },
  'Cst.porkbun.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://porkbun.com/account/api\'>Create Access</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://porkbun.com/account/api\'>创建 Access</a>'
  },
  'Cst.porkbun.name': {
    'en': 'Porkbun',
    'zh-cn': 'Porkbun'
  },
  'Cst.spaceship.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://www.spaceship.com/application/api-manager/\'>Create API Key</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://www.spaceship.com/application/api-manager/\'>创建 API 密钥</a>'
  },
  'Cst.spaceship.name': {
    'en': 'Spaceship',
    'zh-cn': 'Spaceship'
  },
  'Cst.tencentcloud.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://console.dnspod.cn/account/token/apikey\'>Create AccessKey</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://console.dnspod.cn/account/token/apikey\'>创建腾讯云 API 密钥</a>'
  },
  'Cst.tencentcloud.name': {
    'en': 'Tencent',
    'zh-cn': '腾讯云'
  },
  'Cst.tnethk.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://help.tnet.hk/domain/resolve/20260407165549/\'>AccessKeySecret</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://help.tnet.hk/domain/resolve/20260407165549/\'>获取 AccessKeySecret</a>'
  },
  'Cst.tnethk.name': {
    'en': 'Tnethk',
    'zh-cn': 'Tnethk'
  },
  'Cst.trafficroute.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://console.volcengine.com/iam/keymanage/\'>Create AccessKey</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://console.volcengine.com/iam/keymanage/\'>创建火山引擎 API 密钥</a>'
  },
  'Cst.trafficroute.name': {
    'en': 'TrafficRoute',
    'zh-cn': '火山引擎'
  },
  'Cst.vercel.helpHtml': {
    'en': '<a target=\'_blank\' href=\'https://vercel.com/account/tokens\'>Create Token</a>',
    'zh-cn': '<a target=\'_blank\' href=\'https://vercel.com/account/tokens\'>创建令牌</a>'
  },
  'Cst.vercel.name': {
    'en': 'Vercel',
    'zh-cn': 'Vercel'
  },
  'Cst.vercel.extParamHelpHtml': {
    'en': 'Optional. If you are using a Vercel Team account, please fill in the Team ID',
    'zh-cn': '可选项，如果您使用的是 Vercel 团队账户，请填写团队 ID'
  },

  'Default': {
    'en': 'Default',
    'zh-cn': '默认'
  },
  'Http Interface': {
    'en': 'HTTP Interface',
    'zh-cn': '请求接口'
  },
  'HttpInterfaceHelp': {
    'en': 'Selecting an endpoint fills in its default URL',
    'zh-cn': '选择探测接口后会自动带出默认地址'
  },
  'Ipv4UrlHelp': {
    'en': 'Custom endpoint URL returning a plain text IP',
    'zh-cn': '可填写自定义接口地址，返回纯文本 IP 即可'
  },
  'Ipv6UrlHelp': {
    'en': 'Custom endpoint URL returning a plain text IP',
    'zh-cn': '可填写自定义接口地址，返回纯文本 IP 即可'
  },
  'Ipv4NetInterfaceHelp': {
    'en': 'Read the IPv4 address from a local interface, no external endpoint',
    'zh-cn': '从本机网卡读取 IPv4 地址，无需外部接口'
  },
  'Ipv6NetInterfaceHelp': {
    'en': 'Read the IPv6 address from a local interface, supports index and regex',
    'zh-cn': '从本机网卡读取 IPv6 地址，支持索引与正则'
  },
  'NetInterfaceEmptyHelp': {
    'en': 'No usable network interface detected',
    'zh-cn': '当前未检测到可用网卡'
  },
  'Ipv4CmdHelp': {
    'en': 'Run a command and use the first output line as the address',
    'zh-cn': '执行命令获取 IP，输出第一行为地址'
  },
  'Ipv6CmdHelp': {
    'en': 'Run a command and use the first output line as the address',
    'zh-cn': '执行命令获取 IP，输出第一行为地址'
  },
  'NetInterfaceEmpty': {
    'en': 'No interface detected',
    'zh-cn': '未检测到网卡'
  },
  'CustomProbePh': {
    'en': 'https://example.com/ip',
    'zh-cn': 'https://example.com/ip'
  },
  'Expand': {
    'en': 'Expand',
    'zh-cn': '展开'
  },
  'languageSelectTooltip': {
    'en': 'Switch language',
    'zh-cn': '切换语言'
  },
  'webhookTestTooltip': {
    'en': 'Send a mock payload to test the webhook',
    'zh-cn': '发送一条模拟数据测试回调'
  },
  'LangZh': {
    'en': 'Chinese',
    'zh-cn': '中文'
  },
  'DocTitleSettings': {
    'en': 'supperddns · Settings',
    'zh-cn': 'supperddns · 配置'
  },
  'DocTitleDashboard': {
    'en': 'supperddns · Dashboard',
    'zh-cn': 'supperddns · 仪表盘'
  },
  'DocTitleLogin': {
    'en': 'supperddns · Login',
    'zh-cn': 'supperddns · 登录'
  },
  'DnsCredHint': {
    'en': 'Field meaning follows the selected provider',
    'zh-cn': '字段含义随所选服务商自动变化'
  },
  'ExtParamOptional': {
    'en': 'team_xxxxxx (optional)',
    'zh-cn': 'team_xxxxxx (可选)'
  },
  'PageNav': {
    'en': 'Page navigation',
    'zh-cn': '页面导航'
  },
  'ResultFilter': {
    'en': 'Filter by result',
    'zh-cn': '结果筛选'
  },
  'ProviderFilter': {
    'en': 'Filter by provider',
    'zh-cn': '服务商筛选'
  },
  'MainNav': {
    'en': 'Main navigation',
    'zh-cn': '主导航'
  },
  'OverviewStats': {
    'en': 'Overview',
    'zh-cn': '概览统计'
  },
  'CountConfigs': {
    'en': '%s configs',
    'zh-cn': '共 %s 个'
  },
  'CountEndpoints': {
    'en': '%s endpoints',
    'zh-cn': '共 %s 个'
  },
  'Deleting': {
    'en': 'Deleting',
    'zh-cn': '删除中'
  },
  'SaveSuccess': {
    'en': 'Saved successfully',
    'zh-cn': '保存成功'
  },
  'NewLogs': {
    'en': '%s new logs',
    'zh-cn': '新增%s条日志'
  },
  'MoreLogs': {
    'en': '%s earlier logs, open the panel to review',
    'zh-cn': '前%s条日志请自行查看'
  },
  'PwdFillRequired': {
    'en': 'Please fill in the current and new password',
    'zh-cn': '请填写当前密码和新密码'
  },
  'PwdMismatch': {
    'en': 'The two new passwords do not match',
    'zh-cn': '两次输入的新密码不一致'
  },
  'PwdChangeFailed': {
    'en': 'Failed to change password',
    'zh-cn': '修改密码失败'
  },
  'WebhookTestOk': {
    'en': 'Mock webhook test sent. The payload is fake data, only to verify the webhook',
    'zh-cn': '提交模拟测试成功! 数据为假数据, 只是为了测试Webhook正常与否'
  },
  'Ipv6IndexOutOfRange': {
    'en': '<span style=\'color: red\'>Index out of range</span>',
    'zh-cn': '<span style=\'color: red\'>索引超出范围</span>'
  },
  'Ipv6InvalidRegex': {
    'en': '<span style=\'color: red\'>Invalid regular expression</span>',
    'zh-cn': '<span style=\'color: red\'>无效的正则表达式</span>'
  },
  'Ipv6Matched': {
    'en': 'Matched: %s',
    'zh-cn': '匹配到: %s'
  },
  'Ipv6NoMatch': {
    'en': '<span style=\'color: red\'>No match found</span>',
    'zh-cn': '<span style=\'color: red\'>无匹配项</span>'
  },
  'CountAudits': {
    'en': '%s entries',
    'zh-cn': '共 %s 条'
  },
  'UpdateSummary': {
    'en': '%s records · %s ok / %s failed',
    'zh-cn': '共 %s 条 · 成功 %s / 失败 %s'
  },
  'ThemeAutoRestored': {
    'en': 'Theme restored to following the system',
    'zh-cn': '主题已恢复自动跟随系统'
  },
  'CountConfigs': {
    'en': '%s configs',
    'zh-cn': '共 %s 个'
  },
  'CountEndpoints': {
    'en': '%s endpoints',
    'zh-cn': '共 %s 个'
  },
  'Deleting': {
    'en': 'Deleting',
    'zh-cn': '删除中'
  },
  'SaveSuccess': {
    'en': 'Saved successfully',
    'zh-cn': '保存成功'
  },
  'NewLogs': {
    'en': '%s new logs',
    'zh-cn': '新增%s条日志'
  },
  'MoreLogs': {
    'en': '%s earlier logs, open the panel to review',
    'zh-cn': '前%s条日志请自行查看'
  },
  'PwdFillRequired': {
    'en': 'Please fill in the current and new password',
    'zh-cn': '请填写当前密码和新密码'
  },
  'PwdMismatch': {
    'en': 'The two new passwords do not match',
    'zh-cn': '两次输入的新密码不一致'
  },
  'PwdChangeFailed': {
    'en': 'Failed to change password',
    'zh-cn': '修改密码失败'
  },
  'WebhookTestOk': {
    'en': 'Mock webhook test sent. The payload is fake data, only to verify the webhook',
    'zh-cn': '提交模拟测试成功! 数据为假数据, 只是为了测试Webhook正常与否'
  },
  'Ipv6IndexOutOfRange': {
    'en': '<span style=\'color: red\'>Index out of range</span>',
    'zh-cn': '<span style=\'color: red\'>索引超出范围</span>'
  },
  'Ipv6InvalidRegex': {
    'en': '<span style=\'color: red\'>Invalid regular expression</span>',
    'zh-cn': '<span style=\'color: red\'>无效的正则表达式</span>'
  },
  'Ipv6Matched': {
    'en': 'Matched: %s',
    'zh-cn': '匹配到: %s'
  },
  'Ipv6NoMatch': {
    'en': '<span style=\'color: red\'>No match found</span>',
    'zh-cn': '<span style=\'color: red\'>无匹配项</span>'
  },
  'CountAudits': {
    'en': '%s entries',
    'zh-cn': '共 %s 条'
  },
  'UpdateSummary': {
    'en': '%s records · %s ok / %s failed',
    'zh-cn': '共 %s 条 · 成功 %s / 失败 %s'
  },
  'ThemeAutoRestored': {
    'en': 'Theme restored to following the system',
    'zh-cn': '主题已恢复自动跟随系统'
  },
  'Webhook': {
    'en': 'Webhook',
    'zh-cn': '回调'
  },
  'LoginInit': {
    'en': 'Create account',
    'zh-cn': '初始化账户'
  },

};

const getCurrentLang = () => {
  // client-local choice wins (saved by the language selector on every page)
  const localLang = localStorage.getItem('lang');
  if (localLang) {
    return String(localLang).replaceAll('_', '-').toLowerCase();
  }
  const serverLang = window.__MYDDNS_LANG__;
  if (serverLang) {
    return String(serverLang).replaceAll('_', '-').toLowerCase();
  }
  return (navigator.language || navigator.browserLanguage).replaceAll('_', '-').toLowerCase();
};

const getLocalLang = (langs) => {
  const langValue = getCurrentLang();
  if (langs.includes(langValue)) {
    return langValue;
  }
  if (langs.includes(langValue.split('-')[0])) {
    return langValue.split('-')[0];
  }
  for (const l of langs) {
    if (l.split('-')[0] === langValue.split('-')[0]) {
      return l;
    }
  }
  return 'en';
}

const i18n = (keyOrLangDict) => {
  let key = keyOrLangDict;
  let langDict = keyOrLangDict;
  if (typeof keyOrLangDict === 'string') {
    langDict = I18N_MAP[keyOrLangDict];
  } else {
    key = null;
  }
  if (!langDict) {
    console.warn(`i18n: No translation for key "${key}"`);
    return key;
  }
  const lang = getLocalLang(Object.keys(langDict));
  if (lang in langDict) {
    return langDict[lang];
  }
  console.warn(`i18n: No such language "${lang}" in langDict ${langDict}`);
  return key;
}

const i18nFmt = (key, ...args) => {
  let text = i18n(key);
  for (const arg of args) {
    text = text.replace('%s', String(arg));
  }
  return text;
};

const convertDom = (dom = document) => {
  dom.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.dataset.i18n;
    el.textContent = i18n(key);
  });
  dom.querySelectorAll('[data-i18n-html]').forEach(el => {
    const key = el.dataset.i18nHtml;
    el.innerHTML = i18n(key);
  });
  dom.querySelectorAll('[data-i18n-attr]').forEach(el => {
    el.dataset.i18nAttr.split(',').forEach(item => {
      let [attr, key] = item.split(':');
      attr = attr.trim();
      key = key || el.getAttribute(attr);
      el.setAttribute(attr, i18n(key));
    });
  });
}

document.addEventListener('DOMContentLoaded', () => { convertDom(); });
