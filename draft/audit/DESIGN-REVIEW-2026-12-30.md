# Design review, 2026-12-30: the member site

**Verdict: two real problems, both fixed.** The home page was too busy, and 14 of
33 pages had text members could not read. On ten pages text also sat on the edge
of its card. Everything below was measured on the site before and after, on a
phone (390px) first and then a desktop (1440px).

| both screen sizes together | before | after |
|---|---|---|
| Text you effectively cannot see (contrast under 2:1), footer joke excluded | **604** pieces on 14 pages | **0** |
| Text below the accessibility standard (4.5:1, or 3:1 if large) | **1,904** of 11,025 | **0** of 10,945 |
| Text within 6px of its card's edge ("cut off margins") | **329** on 10 pages | **0** |
| Home page height on a phone | 5,297px | **3,924px** (26% shorter) |
| Home page height on a desktop | 3,477px | **2,573px** (26% shorter) |
| Type sizes on the home page (phone / desktop) | 21 / 25 | **7 / 7** |
| Things to tap on the home page | 37 | **31** |

Before and after, side by side, in `draft/audit/screens/`:
`design-review-2026-12-30-home-phone.png`, `-home-desktop.png`,
`-unreadable-phone.png`, `-margins-phone.png`.

## Cory's five words

| | before | now |
|---|---|---|
| **Fun** | The jokes were there, but between your score and everyone else's, and some were invisible: dispatch headlines were white on white. | Rivalry, dispatch and roast sit together after the scores, all readable. |
| **Clean** | Boxes inside boxes; text on card edges. | Rows in one card; every row has a margin. |
| **Professional** | The rivalry page's stats were unstyled text. The vault printed icon names ("chart", "scroll") as words. | Both fixed. |
| **Not too busy** | Home had three navy billboards, a five-tile money wall and a ten-row table of dashes. | One loud thing, your game. |
| **Easy to use** | On The Cup, the reigning champion's name was invisible. On owner cards, so were the name, record, win % and titles. | Readable. |

## Page by page

| page | before | now |
|---|---|---|
| **Home** | **Worst page.** Three votes announced twice; two buttons repeating the menu; an open form at rest | Overhauled |
| Matchup | Head-to-head averages and the "playing the champ" note invisible; season list on the card edge | Fixed. Still long (eight cards) |
| Scores | Good. Its live "coin flip" chip would have printed the word "flame" | Fixed |
| Races | Good idea, every row touching both edges | Fixed |
| Team | Clear. Roster table still scrolls sideways on a phone | Contrast only |
| Money, side bets | Clear; carry-over list on the edge, the "add your side" box poked out of its card | Fixed |
| Rivalry | 27 invisible pieces, unstyled stats | Fixed |
| History: owners, catalogue, records, money, amendments | 52, 169, 10, 18 and 3 invisible pieces | Fixed |
| Votes, rules, chat, pick'em, watch, trophy, draft | Clean and simple; contrast only | Fixed |

## What changed

* **Colour, at the source.** The site went from dark to light in August and about
  60 rules kept their white or pale text. Those now use the site's own colours.
  Four shared colours (red text, gold text, green, flag red) are slightly darker.
* **Margins.** One rule removes padding inside table cards because tables bring
  their own. Lists put in the same cards had none. Rows now carry a margin.
* **Home.** Order is: needs you, your game, your balance, scores, standings, the
  fun, the money, the locker room.

## What was removed from home

* The second "3 votes open" notice; Needs You already says it.
* The two large navigation buttons. Each is now one line under the card it continues.
* The buy-in, pot and weekly-high tiles. All three numbers are still in the cards below.
* The rows of dashes for owners who have won nothing: now "Still at zero: Bates, Sam".
* The open contact form and the install instructions, each folded to one line.
* All but the newest three weekly winners, folded behind a tap.
* Team names in the phone standings (the owner's name stays; desktop keeps both).

Added: one line under the scoreboard card, one under the standings card.

## Decision filed, not shipped

**Should members see the advice on the playoff-odds tile?** When its data file
exists, the tile tells each member how to play it, for example "On the bubble.
Play for points, not for safety." That reads as a tool, and the access rule says
members get results, never tools. It has never shown: `public/season_forward_live.json`
is not in the repo and nothing scheduled writes it. **Recommendation: show the
percentage and drop the advice line.** Default: nothing changes while the file is
absent. I kept the tile in its old place above the scores, because moving it would
change what a decision surface shows first.

## Limits

* Measured on the test season (week 8, live Sunday), plus a late-season version of
  home with prizes paid. Playoff weeks and the off-season were not captured.
* Trash-talk names got the same fix as chat names, but only chat was seen rendered.
* The rivalry banner was measured in the one style live that week.
* The war room is untouched: identical on every measurement. The lineup, waiver and
  analyzer pages pick up the darker colours only; nothing on them moved.
* This was the first review across all five words, but not the first look at the
  site: `member_site_design_pass_2026-08-16.md` and `OWNER-SITE-REDESIGN-2026-08-23.md`
  came first, and their page order was followed.

* Merging this turns two loop tests red until they are changed: they assume no design
  review exists. The one-line fix is in register 582.

**To repeat it:** `node draft/audit/design_review_capture.js <tag> <folder>`, about
30 seconds. It runs the existing screenshot harness and fails if its own planted
bad examples are not caught.
