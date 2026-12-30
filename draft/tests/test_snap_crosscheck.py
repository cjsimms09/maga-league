"""snap_crosscheck: the control has to be able to fail (Rule 3e)."""
import json
import sys
from pathlib import Path

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = "A second-source cross-check for snap counts; no board row reads it."

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft" / "tools"))
import snap_crosscheck as sc  # noqa: E402

WEEKS = json.loads((ROOT / "draft" / "backtest" / "snap_counts_2025.json").read_text())["weeks"]


def test_identical_weeks_agree():
    r = sc.compare(WEEKS["1"], WEEKS["1"])
    assert sc.verdict(r) == 0 and r["agree_share"] == 1.0, r


def test_a_shifted_week_disagrees():
    """Week 2's numbers under week 1's label: the mislabelled-week failure."""
    assert sc.verdict(sc.compare(WEEKS["1"], WEEKS["2"])) == 1


def test_a_truncated_second_source_disagrees_and_an_empty_one_is_not_clean():
    half = dict(list(WEEKS["1"].items())[::2])
    assert sc.verdict(sc.compare(WEEKS["1"], half)) == 1
    assert sc.verdict(sc.compare(WEEKS["1"], {})) == 2


def test_sleeper_payload_takes_the_primary_shape_and_absent_stays_absent():
    got = sc.sleeper_rows({"1": {"off_snp": 30.0, "tm_off_snp": 60.0}, "2": {"gp": 1.0}})
    assert got == {"1": {"snaps": 30.0, "pct": 0.5}}


def test_committed_sleeper_season_rows_match_nflverse_weeks_1_to_17():
    """REAL ROWS, two providers. 2025: every offensive player in the committed
    Sleeper sample equals the nflverse sum over weeks 1-17 (not 1-18)."""
    doc = json.loads((ROOT / "draft" / "audit" / "rule12_statlines.json").read_text())
    pairs = {}
    for sid, p in doc["players"].items():
        snp = (p.get("prior_season_row") or {}).get("off_snp")
        if snp is not None:
            pairs[sid] = (snp, sum(v[sid]["snaps"] for k, v in WEEKS.items()
                                   if int(k) <= 17 and sid in v))
    assert len(pairs) == 9 and all(a == b for a, b in pairs.values()), pairs
