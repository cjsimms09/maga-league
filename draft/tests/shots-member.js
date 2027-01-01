// TERRITORY: A
/* MEMBER-SITE SCREENSHOT HARNESS — the member-site design pass's camera.
 *
 * Same acceptance order as the war room and the two passes before this one:
 * visual review PRECEDES mechanical verification. Boots the REAL app on a temp
 * store and seeds a mid-season Sunday entirely through the docs the app
 * actually reads (sleeper-cache, players-cache, weekpoints/pickem docs, a
 * scratch DRAFT_DATA_PATH artifact, the schedule doc) — no module stubbed, so
 * what renders is what production would render for this data.
 *
 * THE VIEWER IS A NON-COMMISSIONER (David). Doctrine §7: members live on
 * phones, so phone 390 is captured FIRST here — the inverse of the in-season
 * commissioner harness — and desktop 1440 second, because both must be clean.
 * Zero horizontal overflow and zero console errors are asserted on every
 * capture.
 *
 * Two worlds, one seed: the live Sunday board (scores on), then the SAME week
 * pre-kick (scores zeroed in the cache doc) for the surfaces that only exist
 * before kickoff (the Sleeper-fed odds line, the preview strips).
 *
 * Not in the default suite: needs the pre-installed Chromium.
 * Run:  SHOT_TAG=ms-before node draft/tests/shots-member.js
 */
'use strict';
const os = require('os'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
process.env.DATA_DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'shots-ms-'));
const SCRATCH = fs.mkdtempSync(path.join(os.tmpdir(), 'shots-ms-artifact-'));
process.env.DRAFT_DATA_PATH = path.join(SCRATCH, 'draft_data.json');
const store = require(path.join(ROOT, 'src', 'store')); store.initFiles();
const data = require(path.join(ROOT, 'src', 'data'));
const SB = require(path.join(ROOT, 'src', 'sidebets'));
const L = require(path.join(ROOT, 'src', 'ledger'));
const PE = require(path.join(ROOT, 'src', 'routes', 'pickem'));
const { hashPassword } = require(path.join(ROOT, 'src', 'auth'));
const { createApp } = require(path.join(ROOT, 'server-app'));
const { launchChromium } = require('./rehearsal-browser');

const TAG = process.env.SHOT_TAG || 'ms-shot';
const OUT = path.join(__dirname, '..', 'audit', 'screens');
fs.mkdirSync(OUT, { recursive: true });

const LID = 'SHOTLEAGUE';
const SEASON_START = '2026-09-10';

(async () => {
  await data.ensureSeeded();
  const owners = await store.get('owners');
  const active = owners.filter(o => o.active).slice(0, 10);
  const cory = owners.find(o => o.username === 'cory');
  const byName = n => active.find(o => o.name === n) || active.find(o => o.id !== cory.id);
  const david = byName('David'), rich = byName('Richard'), marian = byName('Marian'),
        michael = byName('Michael'), sam = byName('Sam'), dylan = byName('Dylan');
  for (const o of [cory, david]) { o.password_hash = hashPassword('pw'); o.must_change_password = false; }
  await store.set('owners', owners);

  const cfg = await store.get('config');
  cfg.sleeper_league_id = LID;
  cfg.sleeper_map = {};
  active.forEach((o, i) => { cfg.sleeper_map[String(i + 1)] = o.id; });
  cfg.season_start = SEASON_START;
  await store.set('config', cfg);
  const seasons = await store.get('seasons');
  const SEASON = String(Math.max(...Object.keys(seasons).map(Number)));

  // ── players + a scratch board artifact (Sleeper projections live here) ────
  // Nine starting slots per league template; every roster gets nine starters
  // plus two bench. K and DEF deliberately carry NO Sleeper projection (the
  // real board's shape) so the odds line's symmetric exclusion renders.
  const SLOTS = ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'K', 'DEF'];
  const POS_OF = ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'RB', 'K', 'DEF'];
  const FIRST = ['Josh', 'Bijan', 'Jahmyr', 'Puka', 'CeeDee', 'Sam', 'James', 'Harrison', 'Denver'];
  const playersDb = {}, boardPlayers = [];
  const starterIds = i => SLOTS.map((s, k) => `p${i + 1}${k}`);
  active.forEach((o, i) => {
    starterIds(i).forEach((pid, k) => {
      const pos = POS_OF[k];
      playersDb[pid] = { name: `${FIRST[k]} ${o.name}`, pos, team: pos === 'DEF' ? 'DEN' : 'KC', rank: 40, inj: null };
      boardPlayers.push({ player_id: pid, name: `${FIRST[k]} ${o.name}`, position: pos, team: 'KC',
        bye: 12, injury_status: null,
        proj_sleeper: (pos === 'K' || pos === 'DEF') ? null : Math.round((250 - k * 14 + i * 6) * 10) / 10,
        proj_mean: 240 - k * 12, proj_ownmodel: 610.66, weekly_sd: 20 });
    });
    for (const b of [0, 1]) {
      const pid = `b${i + 1}${b}`;
      playersDb[pid] = { name: `Bench ${o.name} ${b + 1}`, pos: 'WR', team: 'KC', rank: 200, inj: null };
    }
  });
  await store.set('players-cache', { fetched_at: Date.now(), data: { players: playersDb, count: Object.keys(playersDb).length } });
  fs.writeFileSync(process.env.DRAFT_DATA_PATH, JSON.stringify({ players: boardPlayers }));

  // ── the Sleeper world: one cache doc the whole app reads ──────────────────
  const bundleDoc = (week, scores) => ({
    league_id: LID, fetched_at: Date.now(),
    data: {
      state: { week, season: SEASON },
      league: { name: 'MFGA', season: SEASON, total_rosters: 10,
        roster_positions: [...SLOTS, 'BN', 'BN'],
        settings: { playoff_week_start: 15, playoff_teams: 4 } },
      users: active.map((o, i) => ({ user_id: 'u' + i, display_name: o.name,
        metadata: { team_name: o.name + "'s Team" } })),
      rosters: active.map((o, i) => {
        const wins = o.id === david.id ? 5 : o.id === marian.id ? 1 : o.id === cory.id ? 4 : 3 + (i % 2);
        const mean = o.id === david.id ? 126 : o.id === marian.id ? 94 : 108 + i * 2;
        return { roster_id: i + 1, owner_id: 'u' + i,
          players: [...starterIds(i), `b${i + 1}0`, `b${i + 1}1`],
          starters: starterIds(i),
          settings: { wins, losses: 7 - wins, ties: 0, fpts: Math.round(mean * 7), fpts_decimal: 0 } };
      }),
      matchups: active.map((o, i) => {
        const pts = scores[i];
        const perStarter = SLOTS.map((s, k) => Math.round(pts * ([18, 16, 14, 13, 12, 9, 8, 6, 4][k] / 100) * 10) / 10);
        const pp = {}; starterIds(i).forEach((pid, k) => { pp[pid] = perStarter[k]; });
        pp[`b${i + 1}0`] = 11.2; pp[`b${i + 1}1`] = 3.4;
        return { roster_id: i + 1, matchup_id: Math.floor(i / 2) + 1, points: pts,
          starters: starterIds(i), starters_points: perStarter,
          players: [...starterIds(i), `b${i + 1}0`, `b${i + 1}1`], players_points: pp };
      }),
      week,
    },
  });
  // Week 8, live Sunday: David's game is close, one blowout, one record-book
  // score (Michael i=3 → 171.9 clears the all-time top five).
  const WEEK8 = [112.4, 98.2, 121.9, 171.9, 132.6, 104.4, 95.0, 118.3, 77.9, 101.5];
  await store.set('sleeper-cache', bundleDoc(8, WEEK8));

  // Finished weeks 1–7: frozen points + frozen pick'em slates (the week-nav
  // sources), pairings rotating so "when do I play X again" has an answer.
  const pairsFor = w => {
    const ids = active.map((o, i) => i);
    const rot = [ids[0], ...ids.slice(1 + ((w - 1) % 9)), ...ids.slice(1, 1 + ((w - 1) % 9))];
    const out = [];
    for (let k = 0; k < 5; k++) out.push([rot[k], rot[9 - k]]);
    return out;
  };
  const wkScores = w => active.map((o, i) => 88 + ((i * 7 + w * 13) % 45) + (i === 1 ? 6 : 0));
  for (let w = 1; w <= 7; w++) {
    const pts = {};
    active.forEach((o, i) => { pts[String(o.id)] = wkScores(w)[i]; });
    await store.set(`weekpoints:${LID}:${w}`, { fetched_at: Date.now(), points: pts });
    await store.set(`pickem-points:${SEASON}:${w}`, pts);
    const games = pairsFor(w).map(([x, y]) => {
      const [a, b] = active[x].id < active[y].id ? [active[x], active[y]] : [active[y], active[x]];
      return { id: `${a.id}:${b.id}`, a: { id: a.id, name: a.name }, b: { id: b.id, name: b.name } };
    });
    await PE.ensureSlate(SEASON, w, games, { locked: true });
  }
  // The upcoming schedule (weeks 9–14) as the schedule doc the week-nav reads.
  const schedWeeks = {};
  for (let w = 9; w <= 14; w++) {
    schedWeeks[w] = pairsFor(w).map(([x, y]) => [active[x].id, active[y].id]);
  }
  await store.set(`schedule:${LID}:${SEASON}`, { fetched_at: Date.now(), season: SEASON, weeks: schedWeeks });

  // Last week's playoff-odds snapshot so movement arrows have a real anchor.
  const prevOdds = {};
  active.forEach((o, i) => { prevOdds[o.id] = Math.max(0.02, Math.min(0.95, 0.35 + (i % 5) * 0.1)); });
  await store.set(`playoff-odds:${SEASON}:7`, { week: 7, odds: prevOdds, saved_at: new Date().toISOString() });

  // This week's pick'em slate (locked — points on the board) with a full split.
  {
    const games = [];
    for (let i = 0; i < 10; i += 2) {
      const [a, b] = active[i].id < active[i + 1].id ? [active[i], active[i + 1]] : [active[i + 1], active[i]];
      games.push({ id: `${a.id}:${b.id}`, a: { id: a.id, name: a.name }, b: { id: b.id, name: b.name } });
    }
    await PE.ensureSlate(SEASON, 8, games, { locked: true });
    for (let pi = 0; pi < 10; pi++) {
      const picks = {};
      games.forEach((g, gi) => { picks[g.id] = ((gi + pi) % 2) ? g.a.id : g.b.id; });
      await PE.savePicks(SEASON, 8, active[pi].id, picks, games);
    }
  }

  // A locked side bet riding on David's game this week (the money chip).
  {
    const opp = active[1];
    const b = await SB.propose({ proposer_id: david.id, party_ids: [opp.id], stake: 25,
      terms: `${david.name} outscores ${opp.name} in week 8`, kind: 'matchup', week: 8,
      conditions: [{ test: 'outscores', when: 'week', week: 8, subject_id: david.id, target_id: opp.id }] });
    await SB.accept(b.id, opp.id, opp.name);
  }

  // ── the books `/bank` reads (S24) ─────────────────────────────────────────
  // On top of the seeded season ledger: payouts already made (The Receipts),
  // prizes still owed both ways, one owner's "I paid this" claim, the
  // commissioner's own unpaid share, a carried balance, long descriptions and
  // long contact strings — the widest things a real row can hold.
  {
    const year = Number(SEASON);
    for (const e of await L.allEntries()) {
      if ([david.id, rich.id].includes(e.owner_id) && e.type === 'buy_in') {
        await L.setSettled(e.id, true, 'Venmo', cory.name);
      }
    }
    for (const [o, w] of [[michael, 1], [sam, 2], [dylan, 3], [marian, 4]]) {
      const e = await L.addEntry({ owner_id: o.id, year, type: 'weekly', week: w, amount: 100,
        desc: `Week ${w} High Point — ${o.name}'s Team (171.90 pts)` });
      if (w < 3) await L.setSettled(e.id, true, '', cory.name);
    }
    await L.addEntry({ owner_id: cory.id, year, type: 'weekly', week: 5, amount: 100,
      desc: 'Week 5 High Point' });
    await L.addEntry({ owner_id: david.id, year, type: 'carryover', amount: 1375,
      desc: 'Carried over from 2025 — championship and weekly highs not yet collected' });
    await store.set(`settlement-claims:${year}`, {
      [String(michael.id)]: { direction: 'owes_hub', amount: 300, claimed_at: new Date().toISOString() },
    });
    const all = await store.get('owners');
    for (const o of all) {
      if ([cory.id, david.id, michael.id].includes(o.id)) {
        o.venmo = `${o.name}-Fantasy-Football-2026`;
        o.email = `${o.name.toLowerCase()}.fantasyfootball.league@longmailprovider.example`;
        o.phone = '(555) 123-4567';
        o.paypal = `paypal.me/${o.name.toLowerCase()}fantasyfootball`;
      }
    }
    await store.set('owners', all);
  }

  // A settled bet too, so the side-bet ledger's money columns hold figures.
  {
    const b = await SB.propose({ proposer_id: david.id, party_ids: [michael.id], stake: 1250,
      terms: 'Whoever finishes higher in the 2026 regular season standings', kind: 'custom' });
    await SB.accept(b.id, michael.id, michael.name);
    await SB.settle(b.id, [david.id], cory.id, cory.name);
  }

  // ── boot the real app, drive the real browser ─────────────────────────────
  const server = createApp().listen(0);
  await new Promise(r => server.once('listening', r));
  const base = `http://127.0.0.1:${server.address().port}`;

  const b = await launchChromium();
  const errs = [];
  // THE MONEY BOARD (S23). Document-level overflow reads 0 here even when text
  // is cut: the table scrolls inside its own box, so look inside that box.
  async function moneyChecks(page, label) {
    const m = await page.evaluate(() => {
      const de = document.documentElement;
      const box = document.querySelector('.chron-scroll');
      const prose = [...document.querySelectorAll('.card p, .card .asterisk-note')];
      return {
        doc: [de.scrollWidth, de.clientWidth],
        table: box ? [box.scrollWidth, box.clientWidth] : null,
        rows: document.querySelectorAll('.ledger tbody tr').length,
        prose: prose.length,
        // prose inside a sideways scroller is faded at the edge and slides
        // off screen with the seasons
        trapped: prose.filter(e => e.closest('.chron-scroll')).length,
        outside: prose.filter(e => { const r = e.getBoundingClientRect();
          return r.left < 0 || r.right > de.clientWidth; }).length,
      };
    });
    console.log(`money-${label}: document ${m.doc.join('/')} · table box ${m.table && m.table.join('/')} · ${m.rows} rows (scrollWidth/clientWidth)`);
    if (m.rows !== 10) errs.push(`money-${label}: expected 10 owner rows, saw ${m.rows}`);
    if (!m.table) errs.push(`money-${label}: no .chron-scroll table box`);
    if (!m.prose) errs.push(`money-${label}: found no prose to check (selector is stale)`);
    if (m.trapped) errs.push(`money-${label}: ${m.trapped} prose block(s) inside the sideways scroller`);
    if (m.outside) errs.push(`money-${label}: ${m.outside} prose block(s) past the screen edge`);
    // Desktop has the room: every season, including the live one, on screen.
    if (label === 'desktop' && m.table && m.table[0] - m.table[1] > 1) {
      errs.push(`money-${label}: ${m.table[0] - m.table[1]}px of seasons hidden off the right`);
    }
    // "Tap the number to see the seasons that built it" must land on screen.
    await page.click('.ledger tbody tr:first-child .derive-trigger');
    const pop = await page.evaluate(() => {
      const p = document.querySelector('.derive-panel:not([hidden])');
      if (!p) return null;
      const r = p.getBoundingClientRect();
      return r.left >= 0 && r.top >= 0 && r.right <= document.documentElement.clientWidth && r.bottom <= window.innerHeight;
    });
    if (pop !== true) errs.push(`money-${label}: career breakdown ${pop === null ? 'did not open' : 'opens off screen'}`);
    await page.keyboard.press('Escape');
  }

  // LEAGUE FINANCES (S24). Most of this page is folded shut and its tables sit
  // in scroll boxes, so a document-width check alone sees neither. Open every
  // fold, then look for content that is cut, hidden off a box, or on its edge.
  async function bankChecks(page, label) {
    const m = await page.evaluate(() => {
      document.querySelectorAll('details.card, .card details').forEach(d => { d.open = true; });
      const de = document.documentElement;
      const name = e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className
        ? '.' + e.className.trim().split(/\s+/).join('.') : '');
      const cut = [], boxes = [], edge = [];
      for (const e of document.querySelectorAll('main *, .wrap *, .card *')) {
        const cs = getComputedStyle(e), r = e.getBoundingClientRect();
        if (!r.width || !r.height || cs.visibility === 'hidden') continue;
        if (/auto|scroll/.test(cs.overflowX) && e.scrollWidth - e.clientWidth > 1
            && !/^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName)) {
          boxes.push(`${name(e)} > ${e.firstElementChild ? name(e.firstElementChild) : '?'} ${e.scrollWidth}/${e.clientWidth}`);
        }
        // A <select> clips its chosen option silently — no box ever scrolls.
        if (e.tagName === 'SELECT' && e.selectedOptions[0]) {
          const g = document.createElement('canvas').getContext('2d');
          g.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
          // What is showing now. The two longest pool rules cannot fit a phone
          // line; the slip under the form reads them back, asserted below.
          const need = g.measureText(e.selectedOptions[0].textContent.trim()).width;
          // ~20px of the control belongs to the drop-down arrow.
          const have = e.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 20;
          if (need > have + 1) cut.push(`${name(e)} "${e.selectedOptions[0].textContent.trim()}" by ${Math.round(need - have)}px`);
          continue;
        }
        const text = [...e.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
        if (!text.length) continue;
        const range = document.createRange(); range.selectNodeContents(text[0]);
        const t = [...text].reduce((acc, n) => {
          range.selectNodeContents(n);
          const b = range.getBoundingClientRect();
          return { left: Math.min(acc.left, b.left), right: Math.max(acc.right, b.right) };
        }, { left: Infinity, right: -Infinity });
        const what = `${name(e)} "${e.textContent.trim().slice(0, 40)}"`;
        let lo = 0, hi = de.clientWidth;
        for (let p = e; p && p !== document.body; p = p.parentElement) {
          if (getComputedStyle(p).overflowX !== 'visible') {
            const b = p.getBoundingClientRect(); lo = Math.max(lo, b.left); hi = Math.min(hi, b.right);
          }
        }
        if (t.left < lo - 1 || t.right > hi + 1) cut.push(`${what} by ${Math.round(Math.max(lo - t.left, t.right - hi))}px`);
        const card = e.closest('.card');
        if (card) {
          const c = card.getBoundingClientRect();
          const gap = Math.min(t.left - c.left, c.right - t.right);
          if (gap < 6) edge.push(`${what} ${Math.round(gap)}px`);
        }
      }
      return { doc: [de.scrollWidth, de.clientWidth], cut, boxes, edge,
               cards: document.querySelectorAll('.card').length };
    });
    console.log(`${label}: document ${m.doc.join('/')} (scrollWidth/clientWidth) · ${m.cards} cards`
      + ` · ${m.cut.length} cut · ${m.boxes.length} sideways boxes · ${m.edge.length} on a card edge`);
    const slip = await page.evaluate(() => {
      const s = document.querySelector('#rule-rows select');
      if (!s) return null;
      const before = s.value;
      const longest = [...s.options].sort((a, b) => b.text.length - a.text.length)[0];
      s.value = longest.value;
      s.dispatchEvent(new Event('change', { bubbles: true }));
      const ok = document.getElementById('slip').textContent.includes(longest.text);
      s.value = before;
      s.dispatchEvent(new Event('change', { bubbles: true }));
      return ok;
    });
    if (label.includes('sidebets') && slip !== true) errs.push(`${label}: the slip does not read back the longest pool rule (${slip})`);
    for (const k of ['cut', 'boxes', 'edge']) {
      for (const x of m[k]) errs.push(`${label}: ${k}: ${x}`);
    }
    if (!m.cards) errs.push(`${label}: no cards on the page (selector is stale or the page did not render)`);
  }

  async function shoot(viewport, label, paths, user) {
    const ctx = await b.newContext({ viewport });
    const page = await ctx.newPage();
    page.on('pageerror', e => errs.push(label + ': ' + e.message));
    page.on('console', m => {
      if (m.type() !== 'error') return;
      if (/Failed to load resource/.test(m.text())) return;
      errs.push(label + ' console: ' + m.text());
    });
    await page.goto(base + '/login', { waitUntil: 'domcontentloaded' });
    await page.fill('input[name=username]', user || 'david');
    await page.fill('input[name=password]', 'pw');
    await Promise.all([page.waitForNavigation(), page.click('button[type=submit]')]);
    for (const [slug, url] of paths) {
      await page.goto(base + url, { waitUntil: 'networkidle' });
      await page.waitForTimeout(350);
      // A member page must never scroll sideways — the standing acceptance bar.
      const over = await page.evaluate(() =>
        document.documentElement.scrollWidth - document.documentElement.clientWidth);
      if (over > 1) errs.push(`${slug}-${label}: horizontal overflow ${over}px`);
      if (slug === 'history-money') await moneyChecks(page, label);
      if (slug.startsWith('bank')) await bankChecks(page, `${slug}-${label}`);
      const file = path.join(OUT, `${TAG}-${slug}-${label}.png`);
      await page.screenshot({ path: file, fullPage: true });
      console.log('saved', file);
    }
    await ctx.close();
  }

  // The member surfaces, live-Sunday world. Phone FIRST (doctrine §7).
  const LIVE_PAGES = [
    ['home', '/'],
    ['matchup', '/matchup'],
    ['matchup-past', '/matchup?week=5'],
    ['matchup-future', '/matchup?week=11'],
    ['scoreboard', '/scoreboard'],
    ['scoreboard-past', '/scoreboard?week=5'],
    ['watch', '/watch?preview=1'],
    ['races', '/races'],
    ['team', '/team'],
    ['history-money', '/history/money'],
  ];
  await shoot({ width: 390, height: 844 }, 'phone', LIVE_PAGES);
  await shoot({ width: 1440, height: 950 }, 'desktop', LIVE_PAGES);

  // Cory reads `/` as the commissioner, whose nav and home differ from a
  // member's; the passes above only ever saw David's.
  await shoot({ width: 390, height: 844 }, 'phone', [['home-commish', '/']], 'cory');
  await shoot({ width: 1440, height: 950 }, 'desktop', [['home-commish', '/']], 'cory');

  // League Finances, as a member and as the commissioner (who gets the extra
  // buttons and the record-a-payment form).
  const BANK = [['bank', '/bank'], ['bank-sidebets', '/bank?section=sidebets']];
  const BANK_C = [['bank-commish', '/bank'], ['bank-commish-owner', `/bank?owner=${david.id}`],
    ['bank-commish-sidebets', '/bank?section=sidebets']];
  for (const [vp, label] of [[{ width: 390, height: 844 }, 'phone'], [{ width: 1440, height: 950 }, 'desktop']]) {
    await shoot(vp, label, BANK);
    await shoot(vp, label, BANK_C, 'cory');
  }

  // The pre-kick world: same week, no scores yet — the odds line + preview
  // strips live here. Only the two surfaces that change are captured.
  await store.set('sleeper-cache', bundleDoc(8, WEEK8.map(() => 0)));
  const PREKICK = [
    ['matchup-prekick', '/matchup'],
    ['scoreboard-prekick', '/scoreboard'],
  ];
  await shoot({ width: 390, height: 844 }, 'phone', PREKICK);
  await shoot({ width: 1440, height: 950 }, 'desktop', PREKICK);
  await store.set('sleeper-cache', bundleDoc(8, WEEK8));

  await b.close();
  server.close();
  if (errs.length) { console.log('CONSOLE/PAGE ERRORS:'); errs.forEach(e => console.log('  ' + e)); process.exit(1); }
  console.log('zero console errors');
  process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
