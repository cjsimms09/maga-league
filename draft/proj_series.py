#!/usr/bin/env python3
# TERRITORY: A
# TERRITORY-GRANT: C raw_by_id raw week proj sleeper_weekly append_snapshot stats stat_line pid score_stat_line scoring vendor archiver 2026-08-19
"""PRESEASON PROJECTION SNAPSHOTS — the frozen record that makes a CLEAN projection grade possible.

The exp33 lesson (Cory, 2026-08-10): a projection source graded retroactively is LEAKED if its
endpoint updates in-season — Sleeper's 0.69/0.82 was disqualified for exactly that. The only honest
grade of a projection source is against a PRESEASON-FROZEN snapshot taken before any games. We have
never frozen one, so we have never cleanly graded projections at all.

This freezes them, append-only, dated, deduped by (date, source) — same shape as the ADP series.
The board already carries the Sleeper preseason projection as `proj_baseline`; FantasyPros
projections are fetched in CI. Snapshot NOW (preseason), grade after the 2026 season. Every
un-frozen day before Sleeper's endpoint drifts in-season is a clean grade we can never recover.

Pure functions here (unit-tested); the CI probe fetches FP and the build appends the snapshots.
"""
from __future__ import annotations

MAX_SNAPS = 400          # bound the archive; plenty for weekly preseason snapshots across sources
# 700, RAISED FROM 400 ON C's MEASUREMENT (2026-08-13). "Only the draftable
# region carries signal" was the wrong reason for the wrong cut: 9 snapshots
# across 08-09..08-13 all truncated to EXACTLY 400, against a board where 576
# players carry proj_mean > 0 — so the cap was binding on every capture and
# discarding 176 priced players.
#
# The discarded band is the one worth grading. C measured the deep bands as
# where the projection is MOST WRONG (proj_rank 33+ runs ~2x high at QB and TE
# against ~1.1-1.45 early), and a component grade needs the errors, not just the
# comfortable head of the distribution.
#
# AND IT EXPIRES, which is why it is not deferred past the draft. A PRESEASON
# projection is observable only before the season; a retroactive fetch leaks
# (exp33). Grading against actuals first becomes possible in January 2027, off
# this archive or not at all — so a band not captured now is not late, it is
# gone.
#
# Cost is the whole argument against and it is small: 5.2 KB/snapshot today,
# ~1.0 MB more at the MAX_SNAPS ceiling, which is 400 snapshot-days away.
TOP_N = 700


#: Situational fields captured ALONGSIDE the projection, added 2026-08-17.
#:
#: Cory: "What other massive hole like that do we have in our data?? That's
#: ridiculous.. wtf" — asked after VAR_BACKUP and VAR_INJURED came back
#: unmeasurable because depth charts and injury designations exist only for
#: today. The sweep (draft/audit/data_holes_2026-08-17.md) found that THIS FILE
#: was digging the same hole: a snapshot built expressly to make a clean 2027
#: grade possible stored `{"11563": 415.88}` and nothing else.
#:
#: So in January 2027 we could have said "we projected 415.88, he scored 380"
#: and STILL not "he was QB2 on the depth chart carrying a Questionable tag when
#: we wrote that." The projection without the situation cannot answer WHY it was
#: wrong, which is the only question worth asking of a graded projection.
#:
#: Every field here is LIVE STATE — true today and therefore never recoverable
#: for today again. That is the whole argument for capturing it now rather than
#: after the draft: unlike a model, a fact about this moment expires.
SITUATION_FIELDS = ("injury_status", "depth_chart_order", "team", "years_exp",
                    "adp", "position")


def situation_from_board(players, fields=SITUATION_FIELDS):
    """{player_id: {field: value}} for the board rows, ABSENT-NOT-NULL.

    A field the source did not serve is OMITTED rather than written as None, so
    "Sleeper reported no injury designation" (healthy) stays distinguishable
    from "our fetch did not carry the field" (unknown). Those are different
    facts and one null would merge them — the same distinction
    `opportunity_share` draws on the board and `attach_capital` draws for draft
    capital.
    """
    out = {}
    for p in players or []:
        pid = str(p.get("player_id") or "")
        if not pid:
            continue
        row = {}
        for f in fields:
            v = p.get("adp") if f == "adp" else p.get(f)
            if v is not None and v != "":
                row[f] = v
        if row:
            out[pid] = row
    return out


#: The DISTRIBUTION around the projection, frozen alongside it (2026-08-17).
#:
#: Cory: "have we made sure these ceilings and floors are correct for snapshots
#: going forward??" — and the answer was NO, in the worst way: the snapshot froze
#: the projection and nothing about the distribution, so in January 2027 we could
#: have asked "did the projection hit?" and never "was our CEILING calibrated?"
#: — which is precisely the question that turned out to matter.
#:
#: The `_source` fields ride along and are not decoration. proj_ceiling changed
#: MEANING on 2026-08-17, from a Gaussian over the mean to the measured p90.
#: Without the source stamp a 2027 reader sees two boards with the same field
#: name holding two different quantities and no way to tell them apart.
DIST_FIELDS = ("proj_floor", "proj_ceiling", "proj_sd",
               "proj_floor_source", "proj_ceiling_source", "proj_sd_source")


def distribution_from_board(players, fields=DIST_FIELDS):
    """{player_id: {field: value}} — same absent-not-null rule as the rest."""
    out = {}
    for p in players or []:
        pid = str(p.get("player_id") or "")
        if not pid:
            continue
        row = {f: p.get(f) for f in fields if p.get(f) is not None}
        if row:
            out[pid] = row
    return out


def append_snapshot(series, date, source, proj_by_id, top_n=TOP_N, max_snaps=MAX_SNAPS,
                    week=None, situation_by_id=None, dist_by_id=None, raw_by_id=None):
    """series: [{date, source, proj:{id:points}}] oldest->newest. Returns a NEW list with this
    (date, source, week) snapshot added or REPLACED (a same-day re-run of the same source and
    week overwrites, never doubles), keeping the top_n highest-projection players and the most
    recent max_snaps. Deterministic; no clock (date is passed in).

    WEEK, ADDED 2026-08-11 FOR THE IN-SEASON SNAPSHOT, and it is part of the dedupe key rather
    than a label. THE WINDOW THIS EXISTS FOR: a shadow strategy's choice is a function of
    (roster, projections). Sleeper returns the roster retroactively; providers OVERWRITE weekly
    projections in place, so the projections a strategy would have read are gone the moment the
    week turns. That makes the weekly snapshot the only input with a real deadline — the shadow
    layer itself is recomputable in January, and is not being built.

    `week=None` is the PRESEASON record and is unchanged in shape, so every existing snapshot and
    every existing reader keeps working. A None week is written as absent rather than null,
    because a field that is present-and-empty on 5 preseason rows and meaningful on 80 in-season
    ones is read wrong exactly once.

    RAW_BY_ID, ADDED 2026-08-19 (TERRITORY-GRANT: C, weekly_proj_snapshot.py's own raw stat_line
    gap): same side-channel shape as situation_by_id/dist_by_id -- same population as `proj`, so
    raw_by_id can never describe a player the snapshot does not price, archiver stats vendor.
    """
    trimmed = {str(pid): round(float(p), 2)
               for pid, p in sorted(proj_by_id.items(), key=lambda kv: -kv[1])[:top_n]}

    #: ⛔ A FROZEN WEEK RE-CAPTURED IS A COPY, NOT A CAPTURE (register 629).
    #: `sleeper_weekly week=1` grew to 84 dated rows (2026-10-07..2026-12-31) all
    #: sharing ONE payload -- one a day, into a store that is append-only and
    #: cannot be repaired (exp33). A weekly provider OVERWRITES in place, which is
    #: the whole reason this snapshot exists; once that week has been played the
    #: number stops moving, so every later read returns the same bytes and every
    #: append adds a date and no information.
    #:
    #: Fixed HERE, at the one chokepoint every writer passes through, and not in a
    #: caller: THREE ROUNDS OF REASONING plus a purpose-built AT CHECKOUT/AFTER
    #: BUILD bisection failed to name which writer was responsible (the AFTER BUILD
    #: pair measured 84 -> 84 within the job, and the 12-31 row was already present
    #: at 00:32Z checkout), because the nightly crosses midnight and the rescue path
    #: commits the capture even when the board gate refuses. A guard at the append
    #: is correct whichever caller it is, and needs no writer identified.
    #:
    #: NARROW BY CONSTRUCTION: only rows carrying an explicit `week`, and only when
    #: the payload EXACTLY equals the newest row already stored for that same
    #: (source, week). The preseason shape (`week=None`) is untouched, and a weekly
    #: refresh that actually moved a number still appends -- which is what keeps
    #: this from hiding a real capture.
    if week is not None:
        same_key = [s for s in (series or [])
                    if s.get("source") == source and s.get("week") == week]
        if same_key and (same_key[-1].get("proj") or {}) == trimmed:
            return list(series or [])

    kept = [s for s in (series or [])
            if not (s.get("date") == date and s.get("source") == source
                    and s.get("week") == week)]
    snap = {"date": date, "source": source, "proj": trimmed}
    # WHY A PLAYER IS ABSENT, RECORDED RATHER THAN GUESSED. 787 players appear
    # in at least one Sleeper snapshot and only 400 in every one, so 49% of
    # them have a gap — and a reader could not tell whether a gap meant "the
    # source did not serve him" or "our own top_n cut him". `n_offered` makes
    # the two recoverable: offered > len(proj) means WE trimmed, offered ==
    # len(proj) means the source is the limit.
    snap["n_offered"] = len(proj_by_id)
    if situation_by_id:
        # Same population as `proj`, so the situation can never describe a
        # player the snapshot does not price.
        snap["situation"] = {pid: situation_by_id[pid]
                             for pid in trimmed if pid in situation_by_id}
    if dist_by_id:
        snap["dist"] = {pid: dist_by_id[pid]
                        for pid in trimmed if pid in dist_by_id}
    if raw_by_id:
        snap["raw"] = {pid: raw_by_id[pid] for pid in trimmed if pid in raw_by_id}
    if week is not None:
        snap["week"] = int(week)
    kept.append(snap)
    # Sort key must not compare None to int — preseason rows carry no week.
    kept.sort(key=lambda s: (s["date"], s["source"], s.get("week") if s.get("week") is not None else -1))
    return kept[-max_snaps:]


def week_snapshot(series, season_week, source=None):
    """The snapshot dict {id:points} taken FOR a given in-season week.

    The reader half of the deadline: January asks "what did the projections say
    in week 5", and this answers it or returns {} rather than falling back to a
    nearby week. A silent fallback to the adjacent week's numbers would grade a
    shadow strategy against inputs it never saw, which is the leak exp33
    disqualified Sleeper for, arriving one level down.
    """
    best = None
    for s in series or []:
        if s.get("week") != season_week:
            continue
        if source is not None and s.get("source") != source:
            continue
        if best is None or s.get("date", "") > best.get("date", ""):
            best = s
    return (best or {}).get("proj", {})


def latest(series, source):
    """The most recent snapshot dict {id:points} for `source`, or {} if none."""
    for s in reversed(series or []):
        if s.get("source") == source:
            return s.get("proj", {})
    return {}


def _ranks(proj):
    """id -> 1-indexed rank by projection (highest = 1)."""
    order = sorted(proj, key=lambda pid: -proj[pid])
    return {pid: i + 1 for i, pid in enumerate(order)}


def divergence(a, b, pids=None):
    """How differently two projection sources rank the SAME players. On the shared id set (or the
    given `pids` that both cover), returns Spearman-style rank agreement and the biggest rank
    disagreements — so 'does the source choice move picks' is a number, not a vibe. No outcomes
    here; this compares two sources to each other, not to realized (that grade waits for the season)."""
    shared = [pid for pid in (pids or set(a) & set(b)) if pid in a and pid in b]
    if len(shared) < 3:
        return {"n": len(shared), "rank_corr": None, "top_disagreements": []}
    ra, rb = _ranks({p: a[p] for p in shared}), _ranks({p: b[p] for p in shared})
    n = len(shared)
    # Spearman on the shared set
    import math
    ma = sum(ra[p] for p in shared) / n
    mb = sum(rb[p] for p in shared) / n
    num = sum((ra[p] - ma) * (rb[p] - mb) for p in shared)
    da = math.sqrt(sum((ra[p] - ma) ** 2 for p in shared))
    db = math.sqrt(sum((rb[p] - mb) ** 2 for p in shared))
    rho = round(num / (da * db), 4) if da and db else None
    diffs = sorted(shared, key=lambda p: -abs(ra[p] - rb[p]))[:15]
    return {"n": n, "rank_corr": rho,
            "top_disagreements": [{"id": p, "rank_a": ra[p], "rank_b": rb[p],
                                   "proj_a": a[p], "proj_b": b[p]} for p in diffs]}
