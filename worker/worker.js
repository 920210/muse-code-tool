// Cloudflare Worker: 极简白名单中继（给 muse-code-tool 用）
// 只允许转发到 tfm.memom.mom / api.mail.tm / mail.jiedia.me，其它一律 403。
const ALLOW_HOSTS = new Set(["tfm.memom.mom", "api.mail.tm", "mail.jiedia.me"]);
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";

function corsHeaders(request) {
  const origin = request.headers.get("Origin") || "*";
  return {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type, Accept",
    "Access-Control-Max-Age": "86400",
    "Access-Control-Allow-Private-Network": "true",
    "Vary": "Origin",
  };
}

function json(status, obj, request) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: Object.assign({ "Content-Type": "application/json; charset=utf-8" }, corsHeaders(request)),
  });
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return new Response("muse-mail-relay ok", { headers: corsHeaders(request) });
    }
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(request) });
    }
    const target = url.searchParams.get("url") || "";
    let t;
    try {
      t = new URL(target);
    } catch (e) {
      return json(400, { ok: false, message: "bad url" }, request);
    }
    if (t.protocol !== "https:" || !ALLOW_HOSTS.has(t.hostname)) {
      return json(403, { ok: false, message: "host not allowed" }, request);
    }
    const headers = new Headers();
    for (const h of ["authorization", "content-type", "accept"]) {
      const v = request.headers.get(h);
      if (v) headers.set(h, v);
    }
    headers.set("User-Agent", UA);
    headers.set("Accept-Language", "zh-CN,zh;q=0.9,en;q=0.8");
    const init = { method: request.method, headers, redirect: "manual" };
    if (request.method !== "GET" && request.method !== "HEAD") {
      init.body = await request.arrayBuffer();
    }
    let res;
    try {
      res = await fetch(t.toString(), init);
    } catch (e) {
      return json(502, { ok: false, message: "upstream fetch failed: " + String(e) }, request);
    }
    const out = new Headers();
    const ct = res.headers.get("content-type");
    if (ct) out.set("Content-Type", ct);
    const ch = corsHeaders(request);
    for (const k of Object.keys(ch)) out.set(k, ch[k]);
    return new Response(res.body, { status: res.status, headers: out });
  },
};