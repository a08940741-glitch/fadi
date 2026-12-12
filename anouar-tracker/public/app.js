(() => {
  'use strict';

  const NS = 'http://www.w3.org/2000/svg';
  const ID_RE = /^[A-Za-z0-9_-]{22}$/;
  const NAV = [
    ['overview', '#/overview', 'Overview'],
    ['links', '#/links', 'My links'],
    ['create', '#/create', 'Create link'],
    ['security', '#/security', 'Account security'],
  ];
  const state = { csrf: null, username: null, token: 0, started: false };
  const app = document.getElementById('app');

  function mount(node) {
    app.classList.remove('boot');
    app.replaceChildren(node);
  }

  // ---------- DOM helpers (text is always inserted as text, never as HTML) ----------
  function h(tag, props, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key === 'class') node.className = value;
      else if (key === 'text') node.textContent = value;
      else if (key.startsWith('on') && typeof value === 'function') node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? '' : String(value));
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  function svg(tag, attrs) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
    return node;
  }

  function toast(message, kind = 'ok') {
    let node = document.getElementById('toast');
    if (!node) {
      node = h('div', { id: 'toast', role: 'status', 'aria-live': 'polite' });
      document.body.append(node);
    }
    node.textContent = message;
    node.dataset.kind = kind;
    node.classList.add('show');
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => node.classList.remove('show'), 3200);
  }

  function fmtDate(ms) {
    if (!ms) return '—';
    return new Date(ms).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
  }

  function shortUrl(id) {
    return `${location.origin}/t/${id}`;
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      toast('Copied to clipboard');
    } catch (e) {
      const area = h('textarea', { readonly: true, class: 'offscreen' }, text);
      document.body.append(area);
      area.select();
      const ok = document.execCommand('copy');
      area.remove();
      toast(ok ? 'Copied to clipboard' : 'Copy failed. Select the text and copy it.', ok ? 'ok' : 'error');
    }
  }

  // ---------- API ----------
  async function api(method, path, body) {
    const options = { method, credentials: 'same-origin', headers: { Accept: 'application/json' } };
    if (body !== undefined) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }
    if (method !== 'GET' && state.csrf) options.headers['X-CSRF-Token'] = state.csrf;
    const res = await fetch(path, options);
    let data = {};
    try { data = await res.json(); } catch (e) { /* empty body */ }
    if (res.status === 401 && path !== '/api/login') {
      state.csrf = null;
      showLogin('Your session has ended. Sign in again.');
      const err = new Error('Signed out');
      err.handled = true;
      throw err;
    }
    if (!res.ok) {
      const err = new Error(data.error || `Request failed (${res.status})`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  // ---------- Layout ----------
  function shell(active, content) {
    return h('div', { class: 'app' },
      h('header', { class: 'topbar' },
        h('a', { class: 'brand', href: '#/overview' },
          h('span', { class: 'brand-mark', 'aria-hidden': 'true', text: 'AT' }),
          h('span', { text: 'ANOUAR TRACKER' })),
        h('nav', { class: 'nav', 'aria-label': 'Main' },
          NAV.map(([key, href, label]) => h('a', {
            href,
            class: key === active ? 'active' : null,
            'aria-current': key === active ? 'page' : null,
          }, label))),
        h('button', { class: 'btn ghost small', type: 'button', onclick: signOut }, 'Sign out')),
      h('main', { class: 'content view' }, content));
  }

  function pageHead(title, subtitle) {
    return h('div', { class: 'page-head' },
      h('h1', { text: title }),
      subtitle ? h('p', { class: 'muted', text: subtitle }) : null);
  }

  function card(title, ...body) {
    return h('section', { class: 'card' },
      title ? h('h2', { text: title }) : null, ...body);
  }

  function kpi(label, value, hint) {
    return h('div', { class: 'kpi' },
      h('span', { class: 'kpi-label', text: label }),
      h('strong', { class: 'kpi-value', text: String(value) }),
      hint ? h('span', { class: 'kpi-hint', text: hint }) : null);
  }

  function empty(text) {
    return h('p', { class: 'empty', text });
  }

  function linkTitle(link) {
    return link.title || link.destination;
  }

  // ---------- Auth ----------
  function showLogin(message) {
    state.csrf = null;
    state.token += 1;
    mount(h('main', { class: 'auth' },
      h('section', { class: 'card auth-card' },
        h('div', { class: 'brand-mark big', 'aria-hidden': 'true', text: 'AT' }),
        h('h1', { text: 'ANOUAR TRACKER' }),
        h('p', { class: 'muted', text: 'Owner sign-in' }),
        message ? h('p', { class: 'notice', role: 'alert', id: 'login-error', text: message }) : null,
        h('form', { id: 'login-form', class: 'stack', onsubmit: onLogin },
          h('label', null, 'Username',
            h('input', { name: 'username', autocomplete: 'username', required: true, maxlength: 40 })),
          h('label', null, 'Password',
            h('input', { name: 'password', type: 'password', autocomplete: 'current-password', required: true, maxlength: 200 })),
          h('button', { class: 'btn primary block', type: 'submit' }, 'Sign in')),
        h('p', { class: 'fineprint' },
          h('a', { href: '/privacy' }, 'Privacy notice'),
          ' · There is no public sign-up.'))));
  }

  async function onLogin(event) {
    event.preventDefault();
    const form = event.target;
    const button = form.querySelector('button[type=submit]');
    button.disabled = true;
    try {
      const data = await api('POST', '/api/login', {
        username: form.username.value.trim(),
        password: form.password.value,
      });
      state.csrf = data.csrfToken;
      state.username = data.username;
      startApp();
    } catch (err) {
      const note = document.getElementById('login-error') || h('p', { class: 'notice', role: 'alert', id: 'login-error' });
      note.textContent = err.message;
      if (!note.isConnected) form.before(note);
      form.password.value = '';
    } finally {
      button.disabled = false;
    }
  }

  async function signOut() {
    try { await api('POST', '/api/logout'); } catch (e) { /* already signed out */ }
    location.hash = '';
    showLogin('You have signed out.');
  }

  function startApp() {
    if (!state.started) {
      state.started = true;
      window.addEventListener('hashchange', render);
    }
    if (!location.hash || location.hash === '#') location.hash = '#/overview';
    else render();
  }

  // ---------- Router ----------
  async function render() {
    if (!state.csrf) return;
    const token = ++state.token;
    const parts = (location.hash || '#/overview').replace(/^#\/?/, '').split('/');
    const [name, arg] = parts;
    let content;
    try {
      if (name === 'links' && arg) content = await renderLinkDetail(arg);
      else if (name === 'links') content = await renderLinks();
      else if (name === 'create') content = renderCreate();
      else if (name === 'security') content = await renderSecurity();
      else if (name === 'overview' || name === '') content = await renderOverview();
      else content = h('div', null, pageHead('Page not found'), card(null, empty('This page does not exist.')));
    } catch (err) {
      if (err.handled) return;
      content = h('div', null, pageHead('Something went wrong'), card(null, h('p', { class: 'notice', role: 'alert', text: err.message })));
    }
    if (token !== state.token) return; // a newer navigation has started
    const activeKey = name === 'links' || name === 'create' || name === 'security' ? name : 'overview';
    mount(shell(activeKey, content));
    window.scrollTo(0, 0);
  }

  // ---------- Overview ----------
  async function renderOverview() {
    const data = await api('GET', '/api/overview');
    const t = data.totals;
    const mostVisited = data.mostVisited.length
      ? h('ul', { class: 'rank' }, data.mostVisited.map((row) => h('li', null,
          h('a', { href: `#/links/${row.id}` }, linkTitle(row)),
          h('span', { class: 'count', text: `${row.clicks}` }))))
      : empty('No clicks in the last 30 days yet.');
    const recent = data.recent.length
      ? h('ul', { class: 'activity' }, data.recent.map((row) => h('li', null,
          h('span', { class: 'when', text: fmtDate(row.at) }),
          h('a', { href: `#/links/${row.id}`, text: linkTitle(row) }),
          h('span', { class: 'tag', text: row.device || 'Not recorded' }),
          row.isNew === 1 ? h('span', { class: 'tag new', text: 'New' }) : null)))
      : empty('No recent clicks.');
    return h('div', null,
      pageHead('Overview', `Last ${data.windowDays} days. Detailed records are deleted automatically after ${data.windowDays} days.`),
      h('section', { class: 'kpis' },
        kpi('Links', t.links),
        kpi('Clicks recorded', t.clicks, `last ${data.windowDays} days`),
        kpi('Unique visitors', t.uniqueVisitors, 'approximate, per link')),
      h('div', { class: 'grid-2' },
        card('Most visited links', mostVisited),
        card('Recent activity', recent)),
      h('p', { class: 'fineprint' }, 'Visitor counts use a salted, one-way identifier. IP addresses are never stored. ',
        h('a', { href: '/privacy' }, 'Privacy notice')));
  }

  // ---------- Links ----------
  async function renderLinks() {
    const { links } = await api('GET', '/api/links');
    if (!links.length) {
      return h('div', null,
        pageHead('My tracking links'),
        card('No links yet', empty('Create your first tracking link to start counting clicks.'),
          h('p', null, h('a', { class: 'btn primary', href: '#/create' }, 'Create a link'))));
    }
    return h('div', null,
      pageHead('My tracking links', `${links.length} link${links.length === 1 ? '' : 's'}. Clicks are counted for the last 30 days.`),
      h('div', { class: 'table-wrap' },
        h('table', { class: 'links' },
          h('thead', null, h('tr', null,
            h('th', { scope: 'col' }, 'Destination'),
            h('th', { scope: 'col' }, 'Tracking URL'),
            h('th', { scope: 'col', class: 'num' }, 'Clicks (30d)'),
            h('th', { scope: 'col' }, 'Last click'),
            h('th', { scope: 'col' }, 'Actions'))),
          h('tbody', null, links.map((link) => {
            const url = shortUrl(link.id);
            return h('tr', null,
              h('td', { 'data-label': 'Destination' },
                h('div', { class: 'strong', text: link.title || 'Untitled' }),
                h('div', { class: 'muted small truncate', title: link.destination, text: link.destination })),
              h('td', { 'data-label': 'Tracking URL' },
                h('code', { class: 'truncate', text: url })),
              h('td', { 'data-label': 'Clicks (30d)', class: 'num' }, String(link.clicks)),
              h('td', { 'data-label': 'Last click' }, link.lastClickAt ? fmtDate(link.lastClickAt) : 'No clicks yet'),
              h('td', { 'data-label': 'Actions', class: 'actions' },
                h('button', { class: 'btn ghost small', type: 'button', onclick: () => copyText(url) }, 'Copy'),
                h('a', { class: 'btn ghost small', href: `#/links/${link.id}` }, 'Analytics'),
                h('button', { class: 'btn danger small', type: 'button', onclick: () => deleteLink(link.id, link.title || link.destination) }, 'Delete'))); })))));
  }

  async function deleteLink(id, label) {
    if (!window.confirm(`Delete this tracking link permanently?\n\n${label}\n\nIts analytics will be erased and the short URL will stop working.`)) return;
    try {
      await api('DELETE', `/api/links/${id}`);
      toast('Link deleted');
      if (location.hash.startsWith('#/links/')) location.hash = '#/links';
      else render();
    } catch (err) {
      if (!err.handled) toast(err.message, 'error');
    }
  }

  // ---------- Create ----------
  function renderCreate() {
    const result = h('div', { id: 'create-result', 'aria-live': 'polite' });
    const form = h('form', { class: 'stack', onsubmit: async (event) => {
      event.preventDefault();
      const button = form.querySelector('button[type=submit]');
      button.disabled = true;
      try {
        const data = await api('POST', '/api/links', {
          destination: form.destination.value,
          title: form.title.value,
        });
        const url = shortUrl(data.id);
        result.replaceChildren(h('div', { class: 'card success' },
          h('h2', { text: 'Tracking link created' }),
          h('p', { class: 'muted small', text: 'Share this short URL. Visitors are redirected straight to the destination.' }),
          h('div', { class: 'copy-row' },
            h('code', { class: 'truncate', text: url }),
            h('button', { class: 'btn primary small', type: 'button', onclick: () => copyText(url) }, 'Copy')),
          h('p', null, h('a', { class: 'btn ghost small', href: `#/links/${data.id}` }, 'Open analytics'))));
        form.reset();
        form.destination.focus();
      } catch (err) {
        if (!err.handled) toast(err.message, 'error');
      } finally {
        button.disabled = false;
      }
    } },
      h('label', null, 'Destination URL',
        h('input', { name: 'destination', type: 'url', inputmode: 'url', required: true, maxlength: 2048,
          placeholder: 'https://example.com/page', autocomplete: 'off', spellcheck: 'false' })),
      h('label', null, 'Label (optional)',
        h('input', { name: 'title', maxlength: 120, placeholder: 'For example: Spring campaign' })),
      h('p', { class: 'fineprint' }, 'Only http:// and https:// addresses are accepted. Local and private network addresses are refused.'),
      h('div', null, h('button', { class: 'btn primary', type: 'submit' }, 'Generate tracking link')));
    return h('div', null,
      pageHead('Create new link', 'Turn any web address into a shareable tracking URL.'),
      h('div', { class: 'grid-2' }, card('Destination', form), result));
  }

  // ---------- Link analytics ----------
  function dailyChart(daily, days) {
    const counts = new Map(daily.map((row) => [row.day, row.n]));
    const series = [];
    const today = Date.now();
    for (let i = days - 1; i >= 0; i--) {
      const day = new Date(today - i * 86400000).toISOString().slice(0, 10);
      series.push({ day, n: counts.get(day) || 0 });
    }
    const max = Math.max(1, ...series.map((s) => s.n));
    const W = 600;
    const H = 180;
    const pad = 24;
    const bw = (W - pad * 2) / series.length;
    const chart = svg('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', class: 'chart', preserveAspectRatio: 'none' });
    chart.append(svg('line', { x1: pad, x2: W - pad, y1: H - pad, y2: H - pad, class: 'axis' }));
    series.forEach((s, i) => {
      const bh = (s.n / max) * (H - pad * 2);
      const rect = svg('rect', { x: pad + i * bw + 2, y: H - pad - bh, width: Math.max(1, bw - 4), height: bh, rx: 2, class: 'bar' });
      const title = svg('title', {});
      title.textContent = `${s.day}: ${s.n} click${s.n === 1 ? '' : 's'}`;
      rect.append(title);
      chart.append(rect);
    });
    const label = (text, x, anchor) => {
      const t = svg('text', { x, y: H - 6, class: 'axis-label', 'text-anchor': anchor });
      t.textContent = text;
      return t;
    };
    chart.append(label(series[0].day.slice(5), pad, 'start'), label(series[series.length - 1].day.slice(5), W - pad, 'end'));
    chart.setAttribute('aria-label', `Clicks per day, last ${days} days. Peak ${max} on a single day.`);
    return h('div', { class: 'chart-wrap' }, chart);
  }

  function barFill(pct) {
    const fill = h('div', { class: 'bar-fill' });
    fill.style.width = `${pct}%`;
    return fill;
  }

  function breakdown(rows, total) {
    if (!rows.length) return empty('No detailed records in the last 30 days.');
    return h('ul', { class: 'bars' }, rows.map((row) => {
      const pct = total ? Math.round((row.n / total) * 100) : 0;
      return h('li', null,
        h('div', { class: 'bar-head' }, h('span', { text: row.label }), h('span', { class: 'muted', text: `${row.n} · ${pct}%` })),
        h('div', { class: 'bar-track' }, barFill(pct)));
    }));
  }

  function timelineTable(rows) {
    if (!rows.length) return empty('No click timestamps in the last 30 days.');
    return h('div', { class: 'table-wrap' },
      h('table', { class: 'timeline' },
        h('thead', null, h('tr', null,
          h('th', { scope: 'col' }, 'Time'),
          h('th', { scope: 'col' }, 'Device'),
          h('th', { scope: 'col' }, 'Browser'),
          h('th', { scope: 'col' }, 'Country'),
          h('th', { scope: 'col' }, 'Visit'))),
        h('tbody', null, rows.map((row) => h('tr', null,
          h('td', { 'data-label': 'Time' }, fmtDate(row.at)),
          h('td', { 'data-label': 'Device' }, row.device || 'Not recorded'),
          h('td', { 'data-label': 'Browser' }, row.browser || 'Not recorded'),
          h('td', { 'data-label': 'Country' }, row.country || '—'),
          h('td', { 'data-label': 'Visit' }, row.isNew === 1 ? 'New' : row.isNew === 0 ? 'Returning' : 'Counted only'))))));
  }

  async function renderLinkDetail(id) {
    if (!ID_RE.test(id)) return h('div', null, pageHead('Link not found'), card(null, empty('That link does not exist.')));
    const { link, stats: s } = await api('GET', `/api/links/${id}`);
    const url = shortUrl(link.id);
    const detailed = s.byDevice.reduce((sum, r) => sum + r.n, 0);
    const browserTotal = s.byBrowser.reduce((sum, r) => sum + r.n, 0);
    const countryTotal = s.byCountry.reduce((sum, r) => sum + r.n, 0);
    return h('div', null,
      h('div', { class: 'page-head' },
        h('p', { class: 'crumb' }, h('a', { href: '#/links' }, '← My links')),
        h('h1', { text: link.title || 'Link analytics' }),
        h('p', { class: 'muted truncate', text: link.destination })),
      card('Tracking URL', h('div', { class: 'copy-row' },
        h('code', { class: 'truncate', text: url }),
        h('button', { class: 'btn primary small', type: 'button', onclick: () => copyText(url) }, 'Copy'))),
      h('section', { class: 'kpis' },
        kpi('Clicks', s.clicks, `last ${s.windowDays} days`),
        kpi('Unique visitors', s.uniqueVisitors, 'approximate'),
        kpi('New visits', s.newVisits, 'first time seen'),
        kpi('Returning visits', s.returningVisits, 'seen before')),
      h('div', { class: 'grid-2' },
        card('Clicks per day', dailyChart(s.daily, s.windowDays)),
        card('Devices', breakdown(s.byDevice, detailed))),
      h('div', { class: 'grid-2' },
        card('Browsers', breakdown(s.byBrowser, browserTotal)),
        card('Countries', s.byCountry.length
          ? breakdown(s.byCountry, countryTotal)
          : empty('No country data. It appears only when the hosting edge sends a country header (see README).'))),
      card('Click timestamps', h('p', { class: 'muted small', text: 'Newest first, up to 100 clicks. Records older than 30 days are deleted automatically.' }), timelineTable(s.timeline)),
      h('div', { class: 'danger-zone' },
        h('div', null,
          h('strong', { text: 'Delete this link' }),
          h('p', { class: 'muted small', text: 'Removes the link, its short URL and all analytics, permanently.' })),
        h('button', { class: 'btn danger', type: 'button', onclick: () => deleteLink(link.id, link.title || link.destination) }, 'Delete link')));
  }

  // ---------- Account security ----------
  async function renderSecurity() {
    const { analyticsMode } = await api('GET', '/api/settings');

    const passwordForm = h('form', { class: 'stack', onsubmit: async (event) => {
      event.preventDefault();
      const f = event.target;
      if (f.newPassword.value !== f.confirmPassword.value) {
        toast('The new passwords do not match.', 'error');
        return;
      }
      const button = f.querySelector('button[type=submit]');
      button.disabled = true;
      try {
        await api('POST', '/api/account/password', {
          currentPassword: f.currentPassword.value,
          newPassword: f.newPassword.value,
        });
        f.reset();
        toast('Password changed. Other sessions were signed out.');
      } catch (err) {
        if (!err.handled) toast(err.message, 'error');
      } finally {
        button.disabled = false;
      }
    } },
      h('label', null, 'Current password', h('input', { name: 'currentPassword', type: 'password', autocomplete: 'current-password', required: true, maxlength: 200 })),
      h('label', null, 'New password (12 characters or more)', h('input', { name: 'newPassword', type: 'password', autocomplete: 'new-password', required: true, minlength: 12, maxlength: 200 })),
      h('label', null, 'Confirm new password', h('input', { name: 'confirmPassword', type: 'password', autocomplete: 'new-password', required: true, minlength: 12, maxlength: 200 })),
      h('div', null, h('button', { class: 'btn primary', type: 'submit' }, 'Change password')));

    const modeForm = h('form', { class: 'stack', onsubmit: async (event) => {
      event.preventDefault();
      const mode = event.target.analyticsMode.value;
      try {
        await api('PUT', '/api/settings', { analyticsMode: mode });
        toast(mode === 'full' ? 'Detailed analytics are on' : 'Counts-only mode is on');
      } catch (err) {
        if (!err.handled) toast(err.message, 'error');
      }
    } },
      h('label', { class: 'radio' },
        h('input', { type: 'radio', name: 'analyticsMode', value: 'full', checked: analyticsMode === 'full' ? true : null }),
        h('span', null, h('strong', null, 'Detailed analytics'), ' — device, browser, country, unique and new/returning visitors, click times. Kept 30 days.')),
      h('label', { class: 'radio' },
        h('input', { type: 'radio', name: 'analyticsMode', value: 'minimal', checked: analyticsMode === 'minimal' ? true : null }),
        h('span', null, h('strong', null, 'Counts only'), ' — only the click time is stored. Use this when consent is not available. Visitors who send Do Not Track or Global Privacy Control are always counted this way.')),
      h('div', null, h('button', { class: 'btn primary', type: 'submit' }, 'Save')));

    return h('div', null,
      pageHead('Account security', 'Protect the owner account and control what is collected.'),
      h('div', { class: 'grid-2' },
        card('Account', h('p', null, 'Signed in as ', h('strong', { text: state.username || 'owner' }), '.'),
          h('p', { class: 'muted small', text: 'Sessions end after 12 hours. Passwords are stored as salted scrypt hashes.' })),
        card('Sign out everywhere', h('p', { class: 'muted small', text: 'Ends every session, including this one, on every device.' }),
          h('button', { class: 'btn danger', type: 'button', onclick: async () => {
            try {
              await api('POST', '/api/account/revoke-all');
            } catch (err) {
              if (!err.handled) toast(err.message, 'error');
              return;
            }
            location.hash = '';
            showLogin('All sessions were ended. Sign in again.');
          } }, 'Sign out everywhere'))),
      h('div', { class: 'grid-2' },
        card('Change password', passwordForm),
        card('Analytics collection', h('p', { class: 'muted small', text: 'Choose what is recorded when someone opens a tracking link.' }), modeForm)),
      card('Data and privacy', h('ul', { class: 'plain' },
        h('li', null, 'Detailed click records and visitor identifiers are deleted automatically after 30 days.'),
        h('li', null, 'IP addresses are never stored. The visitor identifier is a salted, one-way hash.'),
        h('li', null, 'Tracking links set no cookies and load no third-party trackers on visitors.'),
        h('li', null, h('a', { href: '/privacy' }, 'Read the privacy notice')))));
  }

  // ---------- Boot ----------
  async function boot() {
    let session;
    try {
      const res = await fetch('/api/session', { credentials: 'same-origin', headers: { Accept: 'application/json' } });
      session = await res.json();
    } catch (err) {
      mount(h('main', { class: 'auth' }, h('section', { class: 'card auth-card' },
        h('h1', { text: 'ANOUAR TRACKER' }), h('p', { class: 'notice', role: 'alert', text: 'Cannot reach the server. Check your connection and reload.' }))));
      return;
    }
    if (!session.authenticated) {
      showLogin(session.setup ? '' : 'The owner account is not set up yet. Run: npm run set-owner -- <username>');
      return;
    }
    state.csrf = session.csrfToken;
    state.username = session.username;
    startApp();
  }

  boot();
})();
