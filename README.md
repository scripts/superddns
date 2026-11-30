# supperddns

[中文](README.CN.md) | [English](README.md)

A lightweight dynamic DNS (DDNS) service written in Python, with a built-in web UI.
It detects the public IPv4/IPv6 address and updates the DNS records at your provider.

## Features

- 26 DNS providers: Aliyun, Aliyun ESA, Tencent Cloud, DnsPod, Cloudflare, Huawei Cloud,
  Baidu Cloud, Callback, Porkbun, GoDaddy, NameCheap, NameSilo, Vercel, Dynadot,
  Volcengine TrafficRoute, dynv6, Spaceship, DnsLA, Now.cn, Eranet, TnetHK, Gcore,
  EdgeOne, Name.com, ClouDNS, deSEC
- Web UI (default port 9876) with login auth, WAN access restriction and login lockout
- Three IPv4/IPv6 acquisition modes: endpoint URL / network interface / command
- Webhook notifications with placeholders such as `#{ipv4Addr}`
- Update records: time, config, provider, record type, domain, IP, result, duration and detail
  for every domain update are stored in `supperddns_updates.jsonl` next to the config file, and
  can be filtered, expanded and cleared from the dashboard
- Account security: a "Change password" block in Security settings (verifies the current
  password and is independent of config save); admin audit logs are append-only, the page offers
  no clear entry and direct API calls are rejected with 403
- Full i18n: UI and log messages in Chinese and English; UI language is remembered in the
  browser, log language follows the config
- Single light (white) theme, independent of the OS dark mode
- Docker, Termux, custom DNS server, skip TLS verification and daemon mode supported

## Install and run

```bash
pip install -r requirements.txt
python main.py            # or python -m myddns
```

Open http://127.0.0.1:9876 in a browser to configure.

## Docker

The image is based on `ubuntu:24.04`, installs dependencies into `/opt/venv`, runs as a non-root
user (uid 10001), and keeps all state in `/data`.

```bash
docker compose up -d --build     # build and start
docker compose logs -f           # follow logs
docker compose down              # stop
```

- Open `http://<host-ip>:9876`; the first login creates the account.
- Config, stats and update records live in `./data` (`myddns_config.yaml`, `myddns_stats.json`,
  `supperddns_updates.jsonl`), so recreating the container keeps them. An existing config can be
  dropped into `./data` and reused as-is. The encryption key `myddns_secret.key` also lives there,
  so back it up together with the config, or supply the key via `MYDDNS_SECRET_KEY`.
- `DDNS_PORT`, `TZ` and `UPDATE_INTERVAL` override the port, timezone and update interval; for
  faster builds in China add `--build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple`.
- "IP from network interface" reads the container interface. To use the host interface, switch to
  `network_mode: host` (Linux hosts only) or use the endpoint mode.
- Initial setup through a public address clears the "LAN only" restriction; setting up over a LAN
  address keeps it. Behind a reverse proxy, forward `X-Forwarded-For`, otherwise the audit log
  records the proxy address.

## Command line

| Flag           | Description                                   | Default               |
| -------------- | --------------------------------------------- | --------------------- |
| -v             | Show version                                  |                       |
| -u             | Self-update to the latest release             |                       |
| -l             | Listen address                                | :9876                 |
| -f             | Update interval (seconds)                     | 300                   |
| -cacheTimes    | IP cache comparison count                     | 5                     |
| -s             | Service management: install/uninstall/restart |                       |
| -c             | Config file path                              | ~/.myddns_config.yaml |
| -noweb         | Do not start the web server                   |                       |
| -skipVerify    | Skip certificate verification                 |                       |
| -dns           | Custom DNS server                             |                       |
| -resetPassword | Reset the password                            |                       |
| -d             | Run in background                             |                       |

## Layout

```
supperddns/
  i18n/     server-side message catalog (key -> zh/en)
  util/     utilities (HTTP client, signers, IDNA, logging, self-update)
  config/   configuration (YAML config, domains, IP acquisition, webhook)
  dns/      DNS providers plus RunOnce/RunTimer scheduling
  web/      Flask layer (login/writing/save/logs/setLang/webhookTest/dashboard)
  static/   front-end assets (including the i18n.js language pack)
  main.py   CLI entry point
tests/      pytest suite
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests -q
```

## Platforms

- On Windows, service management uses scheduled tasks (auto start at boot); on Linux it uses
  systemd or SysV.
- Self-update (-u) checks, downloads, unpacks and replaces files from a GitHub release; the
  repository comes from the MYDDNS_UPDATE_REPO (owner/repo) environment variable and is disabled
  when unset.
- Config format, web API, log messages, domain resolution and signing algorithms are covered by tests.

## Security

- DNS credentials (provider id / secret / extparam, including the per-provider `creds` copies) and the Webhook URL, headers and body are encrypted with AES-256-GCM (`enc:v1:` prefix) before being written to disk. The key lives in `myddns_secret.key` next to the config (0600) or comes from `MYDDNS_SECRET_KEY`; the account password is always stored as a bcrypt hash
- The session cookie is `HttpOnly` and `SameSite=Lax`, and gains `Secure` when served over HTTPS
- State-changing endpoints verify Origin/Referer and reject cross-site requests with 403
- The public IP probe rejects private, loopback, link-local and reserved targets; the webhook test
  only accepts http(s) URLs
- Responses carry `X-Content-Type-Options`, `X-Frame-Options` and `Referrer-Policy`

## Dashboard

Sign in and open `/dashboard` (the Dashboard link in the config page header):

- Overview cards: probe count, successful/failed updates, provider switches, current provider and IPs
- Probe trend chart (last 60 runs, stacked success/failed/unchanged), result donut and provider bars
- Provider switch timeline recorded whenever a save changes the provider
- Update records table with result/provider filters, expandable detail and one-click clear
- Admin audit table (login success/failure/lockout, account init, logout, save config, clear run
  log, change language, webhook test, password change); audit entries cannot be deleted
- Auto refresh every 10 seconds; charts use a bundled ECharts build (`static/echarts.min.js`,
  no CDN), tuned for mobile

## Data and API

- Statistics and audit data live in `myddns_stats.json` next to the config file (1000 probes,
  200 switches, 500 audit entries, rolling)
- Authenticated endpoints: `GET /stats`, `GET /auditLogs`, `POST /clearAuditLog` (always 403),
  `GET /updateLogs`, `POST /probeIp` (fields `Url` / `Family` / `Interface`)
- UI redesign: `static/redesign.css` follows the shadcn/ui language; the login page is a centered
  card, the config page has a section menu (DNS provider / Public IP probe / Webhook / Security)
  with a provider dropdown and a list of saved configs; brand assets are `static/logo.png` and
  `favicon.ico` (`tools/make_brand_assets.py` regenerates them)

## License

MIT (see LICENSE)
