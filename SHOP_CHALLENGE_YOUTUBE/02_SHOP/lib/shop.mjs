// The shop is fictional. Everything the site shows and every booking rule comes from this file.
export const SHOP = { name: 'حلاق الدرب', chairs: ['الكرسي 1', 'الكرسي 2'], step: 15, daysAhead: 14, maxPerPhone: 2, tz: 'Africa/Casablanca',
  services: [
    { id: 'cut', name: 'قصة عادية', price: 40, min: 30 }, { id: 'fade', name: 'فايد', price: 60, min: 45 }, { id: 'beard', name: 'لحية', price: 25, min: 15 },
    { id: 'both', name: 'قصة ولحية', price: 60, min: 45 }, { id: 'kid', name: 'قصة ديال الدراري', price: 30, min: 30 }, { id: 'full', name: 'الخدمة الكاملة', price: 120, min: 75 } ],
  // minutes after midnight; 0 = Sunday. Monday is closed, Friday has a longer break.
  hours: { 0: [[600, 810], [870, 1260]], 1: [], 2: [[600, 810], [870, 1260]], 3: [[600, 810], [870, 1260]], 4: [[600, 810], [870, 1260]], 5: [[600, 735], [870, 1290]], 6: [[540, 810], [870, 1320]] } };
export const service = (id) => SHOP.services.find((s) => s.id === id);
export const hhmm = (m) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
/** weekday of a calendar date written YYYY-MM-DD, or -1 when the date does not exist */
export const weekday = (day) => { if (!/^\d{4}-\d\d-\d\d$/.test(day)) return -1; const d = new Date(day + 'T12:00:00Z'); return isNaN(d) || d.toISOString().slice(0, 10) !== day ? -1 : d.getUTCDay(); };
/** date and minute of the day on the shop's own clock */
export const localNow = (ms) => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-CA', { timeZone: SHOP.tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(ms).map((x) => [x.type, x.value])); return { day: `${p.year}-${p.month}-${p.day}`, min: +p.hour * 60 + +p.minute }; };
export const addDays = (day, n) => new Date(Date.parse(day + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10);
