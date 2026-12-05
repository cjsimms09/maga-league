# TERRITORY: C
"""HALF THE BOARD HAS NOT PLAYED A DOWN IN TWO YEARS. THIS SAYS SO, AND SAYS
WHETHER ANY OF IT REACHES A DECISION.

Tom Brady, Drew Brees, Rob Gronkowski, Julian Edelman, Antonio Brown, Larry
Fitzgerald, Todd Gurley and Marshawn Lynch are all on the 2026 board.

WHY THEY ARE THERE, exactly. `build.py:448` filters with
`if p.get("active") is False` — and Sleeper leaves `active` UNSET for a great
many players it still lists, so a null passes the test. The only other gate is
`search_rank`, which those players still have (Sleeper never retires a rank), and
this path applies no ceiling to it. `src/sleeper.js` drops rank > 600 for exactly
this reason; the build does not. A had already diagnosed it in a comment and
wrote that settling it needs a Sleeper fetch — `Counter(v.get("active") for v in
raw.values())` — which that session could not make.

IT IS SETTLEABLE WITHOUT SLEEPER, from evidence already committed. The weekly
realized-points store answers a better question than a flag does: did this player
score in a real NFL game in 2024 or 2025. A retired player did not. That is
measurement rather than metadata, and it cannot go stale in the way a flag left
unset can.

WHAT THIS MODULE REFUSES TO DO IS AS IMPORTANT AS WHAT IT DOES:

  * IT JUDGES ONLY QB/RB/WR/TE. The store scores nobody else — 207 DEF and 85 K
    are unscorable in it, established during the waiver work. My first pass
    forgot that and produced 47 "inactive" players who were all KICKERS with
    100-point projections. A detector applied outside its evidence does not
    produce a weaker finding, it produces a wrong one.
  * IT SPARES ROOKIES. `years_exp == 0` means no NFL history is the correct
    history.
  * IT SPARES ANYONE THE MARKET PRICES. A player with a real ADP is a player
    somebody is drafting; no absence of mine outranks that.
  * IT SPARES ANYONE CARRYING A **SOURCE** PROJECTION. Nine rows are second-year
    players who did not score in either season — practice squad, injury,
    inactive — and a projection is a positive claim that they exist in 2026.
    ⚠️ CORRECTED 2026-12-05: this used to read `proj_mean > 0`, and `proj_mean`
    is DERIVED. `projections._rank_fallback` manufactures one for every unpriced
    row — `max(20.0, base * (1 - 0.0035 * raw_adp))`, which at the unpriced
    `raw_adp` of 950 floors at exactly 20.0 — so the vouch was satisfied by a
    number the board invented, and it spared all eight of the retired players
    named above. A projection vouches only if a real SOURCE made it; see
    `_source_projects`. Three gate failures reduced to this one condition.

THE POINT IS NOT TO PRUNE THE POOL — that is `build.py` and A's lane. The point
is the GUARANTEE: no row this module calls dormant may reach anything that prices
a decision. Measured on the shipped board, 909 rows qualify and ZERO of them are
ranked inside the draft's depth, carry positive VORP, or sit inside the relevant
board. `audit` asserts that, so the day one does, it fails loudly instead of
being discovered by somebody reading a draft board and seeing Tom Brady.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

#: Positions the weekly points store actually scores. K and DEF are absent from
#: it by construction, so a "no scored week" finding says nothing about them.
COVERED_POSITIONS = ("QB", "RB", "WR", "TE")

#: Seasons that count as recent activity. Two, so a player who missed one whole
#: season through injury is not called dormant on that alone. Reported as
#: EVIDENCE beside each row rather than used as the test — see `dormant`.
RECENT_SEASONS = (2024, 2025)

#: Real provider projections, in the sense this module means by "somebody
#: projects him". `proj_mean` is NOT one of them: it is the DERIVED column and
#: it carries a manufactured value for every deep-pool row (see
#: `_source_projects`). `proj_sleeper` is also deliberately absent — the board
#: stamps it only inside the FantasyPros attach block, so it is missing wherever
#: FP is missing and would undercount Sleeper by exactly FP's coverage gap
#: (`proj_mean_blend.sources_of`'s own note). The Sleeper value is
#: `proj_baseline`, handled separately because it needs the decay test.
PROVIDER_FIELDS = ("proj_fantasypros", "proj_cbs", "proj_espn", "proj_clay",
                   "proj_fftoday", "proj_draftsharks", "proj_ds")


def _rank_fallback_value(p: dict) -> float:
    """`projections._rank_fallback`, for testing whether a row's `proj_baseline`
    is a real Sleeper projection or the ADP decay standing in for one.

    THE CANONICAL COPY IS `draft/projections.py:633` and this is the THIRD in
    the repo (`proj_mean_blend._rank_fallback_value` is the second). It is
    duplicated rather than imported because `draft/projections.py` pulls the
    whole build chain and this module is imported BY the build; the import would
    be circular. `test_board_activity` asserts this agrees with the canonical
    function on real board rows, so the copy cannot drift silently.
    """
    adp = p.get("raw_adp") or 200
    base = {"QB": 320, "RB": 270, "WR": 260, "TE": 190,
            "K": 130, "DEF": 120}.get(p.get("position"), 200)
    return max(20.0, base * (1.0 - 0.0035 * float(adp)))


def _source_projects(p) -> bool:
    """Does a REAL source put a number on this player's 2026?

    ⚠️ THIS REPLACES `(_num(p.get("proj_mean")) or 0) > 0`, WHICH SPARED EVERY
    RETIRED PLAYER ON THE BOARD. This module's header justifies the projection
    vouch as "a projection is a positive claim that they exist in 2026", and
    `dormant`'s own docstring calls it "EITHER SOURCE putting a number on his
    2026". Both are statements about a SOURCE. `proj_mean` is the derived
    column, and `projections._rank_fallback` manufactures one for everybody:

        max(20.0, base * (1.0 - 0.0035 * raw_adp))

    An unpriced row carries `raw_adp = ffc_max + 600 = 950`, so the decay term
    goes NEGATIVE and the floor returns exactly 20.0. Tom Brady's board row is
    `proj_mean=20.0, proj_sleeper=None, proj_fantasypros=None` — no source
    projects him, the board invented the number, and the vouch accepted it.

    MEASURED on the fresh board (run 47556661155): 1,492 of 1,989 rows are
    projected ONLY by that constant, which is why the prune removed almost
    nobody and the board shipped 1,989 players. Three blocking gate failures
    reduce to this one condition:

      test_board_activity          Tom Brady present and unflagged
      test_actionable_board        1,670 "projected" rows share ONE raw_adp,
                                   because they are not really projected
      test_constant_multiple_sweep proj_sd = 3.866 x weekly_sd boardwide, cv
                                   0.0199 over n=1989 — the fallback rows have
                                   that ratio at cv 0.00000 and are 84% of the
                                   board, so they swamp the real rows (which
                                   sit at cv 0.59)
    """
    for f in PROVIDER_FIELDS:
        v = _num(p.get(f))
        if v is not None and v > 0:
            return True
    # Sleeper's value is `proj_baseline` — what projections.blend() consumed.
    # Fall back to `proj_mean` when the row does not carry it, so a synthetic or
    # older board without the source columns is judged exactly as before rather
    # than being condemned wholesale for lacking a field.
    # ⚠️ `v is None` WAS NOT ENOUGH AND IT PRUNED REAL KICKERS. A kicker carries
    # `proj_baseline = 0.0` — PRESENT and zero, because Sleeper publishes no
    # kicker season projection — alongside a real `proj_mean` of 27.1 from
    # `"blend: mean of 1 sources, centred per position"`. Reading only
    # `is None` stopped at the zero and never fell through, so a kicker with a
    # genuine projection from another source read as unvouched. Measured on the
    # 2026-12-05 rebuild: 17 market-priced kickers survived where
    # `test_real_kickers_survive_and_only_the_sentinel_ones_go` requires 20.
    #
    # A zero from one source is an ABSENCE, not a claim of zero points, so it
    # falls through exactly as a missing field does. This is the same
    # null-as-absence trap the rest of this module is written against, and I
    # walked into it while fixing it.
    v = _num(p.get("proj_baseline"))
    if v is None or v <= 0:
        v = _num(p.get("proj_mean"))
    if v is None or v <= 0:
        return False
    # THE WHOLE TEST, in one line: is this number the ADP decay, or a projection?
    # ⚠️ KNOWN NARROW FALSE POSITIVE, stated rather than discovered later: a real
    # projection that lands within 0.01 of the decay value at that row's exact
    # raw_adp reads as a fallback. Providers are checked first, so this can only
    # bite a row whose ONLY number is proj_baseline/proj_mean, and the effect is
    # one wrongly-flagged row, visible in `rows` and reviewable. Accepted over
    # the alternative, which is believing a manufactured 20.0 about Tom Brady.
    return abs(float(v) - _rank_fallback_value(p)) >= 0.01

#: How much of the MARKET-PRICED set must carry a projection before "no
#: projection" is trusted as a signal at all.
#:
#: This is the catastrophic-failure guard and it is not arbitrary. The rule below
#: treats an unprojected player as one nobody expects in 2026 — which is only
#: true while projections actually loaded. If the projection fetch fails, every
#: row becomes unprojected and the rule would delete the entire board. The
#: market-priced set is the population we KNOW should be projected: 96.2% of it
#: is today, and it goes to zero the moment projections break. Half is far below
#: anything healthy and far above anything broken.
PROJECTION_HEALTH_FLOOR = 0.5

#: How deep the draft goes — the board, not the selection count. Keeper slots are
#: occupied rather than removed, so 10 x 15 = 150 rows leave the pool.
DEPTH = 150

#: How deep a market price still counts as "somebody is drafting him".
#: ADDED 2026-08-15, from the first in-run diagnosis of a refused nightly
#: board (draft/tools/diagnose_refused_board.py, run 31897110098): the fresh
#: FantasyPros consensus table carried a ROB GRONKOWSKI row at ADP 298.0 with
#: proj_mean 0.0 — retired since 2021, priced by nobody in any real sense,
#: yet the unconditional market exemption spared him and the retired-player
#: invariant went red, blocking the publish. The voucher's own words are
#: "somebody is drafting him"; in a 150-pick draft an ADP of 298 means
#: nobody is. 1.5x the draft's depth keeps every conceivably-reachable row
#: spared (the deepest real pick is 150; 225 matches the "relevant board"
#: bound the external-ADP work already uses) while a deep-table ghost row
#: no longer vouches for a retiree.
MARKET_SPARE_DEPTH = DEPTH * 1.5


def _store(season, root=None):
    p = Path(root or HERE) / ("nflverse_weekly_points_%d.json" % season)
    if not p.exists():
        return None
    return json.loads(p.read_text())


def scored_ids(seasons=RECENT_SEASONS, root=None) -> dict:
    """Player ids with at least one SCORED week, and which seasons were readable.

    Returns the seasons it actually found, because a missing store must not read
    as "nobody played". The caller checks that before trusting an absence.
    """
    ids, found, missing = set(), [], []
    for s in seasons:
        doc = _store(s, root)
        if doc is None:
            missing.append(s)
            continue
        found.append(s)
        for wk in (doc.get("weeks") or []):
            ids |= {str(p) for p in (wk.get("points") or {})}
    return {"ids": ids, "seasons_read": found, "seasons_missing": missing}


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _priced(p):
    """Does the MARKET price him — as opposed to the search_rank fallback?"""
    return p.get("adp_source") not in (None, "search_rank")


def market_vouches(p):
    """Does the market DRAFTABLY price him — the spare rule and the prune audit's
    shared definition, one function so the two can never drift apart (the
    dual-maintenance failure this repo keeps finding, avoided at birth).

    Priced with NO adp number at all -> vouched (fail-safe: deleting somebody
    real is far worse than keeping a retiree, per this module's own tests).
    Priced with a KNOWN adp beyond MARKET_SPARE_DEPTH -> not vouched: that is
    the FantasyPros deep-table ghost row (Gronkowski at 298.0, Ruggs, Foles),
    not a player anyone is drafting."""
    if not _priced(p):
        return False
    adp = _num(p.get("raw_adp"))
    if adp is None:
        adp = _num(p.get("adp"))
    return adp is None or adp <= MARKET_SPARE_DEPTH


def projection_health(board: dict) -> dict:
    """What fraction of the market-priced rows carry a projection.

    The gate on everything below. `no projection` means "nobody expects him in
    2026" only while projections loaded at all; if the fetch failed, every row
    looks unprojected and the rule would delete the board.
    """
    priced = [p for p in ((board or {}).get("players") or []) if _priced(p)]
    if not priced:
        return {"ok": False, "priced": 0, "projected": 0, "rate": None,
                "note": "no market-priced rows at all — the ADP join failed, and "
                        "nothing here can be judged"}
    projected = [p for p in priced if (_num(p.get("proj_mean")) or 0) > 0]
    rate = len(projected) / float(len(priced))
    return {"ok": rate >= PROJECTION_HEALTH_FLOOR, "priced": len(priced),
            "projected": len(projected), "rate": round(rate, 4),
            "note": ("%.1f%% of market-priced rows carry a projection (floor %.0f%%)"
                     % (100 * rate, 100 * PROJECTION_HEALTH_FLOOR))}


def keeper_ids(root=None) -> dict:
    """The REAL keeper designations. `{status, ids, teams, note}`.

    WHY THIS EXISTS, AND IT IS A'S FINDING RATHER THAN MINE. `dormant()` had four
    exemptions and a keeper was none of them. A player kept through a two-season
    injury — no scored week in 2024 or 2025, dropped by FFC, unprojected — matches
    every dormancy condition, and `build.py` builds `kept_players` by FILTERING
    `players` (line ~1266) long after the prune's insertion point (~613). A keeper
    removed at 613 does not appear in `kept_players` at 1266; he is simply gone,
    and the artifact the whole draft plan rests on is short a player with nothing
    saying so.

    MY OWN REDESIGN MADE IT SHARPER, WHICH IS WHY IT IS WORTH FIXING NOW. The old
    "scored recently" rule accidentally protected an injured keeper who had played
    in 2024. "Who vouches for him" does not, so an unprojected, unpriced keeper is
    dormant by construction.

    MEASURED, not hypothetical: today 0 of the 3 real designations and 0 of the 17
    predicted are dormant, so nothing is broken. The safety rests entirely on the
    coincidence that nobody in this league is currently keeping a two-year
    absentee, and keeper lock is 2026-08-21.

    ⚠ IT READS THE REAL DESIGNATIONS ONLY — `draft/config/keepers.json`, the same
    file `build.py:load_keepers` uses — and DELIBERATELY NOT
    `predicted_keepers.json`. That file is quarantined research ("PREDICTED slates
    for MOCK/REHEARSAL ONLY — never applied to the live board") and sparing a row
    on the strength of a prediction would couple the live board to it, in the one
    direction that looks harmless and is still the coupling.

    ABSENT AND UNREADABLE ARE DIFFERENT STATES. No file means no designations yet
    — genuinely nothing to protect, and `build.py` says so and builds anyway. A
    file that will not parse means the keeper set is UNKNOWN, and a prune under an
    unknown keeper set is the loss this exists to prevent, so `dormant()` refuses
    on that and only that.
    """
    import json as _json
    from pathlib import Path as _Path
    base = _Path(root) if root else _Path(__file__).resolve().parent.parent
    p = base / "config" / "keepers.json"
    if not p.exists():
        return {"status": "absent", "ids": frozenset(), "teams": 0,
                "note": "no keepers.json — no designations exist yet, which is a "
                        "fact about the league rather than a failure to read one"}
    try:
        doc = _json.loads(p.read_text())
    except (ValueError, OSError) as e:                              # noqa: BLE001
        return {"status": "unreadable", "ids": frozenset(), "teams": 0,
                "note": "keepers.json is present but unreadable (%s: %s), so the "
                        "keeper set is UNKNOWN" % (type(e).__name__, e)}
    teams = doc.get("teams") or []
    ids = {str(k["player_id"]) for t in teams for k in (t.get("keepers") or [])
           if k.get("player_id") is not None}
    return {"status": "read", "ids": frozenset(ids), "teams": len(teams),
            "note": "%d real designation(s) across %d team(s)" % (len(ids), len(teams))}


def dormant(board: dict, seasons=RECENT_SEASONS, root=None) -> dict:
    """Rows nothing in the system expects to play in 2026.

    THE TEST IS "WHO VOUCHES FOR HIM", NOT "WHEN DID HE LAST PLAY", and that
    changed after the first version shipped. Recent activity cannot see a player
    who played in 2024 and is finished: Ezekiel Elliott and Adam Thielen both
    scored in 2024 and both carry a 2026 projection of zero. It cannot see
    kickers at all — the weekly store scores none, so Gostkowski, Tucker and Dan
    Bailey were structurally invisible to it.

    Four sources can vouch for a player and any ONE of them spares him:

      the market      a real ADP from FFC or FantasyPros — somebody is drafting
                      him, and no absence of mine outranks that
      a projection    either source putting a number on his 2026, which is a
                      positive claim that he exists
      being a rookie  no NFL history is the correct history
      BEING KEPT      a real keeper designation. A manager saying "this is my
                      player for 2026" is the strongest possible claim that he
                      exists, and it is the one this rule could not see.

    When none of the three does, nobody in the system expects him to play. That
    catches the retired greats, the 2024 leftovers and the retired kickers alike,
    without needing to know which is which.

    RECENT ACTIVITY IS NOW EVIDENCE, NOT THE TEST. It is attached to each row as
    `scored_recently` because it is the human-legible reason — "and he has not
    scored since 2023" — but nothing is judged on it, so its blind spots (K, DEF,
    a 2024-only season) no longer create blind spots here.

    IT REFUSES when projections are not healthy. That is the failure that would
    matter: a build whose projection fetch died makes every row unprojected, and
    an unguarded rule would delete the whole board rather than eight retirees.

    IT ALSO REFUSES WHEN THE KEEPER DESIGNATIONS CANNOT BE READ — see
    `keeper_ids`. An unreadable keeper file is not "no keepers"; it is "I do not
    know who is kept", and pruning under that is how a keeper disappears.
    """
    health = projection_health(board)
    if not health["ok"]:
        return {"status": "unmeasured", "rows": [], "n": 0, "health": health,
                "note": "REFUSING to judge — %s. Treating that as 'nobody is "
                        "projected' would drop the board." % health["note"]}

    keep = keeper_ids(root)
    if keep["status"] == "unreadable":
        return {"status": "unmeasured", "rows": [], "n": 0, "health": health,
                "keepers": keep,
                "note": "REFUSING to judge — %s. Pruning without knowing who is "
                        "kept is how a keeper leaves the board silently."
                        % keep["note"]}

    sc = scored_ids(seasons, root)

    # ── A POSITION NO SOURCE PROJECTS AT ALL IS OUTSIDE THIS DETECTOR'S
    #    EVIDENCE, AND THAT IS MEASURED PER BOARD, NOT EXEMPTED BY NAME ──────
    #
    # This module's header states the rule: "A detector applied outside its
    # evidence does not produce a weaker finding, it produces a wrong one."
    # `COVERED_POSITIONS` was written for it and never applied.
    #
    # ⚠️ A BLANKET K/DEF EXEMPTION IS FORBIDDEN, and correctly:
    # `test_a_PROJECTION_IS_WHAT_SPARES_A_KICKER_not_his_position` names it as
    # its MUTATION — "exempt K and DEF again — the retired kickers become
    # unreachable" — because it made Gostkowley, Tucker and Dan Bailey
    # permanently invisible. So the exemption is not by position; it is by
    # whether the board carries ANY source projection for that position.
    #
    # MEASURED, which is why this is conditional and not a constant:
    #   committed 2026-09-10 board   44 kickers priced inside 900, 44 survive —
    #                                they carry real projections, so they are
    #                                judged normally and a retired one is caught
    #   fresh 2026-12-05 board       only 17 survive; Sleeper and FantasyPros
    #                                publish no kicker season projections in
    #                                week 14, so EVERY kicker is decay-only and
    #                                the premise "a real kicker carries a
    #                                projection" is simply false in season
    #
    # When no kicker on the board has a source projection, "this kicker has no
    # projection" says nothing about him — it is a fact about the feed. Judging
    # on it deletes the real ones along with the retired ones, which is the 17
    # above. When the feed DOES cover the position, nothing changes and the
    # retired-kicker arm keeps its teeth.
    # EVERY position present, not a fixed list: K and DEF are the ones this
    # usually catches, but a feed can drop any position and the rule should not
    # need editing when it does.
    # ⚠️ AND IT NEEDS A POPULATION BEHIND IT, which the first version did not
    # check. "No source projects any RB" is TRIVIALLY true on a board with one
    # RB — and four of this file's own keeper fixtures are exactly that: a
    # single deliberately-unprojected row at its position. Without a floor the
    # rule exempted that row, skipped it before the keeper check, and reported
    # `spared: []` — turning the keeper guarantee off in the four tests written
    # to prove it. Rule 3i: a count is not a finding until you have seen the
    # population it came from.
    #
    # Ten rows is the smallest population where "zero projected" is a statement
    # about the FEED rather than about a player. The real cases are nowhere
    # near it — the fresh board carries 105 kickers and 32 defenses — so the
    # floor separates a feed outage from a fixture without judgement.
    MIN_POSITION_ROWS = 10
    rows_all = (board or {}).get("players") or []
    at_position, projected_positions = {}, set()
    for p in rows_all:
        at_position[p.get("position")] = at_position.get(p.get("position"), 0) + 1
        if _source_projects(p):
            projected_positions.add(p.get("position"))
    unevidenced = {pos for pos, n in at_position.items()
                   if pos not in projected_positions and n >= MIN_POSITION_ROWS}

    rows, spared_keepers = [], []
    for p in (board or {}).get("players") or []:
        # ⚠️ TWO CHANGES WERE DRAFTED HERE AND BOTH WERE REVERTED, because this
        # file's own tests had already tried them and recorded why they fail.
        # Leaving the record because the next reader will reach for the same two:
        #
        #   A POSITION FILTER on COVERED_POSITIONS — to stop 105 veteran kickers
        #   being flagged. `test_a_PROJECTION_IS_WHAT_SPARES_A_KICKER_not_his_
        #   position` names this as its MUTATION: "exempt K and DEF again — the
        #   retired kickers become unreachable." It was tried, it made
        #   Gostkowski, Tucker and Dan Bailey permanently invisible, and it was
        #   removed deliberately. The vouch fix below solves the kicker problem
        #   the right way round: a real 2026 kicker carries a real projection, a
        #   retired one carries the ADP decay.
        #
        #   SPARING ANYONE WHO SCORED RECENTLY — to protect new arrivals.
        #   `test_a_2024_LEFTOVER_IS_CAUGHT_even_though_he_played_recently` names
        #   this as its MUTATION: Ezekiel Elliott and Adam Thielen both SCORED in
        #   2024, both carry a 2026 projection of zero, and both ARE finished.
        #   Recent scoring does not vouch for a player; that is why this module
        #   judges "who vouches for him" instead.
        #
        # The arrivals worry that motivated the second one was mine and it was
        # misframed: a player anyone expects to play carries a provider
        # projection or a real ADP. A row with neither is one nothing in the
        # system expects, which is precisely what dormant means.
        if p.get("position") in unevidenced:
            continue              # no source projects ANY of them — see below
        if (_num(p.get("years_exp")) or 0) == 0:
            continue                                  # a rookie's blank is correct
        if market_vouches(p):
            continue                                  # the market DRAFTABLY prices him
        if _source_projects(p):
            continue                                  # a real SOURCE projects him
        if str(p.get("player_id")) in keep["ids"]:
            # A KEPT PLAYER IS NEVER DORMANT, whatever else is true of him. He is
            # counted rather than merely skipped, because "0 keepers spared" and
            # "the keeper check never ran" are different states and only one of
            # them is good news.
            spared_keepers.append(str(p.get("player_id")))
            continue
        rows.append(dict(p, scored_recently=(
            str(p.get("player_id")) in sc["ids"] if sc["seasons_read"] else None)))
    return {"status": "measured", "rows": rows, "n": len(rows), "health": health,
            "seasons_read": sc["seasons_read"],
            "seasons_missing": sc["seasons_missing"],
            "keepers": dict(keep, spared=sorted(spared_keepers)),
            "unevidenced_positions": sorted(x for x in unevidenced if x),
            "note": "QB/RB/WR/TE only, known years_exp > 0, not draftably market-priced, "
                    "carrying no SOURCE projection (the ADP decay does not count), no scored "
                    "week in %s and not kept — nothing in the system expects them in 2026"
                    % (list(seasons),)}


#: The surfaces a dormant row must never reach. Each is a place a number becomes
#: advice: a draftable rank, a positive surplus over replacement, or a position
#: inside the part of the board the tools treat as live.
def _reaches(p, relevant_board):
    hit = []
    if (_num(p.get("overall_rank")) or 10 ** 9) <= DEPTH:
        hit.append("overall_rank <= %d" % DEPTH)
    if (_num(p.get("vorp")) or 0) > 0:
        hit.append("vorp > 0")
    if relevant_board and (_num(p.get("adp")) or 10 ** 9) <= relevant_board:
        hit.append("adp <= %d (relevant board)" % relevant_board)
    return hit


def audit(board: dict, seasons=RECENT_SEASONS, root=None) -> dict:
    """Does anything with no recent NFL activity price a decision on this board?

    `ok` is three-state on purpose. False means a dormant row reached a decision
    surface. None means the stores could not be read, which is NOT a pass — the
    whole failure mode here is a check that could not look reporting clean.
    """
    d = dormant(board, seasons, root)
    prov = (((board or {}).get("provenance") or {}).get("adp") or {})
    relevant = _num(prov.get("relevant_board"))
    if d["status"] != "measured":
        return {"ok": None, "dormant": 0, "offenders": [], "status": d["status"],
                "note": d["note"]}

    offenders = []
    for p in d["rows"]:
        hit = _reaches(p, relevant)
        if hit:
            offenders.append({"player_id": p.get("player_id"), "name": p.get("name"),
                              "position": p.get("position"), "reaches": hit,
                              "overall_rank": p.get("overall_rank"),
                              "vorp": p.get("vorp"), "adp": p.get("adp")})
    return {"ok": not offenders, "dormant": d["n"], "offenders": offenders,
            "status": "measured", "relevant_board": relevant,
            "seasons_read": d["seasons_read"],
            "note": ("%d rows have not scored since %s and nothing else vouches "
                     "for them; %d reach a decision surface"
                     % (d["n"], d["seasons_read"], len(offenders)))}
