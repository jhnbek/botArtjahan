"""Read-only, explicitly price-targeted diagnostics; never a level detector."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from dataclasses import asdict
import hashlib
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = OUT.parent
FROZEN = T / 'btc_levels_resume_20261009/candidate'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(FROZEN.parent))
from candidate.engine.level_discovery import (
    Bar, Level, DiscoveryParams, bar_time, inflection_context,
)
from candidate.engine.level_history import daily_level_history
from candidate.engine.level_structure import level_profile, StructureParams, atr_series
from candidate.engine.level_selection import (
    select_working_levels, enforce_minimum_spacing, stopping_contexts,
    interaction_chopping, ordinary_departures,
)
from candidate.pn import paranormal_observation

PRICE = 107432.6
ORIGIN = '2025-08-29'
DAY = 86400000


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def bar_record(bars, index, offset):
    bar = bars[index]
    return dict(window_index=index, original_index=index + offset,
                open_UTC=utc(bar.open_time), available_at_UTC=utc(bar.open_time + DAY),
                OHLC={k: getattr(bar, k) for k in ('open', 'high', 'low', 'close')})


def make_level(bars, index, profile, atrs, p):
    """Mirror the existing structural-profile adapter, without adding inflection."""
    contacts = [e for e in profile['events'] if e['role'] in ('touch', 'near_touch')]
    exact = profile['precise_contact_count']
    error = max((e['gap_atr'] for e in contacts), default=0.0)
    return Level(price=PRICE, bsu_index=index, bsu_time=bar_time(bars[index]),
        side='mirror' if 'mirror_level' in profile['basis_tags'] else 'support',
        basis_tags=list(profile['basis_tags']), structure=deepcopy(profile),
        atr=atrs[-1], distance_atr=abs(bars[-1].close - PRICE) / atrs[-1],
        touch_indices=sorted({e['index'] for e in contacts}), touch_count=len(contacts),
        false_breakout_count=sum(e['role'].startswith('false_breakout') for e in profile['events']),
        exact_touch_count=exact, touch_error_atr=error,
        touch_quality='tight' if exact >= 2 and error <= p.contact_tol_atr else 'acceptable' if exact >= 2 else 'loose',
        repeated_chop=profile['currently_chopped'], close_side_switches=len(profile['recent_close_switches']),
        last_reaction_atr=contacts[-1]['reaction_atr'] if contacts else 0.0,
        active_after_last_touch=bool(contacts and contacts[-1]['reaction_confirmed_index'] is not None),
        source='explicit_target_probe_not_discovery', inflection_check={})


def main():
    output = OUT / 'target_probe.json'
    if output.exists():
        raise FileExistsError('Never overwrite a completed probe')
    verification = read(FROZEN / 'verification.json')
    for path, expected in verification['code_sha256'].items():
        assert sha(ROOT / path) == expected, path
    source = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    snapshot = read(FROZEN / 'PN_snapshot.json')
    cutoff = snapshot['as_of_ms']
    rows = [r for r in read(source)['bars'] if r['open_time_ms'] + DAY <= cutoff]
    full = [Bar(r['open_time_ms'], *(r[k] for k in ('open', 'high', 'low', 'close')), 0.) for r in rows]
    bars, history = daily_level_history(full, interval='1d', as_of_ms=cutoff)
    offset = history['start_index']
    index = next(i for i, b in enumerate(bars) if utc(b.open_time).startswith(ORIGIN))
    assert bars[index].low == PRICE
    p = DiscoveryParams()
    sp = StructureParams()
    atrs = atr_series(bars, p.atr_period)
    atr = atrs[index]
    pn = paranormal_observation(bars, index, interval_ms=DAY)
    assert pn['scale']['value'] == atr
    profile = level_profile(bars, PRICE, index, 'L', sp, atrs)
    level = make_level(bars, index, profile, atrs, p)
    quality_audit = []
    selected = select_working_levels(bars, [level], p, audit=quality_audit)
    quality = quality_audit[0]
    assert not level.inflection_check

    # A conditional spacing diagnostic reuses the complete saved pre-spacing
    # eligible set. It does not pretend that channel/candidate generation reran.
    eligible = [r for r in snapshot['selection_audit']
                if r['decision'] == 'kept' or r['reasons'] == ['too_close_to_stronger_level']]
    pool = [Level(price=r['price'], bsu_index=r['bsu_index'], bsu_time=r['bsu_time'], side='support')
            for r in eligible]
    scores = {r['price']: r['strength_score'] for r in eligible}
    # Archived audit indices are original; align the target only for the stable
    # origin-time tie breaker. No market data are changed.
    target_spacing = deepcopy(level)
    target_spacing.bsu_index += offset
    pool.append(target_spacing)
    scores[PRICE] = quality['strength_score']
    _, spacing_audit = enforce_minimum_spacing(pool, p.min_level_distance_fraction, scores)
    target_spacing_result = next(r for r in spacing_audit if r['price'] == PRICE)

    chop = interaction_chopping(bars, PRICE, profile['events'], atrs, p)
    contexts = stopping_contexts(bars, PRICE, profile['events'], p, chop['runs'])
    origin_events = [e for e in profile['events'] if e['entry_context_only'] or e['index'] == index]
    own = ordinary_departures(bars, PRICE, origin_events, p, contexts=contexts)
    after = [e for e in profile['events'] if index <= e['index'] <= index + p.reversal_lookahead]
    lp_indices = {i for e in after if e['entry_context_only'] for i in e['indices']}
    assert {i for i in lp_indices if i > index} == {index + 1, index + 3}
    assert all(not e['confirms_level'] and e['reaction_atr'] == 0 for e in after if e['entry_context_only'])
    raw_milestones = {}
    for multiple in (sp.strong_reaction_atr, p.working_min_reaction_atr, p.inflection_move_atr):
        hit = next((j for j in range(index + p.pivot_wing, min(len(bars), index + p.reversal_lookahead + 1))
                    if j not in lp_indices and bars[j].close - PRICE >= multiple * atr), None)
        raw_milestones[str(multiple)] = None if hit is None else dict(
            **bar_record(bars, hit, offset), required_close=PRICE + multiple * atr,
            close_distance_ATR=(bars[hit].close - PRICE) / atr,
            interpretation='Ordinary closed bar crossing existing distance criterion; not an assertion that all independent-origin gates pass.')

    # Reproduce why the origin-specific fast departure stops, without modifying
    # the function or extending its authorized window.
    patterns = [set(e['indices']) for e in origin_events if e['entry_context_only']]
    seen = set()
    entry_gain = path = 0.
    previous = PRICE
    started = False
    ordinary_trace = []
    context = contexts[(index, 'L')]
    for j in range(index, min(len(bars), index + p.working_reaction_bars + 1)):
        close = bars[j].close
        step = close - previous
        path += abs(step)
        previous = close
        row = bar_record(bars, j, offset)
        row['LP_entry_context_only'] = j in lp_indices
        if j in lp_indices:
            entry_gain += max(0., step)
            seen.update(n for n, members in enumerate(patterns) if j in members)
            row.update(excluded_positive_LP_gain=entry_gain, seen_distinct_LP_patterns=len(seen))
            ordinary_trace.append(row)
            if len(seen) > 1 and not (context['basis'] == 'clean_hold' and context['known_index'] <= j):
                row['stop_reason'] = 'second_distinct_LP_without_preexisting_clean_hold'
                break
            continue
        displacement = close - PRICE
        ordinary = max(0., displacement - entry_gain)
        distance = ordinary / atr
        denominator = max(0., path - entry_gain)
        efficiency = ordinary / denominator if denominator else 0.
        started = started or distance >= p.working_reaction_start_atr
        row.update(ordinary_distance_ATR=distance, efficiency=efficiency,
                   excluded_positive_LP_gain=entry_gain, started=started)
        ordinary_trace.append(row)
        if displacement < 0:
            row['stop_reason'] = 'opposite_close'
            break
        if context['basis'] != 'clean_hold' and not started and j-index >= p.working_reaction_start_bars:
            row['stop_reason'] = 'late_reaction_start'
            break

    origin_contact = next(e for e in after if e['index'] == index and e['confirms_level'])
    source_paths = [source, FROZEN/'PN_snapshot.json', FROZEN/'verification.json',
        ROOT/'_knowledge_base/user_level_feedback.jsonl', Path(__file__),
        *[FROZEN/'engine'/name for name in ('level_discovery.py','level_structure.py','level_selection.py','level_history.py')],
        FROZEN/'pn.py', FROZEN/'author_scale.py']
    manifest = {q.relative_to(ROOT).as_posix():sha(q) for q in source_paths}
    journal = (ROOT/'_knowledge_base/user_level_feedback.jsonl').read_text('utf-8').splitlines()
    report = dict(schema='BTC1074326_target_working_quality_probe_v1',
        scope='Explicit author target is a diagnostic input only; no detector, production, state or historical artifacts are modified.',
        source_sha256=manifest, author_record=dict(path='_knowledge_base/user_level_feedback.jsonl',line=246,record=json.loads(journal[245])),
        frozen_as_of_UTC=utc(cutoff), history_window=history,
        target=dict(price=PRICE, **bar_record(bars,index,offset), prior_author_ATR=atr, PN=pn,
            range_ATR=(bars[index].high-bars[index].low)/atr,
            body_ATR=abs(bars[index].close-bars[index].open)/atr),
        diagnostic_Level_input=asdict(make_level(bars,index,profile,atrs,p)),
        working_level_quality=dict(API='Frozen select_working_levels with one diagnostic Level/profile; no standalone working_level_quality API exists in this frozen version.',
            all_per_price_quality_gates_pass=bool(selected), audit=quality,
            no_inflection_status_fabricated=True,
            limits='Single-profile probe excludes cross-profile channel modifications. Its historical contacts and reaction episodes may predate the selected BSU; do not call this an independent Aug29 reversal proof.'),
        conditional_spacing=dict(API='enforce_minimum_spacing', target_result=target_spacing_result,
            saved_pre_spacing_eligible_candidates=len(eligible),target_score=scores[PRICE],
            competing_score=scores.get(target_spacing_result.get('stronger_price')),
            assumption='Other saved candidate scores, channel outcomes and pre-spacing eligibility are held fixed; this is not a complete detector rerun.'),
        nearest_display=dict(distance_ATR=level.distance_atr,maximum_ATR=p.nearest_window_atr,
            passes=level.distance_atr<=p.nearest_window_atr,
            interpretation='Separate current-price display scope, not invalidation of a historical level.'),
        origin_specific_evidence=dict(events_in_first20bars=after, origin_contact=origin_contact,
            first_structural_reaction_available_UTC=utc(bars[origin_contact['reaction_confirmed_index']].open_time+DAY),
            raw_ordinary_close_milestones=raw_milestones,
            strict_inflection_context=inflection_context(bars,index,'L',atr,p),
            actual_origin_ordinary_departures=own, fast_departure_trace=ordinary_trace,
            distinction='Structural1.5ATR reaction, working2ATR/efficiency/LP-stop quality, and inflection2.5ATR plus broad context are different existing gates. The first raw2.5ATR close does not itself cause the frozen inflection detector to accept this origin.'),
        findings=[
            'Per-price working quality passes because the full profile has a historical July7-July11 ordinary episode, not because Aug29 has an accepted own reaction.',
            'Aug30 andSep1 are two distinct LP events, never confirming contacts or positive strength. The origin-specific ordinary_departures branch stops on the secondLP without a previously established clean hold.',
            'The existing1.5ATR structural reaction first becomes available atSep11 00UTC fromSep10close. The raw2.5ATR ordinaryclose criterion is first met bySep16close, availableSep17 00UTC; the broader60bar context still rejects the inflection.',
            'Conditional saved-score spacing rejects107432.6 in favor of108988.0; preserving the target until working selection alone does not guarantee final retention.',
            'At the frozen2026evaluation date the level is also beyond the nearest3ATR display window; display omission must not be called lack of historical validity.'
        ],
        limitations=['No new thresholds, origin detector or author-level fitting.',
            'All dates name UTC bar opens; explicit available_at values add the completedD1 interval.',
            'No fabricated PN, inflection or clean-hold flags; current range ratio1.4417466 is below1.8.',
            'Historical July contacts and later October contacts affect the full2026snapshot; they must not be backdated as evidence available onAug29.'],
        all_checks_passed=True, production_changed=False, state_changed=False)
    assert quality['decision']=='kept' and not own
    assert target_spacing_result['reasons']==['too_close_to_stronger_level']
    assert target_spacing_result['stronger_price']==108988.
    assert raw_milestones['2.5']['open_UTC'].startswith('2025-09-16')
    assert all(sha(ROOT/path)==digest for path,digest in manifest.items())
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(output=str(output.relative_to(ROOT)),sha256=sha(output),
        quality=quality['decision'],score=quality['strength_score'],spacing=target_spacing_result,
        first_raw_reversal=raw_milestones['2.5']['available_at_UTC'])))


if __name__ == '__main__':
    main()
