/* The side-bet condition engine.
 *
 * This module decides who pays whom, so it gets tested harder than the UI
 * around it. The cases that matter are the ones where the honest answer is
 * "I can't tell yet" — an engine that guesses is worse than no engine, because
 * a wrong verdict with confident-looking arithmetic is exactly what starts the
 * argument this feature exists to prevent.
 */
const path = require('path');
const B = require(path.join(__dirname, '..', '..', 'src', 'betlogic.js'));
const SB = require(path.join(__dirname, '..', '..', 'src', 'sidebets.js'));

let pass = 0, fail = 0;
function ok(name, cond, extra) {
  if (cond) { pass++; console.log('PASS ', name); }
  else { fail++; console.log('FAIL ', name, extra != null ? '\n      ' + extra : ''); }
}
const eq = (name, a, b) => ok(name, JSON.stringify(a) === JSON.stringify(b), `got ${JSON.stringify(a)} want ${JSON.stringify(b)}`);

const OWNERS = [
  { id: 1, name: 'Cory' }, { id: 2, name: 'Marian' }, { id: 3, name: 'David' },
  { id: 4, name: 'Michael' }, { id: 5, name: 'Bates' }, { id: 6, name: 'Dylan' },
  { id: 7, name: 'Sam' }, { id: 8, name: 'Jeremy' }, { id: 9, name: 'Richard' },
  { id: 10, name: 'Justin' },
];
const nameOf = id => (OWNERS.find(o => o.id === Number(id)) || {}).name || `#${id}`;
const rows = pairs => pairs.map(([name, wins, pf]) => ({ owner_name: name, wins, pf }));

// A finished 2025: Michael champion, Richard last.
const DONE = {
  season: { year: 2025, status: 'complete', standings: [4, 5, 8, 3, 6, 2, 1, 10, 7, 9] },
  liveRows: rows([['Michael', 11, 1810.5], ['Bates', 10, 1755.2], ['Jeremy', 9, 1700.0],
                  ['David', 8, 1690.1], ['Dylan', 7, 1600], ['Marian', 6, 1590],
                  ['Cory', 5, 1580], ['Justin', 4, 1500], ['Sam', 3, 1400], ['Richard', 2, 1300]]),
  weeklyHigh: [3, 8, 4, 6, 4, 3, 9, 8, 4, 5, 4, 5, 9, 3, 2],
  weekPoints: { 4: { 1: 132.55, 3: 118.20, 9: 132.55 }, 9: { 1: 99.4 } },
  weekNow: 18,
  owners: OWNERS,
};
// A live 2026, currently week 6 (so weeks 1-5 are gradeable).
const LIVE = {
  season: { year: 2026, status: 'active', standings: [] },
  liveRows: rows([['Marian', 4, 620.5], ['Cory', 3, 610.0], ['Richard', 1, 400.0]]),
  weeklyHigh: [2, 1, 2, 1, 2],
  weekPoints: { 4: { 1: 140.10, 2: 121.00 }, 5: { 1: 88.0, 2: 88.0 } },
  weekNow: 6,
  owners: OWNERS,
};
const ctxDone = B.makeContext(DONE);
const ctxLive = B.makeContext(LIVE);

const cond = (o) => ({ id: 'c1', when: 'week', ...o });
const propBet = (conditions, extra = {}) => ({
  format: 'prop', logic: 'all', proposer_id: 1, for_id: 1, stake: 50,
  conditions,
  parties: [{ owner_id: 1, accepted: true }, { owner_id: 3, accepted: true }],
  winner_ids: [], ...extra,
});

console.log('\n--- the sentence reads as English ---');
eq('outscores in a week',
  B.conditionText(cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 4 }), nameOf),
  "Cory's team outscores David in week 4");
eq('a finishing place',
  B.conditionText(cond({ test: 'finishes', subject_id: 2, target_place: 'champion', when: 'season' }), nameOf),
  "Marian's team finishes champion");

console.log('\n--- head-to-head points, a finished week ---');
{
  const r = B.evalCondition(cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 4 }), ctxDone, nameOf);
  ok('Cory 132.55 beat David 118.20', r.value === true, r.line);
  ok('and it shows both numbers', /132\.55/.test(r.line) && /118\.20/.test(r.line), r.line);
}
{
  const r = B.evalCondition(cond({ test: 'outscores', subject_id: 3, target_id: 1, week: 4 }), ctxDone, nameOf);
  ok('the mirror of it is false', r.value === false, r.line);
}
{
  // 132.55 vs 132.55. A tie is not a win for either side.
  const r = B.evalCondition(cond({ test: 'outscores', subject_id: 1, target_id: 9, week: 4 }), ctxDone, nameOf);
  ok('a dead tie is undecided, not a win', r.value === null, r.line);
  ok('and says so in words', /tie/i.test(r.line), r.line);
}
{
  const r = B.evalCondition(cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 12 }), ctxDone, nameOf);
  ok('a week with no scores on file is undecided', r.value === null, r.line);
}

console.log('\n--- a week that has not finished yet ---');
{
  // Week 6 is the current week; the lag says do not grade it.
  const r = B.evalCondition(cond({ test: 'outscores', subject_id: 1, target_id: 2, week: 6 }), ctxLive, nameOf);
  ok('the current week is never graded', r.value === null, r.line);
  ok('and explains why', /isn't final/.test(r.line), r.line);
}
{
  const r = B.evalCondition(cond({ test: 'outscores', subject_id: 1, target_id: 2, week: 4 }), ctxLive, nameOf);
  ok('last week is graded', r.value === true, r.line);
}
{
  const r = B.evalCondition(cond({ test: 'outscores', subject_id: 1, target_id: 2, week: 5 }), ctxLive, nameOf);
  ok('88.0 vs 88.0 is a tie, mid-season too', r.value === null, r.line);
}

console.log('\n--- finishing places ---');
{
  const c = cond({ test: 'finishes', subject_id: 4, target_place: 'champion', when: 'season' });
  ok('Michael was champion', B.evalCondition(c, ctxDone, nameOf).value === true);
}
{
  const c = cond({ test: 'finishes', subject_id: 3, target_place: 'playoffs', when: 'season' });
  ok('David finished 4th — in the playoffs', B.evalCondition(c, ctxDone, nameOf).value === true);
}
{
  const c = cond({ test: 'finishes', subject_id: 6, target_place: 'playoffs', when: 'season' });
  ok('Dylan finished 5th — out of them', B.evalCondition(c, ctxDone, nameOf).value === false);
}
{
  const c = cond({ test: 'finishes', subject_id: 9, target_place: 'last', when: 'season' });
  ok('Richard took the toilet', B.evalCondition(c, ctxDone, nameOf).value === true);
}
{
  const c = cond({ test: 'finishes', subject_id: 2, target_place: 'champion', when: 'season' });
  const r = B.evalCondition(c, ctxLive, nameOf);
  ok('mid-season a finish is undecided', r.value === null, r.line);
  ok('but it still shows where they are now', /1st right now/.test(r.line), r.line);
}

console.log('\n--- ALL vs ANY ---');
const T_WEEK  = cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 4 });          // true
const F_PLACE = cond({ test: 'finishes', subject_id: 1, target_place: 'playoffs', when: 'season' }); // Cory 7th -> false
const T_PLACE = cond({ test: 'finishes', subject_id: 4, target_place: 'champion', when: 'season' }); // true
const U_WEEK  = cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 12 });         // unknown
{
  const v = B.evaluate(propBet([T_WEEK, T_PLACE]), ctxDone, nameOf);
  ok('ALL with both true → the for-side wins', v.decided && JSON.stringify(v.winner_ids) === '[1]', v.headline);
  ok('and it shows a line per condition', v.lines.length === 2, JSON.stringify(v.lines));
}
{
  const v = B.evaluate(propBet([T_WEEK, F_PLACE]), ctxDone, nameOf);
  ok('ALL with one false → the other side wins', v.decided && JSON.stringify(v.winner_ids) === '[3]', v.headline);
}
{
  const v = B.evaluate(propBet([F_PLACE, T_PLACE], { logic: 'any' }), ctxDone, nameOf);
  ok('ANY with one true → the for-side wins', v.decided && JSON.stringify(v.winner_ids) === '[1]', v.headline);
}
{
  // The false already settles it — waiting on the unknown would leave a decided
  // bet open for months.
  const v = B.evaluate(propBet([F_PLACE, U_WEEK]), ctxDone, nameOf);
  ok('ALL short-circuits on the first false', v.decided && JSON.stringify(v.winner_ids) === '[3]', v.headline);
}
{
  const v = B.evaluate(propBet([T_PLACE, U_WEEK], { logic: 'any' }), ctxDone, nameOf);
  ok('ANY short-circuits on the first true', v.decided && JSON.stringify(v.winner_ids) === '[1]', v.headline);
}
{
  const v = B.evaluate(propBet([T_PLACE, U_WEEK]), ctxDone, nameOf);
  ok('ALL with true+unknown stays open', !v.decided, v.headline);
  ok('and says how many are outstanding', /1 condition still open/.test(v.headline), v.headline);
}
{
  const v = B.evaluate(propBet([]), ctxDone, nameOf);
  ok('no conditions → settle by hand, not a guess', !v.decided && /by hand/.test(v.headline), v.headline);
}
{
  ok('only the two useful tests survive — no stat thresholds',
    JSON.stringify(Object.keys(B.TESTS)) === '["outscores","finishes"]', JSON.stringify(Object.keys(B.TESTS)));
}

console.log('\n--- the pool: Cory and Richard each take five teams ---');
// The real bet. Cory: Marian, Bates, Dylan, Justin, himself.
//                Richard: Michael, Sam, Jeremy, David, himself.
const pool = (rules, extra = {}) => ({
  format: 'pool', picks_required: 5, pool_rules: rules, proposer_id: 1, stake: 100,
  terms: 'the annual pool',
  parties: [
    { owner_id: 1, accepted: true, picks: [2, 5, 6, 10, 1] },
    { owner_id: 9, accepted: true, picks: [4, 7, 8, 3, 9] },
  ],
  winner_ids: [], ...extra,
});
{
  const v = B.evaluate(pool(['champion']), ctxDone, nameOf);
  ok('Michael won it, and Richard had him', v.decided && JSON.stringify(v.winner_ids) === '[9]', v.headline);
  ok('the working names the champion', v.lines.some(l => /Michael won it all/.test(l)), JSON.stringify(v.lines));
}
{
  const v = B.evaluate(pool(['last_place']), ctxDone, nameOf);
  ok('Richard finished last and had himself', v.decided && JSON.stringify(v.winner_ids) === '[9]', v.headline);
}
{
  const v = B.evaluate(pool(['champion']), ctxLive, nameOf);
  ok('mid-season it is not settled', !v.decided, v.headline);
  ok('but it still shows who is leading', v.lines.some(l => /lead/.test(l)), JSON.stringify(v.lines));
}

console.log('\n--- the year neither of you has the champion ---');
{
  // THE case this shape exists for. Cory has Marian(6th) and Bates(2nd);
  // Richard has Sam(9th) and Jeremy(3rd). Michael won — neither picked him.
  const p = pool(['champion']);
  p.parties[0].picks = [2, 5];      // Marian 6th, Bates 2nd
  p.parties[1].picks = [7, 8];      // Sam 9th, Jeremy 3rd
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('with only one rule it is a push', v.decided && v.push && !v.winner_ids.length, v.headline);
  ok('and it says to add a tiebreaker', /tiebreaker/.test(v.headline), v.headline);
}
{
  // Same picks, but with the fallback you would actually agree in the chat.
  const p = pool(['champion', 'best_finish']);
  p.parties[0].picks = [2, 5];      // best = Bates, 2nd
  p.parties[1].picks = [7, 8];      // best = Jeremy, 3rd
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('the tiebreaker decides it — Bates 2nd beats Jeremy 3rd',
    v.decided && JSON.stringify(v.winner_ids) === '[1]', v.headline);
  ok('and the working shows the first rule failing first',
    /Nobody hit that one/.test(v.lines.join(' ')), JSON.stringify(v.lines));
  ok('then the tiebreaker with both placings',
    v.lines.some(l => /best was 2nd/.test(l) && /best was 3rd/.test(l)), JSON.stringify(v.lines));
}
{
  // BOTH picked the champion. Old behaviour split the pot; a cascade breaks it.
  const p = pool(['champion', 'most_wins']);
  p.parties[0].picks = [4, 2];      // Michael 11w + Marian 6w = 17
  p.parties[1].picks = [4, 7];      // Michael 11w + Sam 3w    = 14
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('both had the champion, so wins break the tie',
    v.decided && JSON.stringify(v.winner_ids) === '[1]', v.headline);
  ok('and it says they were level first', /Level on that one/.test(v.lines.join(' ')), JSON.stringify(v.lines));
}
{
  // Level all the way down, with rules left unused.
  const p = pool(['champion', 'most_wins']);
  p.parties[0].picks = [5];         // Bates 10w
  p.parties[1].picks = [3];         // David 8w
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('nobody had the champion so it falls to wins',
    v.decided && JSON.stringify(v.winner_ids) === '[1]', v.headline);
}
{
  const p = pool(['champion']);
  p.parties[0].picks = [4]; p.parties[1].picks = [4];
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('identical picks and no tiebreaker refunds both',
    v.decided && v.push && !v.winner_ids.length, v.headline);
}

console.log('\n--- the other rules ---');
{
  const p = pool(['most_playoff']);
  p.parties[0].picks = [2, 5];      // Marian 6th, Bates 2nd  -> 1 in
  p.parties[1].picks = [4, 8, 3];   // Michael 1st, Jeremy 3rd, David 4th -> 3 in
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('most teams in the playoffs', v.decided && JSON.stringify(v.winner_ids) === '[9]', v.headline);
  ok('counted in words', v.lines.some(l => /3 in/.test(l)), JSON.stringify(v.lines));
}
{
  const p = pool(['most_points']);
  p.parties[0].picks = [1];         // Cory 1580
  p.parties[1].picks = [4];         // Michael 1810.5
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('most combined points', v.decided && JSON.stringify(v.winner_ids) === '[9]', v.headline);
}
{
  const p = pool(['top_scorer']);
  p.parties[1].picks = [4];
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('picked the highest-scoring team', v.decided && JSON.stringify(v.winner_ids) === '[9]', v.headline);
}
{
  const p = pool(['reg_first']);
  const v = B.evaluate(p, ctxLive, nameOf);
  ok('a regular-season rule waits for the season to finish', !v.decided, v.headline);
  ok('and says why', /still running/.test(v.headline), v.headline);
}
{
  // A bet written before rules were ordered must still grade.
  const old = { format: 'pool', pool_outcome: 'champion', proposer_id: 1, stake: 100, terms: 'old',
    parties: [{ owner_id: 1, picks: [2] }, { owner_id: 9, picks: [4] }], winner_ids: [] };
  const v = B.evaluate(old, ctxDone, nameOf);
  ok('an old single-outcome pool still resolves', v.decided && JSON.stringify(v.winner_ids) === '[9]', v.headline);
}
{
  eq('the sentence reads like the bet you would text someone',
    B.betText({ format: 'pool', picks_required: 5, pool_rules: ['champion', 'best_finish'] }, nameOf),
    "We each pick 5 teams. Decided by whoever picked the champion; if that ties, whoever's best team finished higher.");
}

console.log('\n--- which weeks we will actually fetch ---');
{
  const bets = [
    { status: 'locked', conditions: [cond({ test: 'outscores', week: 3 }), cond({ test: 'outscores', week: 3 })] },
    { status: 'locked', conditions: [cond({ test: 'outscores', week: 5 })] },
    { status: 'locked', conditions: [cond({ test: 'outscores', week: 6 })] },  // current week — not graded
    { status: 'proposed', conditions: [cond({ test: 'outscores', week: 2 })] }, // not locked — not graded
  ];
  eq('deduped, newest first, current week and unlocked bets excluded',
    B.weeksNeeded(bets, 6), [5, 3]);
  const many = Array.from({ length: 20 }, (_, i) => (
    { status: 'locked', conditions: [cond({ test: 'outscores', week: i + 1 })] }));
  ok('and bounded so one page render cannot fan out twenty requests',
    B.weeksNeeded(many, 30).length === B.CFG.MAX_WEEK_FETCH);
}

console.log('\n--- settlement legs: who actually owes whom ---');
{
  // The paperwork side, in sidebets.js, driven by the same numbers.
  const bets = [{
    id: 'a', status: 'settled', stake: 100, created_at: '2026-01-01', winner_ids: [1],
    parties: [{ owner_id: 1 }, { owner_id: 9 }, { owner_id: 3 }],
    legs: [{ id: 'l1', from: 9, to: 1, amount: 100, paid: false },
           { id: 'l2', from: 3, to: 1, amount: 100, paid: false }],
  }, {
    id: 'b', status: 'settled', stake: 40, created_at: '2026-02-01', winner_ids: [9],
    parties: [{ owner_id: 1 }, { owner_id: 9 }],
    legs: [{ id: 'l3', from: 1, to: 9, amount: 40, paid: false }],
  }];
  const s = SB.settlementsFor(bets, 1, nameOf);
  const richard = s.rows.find(r => r.owner_id === 9);
  ok('Richard owes 100 and is owed 40 → netted to 60', richard.net === 60, JSON.stringify(richard.net));
  ok('both legs are still listed to tick off individually', richard.legs.length === 2);
  eq('and the two sides of the summary', [s.owed_to_me, s.i_owe], [160, 0]);

  const t = SB.tallies(bets, OWNERS);
  eq('outstanding money shows up per owner', [t[1].owed_to_me, t[1].i_owe], [200, 40]);
  bets[0].legs[0].paid = true;
  const t2 = SB.tallies(bets, OWNERS);
  ok('and a paid leg stops counting', t2[1].owed_to_me === 100, String(t2[1].owed_to_me));
}
{
  // A push settles the bet and moves no money.
  const bets = [{ id: 'p', status: 'settled', push: true, stake: 100, created_at: '2026-01-01',
                  winner_ids: [], legs: [], parties: [{ owner_id: 1 }, { owner_id: 9 }] }];
  const t = SB.tallies(bets, OWNERS);
  eq('a push is 0-0 and $0, not a loss', [t[1].net, t[1].wins, t[1].losses], [0, 0, 0]);
  const l = SB.ledgerFor(bets, 1, nameOf);
  eq('and it lands in the ledger as a zero, not a blank', [l.rows[0].delta, l.net], [0, 0]);
}

console.log('\n--- a tie voids the bet and the money goes back ---');
{
  const ctxTie = B.makeContext({ season: { year: 2026, status: 'complete', standings: [1, 3] },
    owners: OWNERS, weekNow: 18, weekPoints: { 4: { 1: 110.5, 3: 110.5 }, 5: { 1: 90, 3: 120 } } });
  const wk = w => cond({ test: 'outscores', subject_id: 1, target_id: 3, week: w });
  {
    const v = B.evaluate(propBet([wk(4)]), ctxTie, nameOf);
    ok('dead level on points is a push, not an open bet', v.decided && v.push, v.headline);
    ok('nobody is paid', !v.winner_ids.length);
    ok('and it says the money goes back', /money back/.test(v.headline), v.headline);
  }
  {
    // A tie is only decisive if nothing else already settled it.
    const v = B.evaluate(propBet([wk(4), wk(5)]), ctxTie, nameOf);
    ok('ALL: a flat loss beats a tie elsewhere', v.decided && !v.push, v.headline);
    eq('the other side wins', v.winner_ids, [3]);
  }
  {
    const ctxWin = B.makeContext({ season: { year: 2026, status: 'complete', standings: [1, 3] },
      owners: OWNERS, weekNow: 18, weekPoints: { 4: { 1: 110.5, 3: 110.5 }, 5: { 1: 130, 3: 120 } } });
    const v = B.evaluate(propBet([wk(4), wk(5)], { logic: 'any' }), ctxWin, nameOf);
    ok('ANY: a win beats a tie elsewhere', v.decided && !v.push, v.headline);
    eq('the for-side wins', v.winner_ids, [1]);
  }
}
{
  // Season-long points, dead level.
  const rows = [['Cory', 5, 1500.0], ['David', 5, 1500.0]].map(([n2, w, pf]) =>
    ({ owner_name: n2, wins: w, pf }));
  const ctxLevel = B.makeContext({ season: { year: 2026, status: 'complete', standings: [1, 3] },
    liveRows: rows, owners: OWNERS, weekNow: 18 });
  const c = cond({ test: 'outscores', subject_id: 1, target_id: 3, when: 'season' });
  const v = B.evaluate(propBet([c]), ctxLevel, nameOf);
  ok('a level season is a push too', v.decided && v.push, v.headline);
}
{
  // A pool that runs out of rules with everyone level refunds rather than splits.
  const p = { format: 'pool', pool_rules: ['champion'], stake: 100,
    parties: [{ owner_id: 1, picks: [4] }, { owner_id: 9, picks: [4] }], winner_ids: [] };
  const v = B.evaluate(p, ctxDone, nameOf);
  ok('identical picks with no tiebreaker is a refund, not a split',
    v.decided && v.push && !v.winner_ids.length, v.headline);
  ok('and says so plainly', /money back/.test(v.headline), v.headline);
}

console.log('\n--- a shared title is a push, not a tiebreak ---');
{
  // 2022 for real: the Bills-Bengals game was cancelled, the league split the
  // trophy, and Sam and Marian were co-champions.
  const ctx22 = B.makeContext({
    season: { year: 2022, status: 'complete', standings: [7, 2, 1, 9, 3, 4, 5, 6, 8, 10] },
    champions: [7, 2], owners: OWNERS, weekNow: 18,
  });
  const p = { format: 'pool', pool_rules: ['champion', 'best_finish'], stake: 100,
    parties: [{ owner_id: 1, picks: [7] }, { owner_id: 9, picks: [2] }], winner_ids: [] };
  const v = B.evaluate(p, ctx22, nameOf);
  ok('each holding one co-champion is a push', v.decided && v.push && !v.winner_ids.length, v.headline);
  ok('and it does NOT fall through to the tiebreaker',
    !v.lines.some(l => /best team finished higher/.test(l)), JSON.stringify(v.lines));
  ok('the headline says the title was shared', /shared/.test(v.headline), v.headline);
  ok('and the working names both', v.lines.some(l => /Sam and Marian shared/.test(l)), JSON.stringify(v.lines));
}
{
  // Both holding the SAME champion is not a dead heat — it is a genuine tie,
  // and that is what tiebreakers are for.
  const ctx22 = B.makeContext({
    season: { year: 2022, status: 'complete', standings: [7, 2, 1, 9, 3, 4, 5, 6, 8, 10] },
    champions: [7, 2], owners: OWNERS, weekNow: 18,
  });
  const p = { format: 'pool', pool_rules: ['champion', 'best_finish'], stake: 100,
    parties: [{ owner_id: 1, picks: [7, 1] }, { owner_id: 9, picks: [7, 9] }], winner_ids: [] };
  const v = B.evaluate(p, ctx22, nameOf);
  ok('both holding the SAME co-champion cascades rather than dead-heating',
    /Level on that one/.test(v.lines.join(' ')), JSON.stringify(v.lines));
  // Both best team is Sam, so the tiebreaker ties too — and a tie refunds.
  ok('and ends as a refund once the rules run out', v.decided && v.push, v.headline);
}
{
  // One clear champion, one holder — no push anywhere near it.
  const v = B.evaluate({ format: 'pool', pool_rules: ['champion'], stake: 100,
    parties: [{ owner_id: 1, picks: [2] }, { owner_id: 9, picks: [4] }], winner_ids: [] },
    ctxDone, nameOf);
  ok('a normal single champion still just wins', v.decided && !v.push, v.headline);
  eq('Richard had Michael', v.winner_ids, [9]);
}

console.log('\n--- nobody can accept a bet after it has started ---');
{
  const wk4 = { kind: 'matchup', week: 4, created_at: '2026-09-28T00:00:00Z',
                conditions: [cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 4 })] };
  ok('Wednesday before the game — fine',
    B.acceptDeadline(wk4, {}, new Date('2026-09-30T18:00:00Z')).open);
  const late = B.acceptDeadline(wk4, {}, new Date('2026-10-05T14:00:00Z'));
  ok('THE SNIPE: Monday morning, 50 points up — refused', !late.open, late.reason);
  ok('and it says which event closed it', /week 4 kicks off/.test(late.reason), late.reason);
}
{
  // A bet touching several weeks locks at the earliest of them. Offered close
  // enough to kickoff that the ten-day rule is not the binding constraint.
  const multi = { created_at: '2026-09-14T00:00:00Z', conditions: [
    cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 9 }),
    cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 2 }),
  ] };
  ok('live the day before week 2',
    B.acceptDeadline(multi, {}, new Date('2026-09-17T00:00:00Z')).open);
  const d = B.acceptDeadline(multi, {}, new Date('2026-09-20T00:00:00Z'));
  ok('the earliest week is what closes it, not week 9', !d.open && /week 2/.test(d.reason), d.reason);
}
{
  // Season bets are perfectly good mid-season — two people can agree in October
  // that one finishes above the other. It is the playoffs that end it.
  const oct = { format: 'pool', created_at: '2026-10-15T00:00:00Z' };
  ok('a pool offered in October is live', B.acceptDeadline(oct, {}, new Date('2026-10-18T00:00:00Z')).open);
  // Week 16 is this league's real playoff_week_start, verified against Sleeper.
  const dec = { format: 'pool', created_at: '2026-12-26T00:00:00Z' };
  const shut = B.acceptDeadline(dec, {}, new Date('2026-12-27T00:00:00Z'));
  ok('but not once the playoffs are under way', !shut.open, shut.reason);
  ok('and it names the playoff week', /playoffs start \(week 16\)/.test(shut.reason), shut.reason);
  ok('the league can move that week', /week 14/.test(
    B.acceptDeadline(dec, { playoffWeek: 14 }, new Date('2026-12-22T00:00:00Z')).reason));
}
{
  // The ten-day rule, on everything.
  const aug = { format: 'pool', created_at: '2026-08-20T00:00:00Z' };
  ok('an offer is live for the first ten days',
    B.acceptDeadline(aug, {}, new Date('2026-08-28T00:00:00Z')).open);
  const dead = B.acceptDeadline(aug, {}, new Date('2026-09-05T00:00:00Z'));
  ok('and dead after them, even though the season has not started', !dead.open, dead.reason);
  ok('flagged as stale rather than too late', dead.stale === true, JSON.stringify(dead));
  ok('and it tells you to send it again', /Send it again/.test(dead.reason), dead.reason);
}
{
  // The ten-day clock does NOT apply to a week bet. A week-17 bet offered in
  // September is still a bet on a week that has not happened, and both of you
  // know exactly as much about week 17 as each other.
  const far = { created_at: '2026-09-05T00:00:00Z',
    conditions: [cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 17 })] };
  ok('a distant week bet stays live past ten days',
    B.acceptDeadline(far, {}, new Date('2026-10-20T00:00:00Z')).open);
  const early = { created_at: '2026-07-01T00:00:00Z',
    conditions: [cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 2 })] };
  ok('offered in July, still live the day before week 2',
    B.acceptDeadline(early, {}, new Date('2026-09-17T00:00:00Z')).open);
  const d = B.acceptDeadline(early, {}, new Date('2026-09-19T00:00:00Z'));
  ok('and closed once week 2 has started', !d.open, d.reason);
  ok('by kickoff, not by a day count', /week 2 kicks off/.test(d.reason), d.reason);
}
{
  // ⛔ PASS THE DATE. These called `kickoffOf(week)` with no season and no `at`,
  // so they leaned on `defaultSeasonStart()` reading the REAL today -- which is
  // correct behaviour for that default and a trap for a test pinning 2026. They
  // passed all season and went red at 00:22 UTC on 2027-01-01, the minute the
  // year rolled over, asserting 2026 against a freshly-2027 default (register
  // 626). A test that only holds during one calendar year is not a test.
  const IN_2026 = new Date('2026-10-01T00:00:00Z');
  eq('week 1 kickoff is the season opener',
    B.kickoffOf(1, null, IN_2026).toISOString(), '2026-09-11T00:15:00.000Z');
  eq('and week 14 is still 8:15pm ET in December',
    B.kickoffOf(14, null, IN_2026).toISOString(), '2026-12-11T01:15:00.000Z');
  // and the default itself still tracks the year it is asked about, which is the
  // behaviour the drift above was a symptom of, not a bug in its own right
  eq('the default season start follows the date it is given',
    B.kickoffOf(1, null, new Date('2027-10-01T00:00:00Z')).toISOString(),
    '2027-09-11T00:15:00.000Z');
}

console.log('\n--- betting on a week already in play ---');
{
  const C = w => cond({ test: 'outscores', subject_id: 1, target_id: 3, week: w });
  const KICK2 = '2026-09-18T00:15:00.000Z';
  eq('week 2 kicks off Thursday night',
    B.kickoffOf(2, null, new Date('2026-10-01T00:00:00Z')).toISOString(), KICK2);

  // Offered before kickoff: dies at kickoff, as before.
  const pre = { created_at: '2026-09-16T00:00:00Z', conditions: [C(2)] };
  ok('live the day before', B.acceptDeadline(pre, {}, new Date('2026-09-17T12:00:00Z')).open);
  const missed = B.acceptDeadline(pre, {}, new Date('2026-09-19T12:00:00Z'));
  ok('dead once the week starts', !missed.open, missed.reason);
  ok('and that is "too late", not "expired"', !missed.stale, JSON.stringify(missed));

  // Offered DURING the week: allowed, but it only stands for three hours.
  const live = { created_at: '2026-09-20T18:00:00Z', conditions: [C(2)] };
  ok('a live offer is legal', B.acceptDeadline(live, {}, new Date('2026-09-20T19:00:00Z')).open);
  ok('still legal at 2h59', B.acceptDeadline(live, {}, new Date('2026-09-20T20:58:00Z')).open);
  const cold = B.acceptDeadline(live, {}, new Date('2026-09-20T22:00:00Z'));
  ok('dead at 4h', !cold.open, cold.reason);
  ok('and it is stale, so it can be sent again', cold.stale, JSON.stringify(cold));
  ok('the wording explains the rule', /live offers only stand for 3 hours/.test(cold.reason), cold.reason);

  // A live offer still cannot outlive the week it is about.
  const veryLate = { created_at: '2026-09-22T23:00:00Z', conditions: [C(2)] };
  ok('offered Monday night, still only three hours',
    !B.acceptDeadline(veryLate, {}, new Date('2026-09-23T04:00:00Z')).open);
}
{
  // Each kind of bet gets its own rule, and only its own.
  const week = { created_at: '2026-09-01T00:00:00Z',
    conditions: [cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 9 })] };
  ok('a week bet is never closed by the ten-day clock',
    !/answered it in/.test(B.acceptDeadline(week, {}, new Date('2026-09-30T00:00:00Z')).why || ''),
    JSON.stringify(B.acceptDeadline(week, {}, new Date('2026-09-30T00:00:00Z'))));
  const season = { format: 'pool', created_at: '2026-09-01T00:00:00Z' };
  const sd = B.acceptDeadline(season, {}, new Date('2026-09-13T00:00:00Z'));
  ok('a season bet IS closed by it', !sd.open && /answered it in 10 days/.test(sd.reason), sd.reason);
}

console.log('\n--- the kickoff cutoff on matchup bets ---');
{
  // Week of 10 Sep 2026. Thursday kickoff is 8:15pm ET = 00:15Z Friday.
  const thuNoon = new Date('2026-09-10T16:00:00Z');   // Thu 12pm ET
  const lock = B.weekLockAt(thuNoon);
  eq('the lock lands on Thursday night ET', lock.toISOString(), '2026-09-11T00:15:00.000Z');
  ok('you can still accept on Thursday afternoon', B.matchupWindow(null, thuNoon).open);
}
{
  const fri = new Date('2026-09-11T18:00:00Z');
  const w = B.matchupWindow(null, fri);
  ok('but not on Friday', !w.open, w.reason);
  ok('and it says why', /Kickoff has passed/.test(w.reason), w.reason);
}
{
  const sun = new Date('2026-09-13T17:00:00Z');       // Sunday 1pm ET
  ok('nor on Sunday', !B.matchupWindow(null, sun).open);
}
{
  const tue = new Date('2026-09-15T14:00:00Z');       // Tuesday, new week
  ok('a new week reopens it on Tuesday', B.matchupWindow(null, tue).open,
    JSON.stringify(B.matchupWindow(null, tue)));
  eq('and the lock moves to the next Thursday',
    B.weekLockAt(tue).toISOString(), '2026-09-18T00:15:00.000Z');
}
{
  // Points on the board beat the clock — this is the signal that matters.
  const thuNoon = new Date('2026-09-10T16:00:00Z');
  const w = B.matchupWindow({ me: { points: 12.4 }, opp: { points: 0 } }, thuNoon);
  ok('any points showing closes it early', !w.open, w.reason);
  ok('and says so', /points on the board/.test(w.reason), w.reason);
  ok('the opponent scoring counts too',
    !B.matchupWindow({ me: { points: 0 }, opp: { points: 3 } }, thuNoon).open);
  ok('a scoreless pre-kickoff matchup stays open',
    B.matchupWindow({ me: { points: 0 }, opp: { points: 0 } }, thuNoon).open);
}
{
  // Standard time, months later — the constant is ET, so it must not drift.
  const dec = new Date('2026-12-10T17:00:00Z');       // Thu 12pm EST
  eq('EST weeks lock at 8:15pm ET too, not an hour off',
    B.weekLockAt(dec).toISOString(), '2026-12-11T01:15:00.000Z');
}
{
  // THE PRESEASON FALSE LOCK, third surface (Cory's phone, 2026-08-24): in
  // late August "this week's Thursday" is a real past instant, so the pure
  // calendar clock read week 1 as closed two weeks before week 1 existed.
  // Week 1's actual kickoff now floors the lock.
  const aug = new Date('2026-08-24T14:00:00Z');       // Mon, two weeks pre-season
  const w = B.matchupWindow(null, aug, { seasonStart: '2026-09-10' });
  ok('late August does NOT close week 1', w.open, w.reason);
  eq('the lock is week 1 kickoff night, not a past Thursday',
    w.locks_at.toISOString(), '2026-09-11T00:15:00.000Z');
  ok('the default seasonStart gives the same answer (live has no config value)',
    B.matchupWindow(null, aug).open, B.matchupWindow(null, aug).reason);
  // Preseason fantasy points are artifacts, not games started — the exact
  // signal that falsely closed the pick'em and bet-accept locks. season_type
  // is the gate (same as those two fixes); an unknown seasonType still
  // trusts the points, so the in-season pins above are untouched.
  ok('preseason points on the board do not close it either',
    B.matchupWindow({ me: { points: 38.2 }, opp: { points: 11.0 } }, aug,
      { seasonStart: '2026-09-10', seasonType: 'pre' }).open);
  // Positive control (rule 3e): the same call CAN close — an early
  // seasonStart puts week 1 in the past and the lock must fire.
  const early = B.matchupWindow(null, aug, { seasonStart: '2026-08-13' });
  ok('control: with the season already started the window closes', !early.open, early.reason);
}

console.log('\n--- who has money on your team ---');
{
  const bets = [
    // Richard backs Cory to outscore David; David takes the other side.
    { status: 'locked', format: 'prop', stake: 50, for_id: 9, terms: 'wk4',
      parties: [{ owner_id: 9 }, { owner_id: 3 }],
      conditions: [cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 4 })] },
    // A pool where Richard holds Cory and David does not.
    { status: 'locked', format: 'pool', stake: 100, terms: 'pool',
      parties: [{ owner_id: 9, picks: [1, 2] }, { owner_id: 3, picks: [4] }] },
    // Cory's own bet — not gossip.
    { status: 'locked', format: 'prop', stake: 20, for_id: 1, terms: 'mine',
      parties: [{ owner_id: 1 }, { owner_id: 3 }],
      conditions: [cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 5 })] },
    // A proposal nobody accepted — telling Cory would leak a dead negotiation.
    { status: 'proposed', format: 'prop', stake: 999, for_id: 9, terms: 'never happened',
      parties: [{ owner_id: 9 }, { owner_id: 3 }],
      conditions: [cond({ test: 'outscores', subject_id: 1, target_id: 3, week: 6 })] },
  ];
  const rows = SB.betsAbout(bets, 1, nameOf);
  eq('only the two live bets Cory is not in', rows.length, 2);
  eq('Richard backed him, David went against', [rows[0].backing, rows[0].against],
     [['Richard'], ['David']]);
  eq('and the pool reads the same way', [rows[1].backing, rows[1].against],
     [['Richard'], ['David']]);
  ok('his own bet is not reported back to him', !rows.some(r => r.bet.terms === 'mine'));
  ok('and neither is an unaccepted proposal', !rows.some(r => r.bet.terms === 'never happened'));
}
{
  // Being the TARGET flips who is backing you.
  const bets = [{ status: 'locked', format: 'prop', stake: 50, for_id: 9, terms: 'vs',
    parties: [{ owner_id: 9 }, { owner_id: 3 }],
    conditions: [cond({ test: 'outscores', subject_id: 4, target_id: 1, week: 4 })] }];
  const rows = SB.betsAbout(bets, 1, nameOf);
  eq('backing Michael to beat Cory is a bet AGAINST Cory',
     [rows[0].backing, rows[0].against], [['David'], ['Richard']]);
}

console.log('\n--- money riding on a team, for the standings marker ---');
{
  const bets = [
    // Cory and Richard's pool: each holds five teams.
    { status: 'locked', format: 'pool', stake: 100, terms: 'The annual pool',
      parties: [{ owner_id: 1, picks: [2, 5, 6, 10, 1] }, { owner_id: 9, picks: [4, 7, 8, 3, 9] }] },
    // A straight bet naming two teams.
    { status: 'locked', format: 'prop', stake: 25, for_id: 3, terms: 'Week 4 head to head',
      parties: [{ owner_id: 3 }, { owner_id: 6 }],
      conditions: [cond({ test: 'outscores', subject_id: 3, target_id: 6, week: 4 })] },
    // Not money: a proposal nobody has accepted, and a bet already settled.
    { status: 'proposed', format: 'pool', stake: 999, terms: 'not yet',
      parties: [{ owner_id: 1, picks: [4] }] },
    { status: 'settled', format: 'pool', stake: 999, terms: 'over',
      parties: [{ owner_id: 1, picks: [4] }], winner_ids: [1] },
  ];
  const m = SB.moneyOnTeams(bets, 1, nameOf);
  ok('a team Cory picked is flagged as his money', m[2] && m[2].mine === 100, JSON.stringify(m[2]));
  ok('a team Richard picked is flagged, but not as Cory\'s',
    m[4] && m[4].total === 100 && m[4].mine === 0, JSON.stringify(m[4]));
  // Dylan is in Cory's pool picks (100) AND is the target of David's bet (25).
  // Both count, and only the pool stake is Cory's.
  ok('both sides of a head-to-head carry the money',
    m[6] && m[6].total === 125 && m[6].mine === 100, JSON.stringify(m[6]));
  ok('and a team on two bets lists both reasons', m[6].notes.length === 2, JSON.stringify(m[6].notes));
  ok('David is on two bets at once — the pool and his own', m[3] && m[3].total === 125, JSON.stringify(m[3]));
  /* Wording superseded 2026-08-23 (Cory, on his Richard bet: the old
   * "has $100 on them" read as bet-PER-TEAM when the truth is one
   * winner-take-all pot). The pin's intent — the marker explains itself in
   * words, naming the owner and the stake — survives with the honest copy. */
  ok('and the marker explains itself in words', m[2].notes.some(n => /one of Cory's picks in a \$100 winner-take-all pool/.test(n)),
    JSON.stringify(m[2].notes));
  // 999 would show up on Michael if proposals or settled bets counted.
  ok('a proposal is not money and a settled bet is over', m[4].total === 100, JSON.stringify(m[4]));
  ok('nobody picked Justin twice, so he is not double counted', !m[10] || m[10].total === 100);
}

/* ⚠️ `at` MUST REACH defaultSeasonStart, OR PASSING IT ONLY HALF-SIMULATES THE
 * DATE. acceptDeadline read `defaultSeasonStart()` with no argument, so the
 * season came from the REAL today while `open` was compared against the PASSED
 * `at`. Asked about 2027-06-01 it answered with the 2026 season's deadline and
 * said CLOSED, for a bet that is in fact open six months before those playoffs.
 *
 * Production never saw it -- callers take the default `at`, which IS now, so
 * both agree. It only misleads a caller that passes `at`: a test, a tool, or a
 * probe. It misled mine, five rows of confident CLOSED that were all wrong,
 * printed cleanly and headed for a register row. Rule 3f. */
{
  const pool = { id: 'p', status: 'proposed', format: 'pool', conditions: [] };
  const on = d => B.acceptDeadline(pool, {}, new Date(d + 'T12:00:00Z'));
  ok('a pool bet is acceptable well before the playoffs', on('2026-12-20').open);
  ok('and is refused once they start', !on('2026-12-26').open);
  ok('AND IS ACCEPTABLE AGAIN NEXT JUNE — the season start follows the date',
    on('2027-06-01').open, JSON.stringify(on('2027-06-01')));
  /* the two controls that keep the fix honest */
  ok('CONTROL — an explicit ctx.seasonStart still overrides the date',
    !B.acceptDeadline(pool, { seasonStart: '2026-09-10' },
      new Date('2027-06-01T12:00:00Z')).open);
  ok('CONTROL — the no-argument call still answers for right now',
    typeof B.acceptDeadline(pool).open === 'boolean');
}

console.log(`\n${pass}/${pass + fail} side-bet logic checks passed`);
if (fail) process.exit(1);
