# Muse 验证码取件

纯静态网页（GitHub Pages），给 Muse 注册 / 登录时用邮箱取验证码，支持三个邮箱平台：

| 邮箱后缀 | 平台 | 取码方式 |
|---|---|---|
| `@jiedia.me` | Xi Mail 自建邮箱 | 官方接口直连（内置管理员账号） |
| `@memom.mom` | memom 临时邮箱 | memom API（内置 API key），查已注册过的地址也能读历史邮件 |
| 其他（`@euploading.com` 等） | mail.tm | 内置已保存的邮箱密码表，登录后读收件箱 |

用法：

1. 输入注册时用的完整邮箱（或者只输前缀，已知前缀会自动补全对应平台后缀；也可点「▾ 已注册邮箱」直接选）
2. 点「获取验证码」
3. 页面显示最新 6 位验证码，点大数字即可复制；最近 6 封邮件列在下面，点带码的邮件也能复制
4. 没邮件/没码时每 5 秒自动刷新，取到码后自动停

## 中继（memom / mail.tm 需要）

`api.mail.tm` 和 `tfm.memom.mom` 的接口不返回 CORS 头，浏览器不允许网页从别的域名直接读取，所以这两个平台要走一个「中继」转发（只转发白名单内的三个邮箱服务）。

- 本机：直接运行 `relay.py`（或双击 `start_relay.bat`，监听 `http://127.0.0.1:8790`）。它同时托管页面本体，电脑上直接打开 **http://127.0.0.1:8790/** 即可，三个平台全部可用、无跨域问题；在这台电脑上打开 GitHub Pages 版时，Chrome/Edge 会弹「访问本地网络设备」授权，点允许后也会自动走本机中继。
- 公网（手机也能用）：把 `worker/` 目录部署为 Cloudflare Worker（`cd worker && wrangler deploy`），得到 `https://muse-mail-relay.<你的子域>.workers.dev`，填到页面右上角「设置 → 中继地址」并保存。

## 部署

无需构建，直接把这个目录推到 GitHub 仓库并开启 Pages（分支 `main`，目录 `/`）即可。

## 目录

- `index.html` — 页面本体（逻辑和内置配置都在这里）
- `relay.py` — 本机中继（Python 标准库，无依赖）
- `worker/worker.js`、`worker/wrangler.toml` — Cloudflare Worker 版中继
- `start_relay.bat` — Windows 下双击启动本机中继

## 配置

页面右上角「设置」可改 Xi Mail 地址/管理员账号、默认后缀、中继地址；配置保存在浏览器 localStorage。