# ANOUAR TRACKER

Owner-only tracking links with privacy-respecting click analytics.

You sign in as the single owner, paste any `http://` or `https://` address, and get a random short URL. When someone opens it they are redirected straight to the destination. You see clicks, approximate unique visitors, new vs returning visits, timestamps, device and browser categories, and (optionally) country. Detailed records are deleted automatically after 30 days.

No npm packages are needed. It runs on the Node.js 22 built-ins: `http`, `node:sqlite`, `node:crypto` and `node:test`.

## Requirements

- Node.js **22.13 or newer** (for `node:sqlite`). Node 22 prints an "ExperimentalWarning" for SQLite. `npm start` hides it.

## Local development

```bash
cd anouar-tracker

# 1. Create the owner account (there is no sign-up in the web app)
printf '%s' 'your long passphrase' | node scripts/set-owner.js owner
#   or: ANOUAR_OWNER_PASSWORD='your long passphrase' node scripts/set-owner.js owner

# 2. Run the server (http://127.0.0.1:8767)
npm start

# 3. Run the tests (73 tests: auth, validation, redirects, analytics, retention, headers, migrations)
npm test
```

Open http://127.0.0.1:8767, sign in, and create a link.

Useful environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `8767` | Port to listen on |
| `HOST` | `127.0.0.1` | Interface to bind. Use `0.0.0.0` only behind a proxy you control |
| `DATA_DIR` | `./data` | Where the SQLite database and secret key are kept |
| `ANOUAR_SECRET` | generated once into `data/secret.key` | Key for the visitor identifier. At least 32 characters. Set it explicitly in production |
| `PUBLIC_ORIGIN` | unset | Public URL, e.g. `https://track.example.com`. Enables origin checks and HTTPS cookies |
| `COOKIE_SECURE` | off (on if `PUBLIC_ORIGIN` is https) | Adds `Secure` to cookies and sends HSTS |
| `TRUST_PROXY` | off | Read the client address from `X-Forwarded-For`. Enable only behind your own proxy |
| `COUNTRY_HEADER` | unset | Name of a header your edge sets to a 2-letter country code, e.g. `CF-IPCountry` |

Keep `data/` out of version control. It is already ignored by `.gitignore`.

## Project layout

```
server.js              entry point: starts the server and the hourly 30-day cleanup
src/config.js          environment-based configuration
src/app.js             HTTP routing, auth, CSRF, rate limits, redirect, static files
src/db.js              SQLite connection and versioned migrations
src/security.js        scrypt hashing, tokens, rate limiter, URL validation
src/analytics.js       click recording, device/browser classification, stats, purge
src/owner.js           creates or resets the owner account
scripts/set-owner.js   CLI to create or reset the owner
public/                dashboard (index.html, app.js, styles.css), privacy notice, favicon
test/                  node:test suite
```

## Database schema (migration 1)

| Table | Contents |
|---|---|
| `owner` | The single owner: username, scrypt salt and hash, last login |
| `sessions` | SHA-256 of the session token, the CSRF token, created and expiry times |
| `links` | Random 22-character id, normalised destination, optional label, creation time |
| `clicks` | One row per click: time, device, browser, country, new/returning. Counts-only mode fills only the time |
| `visitors` | Per link: a keyed hash of the visitor, first seen, last seen |
| `settings` | Key/value, currently `analytics_mode` (`full` or `minimal`) |
| `schema_migrations` | Which migrations have run |

Migrations live in `src/db.js`. Each runs once in a transaction. Add a new version rather than editing a shipped one.

## How it works

- **Links:** the id is 16 random bytes encoded as base64url (128 bits). The database enforces uniqueness, and creation retries on collision.
- **Redirect:** `GET /t/:id` validates the stored destination again, records the click, and returns `302` with `Cache-Control: no-store`. It never sets cookies. If recording fails, the visitor is still redirected.
- **Destinations:** only `http` and `https`, no embedded credentials, no spaces or control characters, at most 2048 characters. Local and private addresses are refused (`localhost`, `127/8`, `10/8`, `172.16/12`, `192.168/16`, `169.254/16`, CGNAT, IPv6 loopback, unique-local, link-local, IPv4-mapped IPv6, `.local`, `.internal`). Links to the tracker itself are refused.
- **Visitor identifier:** `HMAC-SHA256(secret, link id + IP + user agent)`. The IP is used in memory and never stored. Rows are deleted 30 days after last activity, so "returning" means seen again within that window.
- **Device categories:** Android, iPhone, Desktop, Unknown (iPad and other tablets count as Unknown). Browser categories: Chrome, Edge, Firefox, Safari, Opera, Samsung Internet, Other, Bot, Unknown.
- **Do Not Track and Global Privacy Control:** a request carrying `DNT: 1` or `Sec-GPC: 1` is counted in counts-only mode. No device, browser, country or visitor data is stored.
- **Retention:** an hourly job deletes clicks and visitors older than 30 days and expired sessions. Queries also filter by the 30-day window, so expired data never shows even before the job runs.
- **Sessions:** 12 hours. 256-bit random token in an `HttpOnly; SameSite=Strict` cookie. Only its hash is stored. Changing the password or signing out everywhere ends the other sessions.
- **CSRF and origin:** every write needs an `X-CSRF-Token` header matching the session, and a cross-site `Origin` is refused.
- **Login rate limits:** 5 failed attempts lock the owner account for 15 minutes. Each IP gets 30 failed attempts per 15 minutes. Passwords need at least 12 characters.
- **Headers:** strict CSP (no inline scripts or styles), `nosniff`, `X-Frame-Options: DENY`, `frame-ancestors 'none'`, a restrictive Permissions-Policy, and HSTS when cookies are Secure.

## Free deployment

This project is not deployed. Deploying it publicly is a separate step that needs your approval.

Options that fit the free tier:

- **Render (free web service):** the free tier has an ephemeral disk, so the SQLite file is lost on every redeploy or restart. Use a paid disk (Render Disks), or accept that data resets. Set `ANOUAR_SECRET`, `PUBLIC_ORIGIN`, `TRUST_PROXY=1`, and run `npm run set-owner` from the instance shell. Free instances sleep when idle, which adds delay to the first redirect.
- **Fly.io or any VPS with a persistent volume:** mount a volume at `DATA_DIR`, run behind HTTPS, and set the same variables. This keeps the data.
- **Oracle Cloud Always Free VM:** a small VM with a persistent disk suits SQLite and avoids sleep.

Whichever you choose, serve it over HTTPS, back up `data/` regularly, and keep `ANOUAR_SECRET` out of the repository.

## Security and privacy limitations

Read these before using the tracker with real visitors:

1. **No visitor-facing notice.** Visitors are redirected immediately, so there is no page to show a banner or consent prompt. The owner must disclose tracking wherever they share a link, or use counts-only mode. `/privacy` describes what is recorded. The operator must complete the contact details in it.
2. **Consent.** Detailed analytics are on by default. Where consent is required, set the owner's Analytics collection to "Counts only" in Account security. Visitors who send DNT or GPC are always counted that way.
3. **Country and city.** No GeoIP database is bundled, so city is never recorded. Country appears only when your edge supplies it through `COUNTRY_HEADER`.
4. **IP addresses.** Never stored, but they are used in memory to compute the visitor identifier. Behind a proxy, set `TRUST_PROXY=1` only if the proxy overwrites `X-Forwarded-For`. Otherwise anyone can spoof the address.
5. **Unique visitors are approximate.** The identifier changes if IP or user agent changes, and two people behind one NAT with identical user agents count as one.
6. **Rate limits are in memory.** They reset on restart, and with several instances each one keeps its own counts.
7. **Destination checks are syntactic.** Private addresses are refused by name and literal IP. A public hostname that resolves to a private address is not checked, because the tracker never fetches destinations.
8. **Single owner, no recovery.** There is no password reset by email. Recover by running `set-owner` on the server, which also ends all sessions.
9. **Node SQLite is marked experimental** in Node 22. It has been stable in practice, but pin your Node version.
10. **Not audited.** It has automated tests and browser checks, but no independent security review.

## Test coverage

`npm test` runs 73 tests:

- Login, logout, session expiry, and unauthorised dashboard access
- CSRF, cross-site origin, and rate limits on login and password change
- Destination validation (accepted and refused cases) and the tracking-link redirect
- Identifier uniqueness across 5,000 generated values and across API-created links
- Click recording, device and browser classification, new vs returning visits, and unique visitors
- IP addresses absent from every table, country-header handling, DNT and GPC handling
- Counts-only mode enforced for visitors and the owner setting
- The 30-day expiry (query-time filter and cleanup job), and a visitor's return after expiry
- Link deletion removes its clicks and visitors, and the short URL stops working
- Recording failure never blocks the redirect, and logs contain no visitor data
- Strict CSP, allow-listed static files, 404/405 handling, no secrets in client code
- Migrations run once and are recorded

Browser checks: the dashboard was loaded in headless Chromium at 390 px and 1280 px wide across Overview, My links, Create link, Link analytics and Account security. There was no horizontal overflow and no console errors.
