// Bundles everything (three.js, fonts, code) into ONE html file that opens with a double click.
import { build } from 'esbuild'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const here = path.dirname(new URL(import.meta.url).pathname), req = createRequire(path.join(here, 'package.json'));
const r = await build({ entryPoints: [path.join(here, 'src/main.js')], bundle: true, minify: true, format: 'esm', target: 'es2022', write: false, legalComments: 'none', nodePaths: (process.env.NODE_PATH || '').split(':').filter(Boolean) });
const js = r.outputFiles[0].text.replaceAll('</script', '<\\/script');
let fonts = ''; for (const w of [500, 700, 900]) for (const [sub, range] of [['arabic', 'U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFC,U+200C-200E'], ['latin', 'U+0000-00FF,U+2000-206F,U+2190-2193,U+00D7']]) {
  fonts += `@font-face{font-family:Alexandria;font-weight:${w === 500 ? '400 600' : w === 700 ? '700 800' : 900};font-display:block;unicode-range:${range};src:url(data:font/woff2;base64,${fs.readFileSync(path.join(here, `fonts/alexandria-${sub}-${w}-normal.woff2`)).toString('base64')}) format('woff2')}\n`; }
const html = fs.readFileSync(path.join(here, 'src/index.html'), 'utf8').replace('/*FONTS*/', () => fonts).replace('/*JS*/', () => js);
fs.mkdirSync(path.join(here, 'dist'), { recursive: true }); fs.writeFileSync(path.join(here, 'dist/index.html'), html); console.log('dist/index.html', (html.length / 1024).toFixed(0) + ' KB');
