// Macro Monk API: shared posts + web push. One Cloudflare Worker, one KV store.
// Secret needed: ADMIN (the posting key only Jack knows). Push keys are created on first use.
const ORIGIN_OK = ['https://macromonk29.github.io', 'http://localhost:8765'];
const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64u = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
const cors = (req) => { const o = req.headers.get('Origin'); return { 'Access-Control-Allow-Origin': ORIGIN_OK.includes(o) ? o : ORIGIN_OK[0], 'Access-Control-Allow-Headers': 'Content-Type, X-Admin', 'Access-Control-Allow-Methods': 'GET,POST,DELETE,OPTIONS', 'Vary': 'Origin' }; };
const json = (req, body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...cors(req) } });

async function vapid(env) {
  const saved = await env.MM.get('vapid', 'json');
  if (saved) return saved;
  const kp = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
  const pub = b64u(await crypto.subtle.exportKey('raw', kp.publicKey));
  const priv = await crypto.subtle.exportKey('jwk', kp.privateKey);
  const v = { pub, priv };
  await env.MM.put('vapid', JSON.stringify(v));
  return v;
}

async function jwtFor(endpoint, v) {
  const aud = new URL(endpoint).origin;
  const enc = (o) => b64u(new TextEncoder().encode(JSON.stringify(o)));
  const head = enc({ typ: 'JWT', alg: 'ES256' });
  const body = enc({ aud, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: 'mailto:agents@macromonk.local' });
  const key = await crypto.subtle.importKey('jwk', v.priv, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, key, new TextEncoder().encode(head + '.' + body));
  return head + '.' + body + '.' + b64u(sig);
}

// Push with no payload: the app's service worker asks /latest for the text to show.
async function pushAll(env) {
  const v = await vapid(env);
  const list = await env.MM.list({ prefix: 's:' });
  let sent = 0;
  await Promise.all(list.keys.map(async (k) => {
    const sub = await env.MM.get(k.name, 'json');
    if (!sub || !sub.endpoint) return;
    try {
      const r = await fetch(sub.endpoint, { method: 'POST', headers: { Authorization: 'vapid t=' + (await jwtFor(sub.endpoint, v)) + ', k=' + v.pub, TTL: '3600', Urgency: 'high', 'Content-Length': '0' } });
      if (r.status === 404 || r.status === 410) await env.MM.delete(k.name); else if (r.ok) sent++;
    } catch (e) {}
  }));
  return sent;
}

const isAdmin = (req, env) => env.ADMIN && req.headers.get('X-Admin') === env.ADMIN;
const pad = (n) => String(n).padStart(15, '0');

export default {
  async fetch(req, env) {
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(req) });
    const url = new URL(req.url);
    const path = url.pathname;
    try {
      if (path === '/vapid') return json(req, { key: (await vapid(env)).pub });

      if (path === '/posts' && req.method === 'GET') {
        const list = await env.MM.list({ prefix: 'p:', limit: 200 });
        const posts = (await Promise.all(list.keys.map((k) => env.MM.get(k.name, 'json')))).filter(Boolean);
        return json(req, { posts });
      }

      if (path === '/latest' && req.method === 'GET') {
        const list = await env.MM.list({ prefix: 'p:', limit: 1000 });
        const last = list.keys.length ? await env.MM.get(list.keys[list.keys.length - 1].name, 'json') : null;
        return json(req, last ? { type: last.type, text: last.text || '', photo: !!last.img } : {});
      }

      if (path === '/subscribe' && req.method === 'POST') {
        const sub = await req.json();
        if (!sub || !sub.endpoint) return json(req, { error: 'bad subscription' }, 400);
        const id = b64u(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(sub.endpoint))).slice(0, 32);
        await env.MM.put('s:' + id, JSON.stringify(sub));
        return json(req, { ok: true });
      }

      if (path === '/post' && req.method === 'POST') {
        if (!isAdmin(req, env)) return json(req, { error: 'not allowed' }, 401);
        const b = await req.json();
        const text = String(b.text || '').slice(0, 4000);
        const img = typeof b.img === 'string' && b.img.startsWith('data:image/') && b.img.length < 2_500_000 ? b.img : '';
        if (!text && !img) return json(req, { error: 'empty' }, 400);
        const ts = Date.now();
        const post = { id: ts, ts, type: ['trade', 'note', 'breakdown', 'agentlog'].includes(b.type) ? b.type : 'note', text, img };
        await env.MM.put('p:' + pad(ts), JSON.stringify(post));
        const sent = b.notify ? await pushAll(env) : 0;
        return json(req, { ok: true, post, notified: sent });
      }

      if (path.startsWith('/post/') && req.method === 'DELETE') {
        if (!isAdmin(req, env)) return json(req, { error: 'not allowed' }, 401);
        await env.MM.delete('p:' + pad(Number(path.slice(6))));
        return json(req, { ok: true });
      }

      if (path === '/check' && req.method === 'GET') return json(req, { admin: isAdmin(req, env) });
      return json(req, { ok: true, name: 'macro-monk-api' });
    } catch (e) { return json(req, { error: String(e && e.message || e) }, 500); }
  },
};
