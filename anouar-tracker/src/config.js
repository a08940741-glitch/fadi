'use strict';
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = path.join(__dirname, '..');

// Reads settings from environment variables. Nothing secret is hard-coded.
// If ANOUAR_SECRET is not set, a random secret is generated once and stored in
// data/secret.key (mode 0600) so restarts keep the same visitor identifiers.
function loadConfig(env = process.env) {
  const dataDir = env.DATA_DIR ? path.resolve(env.DATA_DIR) : path.join(ROOT, 'data');
  fs.mkdirSync(dataDir, { recursive: true });

  let secret = env.ANOUAR_SECRET ? env.ANOUAR_SECRET.trim() : '';
  if (!secret) {
    const secretFile = path.join(dataDir, 'secret.key');
    if (fs.existsSync(secretFile)) {
      secret = fs.readFileSync(secretFile, 'utf8').trim();
    } else {
      secret = crypto.randomBytes(32).toString('base64url');
      fs.writeFileSync(secretFile, secret, { mode: 0o600 });
    }
  }
  if (secret.length < 32) throw new Error('ANOUAR_SECRET must be at least 32 characters long.');

  const publicOrigin = env.PUBLIC_ORIGIN ? new URL(env.PUBLIC_ORIGIN).origin : null;

  return {
    port: Number(env.PORT) || 8767,
    host: env.HOST || '127.0.0.1',
    dataDir,
    dbFile: path.join(dataDir, 'anouar.sqlite'),
    secret,
    // Public base URL of the deployment, e.g. https://track.example.com (used for origin checks).
    publicOrigin,
    // Mark cookies Secure and send HSTS. Turn on whenever the site is served over HTTPS.
    cookieSecure: env.COOKIE_SECURE === '1' || Boolean(publicOrigin && publicOrigin.startsWith('https:')),
    // Trust X-Forwarded-For for the client address. Only enable behind a proxy you control.
    trustProxy: env.TRUST_PROXY === '1',
    // Optional request header that carries a 2-letter country code added by your edge
    // (for example CF-IPCountry on Cloudflare). No GeoIP database is bundled.
    countryHeader: env.COUNTRY_HEADER ? env.COUNTRY_HEADER.trim().toLowerCase() : null,
  };
}

module.exports = { loadConfig, ROOT };
