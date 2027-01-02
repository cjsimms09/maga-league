# WHAT STUCK — the loops that closed, in plain English

**Cory, 2026-09-02:** *"if we find edge we're presenting it in a way that I can
understand.. every loop closed, the ones that stick, I need to know."*

This is that page. One entry per loop that CLOSED with a measured answer.
Each says what we tested, what we found, what changed for you, and what to do
with it. Anything still running lives at the bottom with its grade date. Every
entry cites the register or ledger row that holds the numbers, so nothing here
is a story — `draft/tests/test_what_stuck.py` fails if a cited row does not
exist. The relay and A keep it current; if a loop closes and it is not here
within a day, that is a defect.

**How to read the numbers.** *Start/sit accuracy* is the share of same-position
pairs where the higher projection actually scored more (a coin is .500). *MAE*
is the average miss in points per player per week (lower is better). Two
seasons means it held in 2025 AND 2024 with the claim written down before the
second season was read.

---

## ✅ STUCK — use these

### 1. Player prop lines are the sharpest weekly signal we have
**Tested:** price every player's weekly points from the betting lines (yards,
receptions, touchdowns) and compare with our own weekly number on the same
players. **Found:** the props number wins at ALL FOUR positions on start/sit
in both seasons — 2024: QB .643 vs .611, RB .805 vs .753, WR .765 vs .709,
TE .766 vs .737. **Changed for you:** a free props file is written every
Wednesday and Thursday (312 players in week 1), and `props_second_opinion`
puts the props number beside ours on YOUR roster with the swaps named.
**Do:** when the two disagree on a start, the props side has been right more
often. Week 1: props would start Judkins over Adams. *(registers 463, 471, 467)*

### 2. Pull the season number toward what the player has actually done
**Tested:** the site's rule — start from the season projection per game, then
pull it toward the player's own in-season points as weeks accumulate.
**Found:** better than the plain per-game number in both seasons (MAE 4.55 vs
4.60; 4.79 vs 4.83) and better at every position on start/sit. **Changed for
you:** it is the live weekly champion (`v1_pull3`) from week 1. *(register 463,
P353)*

### 3. The blended season projection beats our own model as the starting point
**Tested:** same weekly formula, different season prior — the board's
multi-source blend instead of our own model. **Found:** the prior mattered
more than the formula; our own model was the WORST prior on every grade in
both seasons; the blend won at 4 of 4 positions both years. **Changed for
you:** the site's lineup number already used the blend; the graded loop now
carries it as a challenger and will promote it if it keeps winning live
(P359, first read 10-13). *(register 474)*

### 4. Roster shape needed a weight, and it worked
**Tested:** the draft engine took quarterbacks repeatedly (one replay seat
drafted seven). **Found:** the `need` weight at 1.0 closes the conversion gap
— value that reaches a starting slot — and passes the owners' rate in two of
three seasons. **Changed for you:** shipped 08-20 on your ruling. *(register
317, CORY-ASKS A13)*

### 5. The weekly loop was blind to your keepers — fixed the week before kickoff
**Tested:** a control on the second-opinion tool named three of your starters
as unmatched. **Found:** the weekly champion priced zero of the league's 23
keepers (Chase, Henry, Walker among them) and the member matchup odds refused
your lineup every week. **Changed for you:** both fixed; a guard now catches
any new reader that forgets keepers. *(register 476)*

### 11. Three things you can now do on the site that you could not on Friday
**Tested:** all three were BUILT on 09-02 with their own tests, and none of
them ever reached the live site — the commits were on no branch at all, so
the features existed and nobody could use them. Found on 09-05 by checking
the site for a feature that was reported as shipped. **Found:** six pieces of
finished work in that state, six days of them. **Changed for you:** they are
live now. **Mark as paid** — the money loop that could not close: you or an
owner taps "I paid this", the person owed confirms, and the ledger records it
the same way the commissioner's own admin page always did. When you owe an
owner, they clear it themselves with no confirmation. If balances move between
the claim and the confirm, the claim is refused rather than applied to the
wrong number. **Pick'em vs the model** — the model's picks freeze at lock,
show up with everyone else's, and get graded on the same board. You against
the machine, every week. **Chat reactions** — 🔥 💀 🤡 on any locker-room
message. **Do:** nothing. The daily GO now sweeps for this failure by itself,
so work that reaches nobody shows up as a red line the next morning instead of
sitting for three days. *(`stranded_work_sweep.py`; site review items 3, 6, 7)*

### 12. A column on your board said "Sleeper" and was not Sleeper
**Tested:** whether the Sleeper projection shown next to each player is really
Sleeper's number. **Found:** it was not. Sleeper published NOTHING for this
season's totals in December, and the board filled the column anyway — 519
players carried a made-up number worked out from their draft position, wearing
Sleeper's name. The site's member win-odds are built off that column.
**Changed for you:** the board now leaves it blank when Sleeper has not
published, and the blank is checked on every build. Your FantasyPros column was
never affected and still covers 519 players. **Do:** nothing — but if the
Sleeper column looks empty on the board right now, that is correct and honest,
not broken. *(register 566)*

### 13. The weekly projection is well-centred and blind to blow-ups — all 15 weeks
**Tested:** whether our weekly number is biased high or low, or whether it is
centred and just misses the big games. **Found:** centred, all season. The
median miss never left ±0.61 points in any of the 15 weeks, while the average
was below zero every single week — because the misses are lopsided: the bad
weeks we miss by 8 to 11 points, the good weeks by 4 to 6. **Changed for you:**
nothing yet, and that is deliberate — the obvious fix (add a constant) would
make the typical week WORSE to chase a tail. The work is pointed at the tail
instead. **Do:** treat our weekly number as a fair middle, not a ceiling. When
a start matters, the props second opinion is the one that has been catching the
blow-ups. *(register 563, ledger P373)*

### 14. Our own projection still does not beat last year's per-game average
**Tested:** a full season of player-weeks — does our draft-board projection beat
simply using what the player averaged per game last year? **Found:** no, and the
test was big enough to have seen it (3,419 player-weeks; a real effect of 1
point would have shown and the measured effect was 0.07). **Changed for you:**
the 2027 board's first job is now to beat that simple average, instead of
aiming straight at Sleeper and FantasyPros. That is a lower bar on purpose —
we have not earned the higher one. **Do:** nothing. It changes what we build
next, not what you click. *(register 563, ledger P376)*

### 15. You stopped having to write prompts
**Tested:** whether the repo can generate its own work. **Found:** it already
half could — one tool has been writing ready-to-run prompts for projection work
since September and nobody wired it to anything. **Changed for you:** three
streams now read the repo every morning and write the work themselves —
experiments for edge, site interface, and finding useful data — and a dispatcher
hands each one to an agent at a model chosen by how hard the task actually is
(a count gets the cheap model, a graded study gets the expensive one, and only
one expensive job runs per day). **The first morning it picked, on its own, the
single most valuable stuck item in the project: a prediction 115 days overdue
that has been freezing a whole season of evidence nobody is allowed to touch
until it's graded.** **Do:** nothing. If you want to see what it's working on,
the daily run posts a summary in Actions, and it opens an issue if a stream goes
quiet. *(register 571, AGENT-LOOP.md)*

### The daily "scheduled workflows are failing" email — all eight fixed

**Tested:** you said *"I get alert everyday that it never works"*, so all eight
failing jobs behind issue #22 were opened up one at a time. **Found:** not one of
them was a broken capture. **Every single one was the alarm itself, or a sentence
nobody had re-checked.** The projection archive was reported 52 days stale while
it was writing fine — the monitor picked its "newest" file by timestamp-on-disk,
which in a fresh checkout is the same for every file, so it was reading whichever
one the clone happened to hand it. The prediction-ledger check said the ledger
"lives in a Netlify blob store and cannot be read from here"; the file is 634 KB
in the repo root and another tool has been reading it all along — that one had
been escalating daily since September. The ADP probe accused our own capture of
failing every day, without ever looking at our capture: it was a conclusion typed
in October, and the "~22 missing days" in the alert was a literal in the text, not
a count. Two more jobs were alarms about things you deliberately killed. One was
asking for a study, every day, forever, because the number of banked weeks only
grows. **Changed for you:** all eight pass now, each alarm measures both sides of
what it claims, and the monitor closes its own issue when nothing is red instead
of opening one and going silent for four months. The one study that was genuinely
being asked for is now queued as work (S44) rather than shouted about — and if
that work disappears, the alarm comes back. The correlation study that had NEVER
published once in its life now publishes. **Do:** nothing. The daily email should
stop within a day, once each job's next scheduled run replaces its last failed
one. If it doesn't stop, that is a new defect and worth telling me.
*(registers 631-638)*

### The robot that works for you could not start its two most useful jobs

**Tested:** you asked for a loop that catches errors, finds data, studies
things and grades them *"all without input from me"*, and the machinery for
that shipped on 30 December. I checked whether it was actually doing those two
jobs — studying and fixing — rather than assuming it was. **Found:** three
separate things were stopping it, none of them visible. ① Every "study" and
every "fix" job was **impossible to start** — a naming bug meant the system
refused them the moment it tried, and those are the exact two kinds of work you
asked for. That also explains a puzzle the project had written down without
explaining: six studies were queued and **not one had ever finished**. ② When
four jobs did run yesterday and each wrote up what it found, **none of them got
marked finished**, so the system was about to run all four again and pay twice
for work already done. ③ The first attempt at a proper study, on New Year's
Day, **failed** — and the reason was a missing setting on a job I had created
myself the day before. **Changed for you:** all three fixed, each with a test
so it cannot come back quietly; the four finished jobs are now closed against
the write-ups they filed; the study that failed now runs. **Do:** nothing —
but know that when this reports "nothing queued" it now means nothing queued,
which it did not mean before. *(registers 642, 646, 647)*

### Every register row is now in a word the system can actually read

**Tested:** whether the project's own to-do list is being chased. **Found:**
twelve items said `FIXED` or `BUILT`, and the checker that chases unfinished
work does not recognise those words, so it had been listing finished work as
overdue for months — while four of the twelve were **not** finished and named
something real still outstanding (one needs wiring, one needs a key, one needs
your tap). **Changed for you:** the eight that are done are closed, and the
four that are not now say what they are waiting on. **Do:** nothing. The
honest headline is the one I nearly got wrong — this is twelve rows out of
seven hundred, so the long overdue list is real work, not bad labels.
*(register 648)*

## ❌ DID NOT STICK — stop expecting these

### 6. The Vegas game-total tilt adds almost nothing on top of the prior
**Tested:** scale each player's weekly number by his team's implied total
(from the game over/under and spread) at 0×, 0.5×, 1×, 1.5×. **Found:** the
four settings span 0.02–0.05 MAE in both seasons — inert. The books' player
props already carry the game environment. **Changed for you:** the tilt stays
at 1× (harmless) and a no-tilt arm is graded beside it; the shadow rule will
say if it ever matters. *(registers 463, 471, P353)*

### 7. Adding "ceiling" to every player's draft value
**Tested:** three preregistered runs said a ceiling weight helps. **Found:**
the evidence was taken before the ceiling source changed, and the published
reference model never adds ceiling into value. **Changed for you:** you
switched it off 08-20 (*"it's so arbitrary"*); the board agrees with the
reference model. *(register 99)*

### 8. Pace of play — as a draft signal AND as a weekly tilt
**Tested:** a tempo tilt on the season model (draft), then a prior-season
pace tilt on the weekly number in both backtest seasons. **Found:** null both
times — weekly pooled miss 4.018 vs 4.010 and 4.365 vs 4.360, start/sit
unchanged to the third decimal. **Changed for you:** nothing shipped; pace is
a dead axis. *(pace study; `game_env_lab.json`)*

### 9. Weather and the game total on top of the player lines — your question
**Tested (09-02, claims written before the run):** wind ≥15 mph and freezing
temperatures on outdoor games, as a discount on the affected players, on top
of our own number AND on top of the props number, in both seasons; the game
total is already the champion's tilt (entry 6). **Found:** on our own number
it is noise. On the props number the affected players miss by 0.07 less in
2025 and by 0.001 less in 2024, both beating a shuffled weather map — a
small, one-directional hint that the books do not fully price wind, not an
edge. **Changed for you:** nothing yet; it goes to D as a live weekly arm
graded from week 1, and it moves here only if real weeks confirm it.
*(`game_env_lab.json`)*

### 10. Turning a player's weekly swings into a season ceiling with one knob
**Tested (graded 09-02):** scale each player's week-to-week spread up to a
season ceiling with a single fitted exponent, walk-forward on 2021-25.
**Found:** it calibrates (about 10% of players beat their ceiling, as
designed) and it keeps player-specific information — but the same setting
prints ceilings no one has ever scored: a 557-point receiver season against
a best-ever of 367, at every position. One knob cannot buy both breakout
coverage and plausibility. **Changed for you:** nothing ships; the ceiling
family stays as it was, and the next candidate is a two-parameter form with
the ceiling capped at the best season ever recorded. *(P20; register 4w)*

### 16. Which teams throw more than they "should" — on top of the player lines
**Tested (12-30, claim written before the run):** some coaches call more passes
than the down, distance and score say they should. We nudged every receiver and
tight end up or down by his team's habit so far that season, on top of the
props number, for 2024 and 2025. **Found:** nothing worth having. The best
version changed start/sit accuracy by +0.0002 (range −0.0002 to +0.0005, so it
could be zero), and on all ten owners' real rosters it was worth a tenth of a
point a week, also indistinguishable from zero. The habit itself is real and it
does repeat week to week. It is just too small to reorder players once the
betting line is in: even knowing in advance how pass-heavy each game would be
adds only about half a percentage point. **Changed for you:** nothing ships,
and this idea is retired for weekly lineups. We can't say the books price all
of it, only that what they might miss is too small to matter. **Do:** when you
are choosing between two receivers, don't break the tie on "his team throws a
lot"; go with the props number. *(ledger P384, `proe_props_lab.json`)*

## ⏳ STILL RUNNING — grade dates

| loop | what it will tell you | first grade |
|---|---|---|
| props arm live (P354) | does the backtested props edge hold on real 2026 weeks | 09-15, then weekly |
| blend prior live (P359) | does the blend beat our model as the weekly champion | 10-13 |
| MAE vs start/sit as the promotion judge (P358) | which metric should pick the champion — your call, on evidence | 10-13 |
| props + pull blend (P357) | the best combined arm from the backtests, entering 10-08 | 11-03 |
| weather as a live WEEKLY arm (pace is dead, entry 8) | whether the small props-side wind/cold hint from two backtest seasons survives real weeks | D, weekly from 09-15 |
| usage (snap share / target share) as a weekly arm | the most-cited weekly predictor we have never measured | D, by 09-15 |
| tool vs what you actually did (lineup, waiver, stream) | the dollars-shaped grade: did following the tool beat your gut | every Sunday from week 2 |
| roster shape WITHOUT a cap (P363) | whether the model learned the format (one TE, K with the last pick) from a roster-aware value function, or has to be told — 2026 half says learned: 1.0 violations/seat, every roster complete | replay half 10-06 |
| three outside WEEKLY projection sources as a challenger (P365, registers 478/480) | ESPN, FleaFlicker and NumberFire publish real weekly numbers (CBS answers a weekly request with its season totals, so it is dropped by name — caught the same night). Built 09-02: captured every Wednesday, averaged under our scoring, graded beside our champion on the same players; it can never promote itself | first graded week 09-15; verdict on weeks 1-4 by 10-13 |
| an automatic bench rule for the champion (A-DECISIONS D4) | the champion can be benched only when a challenger beats it on the season, the last three weeks AND start/sit — built report-only first, so the first weeks show what it WOULD do before it is allowed to act | D, by 09-15 |
