import http from 'http'; import fs from 'fs'; import path from 'path';
const T = { html: 'text/html; charset=utf-8', css: 'text/css', js: 'text/javascript', mjs: 'text/javascript', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', woff2: 'font/woff2', svg: 'image/svg+xml', avif: 'image/avif' };
/** routes: { '/fr/': framesDir, '/npm/': node_modules, '/p/': production folder } */
export function serve(routes, port = 0) { const s = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); let f = null; for (const [k, d] of Object.entries(routes)) if (u.startsWith(k)) f = path.join(d, u.slice(k.length)); f ??= path.join(import.meta.dirname, u === '/' ? 'index.html' : u);
  fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream', 'cache-control': 'max-age=60' }); r.end(d); }); }); return new Promise((ok) => s.listen(port, () => ok({ port: s.address().port, close: () => s.close() }))); }
