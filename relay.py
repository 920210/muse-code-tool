# -*- coding: utf-8 -*-
"""本机中继：给 muse-code-tool 转发 memom / mail.tm 请求（解决浏览器跨域）。
用法：python relay.py   （监听 http://127.0.0.1:8790）
只允许转发到白名单里的三个邮箱服务，其它一律 403。
"""
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("MUSE_RELAY_PORT", "8790"))
ALLOW_HOSTS = {"tfm.memom.mom", "api.mail.tm", "mail.jiedia.me"}
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# 清掉系统代理（本机代理经常失效，导致中继自己连不上外网）
for _k in list(os.environ):
    if "proxy" in _k.lower():
        del os.environ[_k]

# Windows 下 IPv6 到 Cloudflare 常卡，统一走 IPv4
_orig_gai = socket.getaddrinfo


def _gai4(host, port, family=0, type=0, proto=0, flags=0):
    return _orig_gai(host, port, socket.AF_INET, type, proto, flags)


socket.getaddrinfo = _gai4


def _cors(origin):
    return {
        "Access-Control-Allow-Origin": origin or "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Authorization, Content-Type, Accept",
        "Access-Control-Max-Age": "86400",
        "Access-Control-Allow-Private-Network": "true",
        "Vary": "Origin",
    }


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        try:
            sys.stdout.write("[relay] " + (fmt % args) + "\n")
            sys.stdout.flush()
        except Exception:
            pass

    def _send(self, status, body=b"", ctype="application/json; charset=utf-8", origin=None):
        if isinstance(body, str):
            body = body.encode("utf-8", "ignore")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in _cors(origin).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _handle_preflight_or_health(self):
        parsed = urllib.parse.urlparse(self.path)
        qs0 = urllib.parse.parse_qs(parsed.query)
        origin = self.headers.get("Origin")
        if parsed.path in ("/", "/index.html") and self.command in ("GET", "HEAD") and not qs0.get("url"):
            idx = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
            if os.path.exists(idx):
                with open(idx, "rb") as f:
                    data = f.read()
                self._send(200, data, "text/html; charset=utf-8", origin)
                return True
        if parsed.path == "/health":
            self._send(200, b"muse-mail-relay ok", "text/plain; charset=utf-8", origin)
            return True
        if self.command == "OPTIONS":
            self.send_response(204)
            for k, v in _cors(origin).items():
                self.send_header(k, v)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return True
        return False

    def do_OPTIONS(self):
        self._handle_preflight_or_health()

    def do_HEAD(self):
        if not self._handle_preflight_or_health():
            self._relay()

    def do_GET(self):
        if not self._handle_preflight_or_health():
            self._relay()

    def do_POST(self):
        self._relay()

    def _relay(self):
        origin = self.headers.get("Origin")
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        target = (qs.get("url") or [""])[0]
        try:
            t = urllib.parse.urlparse(target)
        except Exception:
            t = None
        if not t or t.scheme != "https" or t.hostname not in ALLOW_HOSTS:
            self._send(403, json.dumps({"ok": False, "message": "host not allowed"}), origin=origin)
            return
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length > 0 else None
        hdrs = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
        for h in ("Authorization", "Content-Type", "Accept"):
            v = self.headers.get(h)
            if v:
                hdrs[h] = v
        req = urllib.request.Request(t.geturl(), data=body, headers=hdrs, method=self.command)
        last_err = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    raw = resp.read()
                    self._send(resp.status, raw, resp.headers.get("Content-Type") or "application/json", origin)
                    return
            except urllib.error.HTTPError as e:
                try:
                    raw = e.read()
                except Exception:
                    raw = b""
                ct = e.headers.get("Content-Type") if e.headers else "application/json"
                if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                    last_err = "HTTP %d" % e.code
                    time.sleep(1.5 + attempt)
                    continue
                self._send(e.code, raw, ct or "application/json", origin)
                return
            except Exception as e:
                last_err = "%s: %s" % (type(e).__name__, str(e)[:120])
                if attempt < 2:
                    time.sleep(1.5 + attempt)
                    continue
        msg = json.dumps({"ok": False, "message": "upstream error: %s" % (last_err or "unknown")})
        self._send(502, msg, origin=origin)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("[relay] muse-mail-relay listening on http://127.0.0.1:%d" % PORT, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()