#!/usr/bin/env node
'use strict';
// Creates or resets the single owner account. There is no sign-up in the web app.
//
//   printf '%s' 'a-long-passphrase' | node scripts/set-owner.js <username>
//   ANOUAR_OWNER_PASSWORD='a-long-passphrase' node scripts/set-owner.js <username>
//
// The password is read from ANOUAR_OWNER_PASSWORD or from stdin. It is never written to disk.
const { loadConfig } = require('../src/config');
const { openDatabase } = require('../src/db');
const { setOwner, USERNAME_RE } = require('../src/owner');


function readStdin() {
  return new Promise((resolve, reject) => {
    let data = '';
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (chunk) => { data += chunk; });
    process.stdin.on('end', () => resolve(data.replace(/\r?\n$/, '')));
    process.stdin.on('error', reject);
  });
}

async function main() {
  const username = process.argv[2];
  if (!username || !USERNAME_RE.test(username)) {
    console.error('Usage: printf "%s" "<password>" | node scripts/set-owner.js <username>');
    console.error('   or: ANOUAR_OWNER_PASSWORD="<password>" node scripts/set-owner.js <username>');
    console.error('Username: 3-40 characters, letters, digits, dot, dash or underscore.');
    process.exit(1);
  }
  const password = process.env.ANOUAR_OWNER_PASSWORD || (await readStdin());
  const config = loadConfig();
  const db = openDatabase(config.dbFile);
  try {
    setOwner(db, username, password);
    console.log(`Owner account "${username}" is set. Existing sign-in sessions were ended.`);
  } catch (err) {
    console.error(`Could not set the owner: ${err.message}`);
    process.exitCode = 1;
  } finally {
    db.close();
  }
}

main();
