'use strict';
const fs = require('fs');
const { DatabaseSync } = require('node:sqlite');

// Versioned migrations. Each one runs once, inside a transaction, and is recorded in
// schema_migrations. Never edit a migration that has shipped: add a new version instead.
const MIGRATIONS = [
  {
    version: 1,
    name: 'initial schema',
    sql: `
      CREATE TABLE owner (
        id            INTEGER PRIMARY KEY CHECK (id = 1),
        username      TEXT    NOT NULL,
        password_salt TEXT    NOT NULL,
        password_hash TEXT    NOT NULL,
        created_at    TEXT    NOT NULL,
        updated_at    TEXT    NOT NULL,
        last_login_at TEXT
      );

      -- Only a SHA-256 of the session token is stored, never the token itself.
      CREATE TABLE sessions (
        token_hash  TEXT    PRIMARY KEY,
        csrf_token  TEXT    NOT NULL,
        created_at  INTEGER NOT NULL,
        expires_at  INTEGER NOT NULL
      );
      CREATE INDEX sessions_expires_at ON sessions (expires_at);

      CREATE TABLE links (
        id           TEXT    PRIMARY KEY,
        destination  TEXT    NOT NULL,
        title        TEXT    NOT NULL DEFAULT '',
        created_at   INTEGER NOT NULL
      );

      -- One row per click. In counts-only mode only clicked_at is filled in.
      CREATE TABLE clicks (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        link_id    TEXT    NOT NULL REFERENCES links (id) ON DELETE CASCADE,
        clicked_at INTEGER NOT NULL,
        device     TEXT,
        browser    TEXT,
        country    TEXT,
        is_new     INTEGER
      );
      CREATE INDEX clicks_link_time ON clicks (link_id, clicked_at);
      CREATE INDEX clicks_time ON clicks (clicked_at);

      -- Visitor identifier = HMAC(secret, link, IP, user agent). Not reversible without the
      -- secret, and deleted 30 days after the visitor was last seen.
      CREATE TABLE visitors (
        link_id      TEXT    NOT NULL REFERENCES links (id) ON DELETE CASCADE,
        visitor_hash TEXT    NOT NULL,
        first_seen   INTEGER NOT NULL,
        last_seen    INTEGER NOT NULL,
        PRIMARY KEY (link_id, visitor_hash)
      );
      CREATE INDEX visitors_last_seen ON visitors (last_seen);

      CREATE TABLE settings (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
      );
    `,
  },
];

function migrate(db) {
  db.exec(`CREATE TABLE IF NOT EXISTS schema_migrations (
    version    INTEGER PRIMARY KEY,
    name       TEXT    NOT NULL,
    applied_at TEXT    NOT NULL
  )`);
  const applied = new Set(db.prepare('SELECT version FROM schema_migrations').all().map((r) => r.version));
  for (const m of MIGRATIONS) {
    if (applied.has(m.version)) continue;
    db.exec('BEGIN IMMEDIATE');
    try {
      db.exec(m.sql);
      db.prepare('INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)')
        .run(m.version, m.name, new Date().toISOString());
      db.exec('COMMIT');
    } catch (err) {
      db.exec('ROLLBACK');
      throw err;
    }
  }
}

function openDatabase(file) {
  const db = new DatabaseSync(file);
  db.exec('PRAGMA foreign_keys = ON; PRAGMA journal_mode = WAL; PRAGMA busy_timeout = 5000;');
  migrate(db);
  try { fs.chmodSync(file, 0o600); } catch (e) { /* not supported on every platform */ }
  return db;
}

module.exports = { openDatabase, MIGRATIONS };
