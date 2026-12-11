"""Compare both prices of an actual D1 replacement using only that price's own bars."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from candidate_validation import HERE, digest, jobs, read
from december_selection import publish_record
from independent_contact_density import market_frame
from mirror_visit_validation import algorithm
from own_contact_cycles import describe

PEER = {
    "same_area_qualified_origin": "representative",
    "too_close_to_stronger_level": "stronger",
    "nearby_stronger_level_within_snapshot_author_ATR": "stronger",
}


def summarize(scope):
    directory = HERE / ("mirror_visits_" + scope)
    version = algorithm("visits")[1]
    originals = jobs()
    counts = Counter()
    result = []
    skipped = []
    snapshots = sorted(directory.glob("*.json"))
    for path in snapshots:
        row = read(path)
        key = path.stem
        assert row["configuration"]["algorithm"] == version
        if not row["working_removed"]:
            continue
        additions = set(row["working_added"])
        raw, _, _, _, _, history = market_frame(key, scope)
        assert history == row["configuration"]["sources"]
        assert raw[-1]["close_time_ms"] == row["configuration"]["clock"]
        observations = {}
        for price in row["working_removed"]:
            old = row["changed_details"][str(price)]
            reasons = old["reasons"]
            peers = {old[PEER[reason]] for reason in reasons if reason in PEER}
            if not reasons or any(r not in PEER for r in reasons) or len(peers) != 1 or not peers <= additions:
                skipped.append(dict(key=key, price=price, reasons=reasons))
                continue
            winner = peers.pop()
            for quote in (winner, price):
                if quote in observations:
                    continue
                own = describe(raw, quote)
                origin = row["changed_details"][str(quote)]["origin"][:10]
                origin_bar = next(bar for bar in raw if bar["open_time"][:10] == origin)
                assert quote in (origin_bar["low"], origin_bar["high"])
                observations[quote] = dict(origin=origin, contact_days=own["distinct_contact_days"],
                    departures=len(own["ordinary_movements"]), ordinary_dates=own["dates"],
                    separate_departures=own["ordinary_movements"], own_event_roles=own["roles"],
                    last_closed_ATR=own["atr_for_next_session"])
            chosen, previous = observations[winner], observations[price]
            dc = chosen["contact_days"] - previous["contact_days"]
            dr = chosen["departures"] - previous["departures"]
            if dc == 0 and dr == 0:
                outcome = "same_counts"
            elif dc >= 0 and dr >= 0:
                outcome = "added_has_more"
            elif dc <= 0 and dr <= 0:
                outcome = "removed_has_more"
            else:
                outcome = "mixed"
            counts[outcome] += 1
            new_public = winner in row["public_added"]
            old_public = price in row["public_removed"]
            result.append(dict(key=key, original_chart=key in originals,
                added=winner, removed=price, added_to_display=new_public, removed_from_display=old_public,
                loss_reasons=reasons, gap_in_closed_ATR=abs(winner-price)/chosen["last_closed_ATR"],
                own_counts=outcome, ordinary_day_difference=dc, separate_departure_difference=dr,
                added_evidence=chosen, removed_evidence=previous,
                active_window_start=raw[0]["open_time"][:10], decision_utc_ms=row["configuration"]["clock"],
                market_sources=history, changed_snapshot_sha256=digest(path)))
    prior = read(HERE / "own_contact_cycles.json")
    root = next(p for p in HERE.parents if (p / "knowledge" / "catalog").is_dir())
    assert all(digest(root/s["path"]) == s["sha256"] for s in prior["knowledge"])
    unique = {(r["key"].partition("_")[0], r["added"], r["removed"]) for r in result}
    out = dict(scope=scope, algorithm=version, native_files_seen=len(snapshots),
        compared_dates=len({r["key"] for r in result}), distinct_market_price_pairs=len(unique),
        counts=counts, direct_replacements=result, other_removals=skipped, knowledge=prior["knowledge"],
        method_sha256=digest(Path(__file__)), evidence_function_sha256=digest(HERE/"own_contact_cycles.py"),
        interpretation="Count each quote's own ordinary daily contacts and distinct completed departures at the comparison date. False breaks and chop are reported separately by their own event roles. These two counts describe the bars; they are not new score weights or human trade labels. A direct replacement requires the original decision to name the newly selected price as its peer.")
    publish_record(HERE / ("mirror_replacement_comparison_" + scope + ".json"), out)
    print(scope, len(result), "dated comparisons;", len(unique), "distinct pairs;", dict(counts), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--scope", choices=("panel", "full"), default="panel")
    summarize(parser.parse_args().scope)
