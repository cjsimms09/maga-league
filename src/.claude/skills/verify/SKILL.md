---
name: verify
description: "Prove a change to the SITE works — a route, a view, the CSS, the money surfaces. Use after editing anything under src/, views/ or public/, and before saying a page works or a payment path is safe."
user-invocable: true
---

# Verify — the site

The site is what Cory actually touches. A broken view is a 500 on his phone, not a red test — so the checks here are about **rendering the real page and looking at it**, not about unit assertions.

---

## 1. Always, before pushing

```bash
# every view compiles — 77 of them, under a second
node -e "const ejs=require('ejs'),fs=require('fs'),path=require('path');
const w=(d,o=[])=>{for(const e of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,e.name);
e.isDirectory()?w(p,o):/\.ejs$/.test(e.name)&&o.push(p)}return o};
let bad=0;for(const f of w('views')){try{ejs.compile(fs.readFileSync(f,'utf8'),{filename:f})}
catch(e){bad++;console.log('⛔',f,e.message.split('\n')[0])}}
console.log(bad?bad+' view(s) will 500':'✅ all '+w('views').length+' views compile')"
```

**Two EJS traps, both of which have shipped to production here:**

- **A comment ends at the FIRST `%>`.** A comment containing that delimiter — even as an *example* — ends there and spills the rest onto the page as body text. That ran on the live money page for weeks, and the comment it was inside was warning about exactly this.
- **`<%- ic('x') %>` inside a `<% %>` block does not parse.** Inside JS, `ic()` is a function call: `'<span>' + ic('lock') + '</span>'`.

`ic` is an **app** local (`server-app.js`), not a router local. It was wired to the member router first and `/lineup` and `/waivers` have their own routers — both served a 500. A test that calls `ejs.render` directly bypasses Express and must pass `ic` itself.

---

## 2. Look at the page

A screenshot catches what no assertion does. Both of these were green in every test while visibly wrong on screen:

- a card heading rendering `ICON … far left … TITLE … centred … SUB far right`, because an icon is its own flex item under `justify-content: space-between`;
- a tricolor brand rule whose middle third was `#fff` on a `#fff` page — two disconnected bars with a hole between them, in every screenshot, for months.

```bash
# boot the real app, log in as commissioner, screenshot any route
node /path/to/scratchpad/look.js /bank /scoreboard     # W=390 for phone
```

Use `chromium.launch({ executablePath: '/opt/pw-browsers/chromium', args: ['--headless','--no-sandbox'] })`.

---

## 3. Phone

Cory is on an iPhone. Three things have each been wrong here, and none is visible at desktop width:

```bash
node .../tiny_type.js         # anything under 11px (Apple's floor). Target: 0.
node .../overflow_audit.js --width 320
node .../tabbar.js            # tab labels truncated by text-overflow: ellipsis
```

- **`env(safe-area-inset-*)` is ZERO without `viewport-fit=cover`.** Five bottom-inset rules sat in the stylesheet doing nothing for months, and there was no top inset at all, so the iOS clock rendered on top of the wordmark. The insets are now `--sa-top/right/bottom/left` on `:root` **specifically so they can be tested** — an `env()` is zero in every browser you can drive. Set the variables to a real iPhone's 59/34 and measure that the chrome moves.
- **`text-overflow: ellipsis` hides its own failure.** Compare `scrollWidth` to `clientWidth`; do not eyeball it.
- **The top nav is `display: none` on phones** — the tab bar replaces it. Measuring `.navbar` at 390px returns a zero-size box, which looks exactly like the bug you are hunting.

---

## 4. Money paths — the only ones that need a real round trip

Never assert a money change from markup. Drive the real button through the real app and read the ledger afterwards.

```bash
node draft/tests/settle_up_mark_received.test.js   # the pattern to copy
node draft/tests/commissioner_self_prize_route.test.js
```

**The assertion that earns its place is NO PHANTOM CREDIT.** `applyPayment` settles what a payment pays off and writes a standalone entry only for a remainder. A change that both settles a $400 buy-in *and* appends a standalone +$400 leaves the owner reading as $400 in credit — worse than the bug being fixed, and invisible unless you count entries before and after.

Check all four, every time:

1. the debt it paid off is **settled**;
2. it carries a **date** and a **name** (the receipts are public);
3. the **entry count did not grow**;
4. it shows up in **The Receipts** for a *different* owner, not just the commissioner.

---

## 5. The suites

```bash
# the money surfaces — ~34 suites, about two minutes
for t in accounting bank_arithmetic bank_career ledger money_position money_sign \
         payment_match payment_settles_route settlement settlement_mark_paid \
         settle_up_mark_received settle_now_route; do
  printf '%-30s ' "$t"; node draft/tests/$t.test.js >/dev/null 2>&1 && echo PASS || echo FAIL
done
```

There are 488 JS suites and running all of them takes about twelve minutes. Do that once before a push that touched shared chrome (the header, `style.css`, the icon set) — a change there reaches every page, and thirteen suites broke on the icon pass alone.

**When a suite breaks on a cosmetic change, it is almost always pinning a glyph rather than the thing it is about.** Repoint it at the durable part — the class, the word, the icon name — not at the character. Two of those thirteen needed a real fix instead: a 120-character regex window sized for an emoji cannot reach past several hundred characters of inline SVG, and text that moves from literal markup into `<%= %>` becomes HTML-escaped, so `haven't` arrives as `haven&#39;t`.
