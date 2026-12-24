// node server.mjs     env: PORT, DB (file), WORKERS (processes sharing the same database), NOW (fixed clock, for tests and recordings), OWNER_KEY (opens the owner's diary; closed without it)
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import cluster from 'node:cluster'; import { Book, BookError } from './lib/book.mjs'; import { SHOP, localNow } from './lib/shop.mjs';
const PORT = +(process.env.PORT || 8080), N = +(process.env.WORKERS || 1), ROOT = path.join(import.meta.dirname, 'public'), now = process.env.NOW ? () => Date.parse(process.env.NOW) : () => Date.now();
const TYPE = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2' };
if (cluster.isPrimary && N > 1) { new Book(process.env.DB || 'shop.db').db.close(); let up = 0; for (let i = 0; i < N; i++) cluster.fork(); cluster.on('listening', () => { if (++up === N) console.log(`ready ${PORT} (${N} processes)`); }); }
else { const book = new Book(process.env.DB || 'shop.db', now);
  const json = (r, c, o) => { r.writeHead(c, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }); r.end(JSON.stringify(o)); };
  const body = (q) => new Promise((ok, no) => { let s = ''; q.on('data', (d) => { s += d; if (s.length > 4096) { no(new BookError('large', 413)); q.destroy(); } }); q.on('end', () => { try { const o = JSON.parse(s); o && typeof o === 'object' ? ok(o) : no(new BookError('json')); } catch { no(new BookError('json')); } }); q.on('error', no); });
  http.createServer(async (q, r) => { try { const u = new URL(q.url, 'http://x'); r.setHeader('x-content-type-options', 'nosniff'); r.setHeader('referrer-policy', 'same-origin');
      if (u.pathname === '/api/shop') return json(r, 200, { ...SHOP, now: localNow(now()) });
      if (u.pathname === '/api/slots') return json(r, 200, book.slots(u.searchParams.get('day') || '', u.searchParams.get('service') || ''));
      if (u.pathname === '/api/book' && q.method === 'POST') return json(r, 201, book.book(await body(q)));
      if (u.pathname === '/api/cancel' && q.method === 'POST') return json(r, 200, book.cancel((await body(q)).token));
      if (u.pathname === '/api/diary') return process.env.OWNER_KEY && q.headers['x-owner-key'] === process.env.OWNER_KEY ? json(r, 200, book.all(u.searchParams.get('day') || '')) : json(r, 403, { error: 'owner' });
      if (u.pathname.startsWith('/api/')) return json(r, 404, { error: 'not found' });
      const f = path.join(ROOT, path.normalize(decodeURIComponent(u.pathname)).replace(/\/$/, '/index.html')); if (!f.startsWith(ROOT + path.sep)) return json(r, 403, { error: 'path' });
      fs.readFile(f, (e, d) => { if (e) return json(r, 404, { error: 'not found' }); r.writeHead(200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=300' }); r.end(d); });
    } catch (e) { if (r.headersSent) return r.end(); e instanceof BookError ? json(r, e.status, { error: e.code }) : (console.error(e), json(r, 500, { error: 'server' })); } }).listen(PORT, () => N > 1 || console.log(`ready ${PORT}`)); }
