# TERRITORY: A
"""A TEST MUST NOT REASON ABOUT "NOW" FROM A DATE SOMEBODY TYPED.

⛔ THE FAILURE THIS CLOSES. The acceptance gate blocks the player board on any
untriaged suite failure, and in December 2026 twenty blocking failures held the
artifact shut from 09-10. **Three of the four root causes were assertions about
the CALENDAR, not about the board:**

    a fixture pinned `season_start = '2026-09-10'` and asserted that "week 9 is
      months away" — true in August, false from November
    another asserted `== 3` completed seasons — true until a fourth was played
    a third demanded the word "behind" in a drift message that had been split
      into three separate messages fifteen months earlier

Each was found and fixed one at a time over three months. Nothing in the repo
made the question "will this assertion still be true next season?" get asked
when the test was WRITTEN.

── WHAT THIS CATCHES, AND WHY IT IS NARROW ───────────────────────────────────

A literal date in a test is almost always CORRECT: a synthetic store's rows
carry dates, and pinning them is what makes a fixture reproducible. A sweep for
literal dates finds 66 files and says nothing — that version of this probe was
written first and its count was worthless.

The dangerous shape is specific: **a hand-typed date and a call to the real
clock inside the same test.** That is a test whose verdict depends on the day it
runs. It passes in August, it fails in November, and it fails looking exactly
like a defect in the thing under test.

── THE PROBE'S OWN CONTROLS, WHICH ARE NOT OPTIONAL ──────────────────────────

⚠️ THE SECOND VERSION OF THIS PROBE RETURNED A CLEAN NULL AND WAS BROKEN. It
matched a literal and a clock call on the SAME LINE, found two benign hits, and
reported "nothing to fix" — while the actual December bug spans two lines:

    season_start = '2026-09-10'
    assert dt.date.today() < dt.date.fromisoformat(season_start)

Run against a synthetic reproduction of that exact bug it found NOTHING. A null
from a probe that cannot see the thing is Rule 3e, and this one read as a clean
bill of health. So the scan is per-BLOCK, and `test_THE_PROBE_FINDS_THE_BUG...`
below rebuilds the December failure and the benign fixture beside it. If the
known-positive stops firing, this file fails rather than reporting zero.

── THE CURRENT STATE, measured 2026-12-24 ────────────────────────────────────

959 test files, 6 blocks where a pinned date meets the clock, and all six are
benign on inspection: five stamp a cache with `Date.now()` (not a calendar
comparison) and the sixth is `test_proj_series_completeness.py`'s own fail-arm,
where the literals are fixture rows and the clock is used only for relative
arithmetic. They are listed in `ALLOWED` with that reasoning. The December
instances are fixed and no new one exists — which is why this guard is a
RATCHET, not a cleanup.
"""
from __future__ import annotations

import pathlib
import re
import tempfile
import textwrap

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "a property of the test suite's own authoring, not of the artifact: it "
    "scans draft/tests for assertions whose verdict depends on the day they "
    "run. No player row on the wire can be wrong because a new test mixed a "
    "pinned date with the clock, and holding the Tuesday publish shut over it "
    "would spend the alarm a real board defect needs — which is precisely the "
    "harm the calendar assertions it hunts actually caused."
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
TESTS = ROOT / "draft" / "tests"

LIT = re.compile(r"['\"](20\d\d-\d\d-\d\d)['\"]")
CLOCK = re.compile(
    r"\b(date\.today\(\)|datetime\.now\(|datetime\.utcnow\(|Date\.now\(\)|time\.time\(\))")
DEF = re.compile(r"^\s*(def |it\(|test\(|describe\(|function |const \w+\s*=\s*\()")
COMMENT = re.compile(r"^\s*(#|//|\*|/\*)")

#: Reviewed on 2026-12-24 and kept. Each entry states why the mix is harmless.
#: Adding a name here is a claim somebody has to defend, the same way
#: gate_triage.ADVISORY works.
ALLOWED = {
    "draft_banner.test.js":
        "computes a future date ON PURPOSE (Date.now() + 30 days) to drive the "
        "pre-draft banner, and compares it to a fixture — the clock is the "
        "INPUT being varied, not a hidden premise.",
    "member_site_surface.test.js":
        "`fetched_at: Date.now()` stamps a cache entry so the app treats it as "
        "fresh. It is never compared to the pinned date.",
    "pickem_copy.test.js":
        "same cache stamp as member_site_surface; the pinned date is league "
        "fixture data.",
    "pickem_vs_model.test.js":
        "same cache stamp; the 2020-01-01 literal is a deliberately ancient "
        "fixture row.",
    "sidebet_card_grammar.test.js":
        "same cache stamp; the pinned date is league fixture data.",
    "pickem.test.js":
        "sets `cfg.season_start = '2099-09-10'`, a far-future SENTINEL so the "
        "app treats the season as not yet started. That is the CORRECT shape — "
        "the December bug was the same assignment with a REAL date (2026-09-10), "
        "which stopped being in the future. A sentinel beyond any clock cannot.",
    "test_proj_series_completeness.py":
        "its FAIL ARM builds a synthetic gap from pinned dates and uses the "
        "clock only for RELATIVE arithmetic (today minus 30 days vs today minus "
        "2), so no assertion turns on what today is. The freshness check above "
        "it reads the clock but pins no date.",
}


def _blocks(text: str):
    """Yield (start_line, body_lines) per definition-delimited block."""
    lines = text.split("\n")
    block, start = [], 1
    for i, ln in enumerate(lines, 1):
        if DEF.match(ln) and block:
            yield start, block
            block, start = [ln], i
        else:
            block.append(ln)
    if block:
        yield start, block


def scan(tests_dir: pathlib.Path) -> list:
    out = []
    files = sorted(list(tests_dir.glob("test_*.py")) + list(tests_dir.glob("*.test.js")))
    for f in files:
        #: EXCLUDE THIS FILE. Its docstring quotes the December bug verbatim and
        #: its known-positive arm builds that bug on purpose, so a guard that
        #: scans itself reports itself — which on the first run it did, three
        #: times over. A self-exclusion is normally a smell; here the file IS
        #: the specimen jar.
        if f.name == pathlib.Path(__file__).name:
            continue
        for start, block in _blocks(f.read_text(errors="replace")):
            body = "\n".join(l for l in block if not COMMENT.match(l))
            if LIT.search(body) and CLOCK.search(body):
                out.append((f.name, start,
                            sorted({m.group(1) for m in LIT.finditer(body)})))
    return out


def test_THE_PROBE_FINDS_THE_BUG_IT_WAS_WRITTEN_FOR():
    """Rule 3f, and the reason this file exists in this shape.

    Rebuilds the December failure and a benign fixture beside it. The
    same-line version of this probe returned ZERO on the positive case and read
    as a clean pass, so without this arm the guard below is a statement that has
    only ever been shown to agree with itself.
    """
    with tempfile.TemporaryDirectory() as d:
        t = pathlib.Path(d)
        (t / "test_known_positive.py").write_text(textwrap.dedent("""
            import datetime as dt
            def test_week_9_is_months_away():
                season_start = '2026-09-10'
                assert dt.date.today() < dt.date.fromisoformat(season_start)
        """))
        (t / "test_known_negative.py").write_text(textwrap.dedent("""
            def test_a_fixture_date_is_fine():
                rows = [{"date": "2026-09-10"}, {"date": "2026-09-17"}]
                assert len(rows) == 2
        """))
        found = {name for name, _s, _l in scan(t)}
    assert "test_known_positive.py" in found, (
        "the probe does NOT detect a pinned season_start compared to "
        "date.today() two lines later — which is the exact shape that held the "
        "board shut. Any zero it reports is meaningless until this passes."
    )
    assert "test_known_negative.py" not in found, (
        "the probe flags a plain fixture date, so the real hits would be buried "
        "in the 66 false ones the first version produced"
    )


def test_NO_NEW_TEST_REASONS_ABOUT_NOW_FROM_A_LITERAL():
    """The ratchet. Six known-benign blocks are allowed by name; a seventh is new."""
    hits = scan(TESTS)
    new = [(n, s, l) for n, s, l in hits if n not in ALLOWED]
    assert not new, (
        "a test mixes a hand-typed date with the real clock, so its verdict "
        "depends on the day it runs:\n" +
        "\n".join(f"  {n}:{s}  dates {l}" for n, s, l in new) +
        "\n\nCompute the date from the data or from a parameter, or — if the "
        "mix is genuinely harmless — add the file to ALLOWED in this file with "
        "the reason, the way gate_triage.ADVISORY works."
    )


def test_the_allowlist_does_not_rot():
    """An allowlist entry whose file no longer mixes the two is stale.

    `gate_triage` learned this once already: an allowlist is exactly the thing
    that accumulates dead names, and a dead name is a reviewed exception nobody
    reviewed.
    """
    mixing = {n for n, _s, _l in scan(TESTS)}
    missing = sorted(n for n in ALLOWED if not (TESTS / n).exists())
    assert not missing, f"ALLOWED names file(s) that no longer exist: {missing}"
    stale = sorted(n for n in ALLOWED if n not in mixing)
    assert not stale, (
        f"ALLOWED still excuses {stale}, which no longer mixes a literal date "
        "with the clock — remove the entry so the list keeps meaning something"
    )
