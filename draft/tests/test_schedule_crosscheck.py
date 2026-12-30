"""The schedule cross-check must be able to go red (known positive), stay green
on agreement (known negative) and refuse to call a broken join clean."""
import json
import subprocess
import sys
from pathlib import Path

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "runs a schedule comparison on fixtures it writes itself; it reads no board "
    "artifact and nothing it can say makes a player row wrong."
)

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "draft" / "tools" / "schedule_crosscheck.py"
HEAD = "season,game_type,week,gameday,gametime,home_team,away_team\n"


def _run(tmp_path, committed_utc, csv_row, now="2026-12-30T12:00:00+00:00"):
    sched = tmp_path / "s.json"
    sched.write_text(json.dumps({"rows": [
        # an agreeing anchor game, plus the game under test
        {"week": 17, "home": "BAL", "away": "PIT", "date": "2027-01-03T18:00:00.000Z"},
        {"week": 17, "home": "JAX", "away": "WSH", "date": committed_utc},
    ]}))
    games = tmp_path / "g.csv"
    games.write_text(HEAD + "2026,REG,17,2027-01-03,13:00,BAL,PIT\n" + csv_row)
    return subprocess.run([sys.executable, str(TOOL), "--schedule", str(sched),
                           "--csv", str(games), "--now", now],
                          capture_output=True, text=True)


def test_known_positive_a_saturday_game_stored_as_sunday_tbd(tmp_path):
    r = _run(tmp_path, "2027-01-03T05:00:00.000Z",
             "2026,REG,17,2027-01-02,16:30,JAX,WAS\n")
    assert r.returncode == 1, r.stdout
    assert "DIFFERS wk17 WSH at JAX" in r.stdout


def test_known_negative_same_kickoff_in_two_spellings(tmp_path):
    r = _run(tmp_path, "2027-01-02T21:30:00.000Z",
             "2026,REG,17,2027-01-02,16:30,JAX,WAS\n")
    assert r.returncode == 0, r.stdout


def test_an_old_disagreement_is_not_an_alarm(tmp_path):
    r = _run(tmp_path, "2027-01-03T05:00:00.000Z",
             "2026,REG,17,2027-01-02,16:30,JAX,WAS\n",
             now="2027-02-01T00:00:00+00:00")
    assert r.returncode == 0, r.stdout


def test_a_broken_join_is_not_a_clean_result(tmp_path):
    r = _run(tmp_path, "2027-01-02T21:30:00.000Z",
             "2026,REG,17,2027-01-02,16:30,JAC,WAS\n")
    assert r.returncode == 2, r.stdout
