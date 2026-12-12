'use strict';
const fs = require('fs');
const path = require('path');
const http = require('http');
const { openDatabase } = require('./db');
const sec = require('./security');
const analytics = require('./analytics');
const { setOwner } = require('./owner');

const PUBLIC_DIR = path.join(__dirname, '..', 'public');
const SESSION_COOKIE = 'at_session';
const SESSION_MS = 12 * 60 * 60 * 1000;
const LOGIN_WINDOW_MS = 15 * 60 * 1000;
const LINK_ID_RE = /^[A-Za-z0-9_-]{22}$/;
const BODY_LIMIT = 16 * 1024;

// Static files are served from this allow-list only. Nothing else in the project is reachable.
const STATIC = {
  '/': ['index.html', 'text/html; charset=utf-8'],
  '/index.html': ['index.html', 'text/html; charset=utf-8'],
  '/privacy': ['privacy.html', 'text/html; charset=utf-8'],
  '/privacy.html': ['privacy.html', 'text/html; charset=utf-8'],
  '/app.js': ['app.js', 'text/javascript; charset=utf-8'],
  '/styles.css': ['styles.css', 'text/css; charset=utf-8'],
  '/favicon.svg': ['favicon.svg', 'image/svg+xml'],
};

const CSP = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self'",
  "img-src 'self' data:",
  "connect-src 'self'",
  "font-src 'self'",
  "object-src 'none'",
  "base-uri 'none'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join('; ');

function httpError(status, message) {
  const err = new Error(message);
  err.status = status;
  return err;
}

function readJson(req) {
  return new Promise((resolve, reject) => {
    const type = String(req.headers['content-type'] || '').split(';')[0].trim().toLowerCase();
    if (type !== 'application/json') return reject(httpError(415, 'Send the request as JSON.'));
    const declared = Number(req.headers['content-length'] || 0);
    if (declared > BODY_LIMIT) return reject(httpError(413, 'The request is too large.'));
    const chunks = [];
    let size = 0;
    let failed = false;
    req.on('data', (chunk) => {
      if (failed) return;
      size += chunk.length;
      if (size > BODY_LIMIT) {
        failed = true;
        reject(httpError(413, 'The request is too large.'));
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      if (failed) return;
      try {
        const parsed = chunks.length ? JSON.parse(Buffer.concat(chunks).toString('utf8')) : {};
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) throw new Error('not an object');
        resolve(parsed);
      } catch (e) {
        reject(httpError(400, 'The request body is not valid JSON.'));
      }
    });
    req.on('error', () => {
      failed = true;
      reject(httpError(400, 'The request could not be read.'));
    });
  });
}

function createApp({ config, now = () => Date.now(), logger = console }) {
  const db = openDatabase(config.dbFile);
  const securityHeaders = {
    'Content-Security-Policy': CSP,
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=()',
    'Cross-Origin-Opener-Policy': 'same-origin',
    ...(config.cookieSecure ? { 'Strict-Transport-Security': 'max-age=31536000' } : {}),
  };
  const NO_STORE = { 'Cache-Control': 'no-store' };
  const loginIp = new sec.RateLimiter({ max: 30, windowMs: LOGIN_WINDOW_MS, now });
  const loginAccount = new sec.RateLimiter({ max: 5, windowMs: LOGIN_WINDOW_MS, now });
  const ACCOUNT_KEY = 'owner-account';

  function send(res, status, body, extraHeaders = {}) {
    const isText = typeof body === 'string';
    const payload = isText ? body : JSON.stringify(body);
    res.writeHead(status, {
      ...securityHeaders,
      'Content-Type': isText ? 'text/plain; charset=utf-8' : 'application/json; charset=utf-8',
      'Content-Length': Buffer.byteLength(payload),
      ...extraHeaders,
    });
    res.end(payload);
  }

  function readCookie(req, name) {
    const raw = req.headers.cookie || '';
    for (const part of raw.split(';')) {
      const i = part.indexOf('=');
      if (i > 0 && part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
    }
    return null;
  }

  function sessionCookie(token, maxAgeSeconds) {
    const parts = [`${SESSION_COOKIE}=${token}`, 'Path=/', 'HttpOnly', 'SameSite=Strict', `Max-Age=${maxAgeSeconds}`];
    if (config.cookieSecure) parts.push('Secure');
    return parts.join('; ');
  }

  function clientIp(req) {
    if (config.trustProxy) {
      const forwarded = req.headers['x-forwarded-for'];
      if (typeof forwarded === 'string' && forwarded) return forwarded.split(',')[0].trim();
    }
    return req.socket.remoteAddress || 'unknown';
  }

  function header(req, name) {
    const v = req.headers[name];
    return typeof v === 'string' ? v : '';
  }

  function countryFrom(req) {
    if (!config.countryHeader) return null;
    const v = header(req, config.countryHeader);
    return /^[A-Z]{2}$/.test(v) ? v : null;
  }

  function getSetting(key, fallback) {
    const row = db.prepare('SELECT value FROM settings WHERE key = ?').get(key);
    return row ? row.value : fallback;
  }

  function expectedOrigin(req) {
    if (config.publicOrigin) return config.publicOrigin;
    return `${config.cookieSecure ? 'https' : 'http'}://${req.headers.host}`;
  }

  function currentSession(req) {
    const token = readCookie(req, SESSION_COOKIE);
    if (!token || token.length > 100) return null;
    const tokenHash = sec.sha256(token);
    const row = db.prepare('SELECT csrf_token, expires_at FROM sessions WHERE token_hash = ?').get(tokenHash);
    if (!row || row.expires_at <= now()) return null;
    return { tokenHash, csrf: row.csrf_token };
  }

  function requireAuth(req, { write = false } = {}) {
    const session = currentSession(req);
    if (!session) throw httpError(401, 'Sign in to continue.');
    if (write) {
      const sent = header(req, 'x-csrf-token');
      if (!sent || !sec.safeEqual(sent, session.csrf)) {
        throw httpError(403, 'Security check failed. Reload the page and try again.');
      }
    }
    return session;
  }

  function ownerRow() {
    return db.prepare('SELECT username, password_salt, password_hash FROM owner WHERE id = 1').get();
  }

  // ---------- API handlers. Each returns { status, body, headers? } ----------

  function sessionInfo(req) {
    const owner = ownerRow();
    const session = currentSession(req);
    const authenticated = Boolean(owner && session);
    return {
      status: 200,
      body: {
        setup: Boolean(owner),
        authenticated,
        username: authenticated ? owner.username : null,
        csrfToken: authenticated ? session.csrf : null,
      },
    };
  }

  async function login(req) {
    const body = await readJson(req);
    const username = typeof body.username === 'string' ? body.username.trim() : '';
    const password = typeof body.password === 'string' ? body.password : '';
    const ip = clientIp(req);
    if (!loginIp.check(ip) || !loginAccount.check(ACCOUNT_KEY)) {
      const wait = Math.max(loginIp.retryAfterSeconds(ip), loginAccount.retryAfterSeconds(ACCOUNT_KEY), 60);
      return {
        status: 429,
        body: { error: 'Too many sign-in attempts. Wait 15 minutes and try again.' },
        headers: { 'Retry-After': String(wait) },
      };
    }
    const owner = ownerRow();
    if (!owner) {
      return { status: 503, body: { error: 'The owner account is not set up yet. Run: npm run set-owner -- <username>' } };
    }
    // Always run the password check so that wrong usernames take the same time.
    const passwordOk = password.length > 0 && sec.verifyPassword(password, owner.password_salt, owner.password_hash);
    const usernameOk = username === owner.username;
    if (!(passwordOk && usernameOk)) {
      loginIp.hit(ip);
      loginAccount.hit(ACCOUNT_KEY);
      return { status: 401, body: { error: 'Wrong username or password.' } };
    }
    loginAccount.reset(ACCOUNT_KEY);
    const token = sec.randomToken(32);
    const csrf = sec.randomToken(24);
    const t = now();
    db.prepare('INSERT INTO sessions (token_hash, csrf_token, created_at, expires_at) VALUES (?, ?, ?, ?)')
      .run(sec.sha256(token), csrf, t, t + SESSION_MS);
    db.prepare('UPDATE owner SET last_login_at = ? WHERE id = 1').run(new Date(t).toISOString());
    return {
      status: 200,
      body: { ok: true, username: owner.username, csrfToken: csrf },
      headers: { 'Set-Cookie': sessionCookie(token, SESSION_MS / 1000) },
    };
  }

  function logout(req) {
    const session = requireAuth(req, { write: true });
    db.prepare('DELETE FROM sessions WHERE token_hash = ?').run(session.tokenHash);
    return { status: 200, body: { ok: true }, headers: { 'Set-Cookie': sessionCookie('', 0) } };
  }

  function overview(req) {
    requireAuth(req);
    return { status: 200, body: analytics.overview(db, now()) };
  }

  function listLinks(req) {
    requireAuth(req);
    const cutoff = now() - analytics.RETENTION_MS;
    const links = db.prepare(`
      SELECT l.id, l.title, l.destination, l.created_at AS createdAt,
        (SELECT COUNT(*) FROM clicks c WHERE c.link_id = l.id AND c.clicked_at >= ?) AS clicks,
        (SELECT MAX(c.clicked_at) FROM clicks c WHERE c.link_id = l.id AND c.clicked_at >= ?) AS lastClickAt
      FROM links l ORDER BY l.created_at DESC
    `).all(cutoff, cutoff);
    return { status: 200, body: { links } };
  }

  async function createLink(req) {
    requireAuth(req, { write: true });
    const body = await readJson(req);
    const dest = sec.validateDestination(body.destination, { ownOrigin: config.publicOrigin });
    if (dest.error) throw httpError(400, dest.error);
    const label = sec.validateTitle(body.title);
    if (label.error) throw httpError(400, label.error);

    let id = null;
    for (let attempt = 0; attempt < 5 && !id; attempt++) {
      const candidate = sec.randomLinkId();
      try {
        db.prepare('INSERT INTO links (id, destination, title, created_at) VALUES (?, ?, ?, ?)')
          .run(candidate, dest.url, label.title, now());
        id = candidate;
      } catch (err) {
        if (!/UNIQUE constraint failed/.test(err.message)) throw err;
      }
    }
    if (!id) throw new Error('Could not allocate a unique link id');
    return {
      status: 201,
      body: { id, shortPath: `/t/${id}`, destination: dest.url, title: label.title, createdAt: now() },
    };
  }

  function linkDetail(req, id) {
    requireAuth(req);
    const link = db.prepare('SELECT id, destination, title, created_at AS createdAt FROM links WHERE id = ?').get(id);
    if (!link) throw httpError(404, 'That link does not exist, or it was deleted.');
    return { status: 200, body: { link, stats: analytics.linkStats(db, id, now()) } };
  }

  function deleteLink(req, id) {
    requireAuth(req, { write: true });
    // ON DELETE CASCADE removes the clicks and visitor identifiers too.
    const result = db.prepare('DELETE FROM links WHERE id = ?').run(id);
    if (result.changes === 0) throw httpError(404, 'That link does not exist, or it was deleted.');
    return { status: 200, body: { deleted: true } };
  }

  function getSettings(req) {
    requireAuth(req);
    return { status: 200, body: { analyticsMode: getSetting('analytics_mode', 'full') } };
  }

  async function putSettings(req) {
    requireAuth(req, { write: true });
    const body = await readJson(req);
    if (body.analyticsMode !== 'full' && body.analyticsMode !== 'minimal') {
      throw httpError(400, 'Choose "full" or "minimal".');
    }
    db.prepare('INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value')
      .run('analytics_mode', body.analyticsMode);
    return { status: 200, body: { analyticsMode: body.analyticsMode } };
  }

  async function changePassword(req) {
    const session = requireAuth(req, { write: true });
    const body = await readJson(req);
    if (loginAccount.check(ACCOUNT_KEY) === false) {
      throw httpError(429, 'Too many failed attempts. Wait 15 minutes and try again.');
    }
    const owner = ownerRow();
    const currentOk = typeof body.currentPassword === 'string' && body.currentPassword.length > 0 &&
      sec.verifyPassword(body.currentPassword, owner.password_salt, owner.password_hash);
    if (!currentOk) {
      loginAccount.hit(ACCOUNT_KEY);
      throw httpError(403, 'The current password is wrong.');
    }
    loginAccount.reset(ACCOUNT_KEY);
    const problem = sec.validatePassword(body.newPassword);
    if (problem) throw httpError(400, problem);
    if (body.newPassword === body.currentPassword) throw httpError(400, 'Choose a password you have not used just now.');
    const { salt, hash } = sec.hashPassword(body.newPassword);
    db.prepare('UPDATE owner SET password_salt = ?, password_hash = ?, updated_at = ? WHERE id = 1')
      .run(salt, hash, new Date(now()).toISOString());
    // Sign out every other session. The current one stays signed in.
    db.prepare('DELETE FROM sessions WHERE token_hash <> ?').run(session.tokenHash);
    return { status: 200, body: { ok: true } };
  }

  function revokeAll(req) {
    const session = requireAuth(req, { write: true });
    db.prepare('DELETE FROM sessions WHERE token_hash = ?').run(session.tokenHash);
    db.prepare('DELETE FROM sessions').run();
    return { status: 200, body: { ok: true }, headers: { 'Set-Cookie': sessionCookie('', 0) } };
  }

  const API_ROUTES = [
    ['GET', /^\/api\/session$/, (req) => sessionInfo(req)],
    ['POST', /^\/api\/login$/, (req) => login(req)],
    ['POST', /^\/api\/logout$/, (req) => logout(req)],
    ['GET', /^\/api\/overview$/, (req) => overview(req)],
    ['GET', /^\/api\/links$/, (req) => listLinks(req)],
    ['POST', /^\/api\/links$/, (req) => createLink(req)],
    ['GET', /^\/api\/links\/([A-Za-z0-9_-]{22})$/, (req, id) => linkDetail(req, id)],
    ['DELETE', /^\/api\/links\/([A-Za-z0-9_-]{22})$/, (req, id) => deleteLink(req, id)],
    ['GET', /^\/api\/settings$/, (req) => getSettings(req)],
    ['PUT', /^\/api\/settings$/, (req) => putSettings(req)],
    ['POST', /^\/api\/account\/password$/, (req) => changePassword(req)],
    ['POST', /^\/api\/account\/revoke-all$/, (req) => revokeAll(req)],
  ];

  async function handleApi(req, res, pathname) {
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      // Cross-site writes are refused outright. SameSite=Strict cookies and the CSRF token are the second and third layers.
      const origin = req.headers.origin;
      if (origin !== undefined && origin !== expectedOrigin(req)) {
        throw httpError(403, 'Cross-site request blocked.');
      }
    }
    let matched = null;
    let pathMatched = false;
    for (const [method, pattern, run] of API_ROUTES) {
      const m = pattern.exec(pathname);
      if (!m) continue;
      pathMatched = true;
      if (method === req.method) { matched = { run, args: m.slice(1) }; break; }
    }
    if (!matched) {
      if (pathMatched) return send(res, 405, { error: 'Method not allowed.' }, NO_STORE);
      return send(res, 404, { error: 'Not found.' }, NO_STORE);
    }
    const out = await matched.run(req, ...matched.args);
    return send(res, out.status, out.body, { ...NO_STORE, ...(out.headers || {}) });
  }

  // ---------- Public tracking redirect ----------

  function handleRedirect(req, res, id) {
    if (!LINK_ID_RE.test(id)) return send(res, 404, 'Not found', NO_STORE);
    const link = db.prepare('SELECT id, destination FROM links WHERE id = ?').get(id);
    if (!link) return send(res, 404, 'Not found', NO_STORE);
    // Re-validate the stored destination on every redirect (defence in depth).
    const check = sec.validateDestination(link.destination, { ownOrigin: config.publicOrigin });
    if (check.error) {
      logger.error(`Refusing to redirect link ${link.id}: stored destination no longer validates`);
      return send(res, 404, 'Not found', NO_STORE);
    }
    // Do Not Track and Global Privacy Control are treated as an objection: count only.
    const objects = header(req, 'dnt') === '1' || header(req, 'sec-gpc') === '1';
    const mode = objects || getSetting('analytics_mode', 'full') === 'minimal' ? 'minimal' : 'full';
    try {
      analytics.recordClick(db, {
        linkId: link.id,
        at: now(),
        userAgent: header(req, 'user-agent').slice(0, 512),
        ip: clientIp(req),
        country: countryFrom(req),
        mode,
        secret: config.secret,
      });
    } catch (err) {
      // Never block the visitor because analytics failed. Log only the error class, never visitor data.
      logger.error('Click could not be recorded:', err.code || err.name);
    }
    res.writeHead(302, {
      ...securityHeaders,
      Location: check.url,
      'Cache-Control': 'no-store',
      'X-Robots-Tag': 'noindex, nofollow',
      'Content-Length': 0,
    });
    res.end();
  }

  function serveStatic(req, res, pathname) {
    const entry = STATIC[pathname];
    if (!entry) return send(res, 404, 'Not found', NO_STORE);
    const [file, type] = entry;
    let content;
    try {
      content = fs.readFileSync(path.join(PUBLIC_DIR, file));
    } catch (e) {
      return send(res, 404, 'Not found', NO_STORE);
    }
    if (req.method === 'HEAD') {
      res.writeHead(200, { ...securityHeaders, 'Content-Type': type, 'Content-Length': content.length });
      return res.end();
    }
    res.writeHead(200, { ...securityHeaders, 'Content-Type': type, 'Content-Length': content.length, 'Cache-Control': 'no-cache' });
    res.end(content);
  }

  async function handle(req, res) {
    let url;
    try {
      url = new URL(req.url, 'http://localhost');
    } catch (e) {
      return send(res, 400, 'Bad request', NO_STORE);
    }
    try {
      const p = url.pathname;
      if (p.startsWith('/api/')) return await handleApi(req, res, p);
      if (req.method !== 'GET' && req.method !== 'HEAD') {
        return send(res, 405, 'Method not allowed', { Allow: 'GET, HEAD' });
      }
      if (p.startsWith('/t/')) return handleRedirect(req, res, p.slice(3));
      return serveStatic(req, res, p);
    } catch (err) {
      if (err.status) {
        return send(res, err.status, { error: err.message }, NO_STORE);
      }
      logger.error('Unexpected error:', err && err.message);
      return send(res, 500, { error: 'Something went wrong. Please try again.' }, NO_STORE);
    }
  }

  const server = http.createServer((req, res) => { handle(req, res); });
  server.requestTimeout = 15000;
  server.headersTimeout = 10000;

  return {
    server,
    db,
    purge: () => analytics.purgeExpired(db, now()),
    setOwner: (username, password) => setOwner(db, username, password, now()),
    close: () => new Promise((resolve) => server.close(() => { db.close(); resolve(); })),
  };
}

module.exports = { createApp, SESSION_COOKIE };
