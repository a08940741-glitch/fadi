'use strict';
const crypto = require('crypto');

const SCRYPT_OPTS = { N: 16384, r: 8, p: 1, maxmem: 64 * 1024 * 1024 };
const KEY_LENGTH = 64;
const MIN_PASSWORD = 12;
const MAX_PASSWORD = 200;
const MAX_URL_LENGTH = 2048;

function hashPassword(password) {
  const salt = crypto.randomBytes(16);
  const hash = crypto.scryptSync(password, salt, KEY_LENGTH, SCRYPT_OPTS);
  return { salt: salt.toString('base64'), hash: hash.toString('base64') };
}

function verifyPassword(password, saltB64, hashB64) {
  const expected = Buffer.from(hashB64, 'base64');
  const actual = crypto.scryptSync(String(password), Buffer.from(saltB64, 'base64'), expected.length, SCRYPT_OPTS);
  return actual.length === expected.length && crypto.timingSafeEqual(actual, expected);
}

function validatePassword(password) {
  if (typeof password !== 'string') return 'Enter a password.';
  if (password.length < MIN_PASSWORD) return `Use at least ${MIN_PASSWORD} characters.`;
  if (password.length > MAX_PASSWORD) return `Use at most ${MAX_PASSWORD} characters.`;
  return null;
}

const randomToken = (bytes = 32) => crypto.randomBytes(bytes).toString('base64url');
const sha256 = (value) => crypto.createHash('sha256').update(String(value)).digest('hex');
const hmac = (key, message) => crypto.createHmac('sha256', key).update(message).digest('hex');

// Constant-time comparison of two strings (hashing first gives equal-length inputs).
function safeEqual(a, b) {
  return crypto.timingSafeEqual(Buffer.from(sha256(a)), Buffer.from(sha256(b)));
}

// 16 random bytes = 128 bits, encoded as 22 URL-safe characters.
function randomLinkId() {
  return crypto.randomBytes(16).toString('base64url');
}

// Fixed-window counter kept in memory. Resets when the process restarts.
class RateLimiter {
  constructor({ max, windowMs, now = Date.now }) {
    this.max = max;
    this.windowMs = windowMs;
    this.now = now;
    this.entries = new Map();
  }

  _entry(key) {
    const t = this.now();
    let e = this.entries.get(key);
    if (!e || t >= e.resetAt) {
      e = { count: 0, resetAt: t + this.windowMs };
      this.entries.set(key, e);
    }
    return e;
  }

  // True while the key is still under its limit.
  check(key) {
    return this._entry(key).count < this.max;
  }

  hit(key) {
    this._entry(key).count += 1;
  }

  reset(key) {
    this.entries.delete(key);
  }

  retryAfterSeconds(key) {
    const e = this.entries.get(key);
    return e ? Math.max(1, Math.ceil((e.resetAt - this.now()) / 1000)) : 0;
  }
}

function isPrivateIPv4(address) {
  const [a, b] = address.split('.').map(Number);
  return (
    a === 0 || a === 10 || a === 127 ||
    (a === 100 && b >= 64 && b <= 127) ||   // carrier-grade NAT
    (a === 169 && b === 254) ||             // link-local / cloud metadata
    (a === 172 && b >= 16 && b <= 31) ||
    (a === 192 && b === 168) ||
    a >= 224                                  // multicast and reserved
  );
}

function isPrivateHost(hostname) {
  const h = hostname.toLowerCase().replace(/^\[|\]$/g, '');
  if (h === 'localhost' || h.endsWith('.localhost') || h.endsWith('.local') ||
      h.endsWith('.internal') || h.endsWith('.home.arpa')) return true;
  if (h.includes(':')) {
    if (h === '::' || h === '::1') return true;
    if (/^f[cd]/.test(h) || h.startsWith('fe80')) return true; // unique-local and link-local
    if (h.startsWith('::ffff:')) return true;                  // IPv4-mapped: refused to be safe
    return false;
  }
  if (/^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$/.test(h)) return isPrivateIPv4(h);
  return false;
}

// Validates an owner-supplied destination. Only http(s) URLs without credentials, that do
// not point at local or private addresses, are accepted. Returns { url } or { error }.
function validateDestination(input, { ownOrigin = null } = {}) {
  if (typeof input !== 'string') return { error: 'Enter a destination URL.' };
  const raw = input.trim();
  if (!raw) return { error: 'Enter a destination URL.' };
  if (raw.length > MAX_URL_LENGTH) return { error: `The URL must be at most ${MAX_URL_LENGTH} characters.` };
  if (/[\s\u0000-\u001f\u007f]/.test(raw)) return { error: 'The URL cannot contain spaces or control characters.' };

  let url;
  try {
    url = new URL(raw);
  } catch (e) {
    return { error: 'That is not a valid URL. Start it with https://' };
  }
  if (url.protocol !== 'https:' && url.protocol !== 'http:') {
    return { error: 'Only http:// and https:// destinations are allowed.' };
  }
  if (url.username || url.password) {
    return { error: 'URLs with a username or password are not allowed.' };
  }
  if (!url.hostname || isPrivateHost(url.hostname)) {
    return { error: 'Local and private network addresses cannot be used as destinations.' };
  }
  if (ownOrigin && url.origin === ownOrigin) {
    return { error: 'A tracking link cannot point to ANOUAR TRACKER itself.' };
  }
  if (url.href.length > MAX_URL_LENGTH) {
    return { error: `The URL must be at most ${MAX_URL_LENGTH} characters.` };
  }
  return { url: url.href };
}

function validateTitle(input) {
  if (input === undefined || input === null || input === '') return { title: '' };
  if (typeof input !== 'string') return { error: 'The label must be text.' };
  const title = input.replace(/[\u0000-\u001f\u007f]/g, '').trim();
  if (title.length > 120) return { error: 'The label must be at most 120 characters.' };
  return { title };
}

module.exports = {
  hashPassword,
  verifyPassword,
  validatePassword,
  randomToken,
  sha256,
  hmac,
  safeEqual,
  randomLinkId,
  RateLimiter,
  validateDestination,
  validateTitle,
  isPrivateHost,
  MAX_URL_LENGTH,
};
