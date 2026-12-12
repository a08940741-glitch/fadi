'use strict';
const sec = require('./security');

const USERNAME_RE = /^[A-Za-z0-9_.-]{3,40}$/;

// Creates or replaces the single owner account. Used by scripts/set-owner.js only;
// there is no sign-up route in the web app. Changing the owner invalidates all sessions.
function setOwner(db, username, password, now = Date.now()) {
  if (typeof username !== 'string' || !USERNAME_RE.test(username)) {
    throw new Error('Username must be 3-40 characters: letters, digits, dot, dash or underscore.');
  }
  const problem = sec.validatePassword(password);
  if (problem) throw new Error(problem);
  const { salt, hash } = sec.hashPassword(password);
  const stamp = new Date(now).toISOString();
  db.prepare(`
    INSERT INTO owner (id, username, password_salt, password_hash, created_at, updated_at)
    VALUES (1, ?, ?, ?, ?, ?)
    ON CONFLICT(id) DO UPDATE SET
      username = excluded.username,
      password_salt = excluded.password_salt,
      password_hash = excluded.password_hash,
      updated_at = excluded.updated_at
  `).run(username, salt, hash, stamp, stamp);
  db.prepare('DELETE FROM sessions').run();
}

module.exports = { setOwner, USERNAME_RE };
