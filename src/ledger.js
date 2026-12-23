// The money system. Every dollar event in the league is one ledger entry with
// a signed amount from the OWNER's point of view:
//   negative = the owner owes the league (buy-in charge)
//   positive = the league owes the owner (weekly win, award, credit)
// An entry counts toward the owner's live balance until the commissioner
// settles it (money actually changed hands). Settled entries stay forever as
// the running tally. Balances therefore carry across seasons automatically —
// built for multi-year tabs like the Germany situation.
//
// CONCURRENCY (audit finding 1+3, 2026-08-16): the ledger is ONE doc and this
// file had four read-modify-write writers — two racing requests could silently
// erase each other's entries (a settle racing an append lost one of them).
// Every writer below now goes through mutateDoc, which serializes the whole
// read→modify→write per key at the store seam. Never add a writer here that
// does a bare getDoc('ledger') + setDoc('ledger').
const { getDoc, mutateDoc, newId, now } = require('./data');

const TYPE_LABELS = {
  buy_in: 'Buy-in',
  weekly: 'Weekly High Point',
  award: 'Season Award',
  adjustment: 'Adjustment',
  payment: 'Payment',
  // A balance walked forward from a previous season. It is its own type because
  // it is the one entry that is neither earned this year nor paid this year —
  // filed as an adjustment it made the chart say "the league owes David $375"
  // next to a Won column of nothing, with no way to tell which year it came from.
  carryover: 'Carried Over',
};

async function allEntries() {
  return getDoc('ledger', []);
}

async function addEntry({ owner_id, year, type, amount, desc, week = null, category = null, settled = false }) {
  const entry = {
    id: newId(), owner_id: Number(owner_id), year: Number(year), type,
    amount: Number(amount), desc, week, category,
    settled: !!settled, created_at: now(), settled_at: settled ? now() : null,
    audit: [{ at: now(), what: `Created${settled ? ' (already settled)' : ''}` }],
  };
  await mutateDoc('ledger', [], ledger => { ledger.push(entry); return ledger; });
  return entry;
}

async function updateEntry(id, patch, auditNote) {
  let out = null;
  await mutateDoc('ledger', [], ledger => {
    const e = ledger.find(x => x.id === id);
    if (!e) return undefined;   // nothing to change — deliberate no-write
    Object.assign(e, patch);
    if (auditNote) {
      e.audit = [...(e.audit || []), { at: now(), what: auditNote }].slice(-20);
    }
    out = e;
    return ledger;
  });
  return out;
}

async function removeEntry(id) {
  await mutateDoc('ledger', [], ledger => ledger.filter(x => x.id !== id));
}

async function setSettled(id, settled, note, by) {
  const cleanNote = settled ? String(note || '').trim().slice(0, 120) : '';
  return updateEntry(id, {
    settled: !!settled, settled_at: settled ? now() : null,
    // One field for "who marked this paid", read by the public receipts.
    // It was only ever in the audit PROSE before, which meant reading it
    // back required parsing an English sentence.
    settled_by: settled ? (by || null) : null,
    settle_note: cleanNote,
  }, `${settled ? 'Settled' : 'Re-opened (undo)'}${cleanNote ? ` — ${cleanNote}` : ''}${by ? ` by ${by}` : ''}`);
}

/* Settle every open entry for one owner in one shot ("we squared up").
 *
 * ⚠️ `by` ADDED 2026-12-23. setSettled() has always recorded who pressed the
 * button; this one did not, so the single action that can settle a dozen
 * entries at once was the one with no name on it. That is backwards, and it
 * matters now that the receipts are public: a payout record that cannot say
 * who marked a thing paid is a list, not a receipt. */
async function settleAll(owner_id, by) {
  const t = now();
  let n = 0;
  await mutateDoc('ledger', [], ledger => {
    n = 0;
    for (const e of ledger) {
      if (e.owner_id === Number(owner_id) && !e.settled) {
        e.settled = true; e.settled_at = t;
        e.settled_by = by || e.settled_by || null;
        e.audit = [...(e.audit || []), { at: t,
          what: 'Settled in a square-up' + (by ? ` by ${by}` : '') }].slice(-20);
        n++;
      }
    }
    return ledger;
  });
  return n;
}

// Live balance per owner: sum of unsettled entries.
function balances(ledger, owners) {
  const map = {};
  for (const o of owners) map[o.id] = { owner: o, balance: 0, open: [], settledCount: 0 };
  for (const e of ledger) {
    const b = map[e.owner_id];
    if (!b) continue;
    if (e.settled) b.settledCount++;
    else { b.balance += e.amount; b.open.push(e); }
  }
  for (const b of Object.values(map)) b.balance = Math.round(b.balance * 100) / 100;
  return map;
}

/**
 * What a ledger entry IS, as opposed to which way its sign points.
 *
 * The sign says which direction the money moves; it does not say why. Those are
 * different questions and conflating them is how "Richard paid his buy-in"
 * ended up in the winnings column: recording a payment received creates a
 * POSITIVE entry (it cancels the negative buy-in charge), and any filter that
 * reads `amount > 0` as "won" counts it as prize money.
 *
 * So: classify by type, never by sign. These predicates are the one definition,
 * used by every view that summarises a season.
 */
const isPrize = e => e.type === 'weekly' || e.type === 'award';
const isPayment = e => e.type === 'payment';
const isCarryover = e => e.type === 'carryover';

/**
 * One owner's season, summarised for the standings chart.
 *
 *   won      prize money earned — weekly highs and season awards, nothing else.
 *            Whether it has been PAID is the balance's job, not this column's.
 *   paid_in  money that actually came from them: payments they made, plus any
 *            charge the commissioner ticked off (ticking a charge means "this
 *            one is square"). A payment the league made TO them is neither.
 *   paid_out cash the league has handed over.
 */
function seasonSummary(entries, year) {
  const yr = entries.filter(e => Number(e.year) === Number(year));
  const sum = (list, f = e => Math.abs(e.amount)) => Math.round(list.reduce((s, e) => s + f(e), 0) * 100) / 100;
  const buy_in = yr.find(e => e.type === 'buy_in') || null;
  // Carryover is signed, unlike the other columns: it can point either way and
  // which way it points is the whole information. Positive = the league came
  // into this season owing them.
  const carried = yr.filter(isCarryover);
  const carried_over = Math.round(carried.reduce((s, e) => s + e.amount, 0) * 100) / 100;
  const paid_in = sum(yr.filter(e =>
    (isPayment(e) && e.amount > 0) ||
    (!isPayment(e) && !isCarryover(e) && e.amount < 0 && e.settled)));
  return {
    entries: yr,
    buy_in,
    // Has the buy-in actually been covered? Two ways to record it and both
    // count: ticking the charge itself, or recording a payment that covers it.
    // Deriving the badge from `buy_in.settled` alone left the chart saying
    // "Owes" next to a balance of zero, which is the site contradicting itself
    // about the one number it exists to keep unambiguous.
    buy_in_paid: !!buy_in && (buy_in.settled || paid_in >= Math.abs(buy_in.amount)),
    won: sum(yr.filter(isPrize)),
    paid_in,
    paid_out: sum(yr.filter(e =>
      (isPayment(e) && e.amount < 0) ||
      (isPrize(e) && e.settled))),
    carried_over,
    // Still outstanding from before — a carryover that nobody has squared yet.
    carried_open: Math.round(carried.filter(e => !e.settled)
      .reduce((s, e) => s + e.amount, 0) * 100) / 100,
    carried_entries: carried,
  };
}

// Winnings actually won in ledger years (weekly + awards; adjustments are
// bookkeeping, not winnings) — added to the legacy grid for career totals.
function ledgerWinningsByOwnerYear(ledger) {
  const grid = {};
  for (const e of ledger) {
    if (e.type !== 'weekly' && e.type !== 'award') continue;
    (grid[e.owner_id] ??= {})[e.year] = (grid[e.owner_id][e.year] || 0) + e.amount;
  }
  return grid;
}

// THE MONEY SCOREBOARD — where each owner actually stands in the pot this season.
//
// The site's standings show WINS. The league plays for DOLLARS, and 37.5% of a
// $4,000 pot pays out weekly during the regular season — so the real scoreboard
// is invisible while the fake one is on every page. This makes it visible.
//
//   won     prize money BANKED this season — weekly highs + season awards, by the
//           isPrize definition. A buy-in payment is money moving, not money won,
//           so it never counts here (that mistake is why isPrize exists).
//   net     won minus the buy-in. Positive net = you are playing with house money.
//   rank    standard competition ranking by winnings; equal winnings tie.
//
// League-level: how much of the pot is still unclaimed, and the weekly-high pool's
// progress (weeks paid vs the 15-week regular season).
function moneyStandings(ledger, owners, season) {
  const r2 = n => Math.round(n * 100) / 100;
  const year = Number(season.year);
  const buyIn = Math.abs(Number(season.buy_in || 0));
  const totalPot = Number(season.total_pot || 0);
  const rows = owners.map(o => {
    const won = r2(ledger
      .filter(e => e.owner_id === o.id && Number(e.year) === year && isPrize(e))
      .reduce((s, e) => s + e.amount, 0));
    return { owner_id: o.id, name: o.name, won, net: r2(won - buyIn) };
  }).sort((a, b) => b.won - a.won || a.name.localeCompare(b.name));
  // Standard competition ranking ("1224"): equal winnings share a rank.
  let rank = 0, prev = null;
  rows.forEach((row, i) => { if (prev === null || row.won !== prev) rank = i + 1; row.rank = rank; prev = row.won; });

  const distributed = r2(rows.reduce((s, row) => s + row.won, 0));
  const weeklyAmount = Number(season.weekly_payout || 0);
  const weeklyWeeks = Number(season.weeks || 0);
  const weeklyPool = r2(weeklyAmount * weeklyWeeks);
  // Weeks actually paid = distinct weeks with a 'weekly' entry this year.
  const paidWeeks = new Set(ledger
    .filter(e => e.type === 'weekly' && Number(e.year) === year && e.week != null)
    .map(e => Number(e.week)));
  const weeklyPaid = r2(paidWeeks.size * weeklyAmount);
  return {
    year, rows, buyIn, totalPot,
    distributed, onTheTable: r2(totalPot - distributed),
    weeklyPool, weeklyPaid, weeklyRemaining: r2(weeklyPool - weeklyPaid),
    weeksPaid: paidWeeks.size, weeklyWeeks, weeklyAmount,
  };
}

function weeklyForYear(ledger, year) {
  return ledger.filter(e => e.type === 'weekly' && e.year === Number(year))
    .sort((a, b) => (a.week || 0) - (b.week || 0));
}

function awardsForYear(ledger, year) {
  const order = ['reg_1', 'reg_2', 'playoff_1', 'playoff_2', 'playoff_3', 'playoff_4'];
  return ledger.filter(e => e.type === 'award' && e.year === Number(year))
    .sort((a, b) => order.indexOf(a.category) - order.indexOf(b.category));
}

module.exports = {
  TYPE_LABELS, allEntries, addEntry, updateEntry, removeEntry, setSettled, settleAll,
  balances, moneyStandings, ledgerWinningsByOwnerYear, weeklyForYear, awardsForYear,
  isPrize, isPayment, isCarryover, seasonSummary,
};
