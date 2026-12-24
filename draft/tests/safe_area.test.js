// TERRITORY: A
'use strict';
/* THE iOS STATUS BAR WAS SITTING ON THE WORDMARK (A, 2026-12-23).
 *
 * Cory sent a screenshot of the home screen app: the clock, the signal bars
 * and the battery rendering ON TOP of "MAKE FOOTBALL GREAT AGAIN". Two facts
 * made that happen and the second is the one worth a test file:
 *
 *   1. There was no `safe-area-inset-top` anywhere in style.css. Not one
 *      rule. The masthead is the first thing in normal flow, so with no top
 *      inset the page simply began at screen y=0.
 *   2. The viewport meta had no `viewport-fit=cover`, and WITHOUT IT every
 *      `env(safe-area-inset-*)` resolves to zero on iOS. The file already
 *      carried five bottom-inset rules and every one had been taking its
 *      `, 0px` fallback since the day it was written. They read as safe-area
 *      handling and did nothing; the bottom only looked right because the
 *      hardcoded 56px/60px constants beside them happened to cover it.
 *
 * ── WHY THIS FILE EXISTS AT ALL ─────────────────────────────────────────────
 * An `env()` is UNTESTABLE. It is zero in every browser I can drive, so a
 * safe-area rule can be wrong for years and look perfect in every screenshot
 * — which is exactly what happened above, twice over. So the insets are
 * declared ONCE as custom properties on :root, and that variable is a SEAM:
 * this file sets them to real iPhone values and measures that the chrome
 * actually moves. The `env()` still feeds them on a real device; what is
 * pinned here is everything downstream of it.
 *
 * KNOWN NEGATIVE FIRST: with the insets at zero, nothing may move. Otherwise
 * "the masthead cleared the status bar" would pass on a page that simply has
 * a large top margin.
 */
const os = require('os'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
process.env.DATA_DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'sa-'));
const store = require(path.join(ROOT, 'src', 'store')); store.initFiles();
const data = require(path.join(ROOT, 'src', 'data'));
const { hashPassword } = require(path.join(ROOT, 'src', 'auth'));
const { createApp } = require(path.join(ROOT, 'server-app'));
// ⚠️ NOT `chromium.launch({ executablePath: '/opt/pw-browsers/chromium' })`.
// That symlink is THIS CONTAINER's, not a Playwright convention, and it exists
// nowhere else — so a suite that hardcodes it runs here and throws on a GitHub
// runner after a green install step. I hardcoded it when I wrote this file
// during the December design pass, and `rehearsal_browser_portability.test.js`
// — which exists for exactly this — failed on it in CI while `safe_area`
// itself failed on the missing path. See rehearsal-browser.js's header.
const { launchChromium } = require('./rehearsal-browser');

let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS ' + n))
  : (fail++, console.log('FAIL ' + n + (d !== undefined ? '  -> ' + JSON.stringify(d).slice(0, 300) : ''))); };

/* An iPhone 15 Pro: 59pt of status bar, 34pt of home indicator. The exact
 * numbers do not matter — what matters is that they are non-zero and that
 * the page is measured to respond to them. */
const TOP = 59, BOTTOM = 34, SIDE = 0;

(async () => {
  await data.ensureSeeded();
  const owners = await store.get('owners');
  const c = owners.find(o => o.username === 'cory');
  c.password_hash = hashPassword('pw'); c.must_change_password = false; c.is_commissioner = true;
  await store.set('owners', owners);
  const server = createApp().listen(0);
  await new Promise(r => server.once('listening', r));
  const base = `http://127.0.0.1:${server.address().port}`;

  const b = await launchChromium({ args: ['--headless', '--no-sandbox'] });
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  await p.goto(base + '/login', { waitUntil: 'domcontentloaded' });
  await p.fill('input[name=username]', 'cory'); await p.fill('input[name=password]', 'pw');
  await Promise.all([p.waitForNavigation({ waitUntil: 'domcontentloaded' }).catch(() => {}),
                     p.click('button[type=submit],input[type=submit]')]);

  /* ── THE VIEWPORT META, which is what makes env() mean anything ────────── */
  const meta = await p.getAttribute('meta[name=viewport]', 'content');
  ck('the viewport opts into the safe area — without `viewport-fit=cover` '
    + 'every env(safe-area-inset-*) on the site silently resolves to zero',
    /viewport-fit\s*=\s*cover/.test(meta || ''), meta);

  const measure = async (insets) => {
    await p.goto(base + '/', { waitUntil: 'domcontentloaded' });
    await p.evaluate(({ t, r, bo, l }) => {
      const s = document.documentElement.style;
      if (t == null) { ['--sa-top','--sa-right','--sa-bottom','--sa-left']
        .forEach(k => s.removeProperty(k)); return; }
      s.setProperty('--sa-top', t + 'px'); s.setProperty('--sa-right', r + 'px');
      s.setProperty('--sa-bottom', bo + 'px'); s.setProperty('--sa-left', l + 'px');
    }, insets);
    await p.waitForTimeout(120);
    return p.evaluate(() => {
      const r = sel => { const e = document.querySelector(sel); if (!e) return null;
        const b = e.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom),
          left: Math.round(b.left), right: Math.round(b.right) }; };
      const band = getComputedStyle(document.body, '::before');
      // The first INK of the masthead: the wordmark, not the padded box.
      return {
        mast: r('.masthead'), word: r('.masthead h1'), nav: r('.navbar'),
        tab: r('.tabbar'), tabFirst: r('.tabbar > a'),
        bandH: Math.round(parseFloat(band.height) || 0),
        bandZ: Number(band.zIndex) || 0,
        vh: window.innerHeight,
      };
    });
  };

  /* ── KNOWN NEGATIVE: zero insets must move nothing ─────────────────────── */
  const zero = await measure({ t: null });
  ck('KNOWN NEGATIVE: with no safe area the wordmark sits where it always did '
    + '— so the arm below is measuring the inset, not a big top margin',
    zero.word.top < 60, { wordmark_top: zero.word.top });
  ck('KNOWN NEGATIVE: ...and the status-bar band has no height at all, so it '
    + 'cannot be a stripe across a desktop page',
    zero.bandH === 0, { band_height: zero.bandH });

  /* ── THE REAL THING ────────────────────────────────────────────────────── */
  const real = await measure({ t: TOP, r: SIDE, bo: BOTTOM, l: SIDE });

  ck(`the wordmark clears a ${TOP}px status bar — THIS is the screenshot Cory `
    + 'sent, as an assertion',
    real.word.top >= TOP, { wordmark_top: real.word.top, status_bar: TOP });
  ck('and it moved by the inset rather than by some other amount',
    real.word.top - zero.word.top === TOP,
    { moved: real.word.top - zero.word.top, expected: TOP });

  ck('the status-bar band is exactly as tall as the inset',
    real.bandH === TOP, { band: real.bandH, inset: TOP });
  ck('...and it paints ABOVE the sticky nav (50), the watermark (80) and the '
    + 'tab bar (90), so nothing scrolls out from under the clock',
    real.bandZ > 90, { band_z: real.bandZ });

  /* The sticky navbar: `top: 0` is what pinned it under the status bar the
   * moment the page was scrolled. ⚠️ IT IS `display: none` ON A PHONE — the
   * bottom tab bar replaces it — so my first attempt measured a zero-size
   * box and read 0, which looks exactly like the bug. Measured at a width
   * where the bar actually exists, which is also the only width where it
   * can be under anything. */
  {
    const wide = await ctx.newPage();
    await wide.setViewportSize({ width: 1100, height: 900 });
    await wide.goto(base + '/', { waitUntil: 'domcontentloaded' });
    await wide.evaluate((t) => {
      document.documentElement.style.setProperty('--sa-top', t + 'px');
    }, TOP);
    await wide.waitForTimeout(120);
    const visible = await wide.evaluate(() =>
      getComputedStyle(document.querySelector('.navbar')).display !== 'none');
    ck('CONTROL — the sticky nav is actually rendered at this width, so the '
      + 'arm below is measuring a box and not an absent element', visible);
    await wide.evaluate(() => window.scrollTo(0, 900));
    await wide.waitForTimeout(150);
    const stuck = await wide.evaluate(() => {
      const e = document.querySelector('.navbar');
      return e ? Math.round(e.getBoundingClientRect().top) : null;
    });
    ck('SCROLLED, the sticky nav pins BELOW the status bar, not under it',
      stuck !== null && Math.abs(stuck - TOP) <= 1, { nav_top: stuck, expected: TOP });
    await wide.close();
  }

  /* The bottom: these rules existed already and were inert. */
  ck(`the tab bar's last row of pixels clears a ${BOTTOM}px home indicator`,
    real.tabFirst && (real.vh - real.tabFirst.bottom) >= BOTTOM,
    { gap_below_label: real.vh - (real.tabFirst || {}).bottom, home_indicator: BOTTOM });
  ck('...and that gap really came from the inset — it was NOT there at zero',
    (real.vh - real.tabFirst.bottom) - (zero.vh - zero.tabFirst.bottom) === BOTTOM,
    { with_inset: real.vh - real.tabFirst.bottom, without: zero.vh - zero.tabFirst.bottom });

  /* ── LANDSCAPE: the notch eats a side, not a gutter ────────────────────── */
  const side = await measure({ t: TOP, r: 48, bo: BOTTOM, l: 48 });
  const wrapL = await p.evaluate(() => {
    const e = document.querySelector('.wrap');
    return e ? Math.round(parseFloat(getComputedStyle(e).paddingLeft)) : null;
  });
  ck('with a side inset the content column keeps a real gutter beyond it, so '
    + 'a notch cannot eat the margin',
    wrapL !== null && wrapL >= 48 + 10, { wrap_padding_left: wrapL, inset: 48 });
  /* ⚠️ this control first read `side.mast.top`, which is the masthead's BOX —
   * always 0, because it is the first thing in the document. The inset moves
   * its PADDING, so the thing to measure is the first ink inside it. */
  ck('CONTROL — the top inset is still applied in this third measurement, so '
    + 'the side result is not from a page that lost its properties',
    side.word.top >= TOP, { wordmark_top: side.word.top });

  await b.close(); server.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
