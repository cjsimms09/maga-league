---
name: verify
description: "Prove a change to this repo actually works, end to end, before saying it does. Use after editing anything under draft/, src/, views/ or public/ — and ALWAYS before writing a finding, a number or a claim into a register row, a commit message or a message to Cory. Not needed for docs-only edits."
user-invocable: true
---

# Verify

**The repo's own rules already say to do this. They were not enough.** `OPERATING-MODEL.md` rules 3e, 3f and 3i have said "control your probe" since August. In a single day on 2026-12-22/23 I shipped five probes that returned confident wrong answers anyway:

| the probe | what it reported | what was true |
|---|---|---|
| `simOdds` call counter on `/analyzer` | "0 calls — the simulation is not the cost" | it was pointed at a function that page never calls |
| emoji-in-chrome detector | "0 remaining" | its regex matched the variable name `rows`, not the key `.rows` |
| `test_crosswalk_position` scope | "advisory — reads no board file" | its last test reads `public/draft_data.json` |
| safe-area sticky-nav arm | "nav pins at 0 — the fix failed" | `.navbar` is `display:none` at phone width |
| part-played season fixture | "the Lab and the site disagree, $375 mispaid" | the fixture deleted week keys; production zeroes them |

A rule in a 30-screen document is not a procedure. This is the procedure.

---

## 1. The one rule

**Before a number, a finding or a claim leaves your hands, run the thing that produced it against a case where you already know the answer.**

Two arms, and the negative goes **first**:

```
KNOWN NEGATIVE  a case that MUST NOT fire   → it doesn't
KNOWN POSITIVE  a case that MUST fire       → it does
```

The negative first, because a probe that fires on everything passes every positive. Of the five failures above, four would have been caught by the negative arm alone.

**A null is not a finding.** "Nothing found" and "asked the wrong question" are the same shape from outside. If a check has never once returned a positive, it has not been tested — it has been run.

---

## 2. Pick the right gate

| you touched | run this | takes |
|---|---|---|
| `draft/**` — model, board, engine, studies | the `draft` verify skill (nested) | see it |
| `src/**`, `views/**`, `public/css/**` — the site | the `src` verify skill (nested) | see it |
| anything at all, before pushing | **§3 the fast gate** | ~5s |
| a claim about the repo's own state | **§4** | ~2s |

A nested skill wins over this one for files in its directory. Add another wherever a new area grows one.

---

## 3. The fast gate — run before every push

Five seconds, and it catches the failure modes that have actually bitten:

```bash
# every view still parses — an EJS typo is a 500 on a live page, not a test failure
node -e "const ejs=require('ejs'),fs=require('fs'),path=require('path');
const w=(d,o=[])=>{for(const e of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,e.name);
e.isDirectory()?w(p,o):/\.ejs$/.test(e.name)&&o.push(p)}return o};
let bad=0;for(const f of w('views')){try{ejs.compile(fs.readFileSync(f,'utf8'),{filename:f})}
catch(e){bad++;console.log('⛔',f,e.message.split('\n')[0])}}
console.log(bad?bad+' view(s) will 500':'✅ all views compile')"

# CSS braces balance — an unclosed block silently kills every rule after it
node -e "for(const f of ['style','chronicle','warroom','contact']){
const s=require('fs').readFileSync('public/css/'+f+'.css','utf8');
const o=(s.match(/{/g)||[]).length,c=(s.match(/}/g)||[]).length;
console.log((o===c?'✅':'⛔')+' '+f+'.css '+o+'/'+c)}"

# the repo's own standing guards
node draft/tools/weight_claim_sweep.js --control   # prose quoting a weight the engine does not carry
node draft/tests/baseline_regression.test.js       # live engine vs the frozen measured core
```

**An EJS comment ends at the FIRST `%>`.** Writing one inside a comment ends the comment and spills the rest onto the page. That shipped to the live money page and sat there for weeks; the comment it was in was *warning about this exact thing*.

---

## 4. Before you write a claim down

```bash
node draft/tools/register_recheck_check.js      # findings past their own recheck date
node draft/tools/prediction_ledger_check.js     # predictions past their grade date
node draft/tools/commitments_check.js           # commitments whose date has passed
node draft/tools/board_input_staleness.js       # board older than its own inputs
```

**Expect some of these to be red.** That is the standing debt, not your change. Run them *before* you start so you know which red is yours — the difference between "I broke it" and "it was already like that" is one command run two minutes earlier.

And two habits that cost ten seconds each:

- **`grep` before asserting an absence.** "X does not exist" has been wrong three times here; every one was a `ls` in the wrong directory.
- **Look at the distribution before quoting a single number.** A value that fits a story usually came from a population that does not.

---

## 5. Environment traps that read as defects

- **`python3` is 3.11 and has no `numpy`/`pandas`. `pip` installs into 3.13.** Run Python tests with **`python3.13`**. A `ModuleNotFoundError` here is the environment, not a bug — it cost an hour and eight false findings once (register 378).
- **The clone is SHALLOW.** Any test that walks git history skips or fails here and passes in CI (`fetch-depth: 0`). A skip is not a pass — a wrong assertion hid behind one of these skips for months and blocked the nightly board for four days.
- **No network to Sleeper, the live site, or Azure.** `fetch failed` in a test run is expected.
- **Playwright:** `chromium.launch({ executablePath: '/opt/pw-browsers/chromium', args: ['--headless','--no-sandbox'] })`.

---

## 6. Say what you ran

Report the command and its output, not your confidence. If it did not run, say so. "Verified" with nothing behind it is the thing this file exists to stop.
