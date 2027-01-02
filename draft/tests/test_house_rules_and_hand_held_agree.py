"""Two registries hold "what Sleeper does not hold". Neither may drift.

Register 560. `league_config.house_rules` holds three facts; `sleeper_settings_
registry._hand_held` holds seven, including those three. CLAUDE.md tells every
session that *"a league rule belongs in `league_config.house_rules` the first
time anyone learns it"* — so a session hunting the buy-in or the payout split
looks there, finds nothing, and re-derives it. **That is exactly how register 560
happened: the draft order was not on the `_hand_held` list, three sessions
re-derived it, and one nearly wrote it backwards from a single data point.**

Neither file is wrong and this does not merge them. It fails when a fact Sleeper
does not hold is in NEITHER place, or when the two DISAGREE about one they share.
"""
from __future__ import annotations

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "league rule bookkeeping: it compares two config files to each other and "
    "reads no player data, so it cannot make a board row wrong."
)

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "draft" / "config" / "league_config.json"
REG = ROOT / "draft" / "config" / "sleeper_settings_registry.json"


def _public(d):
    return {k: v for k, v in (d or {}).items() if not k.startswith("_")}


def _hand_held():
    return _public(json.loads(REG.read_text()).get("_hand_held"))


def _house_rules():
    return _public(json.loads(CFG.read_text()).get("house_rules"))


def test_KNOWN_POSITIVE_both_registries_are_non_empty():
    """Rule 3e: if either read comes back empty every assertion below passes."""
    assert len(_hand_held()) >= 5, f"_hand_held has {len(_hand_held())} entries"
    assert len(_house_rules()) >= 3, f"house_rules has {len(_house_rules())} entries"


def test_every_fact_sleeper_does_not_hold_is_FINDABLE_from_house_rules():
    """Either recorded there, or named in its cross-reference."""
    hr = json.loads(CFG.read_text()).get("house_rules") or {}
    see_also = str(hr.get("_see_also") or "")
    orphans = [k for k in _hand_held()
               if k not in _public(hr) and k not in see_also]
    assert not orphans, (
        f"these facts Sleeper does not hold are in neither house_rules nor its "
        f"_see_also pointer: {orphans}. A session told to look in house_rules "
        "will not find them and will re-derive them, which is register 560."
    )


def test_the_two_registries_do_not_DISAGREE_about_a_shared_fact():
    """standings_tiebreaker is in both. A silent divergence is worse than a gap."""
    shared = set(_hand_held()) & set(_house_rules())
    assert shared, "nothing is shared any more — the overlap this guards is gone"
    for k in sorted(shared):
        a = json.dumps(_hand_held()[k]).lower()
        b = json.dumps(_house_rules()[k]).lower()
        #: Not a string match — the two describe the same rule in different
        #: words. They must agree on the DECIDING TERM.
        if k == "standings_tiebreaker":
            for side, text in (("_hand_held", a), ("house_rules", b)):
                assert "point" in text, (
                    f"{side}'s {k} no longer mentions points: {text[:120]}"
                )


def test_the_cross_reference_says_WHERE_not_just_THAT():
    hr = json.loads(CFG.read_text()).get("house_rules") or {}
    see = str(hr.get("_see_also") or "")
    assert "sleeper_settings_registry.json" in see, \
        "the pointer does not name the file it points at"


def test_the_two_A28_rules_are_RECORDED_and_cannot_regress_to_NOT_RECORDED():
    """Both sat as "ask Cory" for eleven days and were answered with a DEFAULT on
    2027-01-02 instead (register 649). The failure this guards is the one the repo
    keeps hitting: a rule gets recorded, the prose or the config drifts back to an
    absence, and the next session re-asks a question already answered (register 5h).
    """
    hr = json.loads(CFG.read_text())["house_rules"]
    tie = hr["playoff_structure"]["in_playoff_game_tie"]
    assert "NOT RECORDED" not in tie.upper(), "the playoff-tie rule regressed to an absence"
    assert "total points" in tie.lower(), "the tie rule must name the currency it breaks on"
    choose = hr["draft_slot_selection"]["choose_among"]
    assert "5-10" in choose, "the six choose among spots 5-10"
    #: both are DERIVED, not Cory's words — a reader must be able to see that and override it
    for field in (tie, choose):
        assert "DERIVED" in field or "derived" in field, (
            "a rule nobody ruled must SAY it was derived, or a later session will "
            "quote it back to Cory as his own")


def test_no_A28_style_rule_is_left_saying_ASK_CORY_without_a_default():
    """Cory's 2027-01-02 instruction was to stop deferring decisions to him. A
    house rule whose whole content is "ask Cory" is the deferral in stored form.
    """
    hr = json.loads(CFG.read_text())["house_rules"]
    offenders = []

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{path}.{k}")
        elif isinstance(node, str) and "ask cory" in node.lower():
            if "DEFAULT" not in node and "DERIVED" not in node:
                offenders.append(path)

    walk(hr, "house_rules")
    assert not offenders, (
        "these house rules defer to Cory with no default to act on: " + ", ".join(offenders))
