# Muse 验证码取件

一个纯静态网页（GitHub Pages），用来给 `@jiedia.me`（Xi Mail 自建邮箱）里的 Muse 注册账号取验证码：

1. 输入注册时用的邮箱（只输前缀也行，会自动补 `@jiedia.me`）
2. 点「获取验证码」
3. 页面自动查询 Xi Mail 后台并提取最新 6 位验证码，点大数字即可复制；没收到邮件时每 5 秒自动刷新

## 部署

无需构建，直接把这个目录推到 GitHub 仓库并开启 Pages（分支 `main`，目录 `/`）即可。

## 配置

页面右上角「设置」里可以改 Xi Mail 地址、管理员账号、默认后缀。默认已内置，保存在浏览器 localStorage，不会上传。

## 接口

- `POST /api/login` → token
- `GET /api/account/list` → 找到对应邮箱的 accountId
- `GET /api/email/list?accountId=…&size=20&type=0&timeSort=0&emailId=0` → 邮件列表
- `GET /api/email/content?emailId=…` → 邮件正文（列表没带码时兜底）