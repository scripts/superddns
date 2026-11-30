# supperddns

[中文](README.CN.md) | [English](README.md)

轻量级动态域名解析（DDNS）服务，Python 实现，内置 Web 管理界面。
自动获取公网 IPv4/IPv6 地址，并更新到 DNS 服务商的域名解析记录。

## 特性

- 支持 26 家 DNS 服务商：阿里云、阿里云 ESA、腾讯云、DnsPod、Cloudflare、华为云、百度云、
  Callback、Porkbun、GoDaddy、NameCheap、NameSilo、Vercel、Dynadot、火山引擎 TrafficRoute、
  dynv6、Spaceship、DnsLA、时代互联、Eranet、TnetHK、Gcore、EdgeOne、Name.com、ClouDNS、deSEC
- Web 配置界面（默认端口 9876），登录鉴权、公网访问限制、登录失败锁定
- IPv4/IPv6 三种获取方式：接口 URL / 网卡 / 命令
- Webhook 通知（支持 `#{ipv4Addr}` 等变量替换）
- 动态更新记录：每条域名的更新时间、配置、服务商、类型、域名、IP、结果、耗时与详情都落盘到
  配置文件同目录的 `supperddns_updates.jsonl`，可在仪表盘按结果/服务商筛选、展开详情、一键清空
- 账号安全：配置页「安全设置」提供「修改密码」（需验证当前密码，独立于保存配置）；管理员操作
  日志为审计留痕，页面不提供清空入口，直接调接口也会被拒绝（403）
- 全站 i18n：界面与日志文案中英双语；界面语言在浏览器本地记忆，日志语言随配置同步
- 固定浅色主题（白色），不随系统深色模式切换
- 支持 Docker、Termux、自定义 DNS、跳过证书校验、后台守护运行

## 安装与运行

```bash
pip install -r requirements.txt
python main.py            # 或 python -m myddns
```

浏览器打开 http://127.0.0.1:9876 进行配置。

## Docker 部署

镜像基于 `ubuntu:24.04`，依赖装在 `/opt/venv`，容器以非 root 用户（uid 10001）运行，`/data` 是唯一持久化目录。

```bash
docker compose up -d --build     # 构建并启动
docker compose logs -f           # 查看日志
docker compose down              # 停止
```

- 浏览器访问 `http://<主机IP>:9876`，首次登录即设置账号密码。
- 配置、统计与更新记录都写在 `./data`（`myddns_config.yaml`、`myddns_stats.json`、`supperddns_updates.jsonl`），重建容器不丢配置；已有配置直接放进 `./data` 即可复用。加密密钥 `myddns_secret.key` 也在 `./data` 里，备份时要连它一起备份；也可以改用 `MYDDNS_SECRET_KEY` 环境变量提供密钥。
- 端口、时区、更新间隔可用环境变量 `DDNS_PORT`、`TZ`、`UPDATE_INTERVAL` 覆盖；国内构建可加 `--build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple` 换源。
- 「通过网卡获取 IP」在容器里读到的是容器网卡，需要按宿主机网卡取 IP 时，改为 `network_mode: host`（仅 Linux 宿主机）或改用接口方式。
- 首次用公网地址初始化才会关闭「仅内网访问」；先用局域网地址登录会保留内网限制。反向代理部署时记得传 `X-Forwarded-For`，否则审计日志记录的 IP 是代理地址。

## 命令行参数

| 参数           | 说明                               | 默认                  |
| -------------- | ---------------------------------- | --------------------- |
| -v             | 显示版本                           |                       |
| -u             | 自更新到最新版本                   |                       |
| -l             | 监听地址                           | :9876                 |
| -f             | 更新频率（秒）                     | 300                   |
| -cacheTimes    | IP 缓存比对次数                    | 5                     |
| -s             | 服务管理 install/uninstall/restart |                       |
| -c             | 配置文件路径                       | ~/.myddns_config.yaml |
| -noweb         | 不启动 Web 服务                    |                       |
| -skipVerify    | 跳过证书校验                       |                       |
| -dns           | 自定义 DNS 服务器                  |                       |
| -resetPassword | 重置密码                           |                       |
| -d             | 后台守护运行                       |                       |

## 项目结构

```
supperddns/
  i18n/     服务端文案目录（key -> 中英）
  util/     工具层（HTTP 客户端、各家签名器、IDNA、日志、自更新等）
  config/   配置层（YAML 配置、域名解析、IP 获取、Webhook）
  dns/      DNS provider 与 RunOnce/RunTimer 调度
  web/      Flask Web 层（login/writing/save/logs/setLang/webhookTest/dashboard）
  static/   前端静态资源（含 i18n.js 语言包）
  main.py   CLI 入口
tests/      pytest 测试
```

## 测试

```bash
pip install -r requirements-dev.txt
python -m pytest tests -q
```

## 平台说明

- Windows 服务管理通过计划任务（开机自启）实现等效能力；Linux 使用 systemd/SysV。
- 自更新（-u）通过 GitHub release 检测/下载/解压/替换实现，仓库由环境变量
  MYDDNS_UPDATE_REPO（owner/repo）配置，未配置时禁用。
- 配置文件格式、Web API、日志文案、域名解析与签名算法均有测试覆盖。

## 安全说明

- DNS 凭据（服务商 id / secret / extparam，含 `creds` 中各服务商副本）与 Webhook URL、Header、Body 写入配置文件前用 AES-256-GCM 加密（`enc:v1:` 前缀），密钥默认保存在配置文件同目录的 `myddns_secret.key`（0600），也可用环境变量 `MYDDNS_SECRET_KEY` 提供；账号密码始终以 bcrypt 哈希存储
- 登录会话 Cookie 带 `HttpOnly` 与 `SameSite=Lax`，HTTPS 下自动加 `Secure`
- 状态变更接口校验 Origin/Referer 同源，跨站请求返回 403
- 公网 IP 探测接口拒绝内网、回环、链路本地与保留地址；Webhook 测试仅接受 http(s) 地址
- 响应统一加 `X-Content-Type-Options`、`X-Frame-Options`、`Referrer-Policy`

## 仪表盘

登录后访问 `/dashboard`（配置页右上角「仪表盘」入口），提供：

- 概览卡片：探测次数、更新成功/失败、服务切换次数、当前服务商与 IPv4/IPv6
- 服务探测趋势图（最近 60 次，成功/失败/未改变堆叠柱状图）、结果占比环形图、服务商分布条形图
- 服务切换时间线（保存配置时服务商变更自动记录）
- 动态更新记录表（按结果/服务商筛选、详情展开、一键清空）
- 管理员操作日志表（登录成功/失败/锁定、初始化账户、退出登录、保存配置、清空运行日志、
  修改语言、测试 Webhook、修改密码等），审计留痕不可删除
- 页面每 10 秒自动刷新，图表基于本地化 ECharts（`static/echarts.min.js`，无 CDN 依赖），适配移动端

## 数据与接口

- 统计与审计数据保存在配置文件同目录的 `myddns_stats.json`（探测上限 1000 条、切换 200 条、
  审计 500 条，滚动覆盖）
- 数据接口（均需登录）：`GET /stats`、`GET /auditLogs`、`POST /clearAuditLog`（固定返回 403）、
  `GET /updateLogs`、`POST /probeIp`（参数 `Url` / `Family` / `Interface`）
- 界面重设计：`static/redesign.css` 采用 shadcn/ui 设计语言；登录页居中卡片，配置页左侧菜单按
  功能分区（DNS 服务商 / 公网 IP 探测 / Webhook / 安全设置），DNS 服务商为下拉选择 + 已添加配置
  列表；品牌图标见 `static/logo.png` 与 `favicon.ico`（`tools/make_brand_assets.py` 可重新生成）

## License

MIT（见 LICENSE）
