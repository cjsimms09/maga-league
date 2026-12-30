#!/usr/bin/env python3
# TERRITORY: A
"""WHAT THIS REPO ALREADY KNOWS ABOUT THE THING YOU ARE ABOUT TO WORK ON.

⛔ THIS IS THE GAP THAT MADE A HUMAN NECESSARY. On the first dispatch
(2026-12-30) two of four prompts needed hand-patching before they were safe to
send, and both patches were facts the repo already held:

  · **D8** was told "the `season_projections` fallback is recorded DEAD". True —
    and `register 478` says CBS and ESPN did not break, they stopped serving
    SEASON totals on 2026-08-20 and serve WEEKLY rows instead. Without that, a
    sonnet agent re-requests season totals, gets 0 rows, and reports the outage
    that is not an outage.
  · **F11** was told to beat "the props arm". The generator did not know that
    the props arm already beat the live champion at all four positions in two
    backtests (registers 463, 471), so an agent could have graded against the
    champion and declared victory over the wrong baseline.

Both were caught by a person reading the prompt. **That person is the thing
this loop exists to remove**, so the fix is not "read the prompts more
carefully" — it is to give the generator the same lookup the person did.

── WHY A GREP AND NOT A MODEL ────────────────────────────────────────────────

Because the failure is not subtle. Both misses were a substring away: `register
478` contains the word `season_projections`' components, and the props rows
contain `props`. This repo's own rule 3i is *grep before asserting an
absence*, and the corollary is **grep before asserting a premise**. A node does
not need the register summarised; it needs the three rows that mention its
subject, verbatim, with their ids so it can read them in full.

⚠️ IT RETURNS ROWS, NEVER CONCLUSIONS. A matched row is evidence to check, not
a fact to believe — several hundred rows in this register are themselves wrong,
superseded, or retracted, and five "does not exist" claims have been retracted
for want of a grep. The prompt wording says so, because a node that trusts a
matched row has swapped one unchecked premise for another.
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]

#: Where institutional memory actually lives. Ordered by how load-bearing it is.
SOURCES = (
    ("register", ROOT / "DEFECT-REGISTER.md", r"^\|\s*(\d+)\s*\|"),
    ("ledger", ROOT / "PREDICTION-LEDGER.md", r"^\|\s*(P\d+)\s*\|"),
    ("what-stuck", ROOT / "WHAT-STUCK.md", r"^###\s*(\d+)\."),
)

#: Rows this long are usually a whole essay; quote the head so a prompt stays
#: readable. The node is given the id and can read the rest.
QUOTE_CHARS = 320
MAX_HITS = 3

#: ⚠️ A term that matches a large share of the file is not a pointer, it is
#: noise. The first version hand-listed those words and it FAILED ITS OWN
#: CONTROL: `subject` is in 18 register rows (3.4%) and was not on the list, so
#: a known-negative of pure-looking nonsense returned hits. A hand-list cannot
#: be completed by guessing — so rarity is MEASURED against the file instead
#: (see `_df`), and this list is now only the words too common to be worth
#: counting at all.
_TOO_COMMON = {
    "board", "model", "data", "week", "weekly", "season", "player", "players",
    "draft", "value", "score", "number", "row", "rows", "file", "test", "tests",
    "the", "and", "for", "with", "from", "that", "this", "was", "not", "its",
    "source", "status", "workflow", "fallback", "primary", "open", "closed",
}


def terms(*texts: str) -> list[str]:
    """Searchable terms out of a node's title and subject.

    Keeps identifiers (`season_projections`, `nfl_schedule_2026.json`) whole,
    because those are what actually locate a row.

    ⚠️ AND IT KEEPS SHORT UPPERCASE ONES. The first version required 4+
    characters and silently dropped `CBS` — the single most load-bearing term
    in the very example that motivated this module, which is why its
    known-positive failed. `QB`, `TE`, `ADP`, `WR`, `DST` and `SD` are all
    three characters or fewer and all name things here.
    """
    found: list[str] = []
    for text in texts:
        if not text:
            continue
        #: short ALL-CAPS identifiers, before lowercasing loses the signal that
        #: they are identifiers at all
        for tok in re.findall(r"\b[A-Z]{2,4}\b", text):
            t = tok.lower()
            if t not in _TOO_COMMON and t not in found:
                found.append(t)
        #: snake_case names, file names, and ordinary words of 4+
        for tok in re.findall(r"[A-Za-z0-9_]+\.[a-z]{2,4}|[a-z]+_[a-z_]+|\w{4,}",
                              text):
            t = tok.lower()
            if t in _TOO_COMMON or t in found:
                continue
            found.append(t)
    return found


#: How common a term may be before it stops being a pointer. Measured, not
#: guessed: `espn` is in 5.3% of register rows and `ffanalytics` in 3.8%, and
#: both are real pointers — so the ceiling sits above those and well below the
#: fifth-of-the-file words. A term over it is dropped rather than down-weighted,
#: because at that frequency it only displaces better hits.
DF_CEILING = 0.12


def _df(term: str, rows: list[str]) -> float:
    return sum(1 for r in rows if term in r) / max(len(rows), 1)


def lookup(*texts: str, limit: int = MAX_HITS) -> list[dict]:
    """Rows in the register, ledger and WHAT-STUCK that mention these terms.

    Scored by how many distinct terms a row matches, so a row naming both the
    class and its symptom outranks one that happens to contain a common word.
    """
    want = terms(*texts)
    if not want:
        return []

    #: gather the rows once, so rarity is measured against the real corpus
    corpus: list[tuple[str, str, str]] = []   # (kind, id, lowered line)
    for kind, path, id_re in SOURCES:
        if not path.exists():
            continue
        for line in path.read_text(errors="replace").splitlines():
            m = re.match(id_re, line)
            if m:
                corpus.append((kind, m.group(1), line))
    if not corpus:
        return []
    lows = [c[2].lower() for c in corpus]

    #: ⚠️ SCORE BY RARITY, NOT BY COUNT. Counting matches let a row matching one
    #: common word tie with a row matching the subject's own identifier, and the
    #: tie broke alphabetically — which is how the known-positive came back with
    #: registers 100/197/203 instead of the 478 a human had to patch in.
    weights = {t: 1.0 / max(_df(t, lows), 1e-6) for t in want}
    want = [t for t in want if _df(t, lows) <= DF_CEILING]
    if not want:
        return []

    hits: list[dict] = []
    for (kind, rid, line), low in zip(corpus, lows):
        matched = [t for t in want if t in low]
        if not matched:
            continue
        hits.append({
            "kind": kind, "id": rid,
            "matched": sorted(matched, key=lambda t: -weights[t]),
            "score": round(sum(weights[t] for t in matched), 2),
            "quote": re.sub(r"\s+", " ", line)[:QUOTE_CHARS],
        })
    hits.sort(key=lambda h: (-h["score"], h["kind"]))
    #: one row per id, highest score first
    seen, out = set(), []
    for h in hits:
        key = (h["kind"], h["id"])
        if key in seen:
            continue
        seen.add(key)
        out.append(h)
        if len(out) >= limit:
            break
    return out


def block(*texts: str, limit: int = MAX_HITS) -> str:
    """The paragraph that goes into a node's prompt. Empty when nothing matched —
    a heading over zero rows reads as 'the repo knows nothing', which is a
    stronger claim than a grep can make."""
    hits = lookup(*texts, limit=limit)
    if not hits:
        return ""
    lines = [
        "WHAT THIS REPO ALREADY KNOWS ABOUT THIS — READ THESE BEFORE YOU START.",
        "Two of the first four prompts ever dispatched here needed a human to "
        "patch in a fact the repo already held (register 478: CBS and ESPN did "
        "not break, they switched from season totals to weekly rows — an agent "
        "without it re-requests season totals and reports an outage that is not "
        "one). These rows mention your subject:",
    ]
    for h in hits:
        lines.append(f"  · [{h['kind']} {h['id']}] (matched: "
                     f"{', '.join(h['matched'][:4])})\n      {h['quote']}")
    lines.append(
        "⚠️ THESE ARE ROWS TO CHECK, NOT FACTS TO BELIEVE. Several hundred rows "
        "in this register are wrong, superseded or retracted, and five "
        "'does not exist' claims here have been retracted for want of a grep. "
        "Read the row in full before you rely on it — and if it contradicts "
        "your node's premise, THAT is your finding.")
    return "\n".join(lines)


def controls() -> list[tuple[bool, str]]:
    """Known-positives whose answers were established by hand, plus the
    known-negative Rule 3e requires."""
    out = []

    #: ① THE ONE THAT MOTIVATED THE MODULE. A human had to patch register 478
    #: into D8's prompt; the search must find it unaided.
    hits = lookup("season_projections: its fallback is recorded DEAD",
                  "ffanalytics multi-source CBS/ESPN/FFToday 0 rows", limit=6)
    ids = {h["id"] for h in hits if h["kind"] == "register"}
    out.append((bool(ids & {"478", "442"}),
                f"KNOWN POSITIVE — the season_projections node finds the rows a "
                f"human had to patch in (got register {sorted(ids)[:4]})"))

    #: ② a term that is a real identifier must locate its own row
    hits = lookup("nfl_schedule_2026.json week 17 kickoffs", limit=6)
    out.append((any("574" == h["id"] for h in hits),
                "KNOWN POSITIVE — the schedule node finds register 574, the "
                "wrong week-17 kickoffs"))

    #: ③ KNOWN NEGATIVE — nonsense must return nothing. Without this the module
    #: could be matching everything and still look like it works.
    out.append((lookup("zzzqqxx frobnicate wibblethorp") == [],
                "KNOWN NEGATIVE — a subject nobody has written about returns no "
                "rows rather than the top of the file"))

    #: ④ and the common-word guard, because one term matching 200 rows would
    #: push every real hit off the list
    out.append(("board" not in terms("the board value score for this week"),
                "the common-word guard drops vocabulary that matches a fifth "
                "of the register"))

    #: ⑤ an empty match must produce an EMPTY block, not a heading over nothing
    out.append((block("zzzqqxx frobnicate wibblethorp") == "",
                "no matches produces no block — a heading over zero rows reads "
                "as 'the repo knows nothing', a stronger claim than a grep can "
                "make"))
    return out


def main() -> int:
    ok = True
    for passed, why in controls():
        print(("  ✅ " if passed else "  ❌ ") + why)
        ok &= passed
    print("\ncontrols:", "all green" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
