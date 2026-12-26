// The site as a signed-in reader sees it, on this network only:  npm run preview
// Serves dist-preview/ through the real worker/index.js, with stand-ins for what Cloudflare provides:
// Access (a key made at start-up; everyone is preview@example.com), D1 (memory) and R2 (audio/out/).
import { createServer } from 'node:http';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import worker from '../worker/index.js';
const PORT = 4472, DIST = 'dist-preview', TEAM = 'preview.invalid', AUD = 'preview';
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.gif': 'image/gif', '.json': 'application/json', '.xml': 'application/xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.txt': 'text/plain', '.wasm': 'application/wasm' };
const { publicKey, privateKey } = await crypto.subtle.generateKey({ name: 'RSASSA-PKCS1-v1_5', modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: 'SHA-256' }, true, ['sign', 'verify']);
const jwk = { ...(await crypto.subtle.exportKey('jwk', publicKey)), kid: 'k' };
globalThis.fetch = async () => new Response(JSON.stringify({ keys: [jwk] }));
const b64 = (x) => Buffer.from(x).toString('base64url');
async function token() {
  const t = `${b64(JSON.stringify({ alg: 'RS256', kid: 'k' }))}.${b64(JSON.stringify({ aud: AUD, iss: `https://${TEAM}`, email: 'preview@example.com', exp: Date.now() / 1000 + 600 }))}`;
  return `${t}.${b64(await crypto.subtle.sign('RSASSA-PKCS1-v1_5', privateKey, new TextEncoder().encode(t)))}`;
}
const rows = new Map();
const DB = { prepare: (sql) => ({ bind: (email, path, at) => ({
  all: async () => ({ results: [...rows].map(([path, read_at]) => ({ path, read_at })) }),
  run: async () => { if (sql.startsWith('INSERT')) rows.has(path) || rows.set(path, at); else if (path) rows.delete(path); else rows.clear(); },
}) }) };
const AUDIO = { get: async (key, { range } = {}) => {
  const f = join('audio/out', key.replaceAll('/', '__'));
  if (!existsSync(f)) return null;
  const all = readFileSync(f), m = /bytes=(\d*)-(\d*)/.exec(range?.get('range') ?? '');
  if (!m) return { size: all.length, httpEtag: '"p"', body: all };
  const from = m[1] ? +m[1] : all.length - +m[2], to = m[1] && m[2] ? Math.min(+m[2], all.length - 1) : all.length - 1;
  if (from >= all.length) throw new Error('range');
  return { size: all.length, httpEtag: '"p"', range: { offset: from, length: to - from + 1 }, body: all.subarray(from, to + 1) };
} };
const ASSETS = { fetch: async (req) => {
  const p = normalize(decodeURIComponent(new URL(req.url).pathname));
  let f = join(DIST, p);
  if (!f.startsWith(DIST)) return new Response(null, { status: 404 });
  if (existsSync(f) && statSync(f).isDirectory()) {
    if (!p.endsWith('/')) return new Response(null, { status: 307, headers: { location: `${p}/` } });
    f = join(f, 'index.html');
  }
  return existsSync(f) ? new Response(readFileSync(f), { headers: { 'content-type': TYPES[extname(f)] ?? 'application/octet-stream' } })
    : new Response(readFileSync(join(DIST, '404.html')), { status: 404, headers: { 'content-type': TYPES['.html'] } });
} };
createServer(async (req, res) => {
  try {
    if (req.url.startsWith('/cdn-cgi/access/logout')) { res.writeHead(302, { location: '/' }); return res.end(); }
    const headers = new Headers(Object.entries(req.headers).filter(([, v]) => typeof v === 'string'));
    headers.set('cf-access-jwt-assertion', await token());
    const r = await worker.fetch(new Request(`http://${req.headers.host}${req.url}`, { method: req.method, headers }), { ACCESS_TEAM: TEAM, ACCESS_AUD: AUD, DB, AUDIO, ASSETS });
    res.writeHead(r.status, Object.fromEntries(r.headers));
    res.end(Buffer.from(await r.arrayBuffer()));
  } catch (e) { res.writeHead(500); res.end(); }
}).listen(PORT, '0.0.0.0', () => console.log(`preview on http://0.0.0.0:${PORT}`));
