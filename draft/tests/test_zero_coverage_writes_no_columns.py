# TERRITORY: A
"""A SOURCE THAT COVERS NOBODY GETS NO COLUMNS — not the blend's, wearing its name.

⛔ THE DEFECT, measured 2026-12-24, and it is register 566 one level downstream.

`alt_source_rankings.compute_for_source` prices a shadow board by one source's
projection and falls back to the BLEND'S `proj_mean` where that source has no
number:

    sp["proj_mean"] = raw if covered else p.get("proj_mean", 0)

Per player that is a deliberate design — it lets the war-room toggle rank a full
board where one source is thin. But when a source covers **zero** players, every
suffixed column it writes is the blend's own numbers under that source's name:
`vorp_sleeper` equal to `vorp`, `tier_sleeper` equal to `tier`, across all 806
rows.

HOW IT SURFACED. It was invisible while `proj_sleeper` was FABRICATED — the
FantasyPros block stamped the column from `projections._rank_fallback`'s ADP
decay, so `covered` was true for 519 players and the shadow board had
real-looking input (register 566). The moment that fabrication was removed,
Sleeper covered nobody and `test_constant_multiple_sweep` flagged EIGHT
`_sleeper` fields as rescaled copies of the blend — correctly, and within one
board build.

`covered_<key>` was always written `False`, so the honesty existed one field
over. Anything reading `vorp_sleeper` without checking it got the blend.

THE RULE: zero coverage writes no derived column, writes `covered_<key> =
False`, and says so in the diagnostic. Partial coverage is untouched — the
per-player fallback stays, because that is what makes the toggle usable.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

GATE_SCOPE = "board"

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft" / "tools"))
sys.path.insert(0, str(ROOT / "draft"))

import alt_source_rankings as A  # noqa: E402

CFG = json.loads((ROOT / "draft" / "config" / "league_config.json").read_text())
DERIVED = set(A.DERIVED_FIELDS)


def _rows(n: int, field: str, n_covered: int) -> list[dict]:
    return [{"player_id": str(i), "name": f"P{i}", "position": "WR",
             "proj_mean": 200.0 - i, "adjusted_adp": float(i + 1),
             field: (150.0 - i) if i < n_covered else None}
            for i in range(n)]


def _derived_cols(row: dict, key: str) -> list[str]:
    tail = "_" + key
    return sorted(k for k in row
                  if k.endswith(tail) and k[: -len(tail)] in DERIVED)


def test_ZERO_COVERAGE_WRITES_NO_DERIVED_COLUMN():
    """The rule. A column here would be the blend's number under another name."""
    rows = _rows(12, "proj_sleeper", 0)
    diag = A.apply_alt_sources({"players": rows}, CFG)
    assert diag["sleeper"]["covered"] == 0
    assert _derived_cols(rows[0], "sleeper") == [], (
        "derived columns were written for a source covering nobody — every "
        "value is the blend's `proj_mean` wearing this source's suffix"
    )


def test_and_it_still_says_the_source_covers_nobody():
    """Silence is not the same as absence. The flag and the note both stay."""
    rows = _rows(12, "proj_sleeper", 0)
    diag = A.apply_alt_sources({"players": rows}, CFG)
    assert rows[0].get("covered_sleeper") is False
    assert diag["sleeper"].get("skipped"), (
        "the diagnostic does not record WHY the columns are missing, so a "
        "reader cannot tell a skip from a build that lost them"
    )


def test_KNOWN_POSITIVE_partial_coverage_still_writes_everything(
):
    """Rule 3f. The per-player fallback is deliberate and must not be collateral.

    Without this arm, deleting the whole feature would pass the test above.
    """
    rows = _rows(12, "proj_sleeper", 3)
    diag = A.apply_alt_sources({"players": rows}, CFG)
    assert diag["sleeper"]["covered"] == 3
    cols = _derived_cols(rows[0], "sleeper")
    assert len(cols) == len(DERIVED), (
        f"partial coverage lost derived columns: got {cols}, expected all of "
        f"{sorted(DERIVED)}"
    )
    assert not diag["sleeper"].get("skipped")


def test_KNOWN_POSITIVE_full_coverage_is_untouched():
    rows = _rows(12, "proj_sleeper", 12)
    diag = A.apply_alt_sources({"players": rows}, CFG)
    assert diag["sleeper"]["covered"] == 12
    assert len(_derived_cols(rows[0], "sleeper")) == len(DERIVED)


#: ⚠️ NO LIVE-BOARD ARM HERE, ON PURPOSE (A, 2026-12-24). The first version
#: read `public/draft_data.json` and asserted the rule over it. Two things make
#: that wrong: (1) `draft-data.yml` applies `alt_source_rankings.py` at line
#: 1051 and the acceptance gate is at line 467, so the gate can never see a
#: board this rule has touched and the arm refused every build for a step that
#: had not run yet; (2) making it ADVISORY to compensate is refused by
#: `gate_triage.advisory_is_still_honest()` in its own words — "READS THE BOARD
#: (draft_data.json) — it must not be advisory; a board-reading test has to be
#: able to refuse" — which is exactly the rule that stops a board defect being
#: classified as hygiene.
#:
#: The board-level symptom already has a BLOCKING guard that caught this within
#: one build: `test_constant_multiple_sweep.py` flagged the eight `_sleeper`
#: fields as rescaled copies of the blend. This file guards the rule at its
#: SOURCE, on fixtures, where it belongs.
