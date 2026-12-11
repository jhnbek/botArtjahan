"""Bounded J46/114710 triage, with the existing conditional-local reader.

Run with --refresh-reader to reproduce the three bound reader projections.
No selector, discovery, PN, author labels, or candidate files are changed.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
T = Path('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training')
ACTIVE = T / 'author_Aug29_neighbor_20261127'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
READER = T / 'conditional_local_coverage_20261123/conditional_review/evaluate.py'
SOURCES = {}
CHECKS = {}


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def read(p):
    p = Path(p)
    SOURCES[p.as_posix()] = sha(p)
    return json.loads((ROOT / p).read_text(encoding='utf-8'))


def check(name, value):
    CHECKS[name] = bool(value)


def save(name, data):
    (HERE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(refresh):
    inventory = read(T / 'level_group_coverage_20261123/source_inventory.json')
    queue = read(ACTIVE / 'next_actions.json')
    preferences = read(ACTIVE / 'source_preferences_v47.json')
    market = read(MARKET)['bars']
    historical_quality = read(T / 'native_start_priority_20261120/next_quality_review/report.json')
    raw_path = T / 'author_88560_group_20261124/prefixes/current/preselection.json'
    raw_current = read(raw_path)
    reader = None
    if refresh:
        spec = importlib.util.spec_from_file_location('triage_existing_local_reader', ROOT / READER)
        reader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reader)
    cases = []
    target_rows = {}
    for case in ('current', '2026-01-14', '2025-12-17'):
        gate = ACTIVE / 'validation_plan/gates_final' / case
        raw = T / 'author_88560_group_20261124/prefixes' / case / 'preselection.json'
        if case == '2025-12-17':
            raw = T / 'level_group_coverage_20261123/historical_availability/2025-12-17/preselection.json'
        if refresh:
            result = reader.evaluate_paths(preferences=ROOT/ACTIVE/'source_preferences_v47.json',
                snapshot=ROOT/gate/'snapshot.json',preselection=ROOT/raw,working=ROOT/gate/'working_selection.json',
                verification=ROOT/gate/'verification.json',manifest=ROOT/gate/'manifest.json',market=ROOT/MARKET,
                symbol='BTCUSDT',interval='1d')
            save(case + '_conditional_locals.json', result)
        result = read((HERE / (case + '_conditional_locals.json')).relative_to(ROOT))
        snap = read(gate / 'snapshot.json')
        manifest = read(gate / 'manifest.json')
        check(case + ':snapshot_hash_bound', manifest[(gate/'snapshot.json').as_posix()] == SOURCES[(gate/'snapshot.json').as_posix()])
        check(case + ':reader_passed_and_same_snapshot', result['input_checks_passed'] and
              result['source_hashes'][(gate/'snapshot.json').as_posix()] == SOURCES[(gate/'snapshot.json').as_posix()])
        audit = {r['price']: r for r in snap['selection_audit']}
        target_rows[case] = {p: audit[p] for p in (114710.0,114061.7,116123.0,115749.0)}
        reference = next(r for r in result['conditional_local_references'] if r['price'] == 114710.0)
        check(case + ':114710_conditional_local_available_not_entry', reference['available'] and
              reference['status'] == 'author_permitted_conditional_local_reference' and
              not reference['entry_allowed'] and not reference['mandatory_major_working_level'])
        check(case + ':reader_final_selection_matches_snapshot', reference['native_selection_decision'] == audit[114710.0]['decision'] and
              reference['native_selection_reasons'] == audit[114710.0]['reasons'])
        rows = []
        for price in (114710.0,114061.7,116123.0,115749.0):
            r = audit[price]
            own = r['independent_strength']
            rows.append(dict(price=price, origin_index=r['bsu_index'], date=r['bsu_time'], decision=r['decision'],
                reasons=r['reasons'], stronger_price=r.get('stronger_price'), representative_price=r.get('representative_price'),
                own_score=own['score'], native_admission_score=r.get('native_admission_strength_score'),
                ordinary_contacts=own['touch_entry_evidence']['ordinary_contact_count'],
                LP_patterns=own['touch_entry_evidence']['LP_pattern_count'], own_evidence_fields=list(own),
                numeric_entry_quality_rule=reference['machine_entry_quality_rule'] if price == 114710.0 else None))
        cases.append(dict(case=case, snapshot=(gate/'snapshot.json').as_posix(), conditional_local=reference, levels=rows))
    current = target_rows['current']
    ledger = []
    for price in (114710.0,114061.7,116123.0):
        own = current[price]['independent_strength']
        raw = next(x for x in raw_current if x['price'] == price)
        native_by = {(tuple(i + 152 for i in e['indices']), e['kind'], e['role']): e for e in raw['structure']['events']}
        for event in own['profile']['events']:
            if event['role'] not in ('false_breakout', 'false_breakout_two_bar') or not set(event['indices']) & {300,328,342,343,369,370}:
                continue
            ids = event['indices']; candles = [market[i] for i in ids]; high_side = event['kind'] == 'H'
            extreme = max(b['high'] for b in candles) if high_side else min(b['low'] for b in candles)
            penetration = extreme - price if high_side else price - extreme
            margin = price - candles[-1]['close'] if high_side else candles[-1]['close'] - price
            native = native_by.get((tuple(ids),event['kind'],event['role']))
            native_at_start = [e for e in raw['structure']['events'] if e['index'] + 152 == ids[0] and e['kind'] == event['kind']]
            check(f'native_corresponding_endpoint_exists:{price}:{ids}', bool(native_at_start))
            if native is not None:
                check(f'native_same_pattern_clock:{price}:{ids}', native['known_index'] + 152 == event['known_index'])
            check(f'closed_pattern:{price}:{ids}', market[event['known_index']]['open_time_ms'] + 86400000 <= own['as_of_ms'])
            ledger.append(dict(price=price, kind=event['kind'], role=event['role'], indices=ids,
                dates=[b['open_time'][:10] for b in candles], source_role_unchanged=True,
                geometry_layer='own classified pattern; native roles retained separately',
                native_same_pattern=native is not None,
                native_endpoint_roles=[dict(role=e['role'],kind=e['kind'],index=e['index']+152,
                    indices=[i+152 for i in e['indices']],known_index=e['known_index']+152) for e in native_at_start],
                full_pattern_extreme=extreme, penetration_points=penetration,
                penetration_ATR_at_start=penetration/event['atr'], return_close_margin_points=margin,
                return_margin_ATR_at_start=margin/event['atr'], known_index=event['known_index'],
                known_at_ms=market[event['known_index']]['open_time_ms'] + 86400000,
                OHLC=[{k:b[k] for k in ('open_time','open','high','low','close')} for b in candles],
                entry_readiness_proved=False, actual_trade_or_profit=None))
    check('own_count_is_not_author_quality_order', current[116123.0]['independent_strength']['touch_entry_evidence']['LP_pattern_count'] >
          current[114710.0]['independent_strength']['touch_entry_evidence']['LP_pattern_count'])
    check('source_entry_quality_still_undefined', next(x for x in preferences['author_conditional_local_level_reviews']
          if x['price']==114710.0)['numeric_or_machine_entry_quality_rule'] is None)
    source_excerpt_specs = [
        ('local_permission', T/'author_116123_rejection_20261120/local_status_reply.json', 'verbatim'),
        ('relative_116123', T/'author_116123_rejection_20261120/author_instruction.json', 'verbatim'),
        ('LP_confirmation', T/'author_touch_entry_quality_20261120/lp_entry_confirmation.json', 'verbatim'),
    ]
    excerpts = []
    for name,p,field in source_excerpt_specs:
        obj=read(p);excerpts.append(dict(id=name,path=p.as_posix(),pointer='/'+field,quote=obj[field]))
    answers_path=T/'author_touch_entry_quality_20261120/author_answers.json'
    answers=read(answers_path)
    excerpts.append(dict(id='relative_114061_and_entry_quality',path=answers_path.as_posix(),pointer='/answers/1/verbatim',quote=answers['answers'][1]['verbatim']))
    lecture=Path('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md')
    SOURCES[lecture.as_posix()]=sha(lecture)
    lines=(ROOT/lecture).read_text(encoding='utf-8').splitlines()
    excerpts.append(dict(id='primary_clear_contacts_and_shallow_LP',path=lecture.as_posix(),lines=[605,617],quote='\n'.join(lines[604:617])))
    code=ACTIVE/'candidate/engine/level_selection.py'
    SOURCES[code.as_posix()]=sha(code)
    code_lines=(ROOT/code).read_text(encoding='utf-8').splitlines()
    check('spacing_provenance_not_automatic_reselection_contract', 'final rejection is monotone' in '\n'.join(code_lines[764:780]))
    for case in ('2026-01-14','2025-12-17'):
        rows=target_rows[case]
        check(case+':intermediate_spacing_blocker_later_rejected', rows[114710.0]['stronger_price']==115749.0 and rows[115749.0]['decision']=='rejected')
    save('evidence.json',dict(inventory_group=next(x for x in inventory['records'] if x['id']=='LEVEL-J0046'),
        cases=cases,latest_own_and_raw_native_LP_geometry=ledger,primary_excerpts=excerpts,
        prior_quality_contrasts=historical_quality['concrete_contrasts'],
        code_order_reference=dict(path=code.as_posix(),lines=[707,780],excerpt='\n'.join(code_lines[706:780]))))
    SOURCES[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__).relative_to(ROOT))
    check('sources_unchanged',all(sha(Path(p))==h for p,h in SOURCES.items()))
    report=dict(schema='single_group_next_action_source_triage_v1',all_checks_passed=all(CHECKS.values()),checks=CHECKS,
        chosen_group=dict(inventory_id='LEVEL-J0046',price=114710.0,date='2025-07-25',kind='L',role='conditional_local',
            related_comparators=[dict(price=114061.7,date='2025-08-04',kind='L'),dict(price=116123.0,date='2025-07-22',kind='L')]),
        outcome='No lost conditional-local reference found. The remaining concrete task is closed-pattern entry-quality evidence for this already allowed local group, not main-set restoration.',
        checked_potential_mismatch=dict(historical_spacing_reason='114710 names115749 as its earlier spacing blocker;115749 is later rejected.',
            conclusion='This preserves intermediate decision provenance under the explicit monotone late-rejection policy. It is not alone a bug, an author contradiction, or authorization to reselect114710.',
            current_separate_reason='local_held_boundary_inside_confirmed_PN_transition',
            allowed_local_consumer='Existing source-bound reader PASS on current,Jan14,Dec17:114710 available=true,conditional_local,entry_allowed=false.',
            reader_output_files=[c+'_conditional_locals.json' for c in ('current','2026-01-14','2025-12-17')]),
        concrete_remaining_gap='The author requires an excellent entry and distinguishes contact/LP clarity. The current own evidence preserves roles and counts, but does not project full LP-pattern extreme, return-close margin and closed availability as a separate consumer object; the conditional reader correctly leaves entry quality undefined. Counts alone cannot represent the source comparison:116123 has8LP/7ordinary versus1147105LP/5ordinary while116123 remains author-rejected.',
        next_action=dict(name='Add a data-only full-pattern LP geometry consumer for the114710 local group and two dated contrasts.',
            inputs='Existing own classifiedLP1/LP2 with native roles retained separately, full closed OHLC, original ATR at first pattern bar, independently dated foundation certificates.',
            first_test='Sep29–30:114710 LP-H [343] penetrates115.7 and returns696.2;114061.7 LP2-H [342,343] full penetration764.0 and return47.9. Both complete Oct1 00UTC. Use both bars of LP2, not its first event wick only.',
            required_counterexamples=['Sep15 one D1 bar can give opposite-sideLPs at114710 and116123; no intrabar order/two trades inferred.',
                'Aug18 shallow114710 pattern precedes the retained mirror certificate20Aug; separate physical pattern clock from foundation discovery and entry readiness.',
                'Oct27 ownLP geometry can favor rejected116123, but its raw native endpoint is chop. Do not turn own geometric evidence into nativeLP/admission or a global ranking.',
                'Current/Jan14/Dec17 conditional references survive even when main-set selection rejects them.'],
            preserved='Old own/native scores, event roles, reactions, counts, main selection, conditional permissions and trading entry rules remain unchanged.',
            not_authorized='No new quality threshold/weight, profitable-trade claim, automatic entry, globalLP1>LP2 rule, price blacklist or automatic backfill after late veto.',
            success='Reproducible complete geometry with correct clocks and counterexamples; this still does not certify excellent executable entries without the separate scenario context.'),
        question_needed=False,question=None,reason_not_to_ask='The relevant author answers and primaryKB already exist. Next is an evidence consumer and chronology test; do not ask again whether114710 is allowed locally or whether116123/114061.7 are excluded.',
        limits=['Not an assertion that the26 missing identities are author negatives.','Only a bounded group was reviewed, not385sources.',
                'No claim of current main-set selection failure or lost catalogue item.','This does not close broader level-quality or executable-entry validation.'],
        source_hashes=SOURCES,artifact_hashes={'evidence.json':hashlib.sha256((HERE/'evidence.json').read_bytes()).hexdigest()},
        calls=dict(selector=0,discovery=0,PN=0,existing_conditional_reader=3),candidate_changed=False)
    save('report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(CHECKS),failed=[k for k,v in CHECKS.items() if not v])))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--refresh-reader',action='store_true')
    raise SystemExit(main(parser.parse_args().refresh_reader))
