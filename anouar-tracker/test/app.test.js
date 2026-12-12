'use strict';
const { test, describe, before, after } = require('node:test');
const assert = require('node:assert/strict');
const { startTestApp, call, login, sessionCookieFrom, OWNER } = require('./helpers');
const sec = require('../src/security');
const { DAY_MS, RETENTION_MS } = require('../src/analytics');

const FAKE_ID = 'A'.repeat(22);

describe('owner account, login and sessions', () => {
  let t;
  before(async () => { t = await startTestApp(); });
  after(async () => { await t.stop(); });

  test('before setup, the session endpoint reports no owner and login is refused', async () => {
    const s = await call(t.base, 'GET', '/api/session');
    assert.equal(s.status, 200);
    assert.equal(s.data.setup, false);
    assert.equal(s.data.authenticated, false);
    const l = await call(t.base, 'POST', '/api/login', { json: OWNER });
    assert.equal(l.status, 503);
  });

  test('there is no public registration route', async () => {
    const r = await call(t.base, 'POST', '/api/register', { json: OWNER });
    assert.equal(r.status, 404);
  });

  test('owner can be created from the CLI function, and the password is stored hashed', async () => {
    t.app.setOwner(OWNER.username, OWNER.password);
    const row = t.app.db.prepare('SELECT * FROM owner WHERE id = 1').get();
    assert.equal(row.username, OWNER.username);
    assert.ok(!JSON.stringify(row).includes(OWNER.password), 'plain password must not be stored');
    assert.ok(row.password_hash.length > 60);
  });

  test('weak owner passwords and invalid usernames are refused', () => {
    assert.throws(() => t.app.setOwner('owner', 'short'), /at least 12/);
    assert.throws(() => t.app.setOwner('bad name!', 'a long enough password'), /Username must be/);
  });

  test('wrong password and wrong username both get 401 with the same message', async () => {
    const wrongPass = await call(t.base, 'POST', '/api/login', { json: { username: OWNER.username, password: 'nope nope nope' } });
    const wrongUser = await call(t.base, 'POST', '/api/login', { json: { username: 'someone', password: OWNER.password } });
    assert.equal(wrongPass.status, 401);
    assert.equal(wrongUser.status, 401);
    assert.equal(wrongPass.data.error, wrongUser.data.error);
  });

  test('correct login sets an HttpOnly, SameSite=Strict session cookie and returns a CSRF token', async () => {
    const res = await call(t.base, 'POST', '/api/login', { json: OWNER });
    assert.equal(res.status, 200);
    const setCookie = res.headers.get('set-cookie');
    assert.match(setCookie, /^at_session=[A-Za-z0-9_-]{40,}/);
    assert.match(setCookie, /HttpOnly/);
    assert.match(setCookie, /SameSite=Strict/);
    assert.match(setCookie, /Path=\//);
    assert.ok(res.data.csrfToken && res.data.csrfToken.length >= 30);
    // The session token itself is never stored, only its hash.
    const token = setCookie.split(';')[0].slice('at_session='.length);
    const dump = JSON.stringify(t.app.db.prepare('SELECT * FROM sessions').all());
    assert.ok(!dump.includes(token));
  });

  test('dashboard APIs refuse unauthenticated requests', async () => {
    for (const p of ['/api/overview', '/api/links', `/api/links/${FAKE_ID}`, '/api/settings']) {
      const r = await call(t.base, 'GET', p);
      assert.equal(r.status, 401, p);
    }
  });

  test('a valid session can read its own state', async () => {
    const { cookie } = await login(t.base);
    const s = await call(t.base, 'GET', '/api/session', { cookie });
    assert.equal(s.data.authenticated, true);
    assert.equal(s.data.username, OWNER.username);
  });

  test('writes without a CSRF token are refused even with a valid session', async () => {
    const { cookie } = await login(t.base);
    const r = await call(t.base, 'POST', '/api/links', { cookie, json: { destination: 'https://example.com' } });
    assert.equal(r.status, 403);
    const bad = await call(t.base, 'POST', '/api/links', { cookie, csrf: 'forged', json: { destination: 'https://example.com' } });
    assert.equal(bad.status, 403);
  });

  test('cross-site writes are refused by the Origin check', async () => {
    const { cookie, csrf } = await login(t.base);
    const r = await call(t.base, 'POST', '/api/links', {
      cookie, csrf, json: { destination: 'https://example.com' }, headers: { origin: 'https://evil.example' },
    });
    assert.equal(r.status, 403);
  });

  test('logout ends the session on the server, not just in the browser', async () => {
    const { cookie, csrf } = await login(t.base);
    const out = await call(t.base, 'POST', '/api/logout', { cookie, csrf });
    assert.equal(out.status, 200);
    assert.match(out.headers.get('set-cookie'), /Max-Age=0/);
    const after = await call(t.base, 'GET', '/api/overview', { cookie });
    assert.equal(after.status, 401, 'the old cookie must stop working');
  });

  test('login attempts are rate limited: 5 failures lock the owner account for 15 minutes', async () => {
    const attempt = () => call(t.base, 'POST', '/api/login', { json: { username: OWNER.username, password: 'wrong wrong wrong' } });
    for (let i = 0; i < 5; i++) assert.equal((await attempt()).status, 401);
    const blocked = await call(t.base, 'POST', '/api/login', { json: OWNER });
    assert.equal(blocked.status, 429);
    assert.ok(Number(blocked.headers.get('retry-after')) > 0);
    // The lock clears once the window has passed.
    t.advance(15 * 60 * 1000 + 1000);
    const ok = await call(t.base, 'POST', '/api/login', { json: OWNER });
    assert.equal(ok.status, 200);
  });

  test('sessions expire after 12 hours', async () => {
    const { cookie } = await login(t.base);
    t.advance(11 * 60 * 60 * 1000);
    assert.equal((await call(t.base, 'GET', '/api/overview', { cookie })).status, 200);
    t.advance(2 * 60 * 60 * 1000);
    assert.equal((await call(t.base, 'GET', '/api/overview', { cookie })).status, 401);
  });

  test('a login body that is not JSON, or is too large, is rejected', async () => {
    const notJson = await call(t.base, 'POST', '/api/login', { raw: 'username=owner', headers: { 'content-type': 'application/x-www-form-urlencoded' } });
    assert.equal(notJson.status, 415);
    const big = await call(t.base, 'POST', '/api/login', { json: { username: 'x'.repeat(20000), password: 'y' } });
    assert.equal(big.status, 413);
  });

  test('changing the password needs the current one, and signs out other sessions', async () => {
    const a = await login(t.base);
    const b = await login(t.base);
    const wrong = await call(t.base, 'POST', '/api/account/password', {
      cookie: a.cookie, csrf: a.csrf, json: { currentPassword: 'not it at all', newPassword: 'a brand new passphrase' },
    });
    assert.equal(wrong.status, 403);
    const short = await call(t.base, 'POST', '/api/account/password', {
      cookie: a.cookie, csrf: a.csrf, json: { currentPassword: OWNER.password, newPassword: 'short' },
    });
    assert.equal(short.status, 400);
    const ok = await call(t.base, 'POST', '/api/account/password', {
      cookie: a.cookie, csrf: a.csrf, json: { currentPassword: OWNER.password, newPassword: 'a brand new passphrase' },
    });
    assert.equal(ok.status, 200);
    assert.equal((await call(t.base, 'GET', '/api/overview', { cookie: a.cookie })).status, 200, 'current session stays');
    assert.equal((await call(t.base, 'GET', '/api/overview', { cookie: b.cookie })).status, 401, 'other session ends');
    // Restore the original password for the rest of the suite.
    await call(t.base, 'POST', '/api/account/password', {
      cookie: a.cookie, csrf: a.csrf, json: { currentPassword: 'a brand new passphrase', newPassword: OWNER.password },
    });
  });
});

describe('destination validation', () => {
  test('accepts http and https addresses and normalises them', () => {
    assert.equal(sec.validateDestination('https://Example.com').url, 'https://example.com/');
    assert.equal(sec.validateDestination('  http://example.org/a?b=1#c  ').url, 'http://example.org/a?b=1#c');
  });

  const bad = {
    'javascript scheme': 'javascript:alert(1)',
    'data scheme': 'data:text/html,<script>alert(1)</script>',
    'file scheme': 'file:///etc/passwd',
    'ftp scheme': 'ftp://example.com/file',
    'embedded credentials': 'https://user:pass@example.com/',
    'localhost': 'http://localhost/admin',
    'loopback IPv4': 'http://127.0.0.1/',
    'loopback via decimal': 'http://2130706433/',
    'private 10/8': 'http://10.0.0.5/',
    'private 192.168': 'http://192.168.1.1/',
    'link-local metadata': 'http://169.254.169.254/latest/meta-data',
    'IPv6 loopback': 'http://[::1]/',
    'IPv4-mapped IPv6': 'http://[::ffff:127.0.0.1]/',
    '.local host': 'https://printer.local/',
    'not a URL': 'not a url',
    'empty': '   ',
    'spaces inside': 'https://example.com/a b',
    'control char': 'https://example.com/\u0007',
    'too long': 'https://example.com/' + 'a'.repeat(2100),
  };
  for (const [name, value] of Object.entries(bad)) {
    test(`refuses ${name}`, () => {
      const r = sec.validateDestination(value);
      assert.ok(r.error, `expected an error for ${JSON.stringify(value).slice(0, 60)}`);
      assert.equal(r.url, undefined);
    });
  }

  test('refuses a destination that points back at the tracker itself', () => {
    const r = sec.validateDestination('https://track.example.com/anything', { ownOrigin: 'https://track.example.com' });
    assert.ok(r.error);
  });

  test('non-string input is refused', () => {
    assert.ok(sec.validateDestination(['https://example.com']).error);
    assert.ok(sec.validateDestination(undefined).error);
  });
});

describe('tracking links', () => {
  let t;
  let cookie;
  let csrf;
  before(async () => {
    t = await startTestApp();
    t.app.setOwner(OWNER.username, OWNER.password);
    ({ cookie, csrf } = await login(t.base));
  });
  after(async () => { await t.stop(); });

  test('creates a link with a 22-character random identifier and a short path', async () => {
    const r = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: 'https://example.com/offer', title: 'Spring offer' } });
    assert.equal(r.status, 201);
    assert.match(r.data.id, /^[A-Za-z0-9_-]{22}$/);
    assert.equal(r.data.shortPath, `/t/${r.data.id}`);
    assert.equal(r.data.destination, 'https://example.com/offer');
    assert.equal(r.data.title, 'Spring offer');
  });

  test('invalid destinations are rejected by the API with 400', async () => {
    for (const destination of ['javascript:alert(1)', 'http://localhost/', 'ftp://example.com', '', 'nonsense']) {
      const r = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination } });
      assert.equal(r.status, 400, destination);
    }
  });

  test('a label longer than 120 characters is rejected', async () => {
    const r = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: 'https://example.com', title: 'x'.repeat(121) } });
    assert.equal(r.status, 400);
  });

  test('identifiers are unique across 5,000 generated values', () => {
    const seen = new Set();
    for (let i = 0; i < 5000; i++) seen.add(sec.randomLinkId());
    assert.equal(seen.size, 5000);
  });

  test('identifiers are unique across API-created links', async () => {
    const ids = new Set();
    for (let i = 0; i < 25; i++) {
      const r = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: `https://example.com/p${i}` } });
      ids.add(r.data.id);
    }
    assert.equal(ids.size, 25);
  });

  test('the redirect sends visitors straight to the destination, with no-store and no cookies', async () => {
    const created = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: 'https://example.com/landing' } });
    const r = await call(t.base, 'GET', created.data.shortPath, { headers: { 'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0 Safari/537.36' } });
    assert.equal(r.status, 302);
    assert.equal(r.headers.get('location'), 'https://example.com/landing');
    assert.equal(r.headers.get('cache-control'), 'no-store');
    assert.equal(r.headers.get('set-cookie'), null, 'tracking must not set cookies on the visitor');
  });

  test('unknown and malformed identifiers return 404', async () => {
    assert.equal((await call(t.base, 'GET', `/t/${FAKE_ID}`)).status, 404);
    assert.equal((await call(t.base, 'GET', '/t/short')).status, 404);
    assert.equal((await call(t.base, 'GET', '/t/a/b/c')).status, 404);
  });

  test('a stored destination that no longer validates is never redirected to', async () => {
    const created = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: 'https://example.com/ok' } });
    t.app.db.prepare('UPDATE links SET destination = ? WHERE id = ?').run('javascript:alert(1)', created.data.id);
    const r = await call(t.base, 'GET', created.data.shortPath);
    assert.equal(r.status, 404);
    assert.equal(r.headers.get('location'), null);
  });

  test('link detail requires a session, and unknown links return 404', async () => {
    const created = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: 'https://example.com/d' } });
    assert.equal((await call(t.base, 'GET', `/api/links/${created.data.id}`)).status, 401);
    assert.equal((await call(t.base, 'GET', `/api/links/${FAKE_ID}`, { cookie })).status, 404);
  });

  test('the list endpoint returns every link with its 30-day click count', async () => {
    const r = await call(t.base, 'GET', '/api/links', { cookie });
    assert.equal(r.status, 200);
    assert.ok(r.data.links.length >= 25);
    assert.ok(r.data.links.every((l) => typeof l.clicks === 'number'));
  });

  test('deleting a link is permanent: the redirect stops and its analytics are erased', async () => {
    const created = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: 'https://example.com/temp' } });
    const id = created.data.id;
    await call(t.base, 'GET', `/t/${id}`, { headers: { 'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Version/17.0 Mobile/15E148 Safari/604.1' } });
    assert.equal(t.app.db.prepare('SELECT COUNT(*) AS n FROM clicks WHERE link_id = ?').get(id).n, 1);

    assert.equal((await call(t.base, 'DELETE', `/api/links/${id}`, { cookie })).status, 403, 'delete needs CSRF');
    const del = await call(t.base, 'DELETE', `/api/links/${id}`, { cookie, csrf });
    assert.equal(del.status, 200);
    assert.equal((await call(t.base, 'GET', `/t/${id}`)).status, 404);
    assert.equal(t.app.db.prepare('SELECT COUNT(*) AS n FROM clicks WHERE link_id = ?').get(id).n, 0);
    assert.equal(t.app.db.prepare('SELECT COUNT(*) AS n FROM visitors WHERE link_id = ?').get(id).n, 0);
    assert.equal((await call(t.base, 'DELETE', `/api/links/${id}`, { cookie, csrf })).status, 404);
  });
});

describe('click analytics', () => {
  let t;
  let cookie;
  let csrf;
  let linkId;
  const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1';
  const ANDROID = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36';
  const DESKTOP_EDGE = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0';
  const MAC_FIREFOX = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14.5; rv:127.0) Gecko/20100101 Firefox/127.0';

  before(async () => {
    t = await startTestApp({ trustProxy: true, countryHeader: 'cf-ipcountry' });
    t.app.setOwner(OWNER.username, OWNER.password);
    ({ cookie, csrf } = await login(t.base));
    const created = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: 'https://example.com/analytics' } });
    linkId = created.data.id;
  });
  after(async () => { await t.stop(); });

  const click = (ua, extra = {}) => call(t.base, 'GET', `/t/${linkId}`, {
    headers: { 'user-agent': ua, 'x-forwarded-for': extra.ip || '198.51.100.7', ...(extra.headers || {}) },
  });

  test('classifies device categories: iPhone, Android, Desktop, Unknown', () => {
    const { classifyDevice } = require('../src/analytics');
    assert.equal(classifyDevice(IPHONE), 'iPhone');
    assert.equal(classifyDevice(ANDROID), 'Android');
    assert.equal(classifyDevice(DESKTOP_EDGE), 'Desktop');
    assert.equal(classifyDevice('curl/8.5.0'), 'Unknown');
    assert.equal(classifyDevice(''), 'Unknown');
  });

  test('classifies browsers, including Edge before Chrome and Chrome before Safari', () => {
    const { classifyBrowser } = require('../src/analytics');
    assert.equal(classifyBrowser(IPHONE), 'Safari');
    assert.equal(classifyBrowser(ANDROID), 'Chrome');
    assert.equal(classifyBrowser(DESKTOP_EDGE), 'Edge');
    assert.equal(classifyBrowser(MAC_FIREFOX), 'Firefox');
    assert.equal(classifyBrowser('curl/8.5.0'), 'Bot');
  });

  test('records each click with its device and browser, and the timestamp', async () => {
    const r = await click(IPHONE);
    assert.equal(r.status, 302);
    const row = t.app.db.prepare('SELECT * FROM clicks WHERE link_id = ? ORDER BY id DESC LIMIT 1').get(linkId);
    assert.equal(row.device, 'iPhone');
    assert.equal(row.browser, 'Safari');
    assert.equal(row.clicked_at, t.clock.t);
  });

  test('a repeat click from the same visitor is classified as returning; a new visitor as new', async () => {
    await click(ANDROID, { ip: '198.51.100.20' });
    await click(ANDROID, { ip: '198.51.100.20' });
    const rows = t.app.db.prepare('SELECT is_new FROM clicks WHERE link_id = ? AND device = ? ORDER BY id').all(linkId, 'Android');
    assert.deepEqual(rows.map((r) => r.is_new), [1, 0]);
  });

  test('approximate unique visitors count distinct visitor identifiers, not clicks', async () => {
    const detail = await call(t.base, 'GET', `/api/links/${linkId}`, { cookie });
    const s = detail.data.stats;
    assert.equal(s.clicks, 3);
    assert.equal(s.uniqueVisitors, 2, 'two distinct visitors, the repeat is not a new one');
    assert.ok(s.uniqueVisitors < s.clicks, 'repeat visits must not inflate unique visitors');
    assert.ok(s.newVisits >= 1 && s.returningVisits >= 1);
    assert.equal(s.newVisits + s.returningVisits, s.clicks);
  });

  test('the analytics payload contains device, browser and timeline breakdowns', async () => {
    const detail = await call(t.base, 'GET', `/api/links/${linkId}`, { cookie });
    const s = detail.data.stats;
    assert.ok(s.byDevice.some((d) => d.label === 'iPhone'));
    assert.ok(s.byDevice.some((d) => d.label === 'Android'));
    assert.ok(s.byBrowser.some((b) => b.label === 'Chrome'));
    assert.ok(Array.isArray(s.timeline) && s.timeline.length === 3);
    assert.ok(s.timeline[0].at >= s.timeline[s.timeline.length - 1].at, 'newest first');
  });

  test('IP addresses are never written to the database', async () => {
    await click(MAC_FIREFOX, { ip: '203.0.113.99' });
    const dump = JSON.stringify([
      ...t.app.db.prepare("SELECT name FROM sqlite_master WHERE type = 'table'").all(),
    ]);
    const tables = ['clicks', 'visitors', 'links', 'sessions', 'owner', 'settings'];
    for (const table of tables) {
      const text = JSON.stringify(t.app.db.prepare(`SELECT * FROM ${table}`).all());
      assert.ok(!text.includes('203.0.113.99'), `${table} must not contain the IP address`);
    }
    assert.ok(dump.length > 0);
  });

  test('country comes from the configured edge header only, and is stored as two letters', async () => {
    await click(MAC_FIREFOX, { ip: '198.51.100.44', headers: { 'cf-ipcountry': 'MA' } });
    await click(MAC_FIREFOX, { ip: '198.51.100.45', headers: { 'cf-ipcountry': 'not-a-country' } });
    const rows = t.app.db.prepare("SELECT country FROM clicks WHERE link_id = ? AND country IS NOT NULL").all(linkId);
    assert.ok(rows.some((r) => r.country === 'MA'));
    assert.ok(!rows.some((r) => r.country === 'not-a-country'));
  });

  test('Global Privacy Control switches the click to counts-only (no device, browser or visitor data)', async () => {
    const before = t.app.db.prepare('SELECT COUNT(*) AS n FROM visitors WHERE link_id = ?').get(linkId).n;
    const r = await click(IPHONE, { ip: '198.51.100.77', headers: { 'sec-gpc': '1' } });
    assert.equal(r.status, 302, 'the redirect still happens');
    const row = t.app.db.prepare('SELECT * FROM clicks WHERE link_id = ? ORDER BY id DESC LIMIT 1').get(linkId);
    assert.equal(row.device, null);
    assert.equal(row.browser, null);
    assert.equal(row.is_new, null);
    assert.equal(t.app.db.prepare('SELECT COUNT(*) AS n FROM visitors WHERE link_id = ?').get(linkId).n, before);
  });

  test('Do Not Track is treated the same way as Global Privacy Control', async () => {
    const r = await click(ANDROID, { ip: '198.51.100.78', headers: { dnt: '1' } });
    assert.equal(r.status, 302);
    const row = t.app.db.prepare('SELECT * FROM clicks WHERE link_id = ? ORDER BY id DESC LIMIT 1').get(linkId);
    assert.equal(row.device, null);
  });

  test('the owner can switch detailed analytics off, and the switch is enforced for visitors', async () => {
    const put = await call(t.base, 'PUT', '/api/settings', { cookie, csrf, json: { analyticsMode: 'minimal' } });
    assert.equal(put.status, 200);
    const before = t.app.db.prepare('SELECT COUNT(*) AS n FROM clicks WHERE link_id = ?').get(linkId).n;
    await click(IPHONE, { ip: '198.51.100.90' });
    const after = t.app.db.prepare('SELECT COUNT(*) AS n FROM clicks WHERE link_id = ?').get(linkId).n;
    assert.equal(after, before + 1, 'the count is still kept');
    const row = t.app.db.prepare('SELECT * FROM clicks WHERE link_id = ? ORDER BY id DESC LIMIT 1').get(linkId);
    assert.equal(row.device, null);
    assert.equal((await call(t.base, 'PUT', '/api/settings', { cookie, csrf, json: { analyticsMode: 'everything' } })).status, 400);
    await call(t.base, 'PUT', '/api/settings', { cookie, csrf, json: { analyticsMode: 'full' } });
  });

  test('the overview reports totals, most visited links and recent activity', async () => {
    const r = await call(t.base, 'GET', '/api/overview', { cookie });
    assert.equal(r.status, 200);
    assert.ok(r.data.totals.links >= 1);
    assert.ok(r.data.totals.clicks >= 5);
    assert.ok(r.data.mostVisited.length >= 1);
    assert.ok(r.data.recent.length >= 1 && r.data.recent.length <= 10);
    assert.equal(r.data.windowDays, 30);
  });

  test('a failure while recording a click never stops the visitor being redirected', async () => {
    const tmp = await startTestApp();
    tmp.app.setOwner(OWNER.username, OWNER.password);
    const session = await login(tmp.base);
    const created = await call(tmp.base, 'POST', '/api/links', { cookie: session.cookie, csrf: session.csrf, json: { destination: 'https://example.com/resilient' } });
    tmp.app.db.exec('DROP TABLE clicks');
    const r = await call(tmp.base, 'GET', created.data.shortPath);
    assert.equal(r.status, 302);
    assert.equal(r.headers.get('location'), 'https://example.com/resilient');
    assert.ok(tmp.logs.some((line) => line.includes('Click could not be recorded')));
    // The log line must not contain visitor data.
    assert.ok(!tmp.logs.some((line) => line.includes('198.51') || line.includes('iPhone')));
    await tmp.stop();
  });
});

describe('30-day retention', () => {
  let t;
  let cookie;
  let csrf;
  let linkId;
  const UA = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) Chrome/126.0.0.0 Mobile Safari/537.36';

  before(async () => {
    t = await startTestApp({ trustProxy: true });
    t.app.setOwner(OWNER.username, OWNER.password);
    ({ cookie, csrf } = await login(t.base));
    const created = await call(t.base, 'POST', '/api/links', { cookie, csrf, json: { destination: 'https://example.com/retention' } });
    linkId = created.data.id;
    await call(t.base, 'GET', `/t/${linkId}`, { headers: { 'user-agent': UA, 'x-forwarded-for': '192.0.2.1' } });
  });
  after(async () => { await t.stop(); });

  test('a click is still counted after 29 days', async () => {
    t.advance(29 * DAY_MS);
    const fresh = (await login(t.base)).cookie; // the earlier session has expired
    const s = (await call(t.base, 'GET', `/api/links/${linkId}`, { cookie: fresh })).data.stats;
    assert.equal(s.clicks, 1);
    assert.equal(s.uniqueVisitors, 1);
  });

  test('after 31 days the click and visitor are excluded even before the cleanup job runs', async () => {
    t.advance(2 * DAY_MS); // now 31 days after the click
    const fresh = (await login(t.base)).cookie;
    const s = (await call(t.base, 'GET', `/api/links/${linkId}`, { cookie: fresh })).data.stats;
    assert.equal(s.clicks, 0);
    assert.equal(s.uniqueVisitors, 0);
    assert.equal(s.timeline.length, 0);
    const raw = t.app.db.prepare('SELECT COUNT(*) AS n FROM clicks').get().n;
    assert.equal(raw, 1, 'the row still exists until the cleanup runs');
  });

  test('the cleanup job deletes expired click and visitor records', async () => {
    const removed = t.app.purge();
    assert.equal(removed.clicks, 1);
    assert.equal(removed.visitors, 1);
    assert.equal(t.app.db.prepare('SELECT COUNT(*) AS n FROM clicks').get().n, 0);
    assert.equal(t.app.db.prepare('SELECT COUNT(*) AS n FROM visitors').get().n, 0);
  });

  test('a visitor seen again after expiry is counted as new, not returning', async () => {
    await call(t.base, 'GET', `/t/${linkId}`, { headers: { 'user-agent': UA, 'x-forwarded-for': '192.0.2.1' } });
    const row = t.app.db.prepare('SELECT is_new FROM clicks WHERE link_id = ?').get(linkId);
    assert.equal(row.is_new, 1);
  });

  test('cleanup keeps recent records', async () => {
    t.advance(1 * DAY_MS);
    const removed = t.app.purge();
    assert.equal(removed.clicks, 0);
    assert.equal(removed.visitors, 0);
    assert.equal(t.app.db.prepare('SELECT COUNT(*) AS n FROM clicks').get().n, 1);
  });

  test('retention window constant is 30 days', () => {
    assert.equal(RETENTION_MS, 30 * DAY_MS);
  });
});

describe('static files, headers and surface area', () => {
  let t;
  before(async () => {
    t = await startTestApp();
    t.app.setOwner(OWNER.username, OWNER.password);
  });
  after(async () => { await t.stop(); });

  test('the dashboard and privacy notice are served with a strict Content-Security-Policy', async () => {
    const r = await call(t.base, 'GET', '/');
    assert.equal(r.status, 200);
    assert.match(r.headers.get('content-type'), /text\/html/);
    const csp = r.headers.get('content-security-policy');
    assert.match(csp, /default-src 'self'/);
    assert.match(csp, /script-src 'self'/);
    assert.match(csp, /frame-ancestors 'none'/);
    assert.ok(!/unsafe-inline|unsafe-eval/.test(csp));
    assert.equal(r.headers.get('x-content-type-options'), 'nosniff');
    assert.equal(r.headers.get('x-frame-options'), 'DENY');
    const privacy = await call(t.base, 'GET', '/privacy');
    assert.equal(privacy.status, 200);
    assert.match(privacy.text, /Privacy notice/);
  });

  test('only allow-listed files are served', async () => {
    for (const p of ['/server.js', '/src/app.js', '/package.json', '/data/test.sqlite', '/.env', '/%2e%2e/package.json', '/../package.json']) {
      const r = await call(t.base, 'GET', p);
      assert.equal(r.status, 404, p);
    }
  });

  test('unknown API routes return 404 and wrong methods return 405', async () => {
    assert.equal((await call(t.base, 'GET', '/api/nope')).status, 404);
    assert.equal((await call(t.base, 'POST', '/api/overview')).status, 405);
  });

  test('client-side code does not contain the server secret', async () => {
    const js = await call(t.base, 'GET', '/app.js');
    assert.ok(!js.text.includes(t.config.secret));
    assert.ok(!/ANOUAR_SECRET|password_hash|password_salt/.test(js.text));
  });
});

describe('database migrations', () => {
  test('migrations are applied once and recorded', async () => {
    const t = await startTestApp();
    const rows = t.app.db.prepare('SELECT version, name FROM schema_migrations').all();
    assert.deepEqual(rows.map((r) => r.version), [1]);
    await t.stop();
  });

  test('reopening the same database does not re-apply migrations', async () => {
    const { openDatabase } = require('../src/db');
    const t = await startTestApp();
    const db = openDatabase(t.config.dbFile);
    assert.equal(db.prepare('SELECT COUNT(*) AS n FROM schema_migrations').get().n, 1);
    db.close();
    await t.stop();
  });
});
