"""A SOURCE ROW MUST NOT BIND TO A PLAYER AT A DIFFERENT POSITION (A, 2026-12-22).

`draft/adp.py:match_player` walks a ladder: exact name, then initials, then the
DEF special case. Its `pick()` helper disambiguates by POSITION first, with a
comment saying so — but only when there was more than one candidate. With
exactly one it returned that candidate unconditionally.

WHAT THAT COST, measured, not hypothesised. Draft Sharks writes Caleb Williams
as "C Williams", QB, CHI, ds_proj 324. The initials key `cwilliams` had exactly
one Sleeper candidate: CJ Williams, a wide receiver with ADP 950 whom nobody
drafts. The artifact recorded `match_method: "initials"` and a 324-point WR
appeared at the top of the war room's WR list at every one of Cory's twelve
picks — and because an ADP-950 player survives to the next pick in every
simulated room, the WR column's headline VONA read **0.0 at eleven of eleven
picks**, while the per-source breakdown beside it read 10 to 44. One string,
one position, the whole WR column's top-line number.

This is the failure draft_ready.js already calls "an id that resolves to a
different man is the worst version of this failure" — it had a gate for the
KEEPER crosswalk and none for the projection crosswalk.

THE KNOWN NEGATIVES COME FIRST on purpose: a guard that refuses everything
would also make the bad bind go away.
"""
from __future__ import annotations

# ⚠️ I FIRST DECLARED THIS "advisory" AND THE GATE REFUSED IT, CORRECTLY.
# The reason I wrote said it "reads no board file", and the last test in this
# module reads public/draft_data.json — which is exactly what gate_triage's
# BOARD_MARKERS check looks for. A test that reads the board can refuse a
# publish for a board reason, so it does not get to call itself advisory, and
# the guard would not take my word for it. It is right on the substance too:
# a projection row bound to a player at a different position is a WRONG NUMBER
# ON THE BOARD, which is the one thing the publish gate exists to stop.
GATE_SCOPE = "board"

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft"))

import adp  # noqa: E402


def _index(rows):
    """Build the matcher's index out of Sleeper-shaped rows."""
    players = {
        r["id"]: {
            "full_name": r["name"],
            "position": r["pos"],
            "team": r.get("team"),
            "search_rank": r.get("rank"),
        }
        for r in rows
    }
    return adp.build_index(players)


SLEEPER = [
    {"id": "13554", "name": "CJ Williams", "pos": "WR", "team": "SEA", "rank": 900},
    {"id": "4034", "name": "Patrick Mahomes", "pos": "QB", "team": "KC", "rank": 10},
    {"id": "9999", "name": "Taylor Smith", "pos": "TE", "team": "NYJ", "rank": 300},
]


def test_the_real_bind_is_refused():
    """THE CASE ITSELF, with the exact strings the artifact carried."""
    idx = _index(SLEEPER)
    pid, method = adp.match_player(
        {"name": "C Williams", "position": "QB", "team": "CHI"}, idx)
    assert pid is None, (
        f"a QB bound to {pid} ({method}) — CJ Williams is a WR, and this is how "
        "a 324-point receiver reached the war room")


def test_KNOWN_NEGATIVE_the_guard_does_not_refuse_everything():
    """If it did, the arm above would pass for the wrong reason."""
    idx = _index(SLEEPER)
    pid, method = adp.match_player(
        {"name": "Patrick Mahomes", "position": "QB", "team": "KC"}, idx)
    assert pid == "4034", f"an exact, same-position match was lost: {pid} {method}"


def test_KNOWN_NEGATIVE_an_initials_match_at_the_SAME_position_still_works():
    """The initials path is weak, not abolished. This is what it is FOR."""
    idx = _index(SLEEPER)
    pid, method = adp.match_player(
        {"name": "C Williams", "position": "WR", "team": "SEA"}, idx)
    assert pid == "13554", f"a correct initials match was refused: {pid} {method}"
    assert "initials" in method, method


def test_a_FULL_NAME_match_survives_a_position_disagreement_but_SAYS_SO():
    """Sources really do disagree about TE/WR. A full name is strong evidence,
    so the row is kept — and stamped, so it is greppable rather than silent."""
    idx = _index(SLEEPER)
    pid, method = adp.match_player(
        {"name": "Taylor Smith", "position": "WR", "team": "NYJ"}, idx)
    assert pid == "9999", f"a full-name match was dropped: {pid} {method}"
    assert "pos-disagrees" in method, (
        f"kept, but silently — the method must record it: {method!r}")


def test_a_row_with_NO_position_is_not_refused():
    """Absence of a position is not a disagreement. Refusing here would quietly
    drop every source that omits the field."""
    idx = _index(SLEEPER)
    pid, _ = adp.match_player({"name": "C Williams", "team": "SEA"}, idx)
    assert pid == "13554"


def test_THE_LIVE_DRAFT_SHARKS_FILE_has_no_cross_position_bind():
    """The artifact on disk, not a fixture. This is the arm that was red."""
    ds_path = ROOT / "draft" / "data" / "draftsharks_projections_2026.json"
    board_path = ROOT / "public" / "draft_data.json"
    if not ds_path.exists() or not board_path.exists():
        import pytest
        pytest.skip("no committed Draft Sharks file or board to check")

    ds = json.loads(ds_path.read_text())
    board_doc = json.loads(board_path.read_text())
    board = {}
    for p in (board_doc.get("players") or []) + (board_doc.get("kept_players") or []):
        board[str(p.get("player_id"))] = p

    checked, bad = 0, []
    for row in ds.get("players") or []:
        sid = row.get("sleeper_id")
        if sid is None:
            continue
        b = board.get(str(sid))
        if not b or not b.get("position") or not row.get("position"):
            continue
        checked += 1
        if str(b["position"]) != str(row["position"]):
            bad.append(
                f"{row.get('name')} ({row['position']}, {row.get('ds_proj')} pts) "
                f"-> {b.get('name')} ({b['position']}) via {row.get('match_method')}")

    # CONTROL: an empty comparison would pass this trivially.
    assert checked > 100, (
        f"only {checked} Draft Sharks rows resolved to a board row — the check "
        "below would be vacuous, so the join itself is the finding")
    assert not bad, (
        f"{len(bad)} Draft Sharks row(s) point at a board player of a DIFFERENT "
        f"position:\n  " + "\n  ".join(bad[:8]))
