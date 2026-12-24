# حلاق الدرب (a fictional barber shop)

Website and booking system made for a YouTube video. No real shop, no real customers.

- `npm start` opens the site on port 8080 (Node 22.13 or later, no packages to install)
- `npm test` runs the rules, the Saturday rush (500 customers at the same instant, four server processes) and the site in a real browser (needs `playwright`; `AXE=<axe.min.js>` adds the accessibility rules)
- `OWNER_KEY=secret npm start` also opens the owner's diary: `/owner.html#key=secret&day=2027-01-09`
- `evidence/first_run.txt` is the first test run exactly as it came out: 11 of 12. The failed one was a wrong test: it expected GMT+1, and Morocco has been on GMT since 20 September 2026.
