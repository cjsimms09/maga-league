'use strict';
// THE COMMISSIONER'S OWN PRIZE, DRIVEN THROUGH THE REAL PAGE.
//
// Cory, 2026-12-11: "It still says I owe myself $100 and no way to click that I
// paid myself."
//
// ⛔ WHY NOTHING CAUGHT THIS. Both halves had one cause, and it is a blind spot
// rather than a missing feature. `settlement.settlementReport` deliberately
// skips the hub — "The hub's own net is absorbed (it holds the pot), so it never
// appears as a counterparty to itself" — which is RIGHT for computing transfers
// between people: Cory paying Cory moves no money. But every control in Square
// Up hangs off a transfer, and the section's own guard is
// `_st.transfers.length`, so when the pot owed the commissioner there was no
// row, no button, and — if his prize was the only open money — no Square Up card
// at all. The chart's "Still owed BY the league" total meanwhile DOES include
// him, because `balances()` sums every owner. The site stated a debt, offered no
// way to clear it, and he is the league.
//
// The 2026-10-20 pass had already added the commissioner's mark on money the hub
// owes, from the same request in almost the same words ("can you make an easy
// way for me click square to confirm I paid that person") — but it reads
// `t.direction === 'hub_owes'`, which needs a transfer. A payout to another
// owner has one; his own never can. So this is the fourth button's blind spot.
//
// A module test could not have caught it: the rule in settlementReport is
// correct and this test would pass against it. It is a WIRING defect, which is
// why it is driven through the rendered page like payment_settles_route.test.js.
//
// Run: node draft/tests/commissioner_self_prize_route.test.js

const os = require('os'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
process.env.DATA_DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'selfprize-'));
const store = require(path.join(ROOT, 'src', 'store')); store.initFiles();
const data = require(path.join(ROOT, 'src', 'data'));
const L = require(path.join(ROOT, 'src', 'ledger'));
const { hashPassword } = require(path.join(ROOT, 'src', 'auth'));
const { createApp } = require(path.join(ROOT, 'server-app'));

const cookieFrom = r => r.headers.getSetCookie().map(s => s.split(';')[0]).join('; ');
const form = { 'Content-Type': 'application/x-www-form-urlencoded' };
let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS ' + n))
  : (fail++, console.log('FAIL ' + n + (d !== undefined ? ' -> ' + JSON.stringify(d) : ''))); };

(async () => {
  await data.ensureSeeded();
  const owners = await store.get('owners');
  const cory = owners.find(o => o.username === 'cory');
  cory.password_hash = hashPassword('pw');
  cory.must_change_password = false;
  cory.is_commissioner = true;
  await store.set('owners', owners);

  const server = createApp().listen(0); await new Promise(r => server.once('listening', r));
  const b = `http://127.0.0.1:${server.address().port}`;
  const cc = cookieFrom(await fetch(b + '/login', { method: 'POST', headers: form,
    body: 'username=cory&password=pw', redirect: 'manual' }));
  const post = (url, body) => fetch(b + url, { method: 'POST', headers: { ...form, Cookie: cc }, body, redirect: 'manual' });
  const bank = async () => {
    const r = await fetch(b + '/bank', { headers: { Cookie: cc }, redirect: 'manual' });
    return { status: r.status, html: await r.text() };
  };
  const mine = async () => (await L.allEntries()).filter(e => Number(e.owner_id) === Number(cory.id));
  const myBal = async () => L.balances(await mine(), owners)[cory.id].balance;

  // CONTROL: the session really authenticates. Without this every assertion
  // below could be reading a login redirect and calling it a clean page.
  const first = await bank();
  ck('CONTROL: /bank renders for the logged-in commissioner', first.status === 200, first.status);

  // Start from a clean tab so the seed's own entries cannot absorb the prize.
  const all = await L.allEntries();
  await store.set('ledger', all.filter(e => Number(e.owner_id) !== Number(cory.id)));
  ck('CONTROL: the commissioner starts with an empty tab', (await mine()).length === 0);

  // ── KNOWN-NEGATIVE FIRST. At a zero balance the self row must NOT appear, or
  //    it is decoration that would "pass" the positive case for free (rule 3e).
  const clean = await bank();
  ck('KNOWN-NEGATIVE: with nothing owed either way, no pot row is shown',
     !/you are the bank — nothing to send/.test(clean.html));
  ck('KNOWN-NEGATIVE: and no take-from-the-pot button',
     !/I took this from the pot/.test(clean.html));

  // ── 1. HE WINS A WEEK. The daily job records the prize; nobody has paid it.
  const prize = await L.addEntry({ owner_id: cory.id, year: 2026, type: 'weekly',
    amount: 100, week: 3, desc: 'Week 3 high point' });
  ck('the pot owes him $100 and it is open', (await myBal()) === 100, await myBal());

  const owed = await bank();
  // ⚠️ THE CARD ITSELF USED TO VANISH HERE, because `transfers` is empty: he is
  // the only one with an open balance and the hub is absorbed out of it.
  ck('⚠️ Square Up is ON SCREEN even though no transfer exists',
     /Square Up/.test(owed.html));
  ck('the pot→you row is rendered with the amount',
     /you are the bank — nothing to send/.test(owed.html) && /\$100/.test(owed.html));
  ck('and there is a control to clear it — the thing he said did not exist',
     /I took this from the pot/.test(owed.html));
  ck('  … pointed at the trusted write, not a new endpoint',
     /action="\/admin\/payment"/.test(owed.html));

  // ── 2. HE PRESSES IT. Same write as /admin/payment has always had.
  await post('/admin/payment', `owner_id=${cory.id}&amount=100.00&direction=i_paid&note=self`);
  const after = await mine();
  ck('AFTER THE CLICK: he is square with the pot', (await myBal()) === 0, await myBal());
  ck('  … the prize itself is marked settled, not deleted',
     after.some(e => String(e.id) === String(prize.id) && e.settled),
     after.map(e => ({ id: e.id, type: e.type, settled: !!e.settled })));
  // ⚠️ THE DOUBLE-COUNT THIS COULD HAVE INTRODUCED. applyPayment settles what a
  // payment pays off and only writes a standalone entry for a REMAINDER. If it
  // had instead appended a bare -100 beside the still-open +100, the balance
  // would also read 0 — and the books would carry two rows for one event, which
  // is the "inventing debts" class this area already paid for once.
  ck('  … and it did NOT invent a second entry to cancel the first',
     after.filter(e => e.type === 'payment').length === 0,
     after.map(e => e.type));
  ck('  … while the winnings still COUNT as won — settling paid, it did not erase',
     L.seasonSummary(after, 2026).won === 100, L.seasonSummary(after, 2026).won);

  const done = await bank();
  ck('the row is gone once it is square', !/I took this from the pot/.test(done.html));

  // ── 3. THE OTHER DIRECTION. He owes the pot (his own buy-in); the wording and
  //      the payment direction both have to flip, or this row lies on one side.
  await L.addEntry({ owner_id: cory.id, year: 2026, type: 'buyin',
    amount: -200, desc: '2026 buy-in' });
  const owes = await bank();
  ck('when HE owes the pot, the row flips to you→the pot',
     /I put this in the pot/.test(owes.html) && !/I took this from the pot/.test(owes.html));
  ck('  … and posts the opposite direction, so it cannot deepen the debt',
     /name="direction" value="they_paid"/.test(owes.html));

  server.close();
  console.log(`\n${pass}/${pass + fail} commissioner-self-prize checks passed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
