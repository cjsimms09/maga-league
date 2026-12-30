// TERRITORY: A
/* DESIGN-REVIEW CAPTURE — every member page, shot AND measured, two viewports.
 *
 * NOT a second harness. It loads draft/tests/shots-member.js as text and swaps
 * only its page list and its per-page step, so the seed, the login and the real
 * app are the committed ones and cannot drift from them. If that file changes
 * shape, the anchors below throw instead of quietly capturing something else.
 *
 * Per page it records:
 *   busy     — height, words, distinct font sizes/colours, tappable things
 *   contrast — register 531's method, site-wide: hide the glyphs, screenshot,
 *              read the REAL pixels under each glyph run. Every <details> is
 *              opened first so folded text is measured too.
 *   flush    — text closer than 6px to the inside edge of the card holding it
 *              (the "cut off margins" class). Scroll-boxes are exempt.
 * Each page carries planted controls (white-on-white, black-on-white, a flush
 * line, a padded line); a page whose controls misread voids the run.
 *
 *   node draft/audit/design_review_capture.js <tag> [outDir]
 *   DR_ONLY=home,races …   just those pages, for a quick look between edits
 */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const { spawn } = require('child_process');
const ROOT = path.join(__dirname, '..', '..');

const ALL = [
  ['home', '/'], ['matchup', '/matchup'], ['matchup-past', '/matchup?week=5'],
  ['matchup-future', '/matchup?week=11'], ['scoreboard', '/scoreboard'],
  ['scoreboard-past', '/scoreboard?week=5'], ['watch', '/watch?preview=1'],
  ['races', '/races'], ['team', '/team'], ['pickem', '/pickem'], ['bank', '/bank'],
  ['sidebets', '/bank?section=sidebets'], ['votes', '/votes'], ['rules', '/rules'], ['chat', '/chat'],
  ['draft', '/draft'], ['rivalry', '/rivalry?a=David&b=Michael'], ['trophy', '/trophy'],
  ['history', '/history'], ['history-owners', '/history?section=owners'],
  ['history-money', '/history?section=money'], ['hist-records', '/history/records'],
  ['hist-money', '/history/money'], ['hist-badbeats', '/history/badbeats'],
  ['hist-catalogue', '/history/catalogue'], ['hist-amend', '/history/amendments'],
  ['hist-early', '/history/early'], ['hist-season', '/history/season/2025'],
  ['hist-board', '/history/board/2025'], ['hist-franchise', '/history/franchise/David'],
  ['hist-vault', '/history/vault/2026'], ['spectator', '/matchup?a=1&b=2'], ['password', '/password'],
];
const ONLY = (process.env.DR_ONLY || '').split(',').filter(Boolean);
const PAGES = ONLY.length ? ALL.filter(p => ONLY.includes(p[0])) : ALL;

if (!process.env.DR_CHILD) {
  const [tag, out = path.join(os.tmpdir(), 'design-review')] = process.argv.slice(2);
  if (!tag) { console.error('usage: design_review_capture.js <tag> [outDir]'); process.exit(2); }
  fs.mkdirSync(out, { recursive: true });
  // Two workers per viewport: each boots its own app on its own temp store.
  const jobs = [];
  for (const vp of ['phone', 'desktop']) for (const half of [0, 1]) {
    const pages = PAGES.filter((_, i) => i % 2 === half);
    jobs.push(new Promise(res => {
      let log = '';
      const c = spawn(process.execPath, [__filename], { env: { ...process.env, DR_CHILD: '1',
        DR_VP: vp, DR_PAGES: JSON.stringify(pages), DR_OUT: out, DR_TAG: tag } });
      c.stdout.on('data', d => log += d); c.stderr.on('data', d => log += d);
      c.on('close', code => res({ code, log }));
    }));
  }
  Promise.all(jobs).then(rs => {
    const rows = [], other = [];
    for (const r of rs) for (const l of r.log.split('\n')) {
      if (l.startsWith('DR ')) rows.push(JSON.parse(l.slice(3)));
      else if (l && !/^(saved|League data|zero console|sleeper records failed)/.test(l)) other.push(l);
    }
    rows.sort((a, b) => b.vp.localeCompare(a.vp) || b.busy.h - a.busy.h);
    fs.writeFileSync(path.join(out, tag + '.json'), JSON.stringify(rows, null, 1));
    const seen = new Set();
    for (const r of rows) console.log(r.vp.padEnd(8), r.slug.padEnd(16), JSON.stringify(r.busy),
      'unreadable<2:', r.contrast.filter(c => c.ratio < 2).length, 'belowAA:', r.contrast.length, 'flush:', r.flush.length);
    console.log('\nDISTINCT CONTRAST FAILURES (selector | ratio | need | sample)');
    for (const r of rows) for (const c of r.contrast) {
      if (seen.has(c.sel)) continue; seen.add(c.sel);
      console.log(' ', String(c.ratio).padEnd(5), c.need, c.sel, '|', c.color, 'on', c.ground, '|', r.slug, '|', c.text);
    }
    console.log('\nDISTINCT FLUSH TEXT (selector | gap px | page)');
    const f = new Set();
    for (const r of rows) for (const c of r.flush) { const k = r.slug + c.sel; if (f.has(k)) continue; f.add(k);
      console.log(' ', c.gap, c.side, c.sel, '|', r.vp, r.slug, '|', c.text); }
    const bad = rows.filter(r => !r.controls);
    if (other.length) console.log('\nOTHER OUTPUT\n' + other.join('\n'));
    if (rows.length !== PAGES.length * 2) console.log(`⛔ ${rows.length} of ${PAGES.length * 2} captures landed`);
    if (bad.length) console.log('⛔ CONTROLS FAILED ON', bad.map(b => b.slug + '/' + b.vp).join(', '), '— void');
    process.exit(bad.length || rs.some(r => r.code) || rows.length !== PAGES.length * 2 ? 1 : 0);
  });
  return;
}

// ── child: the committed harness with two anchors swapped ──────────────────
const SRC = path.join(ROOT, 'draft', 'tests', 'shots-member.js');
let src = fs.readFileSync(SRC, 'utf8');
const cut = (from, to, put) => {
  const a = src.indexOf(from), b = src.indexOf(to, a);
  if (a < 0 || b < 0) throw new Error('shots-member.js changed shape; anchor missing: ' + (a < 0 ? from : to));
  src = src.slice(0, a) + put + src.slice(b);
};
cut("  await shoot({ width: 390", '  await b.close();',
  `  await shoot(process.env.DR_VP === 'desktop' ? { width: 1440, height: 950 } : { width: 390, height: 844 },
    process.env.DR_VP, JSON.parse(process.env.DR_PAGES));\n`);
cut('      await page.screenshot({ path: file, fullPage: true });', '      console.log(\'saved\'',
  `      await page.screenshot({ path: file, fullPage: true });
      console.log('DR ' + JSON.stringify(await __measure(page, slug, label)));\n`);
cut('const OUT = path.join(', 'fs.mkdirSync(OUT', 'const OUT = process.env.DR_OUT;\n');
process.env.SHOT_TAG = process.env.DR_TAG;

async function measure(page, slug, vp) {
  const busy = await page.evaluate(() => {
    const m = document.querySelector('main') || document.body;
    const vis = [...m.querySelectorAll('*')].filter(e => e.checkVisibility());
    const own = vis.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
    const uniq = k => new Set(own.map(e => getComputedStyle(e)[k])).size;
    return { h: document.documentElement.scrollHeight, words: m.innerText.trim().split(/\s+/).length,
      sizes: uniq('fontSize'), colors: uniq('color'),
      taps: vis.filter(e => e.matches('a,button,summary,input,select')).length };
  });
  const { targets, flush, flushOk } = await page.evaluate(() => {
    document.querySelectorAll('main details').forEach(d => { d.open = true; });
    document.querySelectorAll('.tabbar').forEach(t => { t.style.position = 'static'; });
    const host = document.createElement('div');
    host.innerHTML = '<div class="card" style="background:#fff;color:#000;width:300px">'
      + '<div id="ctl-bad" style="color:#fff;padding-left:20px">CONTROL</div><div id="ctl-ok" style="padding-left:20px">CONTROL</div>'
      + '<div id="ctl-flush" style="padding:0">CONTROL</div></div>';
    document.querySelector('main').appendChild(host);
    const name = e => e.tagName.toLowerCase() + (e.classList.length ? '.' + [...e.classList].join('.') : '');
    const targets = [], flush = [];
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n; (n = w.nextNode());) {
      if (!n.textContent.trim()) continue;
      const e = n.parentElement;
      if (/^(SCRIPT|STYLE|OPTION|TITLE)$/i.test(e.tagName) || !e.checkVisibility()) continue;
      const cs = getComputedStyle(e);
      let op = 1; for (let p = e; p; p = p.parentElement) op *= parseFloat(getComputedStyle(p).opacity);
      const r = document.createRange(); r.selectNodeContents(n);
      const rects = [...r.getClientRects()].filter(b => b.width > 2 && b.height > 2)
        .map(b => ({ x: b.x + scrollX, y: b.y + scrollY, w: b.width, h: b.height }));
      if (!rects.length) continue;
      const px = parseFloat(cs.fontSize), big = px >= 24 || (px >= 18.66 && parseInt(cs.fontWeight) >= 700);
      const sel = (e.parentElement ? name(e.parentElement) + ' > ' : '') + name(e);
      const text = n.textContent.trim().replace(/\s+/g, ' ').slice(0, 40);
      // Colour emoji ignore CSS colour, so a pure-emoji run has no contrast to fail.
      if (cs.webkitTextFillColor !== 'rgba(0, 0, 0, 0)' && /[\p{L}\p{N}$%]/u.test(text))
        targets.push({ id: e.id, sel, text, color: cs.color, op, need: big ? 3 : 4.5, rects });
      const card = e.closest('.card, .ra-card, .hero-item, [class*="panel"]');
      if (!card) continue;
      let scrolls = false;
      for (let p = e; p && p !== card.parentElement; p = p.parentElement)
        if (/auto|scroll/.test(getComputedStyle(p).overflowX) && p.scrollWidth > p.clientWidth + 1) scrolls = true;
      const c = card.getBoundingClientRect(); if (c.width < 120) continue;
      const L = Math.min(...rects.map(b => b.x)) - c.left, R = c.right - Math.max(...rects.map(b => b.x + b.w));
      if (L < 6) flush.push({ id: e.id, sel, text, side: 'L', gap: Math.round(L) });
      else if (R < 6 && !scrolls) flush.push({ id: e.id, sel, text, side: 'R', gap: Math.round(R) });
    }
    const st = document.createElement('style');
    st.textContent = '*,*::before,*::after{color:transparent!important;text-shadow:none!important;-webkit-text-fill-color:transparent!important;caret-color:transparent!important;transition:none!important;animation:none!important}';
    document.head.appendChild(st);
    return { targets, flush: flush.filter(f => !f.id.startsWith('ctl-')),
      flushOk: flush.some(f => f.id === 'ctl-flush') && !flush.some(f => f.id === 'ctl-ok') };
  });
  const dataUrl = 'data:image/png;base64,' + (await page.screenshot({ fullPage: true })).toString('base64');
  const graded = await page.evaluate(async ({ dataUrl, targets }) => {
    const img = new Image(); img.src = dataUrl; await img.decode();
    const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
    const g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
    const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; };
    const lum = p => .2126 * f(p[0]) + .7152 * f(p[1]) + .0722 * f(p[2]);
    return targets.map(t => {
      const m = t.color.match(/[\d.]+/g).map(Number), a = (m[3] == null ? 1 : m[3]) * t.op;
      const rs = [], px = [];
      for (const b of t.rects) {
        const x = Math.max(0, Math.round(b.x)), y = Math.max(0, Math.round(b.y));
        const W = Math.min(Math.round(b.w), cv.width - x), H = Math.min(Math.round(b.h), cv.height - y);
        if (W < 1 || H < 1) continue;
        const d = g.getImageData(x, y, W, H).data;
        for (let i = 0; i < d.length; i += 28) {
          const bg = [d[i], d[i + 1], d[i + 2]], fg = bg.map((v, k) => m[k] * a + v * (1 - a));
          const A = lum(fg), B = lum(bg); rs.push((Math.max(A, B) + .05) / (Math.min(A, B) + .05)); px.push(bg);
        }
      }
      if (!rs.length) return null;
      // Median pixel: one rounded corner or icon under a glyph box is not the ground.
      const o = rs.map((v, i) => [v, i]).sort((p, q) => p[0] - q[0])[rs.length >> 1];
      return { id: t.id, sel: t.sel, text: t.text, color: t.color, need: t.need, ratio: +o[0].toFixed(2), ground: 'rgb(' + px[o[1]] + ')' };
    }).filter(Boolean);
  }, { dataUrl, targets });
  const ctl = id => (graded.find(r => r.id === id) || {}).ratio;
  return { slug, vp, busy, flush, controls: flushOk && ctl('ctl-bad') < 1.1 && ctl('ctl-ok') > 20,
    texts: graded.length, contrast: graded.filter(r => !r.id.startsWith('ctl-') && r.ratio < r.need) };
}

const Module = require('module');
const m = new Module(SRC, module); m.filename = SRC; m.paths = Module._nodeModulePaths(path.dirname(SRC));
global.__measure = measure;
m._compile(src, SRC);
