'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const { createApp } = require('../src/app');

const START = Date.parse('2026-06-01T12:00:00Z');
const OWNER = { username: 'owner', password: 'correct horse battery staple' };

// Creates an isolated app with its own temporary database and a controllable clock.
async function startTestApp({ trustProxy = false, countryHeader = null, publicOrigin = null } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'anouar-test-'));
  const config = {
    port: 0,
    host: '127.0.0.1',
    dataDir: dir,
    dbFile: path.join(dir, 'test.sqlite'),
    secret: 'test-secret-with-at-least-32-characters-0123',
    publicOrigin,
    cookieSecure: false,
    trustProxy,
    countryHeader,
  };
  const clock = { t: START };
  const logs = [];
  const logger = { error: (...args) => logs.push(args.join(' ')), log: () => {} };
  const app = createApp({ config, now: () => clock.t, logger });
  await new Promise((resolve) => app.server.listen(0, '127.0.0.1', resolve));
  const { port } = app.server.address();
  const base = `http://127.0.0.1:${port}`;
  return {
    app,
    base,
    config,
    dir,
    logs,
    clock,
    advance(ms) { clock.t += ms; },
    async stop() {
      await app.close();
      fs.rmSync(dir, { recursive: true, force: true });
    },
  };
}

async function call(base, method, pathname, { json, raw, cookie, csrf, headers = {} } = {}) {
  const h = { ...headers };
  if (cookie) h.cookie = cookie;
  if (csrf) h['x-csrf-token'] = csrf;
  let body;
  if (json !== undefined) {
    h['content-type'] = 'application/json';
    body = JSON.stringify(json);
  } else if (raw !== undefined) {
    h['content-type'] = h['content-type'] || 'text/plain';
    body = raw;
  }
  const res = await fetch(base + pathname, { method, headers: h, body, redirect: 'manual' });
  const text = await res.text();
  let data = null;
  try { data = JSON.parse(text); } catch (e) { /* not JSON */ }
  return { status: res.status, headers: res.headers, data, text };
}

function sessionCookieFrom(res) {
  const raw = res.headers.get('set-cookie') || '';
  return raw.split(';')[0];
}

async function login(base, { username = OWNER.username, password = OWNER.password, headers } = {}) {
  const res = await call(base, 'POST', '/api/login', { json: { username, password }, headers });
  return { res, cookie: sessionCookieFrom(res.headers ? res : res), csrf: res.data && res.data.csrfToken };
}

module.exports = { startTestApp, call, login, sessionCookieFrom, OWNER, START };
