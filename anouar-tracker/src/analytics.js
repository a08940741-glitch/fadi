'use strict';
const { hmac } = require('./security');

const DAY_MS = 24 * 60 * 60 * 1000;
const RETENTION_DAYS = 30;
const RETENTION_MS = RETENTION_DAYS * DAY_MS;

// Device category: Android, iPhone, Desktop or Unknown (as specified).
function classifyDevice(ua) {
  if (!ua) return 'Unknown';
  if (/iPhone|iPod/i.test(ua)) return 'iPhone';
  if (/Android/i.test(ua)) return 'Android';
  if (/iPad|Tablet|Kindle|Silk/i.test(ua)) return 'Unknown';
  if (/Windows NT|Macintosh|X11|CrOS/i.test(ua)) return 'Desktop';
  return 'Unknown';
}

function classifyBrowser(ua) {
  if (!ua) return 'Unknown';
  if (/bot|crawler|spider|curl|wget|python-requests|httpclient|go-http/i.test(ua)) return 'Bot';
  if (/SamsungBrowser/.test(ua)) return 'Samsung Internet';
  if (/Edg(e|A|iOS)?\//.test(ua)) return 'Edge';
  if (/OPR\/|Opera/.test(ua)) return 'Opera';
  if (/Firefox\/|FxiOS\//.test(ua)) return 'Firefox';
  if (/Chrome\/|CriOS\//.test(ua)) return 'Chrome';
  if (/Safari\//.test(ua)) return 'Safari';
  return 'Other';
}

// Records one click inside a transaction.
// mode 'full'    : device, browser, country, a salted visitor identifier and new/returning status.
// mode 'minimal' : only the timestamp (used when Do Not Track / Global Privacy Control is sent,
//                  or when the owner turns detailed analytics off).
function recordClick(db, { linkId, at, userAgent, ip, country, mode, secret }) {
  db.exec('BEGIN IMMEDIATE');
  try {
    if (mode === 'full') {
      const ua = userAgent || '';
      const device = classifyDevice(ua);
      const browser = classifyBrowser(ua);
      // The IP address is used in memory only and never written to the database.
      const visitorHash = hmac(secret, `${linkId}\n${ip}\n${ua}`);
      const seen = db.prepare('SELECT 1 AS found FROM visitors WHERE link_id = ? AND visitor_hash = ?')
        .get(linkId, visitorHash);
      if (seen) {
        db.prepare('UPDATE visitors SET last_seen = ? WHERE link_id = ? AND visitor_hash = ?')
          .run(at, linkId, visitorHash);
      } else {
        db.prepare('INSERT INTO visitors (link_id, visitor_hash, first_seen, last_seen) VALUES (?, ?, ?, ?)')
          .run(linkId, visitorHash, at, at);
      }
      db.prepare('INSERT INTO clicks (link_id, clicked_at, device, browser, country, is_new) VALUES (?, ?, ?, ?, ?, ?)')
        .run(linkId, at, device, browser, country || null, seen ? 0 : 1);
    } else {
      db.prepare('INSERT INTO clicks (link_id, clicked_at) VALUES (?, ?)').run(linkId, at);
    }
    db.exec('COMMIT');
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}

function overview(db, now) {
  const cutoff = now - RETENTION_MS;
  const totals = db.prepare(`
    SELECT
      (SELECT COUNT(*) FROM links) AS links,
      (SELECT COUNT(*) FROM clicks WHERE clicked_at >= ?) AS clicks,
      (SELECT COUNT(*) FROM visitors WHERE last_seen >= ?) AS uniqueVisitors
  `).get(cutoff, cutoff);
  const mostVisited = db.prepare(`
    SELECT l.id, l.title, l.destination, COUNT(c.id) AS clicks
    FROM links l JOIN clicks c ON c.link_id = l.id AND c.clicked_at >= ?
    GROUP BY l.id ORDER BY clicks DESC, l.created_at DESC LIMIT 5
  `).all(cutoff);
  const recent = db.prepare(`
    SELECT c.clicked_at AS at, c.device, c.browser, c.is_new AS isNew,
           l.id, l.title, l.destination
    FROM clicks c JOIN links l ON l.id = c.link_id
    WHERE c.clicked_at >= ?
    ORDER BY c.clicked_at DESC LIMIT 10
  `).all(cutoff);
  return { windowDays: RETENTION_DAYS, totals, mostVisited, recent };
}

function linkStats(db, linkId, now) {
  const cutoff = now - RETENTION_MS;
  const t = db.prepare(`
    SELECT COUNT(*) AS clicks,
           COALESCE(SUM(is_new = 1), 0) AS newVisits,
           COALESCE(SUM(is_new = 0), 0) AS returningVisits
    FROM clicks WHERE link_id = ? AND clicked_at >= ?
  `).get(linkId, cutoff);
  const uniqueVisitors = db.prepare('SELECT COUNT(*) AS n FROM visitors WHERE link_id = ? AND last_seen >= ?')
    .get(linkId, cutoff).n;
  const groupBy = (column, limit = 20) => db.prepare(`
    SELECT ${column} AS label, COUNT(*) AS n FROM clicks
    WHERE link_id = ? AND clicked_at >= ? AND ${column} IS NOT NULL
    GROUP BY ${column} ORDER BY n DESC LIMIT ${limit}
  `).all(linkId, cutoff);
  const daily = db.prepare(`
    SELECT date(clicked_at / 1000, 'unixepoch') AS day, COUNT(*) AS n
    FROM clicks WHERE link_id = ? AND clicked_at >= ?
    GROUP BY day ORDER BY day
  `).all(linkId, cutoff);
  const timeline = db.prepare(`
    SELECT clicked_at AS at, device, browser, country, is_new AS isNew
    FROM clicks WHERE link_id = ? AND clicked_at >= ?
    ORDER BY clicked_at DESC LIMIT 100
  `).all(linkId, cutoff);
  return {
    windowDays: RETENTION_DAYS,
    clicks: t.clicks,
    uniqueVisitors,
    newVisits: t.newVisits,
    returningVisits: t.returningVisits,
    byDevice: groupBy('device'),
    byBrowser: groupBy('browser'),
    byCountry: groupBy('country', 10),
    daily,
    timeline,
  };
}

// Deletes everything older than the retention window. Safe to run repeatedly.
function purgeExpired(db, now) {
  const cutoff = now - RETENTION_MS;
  const clicks = db.prepare('DELETE FROM clicks WHERE clicked_at < ?').run(cutoff).changes;
  const visitors = db.prepare('DELETE FROM visitors WHERE last_seen < ?').run(cutoff).changes;
  const sessions = db.prepare('DELETE FROM sessions WHERE expires_at <= ?').run(now).changes;
  return { clicks, visitors, sessions };
}

module.exports = {
  classifyDevice,
  classifyBrowser,
  recordClick,
  overview,
  linkStats,
  purgeExpired,
  RETENTION_DAYS,
  RETENTION_MS,
  DAY_MS,
};
