#!/usr/bin/env node
'use strict';
const { loadConfig } = require('./src/config');
const { createApp } = require('./src/app');

const HOUR_MS = 60 * 60 * 1000;

function main() {
  const config = loadConfig();
  const app = createApp({ config });

  const removed = app.purge();
  if (removed.clicks || removed.visitors) {
    console.log(`Retention cleanup: removed ${removed.clicks} click(s), ${removed.visitors} visitor record(s).`);
  }
  // Automatic 30-day cleanup, hourly. unref() so it never keeps the process alive.
  const timer = setInterval(() => {
    try { app.purge(); } catch (err) { console.error('Retention cleanup failed:', err.message); }
  }, HOUR_MS);
  timer.unref();

  app.server.listen(config.port, config.host, () => {
    console.log(`ANOUAR TRACKER listening on http://${config.host}:${config.port}`);
  });

  const shutdown = () => {
    console.log('Shutting down...');
    app.close().then(() => process.exit(0));
  };
  process.on('SIGINT', shutdown);
  process.on('SIGTERM', shutdown);
}

if (require.main === module) main();

module.exports = { main };
