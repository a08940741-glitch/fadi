// Bookings in SQLite. A booking owns one row per quarter of an hour; (day, chair, quarter) is the primary key,
// so the database itself refuses a second customer on the same chair, whatever the number of server processes.
import { DatabaseSync } from 'node:sqlite'; import { randomBytes } from 'node:crypto'; import { SHOP, service, weekday, localNow, addDays } from './shop.mjs';
export class BookError extends Error { constructor(code, status = 400) { super(code); this.code = code; this.status = status; } }
export class Book {
  constructor(file, now = () => Date.now()) { this.now = now; const d = this.db = new DatabaseSync(file); d.exec(`PRAGMA busy_timeout = 8000; PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; PRAGMA foreign_keys = ON;
      CREATE TABLE IF NOT EXISTS booking (id INTEGER PRIMARY KEY, token TEXT UNIQUE NOT NULL, day TEXT NOT NULL, chair INTEGER NOT NULL, start INTEGER NOT NULL, len INTEGER NOT NULL, service TEXT NOT NULL, name TEXT NOT NULL, phone TEXT NOT NULL, created INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS cell (day TEXT, chair INTEGER, q INTEGER, booking INTEGER NOT NULL REFERENCES booking(id) ON DELETE CASCADE, PRIMARY KEY (day, chair, q)) WITHOUT ROWID;`);
    this.q = { cells: d.prepare('SELECT chair, q FROM cell WHERE day = ?'), ins: d.prepare('INSERT INTO booking (token, day, chair, start, len, service, name, phone, created) VALUES (?,?,?,?,?,?,?,?,?)'), cell: d.prepare('INSERT INTO cell VALUES (?,?,?,?)'),
      count: d.prepare('SELECT COUNT(*) n FROM booking WHERE phone = ? AND (day > ? OR (day = ? AND start >= ?))'), get: d.prepare('SELECT * FROM booking WHERE token = ?'), del: d.prepare('DELETE FROM booking WHERE token = ?') }; }
  /** start times that fit the opening hours, before looking at other customers */
  open(day, len) { const w = weekday(day), n = localNow(this.now()); if (w < 0 || day < n.day || day > addDays(n.day, SHOP.daysAhead)) return []; const out = []; for (const [a, b] of SHOP.hours[w]) for (let t = a; t + len <= b; t += SHOP.step) if (day > n.day || t > n.min) out.push(t); return out; }
  slots(day, sid) { const s = service(sid); if (!s) throw new BookError('service'); const busy = new Set(this.q.cells.all(day).map((c) => c.chair + ':' + c.q)); return this.open(day, s.min).map((t) => ({ t, chairs: SHOP.chairs.map((_, c) => c).filter((c) => this.quarters(t, s.min).every((q) => !busy.has(c + ':' + q))) })).filter((x) => x.chairs.length); }
  quarters(t, len) { return Array.from({ length: Math.ceil(len / SHOP.step) }, (_, i) => t / SHOP.step + i); }
  /** chair: 0, 1, or null for "whoever is free" */
  book({ day, start, service: sid, chair = null, name, phone }) { const s = service(sid); if (!s) throw new BookError('service'); name = String(name ?? '').trim().replace(/\s+/g, ' '); if (name.length < 2 || name.length > 40) throw new BookError('name');
    phone = String(phone ?? '').replace(/[\s.-]/g, '').replace(/^(\+|00)212/, '0'); if (!/^0[5-7]\d{8}$/.test(phone)) throw new BookError('phone'); if (chair !== null && !(Number.isInteger(chair) && SHOP.chairs[chair])) throw new BookError('chair');
    if (!Number.isInteger(start) || !this.open(String(day), s.min).includes(start)) throw new BookError('closed', 409);
    this.db.exec('BEGIN IMMEDIATE'); try { const n = localNow(this.now()); if (this.q.count.get(phone, n.day, n.day, n.min).n >= SHOP.maxPerPhone) throw new BookError('limit', 429);
      const free = this.slots(day, sid).find((x) => x.t === start)?.chairs ?? [], c = chair ?? free[0]; if (c === undefined || !free.includes(c)) throw new BookError('taken', 409);
      const token = randomBytes(12).toString('base64url'), id = this.q.ins.run(token, day, c, start, s.min, sid, name, phone, this.now()).lastInsertRowid; for (const q of this.quarters(start, s.min)) this.q.cell.run(day, c, q, id); this.db.exec('COMMIT'); return { token, day, start, chair: c, service: sid }; }
    catch (e) { this.db.exec('ROLLBACK'); throw e; } }
  cancel(token) { if (!this.q.del.run(String(token)).changes) throw new BookError('unknown', 404); return { ok: true }; }
  all(day) { return this.db.prepare('SELECT day, chair, start, len, service, name FROM booking WHERE day = ? ORDER BY start, chair').all(day); }
}
