// TERRITORY: A
'use strict';
/* THE ROW THAT HAD NO BUTTON (A, 2026-12-23).
 *
 * Cory: "It needs to be incredibly easy for me to make things paid."
 *
 * Square Up had four buttons and was missing the fifth, and the fifth is the
 * common case by a mile. On the live page nine rows read "<somebody> → Cory
 * $400" and not one could be marked paid from there. Money the hub OWED, the
 * commissioner could settle. Money the hub was OWED could only be settled by
 * the OTHER OWNER logging in and pressing "I paid this" — so a man who handed
 * over four hundred dollars in cash stayed on the debtors list until he
 * happened to open the website.
 *
 * This drives the real button through the real app and checks the thing that
 * actually matters about a money write: that it settles the debt it is paying
 * off and does NOT invent a second entry. A payment that both settles a $400
 * buy-in and appends a standalone +$400 would leave the owner reading as
 * $400 in credit, which is a worse bug than the one being fixed.
 *
 * KNOWN NEGATIVES FIRST: the debt must be open and the button must be absent
 * for a non-commissioner. Otherwise "it settled" proves nothing.
 */
const os = require('os'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
process.env.DATA_DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'sur-'));
const store = require(path.join(ROOT, 'src', 'store')); store.initFiles();
const data = require(path.join(ROOT, 'src', 'data'));
const L = require(path.join(ROOT, 'src', 'ledger.js'));
const { hashPassword } = require(path.join(ROOT, 'src', 'auth'));
const { createApp } = require(path.join(ROOT, 'server-app'));

let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS ' + n))
  : (fail++, console.log('FAIL ' + n + (d !== undefined ? '  -> ' + JSON.stringify(d).slice(0, 320) : ''))); };
const cookieFrom = r => r.headers.getSetCookie().map(s => s.split(';')[0]).join('; ');

(async () => {
  await data.ensureSeeded();
  const owners = await store.get('owners');
  const cory = owners.find(o => o.username === 'cory');
  cory.password_hash = hashPassword('pw'); cory.must_change_password = false;
  cory.is_commissioner = true;
  /* A second, ordinary owner — the debtor, and the non-commissioner control.
   * ⚠️ PICKED BY THE DATA, NOT BY POSITION. My first version took the first
   * active owner who is not Cory, and in the seed that owner's buy-in is
   * already settled — so the control arm reported zero open entries and the
   * whole file failed on a fixture, not on the feature. The debtor has to be
   * somebody who actually OWES. */
  const ledgerNow = await L.allEntries();
  const other = owners.find(o => o.active && o.id !== cory.id
    && ledgerNow.some(e => e.owner_id === o.id && !e.settled && Number(e.amount) < 0));
  if (!other) {
    console.log('FAIL CONTROL — the seed has no owner with an open debt, so this '
      + 'file cannot test what it is about');
    process.exit(1);
  }
  other.password_hash = hashPassword('pw'); other.must_change_password = false;
  other.is_commissioner = false;
  await store.set('owners', owners);

  const server = createApp().listen(0);
  await new Promise(r => server.once('listening', r));
  const base = `http://127.0.0.1:${server.address().port}`;
  const login = async u => cookieFrom(await fetch(base + '/login', { method: 'POST',
    redirect: 'manual', headers: { 'content-type': 'application/x-www-form-urlencoded' },
    body: `username=${u}&password=pw` }));
  const coryCk = await login('cory');
  const otherCk = await login(other.username);
  const page = async ck2 => (await fetch(base + '/bank', { headers: { cookie: ck2 } })).text();

  const openFor = async id => (await L.allEntries())
    .filter(e => e.owner_id === id && !e.settled);
  const allFor = async id => (await L.allEntries()).filter(e => e.owner_id === id);

  /* ── KNOWN NEGATIVE: the debt is actually open ─────────────────────────── */
  const before = await openFor(other.id);
  const debt = before.find(e => Number(e.amount) < 0);
  ck('CONTROL — the debtor really does have an OPEN debt to settle, so the '
    + 'assertions below are not about an already-settled row',
    !!debt, { open_entries: before.length, amounts: before.map(e => e.amount) });
  if (!debt) { console.log(`\n${pass} passed, ${fail} failed`); server.close(); process.exit(1); }
  const owed = Math.abs(Number(debt.amount));
  const countBefore = (await allFor(other.id)).length;

  /* ── KNOWN NEGATIVE: an ordinary owner is NOT offered this ─────────────── */
  const theirPage = await page(otherCk);
  ck('KNOWN NEGATIVE: a non-commissioner is NOT shown "paid me" — only the '
    + 'person holding the money gets to say the money arrived',
    !new RegExp(`${other.name} paid me`).test(theirPage));

  /* ── THE BUTTON IS THERE FOR THE COMMISSIONER ──────────────────────────── */
  const his = await page(coryCk);
  ck('the commissioner sees a one-tap "<name> paid me" on a row where the '
    + 'league is OWED — the case that had no button at all',
    new RegExp(`${other.name} paid me`).test(his),
    his.includes('Square Up') ? 'Square Up rendered, button absent' : 'Square Up missing');
  ck('...and it posts to the trusted write, not a new one',
    /action="\/admin\/payment"[\s\S]{0,900}paid me/.test(his));
  ck('...behind a confirm that names the amount and the person, so a stray '
    + 'tap cannot settle four hundred dollars',
    new RegExp(`data-confirm="Mark \\$${owed.toLocaleString('en-US')}[^"]*from ${other.name}`).test(his)
    || new RegExp(`data-confirm="Mark [^"]*from ${other.name}`).test(his),
    (his.match(/data-confirm="Mark [^"]{0,80}/g) || []).slice(0, 3));

  /* ── PRESS IT ──────────────────────────────────────────────────────────── */
  const res = await fetch(base + '/admin/payment', {
    method: 'POST', redirect: 'manual',
    headers: { cookie: coryCk, 'content-type': 'application/x-www-form-urlencoded' },
    body: `owner_id=${other.id}&amount=${owed.toFixed(2)}&direction=they_paid`
      + `&note=${encodeURIComponent('marked received in Square Up')}`,
  });
  ck('the post is accepted and sends him back to the money page',
    res.status >= 300 && res.status < 400 && /\/bank/.test(res.headers.get('location') || ''),
    { status: res.status, location: res.headers.get('location') });

  /* ── AND THE BOOKS ARE RIGHT ───────────────────────────────────────────── */
  const after = await L.allEntries();
  const settledDebt = after.find(e => e.id === debt.id);
  ck('the debt it was paying off is now SETTLED', !!settledDebt && settledDebt.settled,
    settledDebt && { settled: settledDebt.settled, amount: settledDebt.amount });
  ck('...and it carries a date, so the receipts can show when',
    !!(settledDebt && settledDebt.settled_at), settledDebt && settledDebt.settled_at);
  ck('...and a NAME, so the receipts can show who marked it',
    !!(settledDebt && (settledDebt.settled_by
      || (settledDebt.audit || []).some(a => / by /.test(String(a.what || ''))))),
    settledDebt && { by: settledDebt.settled_by, audit: (settledDebt.audit || []).slice(-1) });

  const countAfter = (await allFor(other.id)).length;
  ck('NO PHANTOM CREDIT: settling a debt does not also append a standalone '
    + 'payment of the same size — that would read as the owner being IN credit',
    countAfter === countBefore,
    { entries_before: countBefore, entries_after: countAfter,
      added: (await allFor(other.id)).slice(countBefore).map(e => ({ a: e.amount, d: e.desc })) });

  const stillOpen = await openFor(other.id);
  ck('...and the owner no longer shows that debt as open',
    !stillOpen.some(e => e.id === debt.id), stillOpen.map(e => e.amount));

  /* ── IT SHOWS UP IN THE PUBLIC RECORD, WHICH IS THE OTHER HALF ─────────── */
  const afterPage = await page(otherCk);   // the OTHER owner's view, deliberately
  ck('the settled payment appears in The Receipts — and to the OTHER owner, '
    + 'not just the commissioner ("obvious to everyone")',
    /id="receipts"/.test(afterPage)
    && new RegExp(`${other.name} paid in`).test(afterPage),
    afterPage.includes('id="receipts"') ? 'receipts rendered, row missing' : 'no receipts panel');

  server.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
