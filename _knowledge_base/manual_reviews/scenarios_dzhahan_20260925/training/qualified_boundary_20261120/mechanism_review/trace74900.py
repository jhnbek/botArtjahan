"""Source/role contrast from saved guard frames, without PN or selection replay."""
import hashlib
import json
from pathlib import Path
import runpy
from datetime import datetime, timezone

OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
HASHES = {}
DAY = 86400000


def read(path):
    data = path.read_bytes()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def main():
    evidence = read(OUT / 'consumer_evidence.json')
    frames = read(OUT / 'guarded_frames.json')
    source = read(T / 'author_88560_choice_20261029/source_preferences_v38.json')
    registry = read(T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    coverage = read(T / 'author_area_79423_20261029/historical_coverage.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    snapshot = read(T / 'held_PN_catalog_20261030/result/snapshot.json')
    # Imports and saved fixtures only: setup() does not call any discovery/PN producer.
    harness = runpy.run_path(str(OUT / 'verify.py'))
    modules, _, _, bars = harness['setup']()
    frame = next(x for x in frames['frames'] if x['closed_count'] == 554)
    params = modules['level_discovery'].DiscoveryParams(**frame['params'])
    prefix = bars[:554]
    g = modules['level_structure']
    native = g.level_profile(prefix, 74900., 510, 'H',
        modules['level_discovery'].structure_params(params), g.atr_series(prefix, params.atr_period))
    roles = [x for x in native['events'] if x['index'] in (510, 511, 539, 547)]
    paths = [x for x in evidence['attribution']['applied_paths'] if x['subject_price'] == 74900.]
    boundary = paths[0]['boundary']
    consumer = next(x for x in evidence['consumers'] if x['price'] == 74900.)
    l07 = source['sources']['spacing_and_rejections_20260924_levels_5']
    direct_l07 = read(ROOT / l07['path'])['levels'][5]
    journal_path = ROOT / '_knowledge_base/user_level_feedback.jsonl'
    journal_bytes = journal_path.read_bytes()
    HASHES[journal_path.relative_to(ROOT).as_posix()] = hashlib.sha256(journal_bytes).hexdigest()
    journal = [json.loads(line) for line in journal_bytes.decode('utf-8-sig').splitlines() if line]
    notes = []
    for number in (23, 131, 167, 170, 172, 211, 213, 229, 230):
        r = journal[number - 1]
        notes.append(dict(journal_line=number, record={k: r[k] for k in
            ('recorded_at', 'action', 'price', 'bsu', 'note', 'human_explanation', 'reason_labels') if k in r},
            source_kind='preserved_journal_record_not_verified_verbatim_chat'))
    exact_target_records = [r['id'] for r in registry if r.get('target', {}).get('price') == 76053.9]
    exact_journal_lines = [i + 1 for i, r in enumerate(journal) if r.get('price') == 76053.9]
    ohlc = []
    for index in (510, 511, 512, 513, 514, 515, 516, 539, 547, 553, 554, 555, 556, 557, 558, 559, 560, 561):
        bar = market['bars'][index]
        ohlc.append(dict(index=index,
            date=datetime.fromtimestamp(bar['open_time_ms'] / 1000, timezone.utc).date().isoformat(),
            open_time_ms=bar['open_time_ms'], actual_close_ms=bar['open_time_ms'] + DAY,
            **{k: bar[k] for k in ('open', 'high', 'low', 'close')}))
    before_april = next(x for x in consumer['before'] if x['best']['index'] == 554)
    at_prior_best = next(x for x in paths if x['evaluated_through_index'] == before_april['best']['known_index'])
    first_cross = next(x for x in paths if x['evaluated_through_index'] == 555)
    checks = dict(
        source_L07_exactly_preserved=direct_l07 == l07['record'],
        M07_still_source_accepted=next(x for x in coverage['rows'] if x['id'] == 'M07')['required'] is True,
        April29_already_named_confirmation=any(x['date'] == '2026-04-29' and x['role'] == 'confirmation' for x in direct_l07['touches']),
        March16_already_named_inflection=direct_l07['inflection_bsu_date'] == '2026-03-16',
        no_exact_76053_registry_target=not exact_target_records,
        no_exact_76053_journal_target=not exact_journal_lines,
        J172_is_Apr22_low76100=journal[171]['price'] == 76100. and journal[171]['bsu']['time'].startswith('2026-04-22'),
        J229_is_other_low_same_March17_bar=journal[228]['price'] == market['bars'][511]['low'],
        selected_boundary_is_March17_high=boundary['price'] == market['bars'][511]['high'],
        mirror_second_contact_is_J172_bar=boundary['native_mirror_witness']['contacts'][1]['index'] == 547 and market['bars'][547]['low'] == journal[171]['price'],
        full_native_guard_frame_precedes_subject=frame['closed_count'] == 554,
        boundary_evidence_known_before_subject=boundary['known_index'] == 547 < 554,
        March17_is_native_own_LP_of74900=any(x['index'] == 511 and x['role'] == 'false_breakout' for x in roles),
        April14_is_native_own_chop_of74900=any(x['index'] == 539 and x['role'] == 'chop' and x['known_index'] == 540 for x in roles),
        same_role_bars_are_boundary_ordinary_group=any(x['kind'] == 'separated_stopping_group' and x['indices'] == [511, 539] for x in boundary['native_boundary_qualification']['evidence']),
        only_April_episode_removed=([x['best']['index'] for x in consumer['before']] == [510,554,694]
            and [x['best']['index'] for x in consumer['after']] == [510,694]),
        subject_price_touch_still_real=market['bars'][554]['low'] == 74900.,
        April30_crosses_candidate_boundary=market['bars'][555]['open'] < boundary['price'] < market['bars'][555]['close'],
    )
    for path in (OUT / 'trace74900.py', OUT / 'verify.py',
                 STAGE / 'candidate/engine/boundary_qualification.py',
                 STAGE / 'candidate/engine/late_contact_attribution.py',
                 STAGE / 'candidate/engine/level_structure.py'):
        HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    report = dict(schema='qualified_boundary_74900_source_role_contrast_v1',
        all_checks_passed=all(checks.values()), checks=checks, source_hashes=HASHES,
        scope='Read-only diagnostic with saved exact guarded554 frame; no PN replay, no new label, no selector or runtime edit.',
        author_area=dict(id='M07', source=l07, source_exact_review_record=direct_l07,
            source_limits='74900 area, March16 inflection, April29 confirmation and the preference over73768/76200 are already answered. This does not label the whole April29-May6 move as exclusive74900 strength.'),
        adjacent_saved_decisions=notes,
        exact_boundary_label_search=dict(registry_records=len(registry), journal_records=len(journal),
            exact_target_price=76053.9, registry_hits=exact_target_records, journal_hits=exact_journal_lines,
            scope='Bounded exact-target check plus v38 related records, not an exhaustive search of unsaved conversation.',
            prohibited_transfers=['J229 negative73323.9 is the low ofMarch17; it does not label the high76053.9.',
                'J172 negative76100/April22 is the second mirror contact, but does not by itself disprove a March17/April14 same-kind group.',
                'J230 negative76200.9/April8 2025 is a different historical endpoint.']),
        OHLC=ohlc,
        guarded_prefix_subject_roles=roles,
        chosen_boundary=boundary,
        native_before_april_reaction=before_april,
        after_native_contact_indices=[x['best']['index'] for x in consumer['after']],
        partition_at_cross={k: v for k, v in first_cross['partition'].items() if k != 'steps'},
        partition_at_old_best={k: v for k, v in at_prior_best['partition'].items() if k != 'steps'},
        current_native_audits=[{k: x.get(k) for k in ('price','bsu_index','bsu_time','decision','reasons','strength_score','representative_price')}
            for x in snapshot['selection_audit'] if x['price'] in (74900.,76053.9,76100.,76010.3)],
        finding='The upper boundary is independently recognizable by unchanged native rules. Its qualifying March17 reaction and March17/April14 group simultaneously use the native LP/chop wick events of74900. This is overlapping structural evidence, not proof of comparative causal ownership. Ordinary role or a valid group alone cannot settle which nearby level owns the later growth.',
        next_question=dict(status='optional_new_contrast_not_sent',
            answered_parts_not_to_repeat=['74900 is retained','March16 is an inflection','April29 confirms74900','76100/April22 was rejected for weak reaction'],
            text='Вы уже оставили 74 900 и назвали 29 апреля его подтверждением. Отдельный вопрос про High 17 марта 2026 — 76 053,9: есть снижение 17–22 марта, повторный High 14 апреля 76 010,3 и касание снизу 22 апреля 76 100 (последнюю линию вы ранее отвергли за слабую реакцию). Даёт ли это самостоятельную силу верхней границе, или эти касания относятся к работе 74 900? По каким барам различить их силу, когда после Low 29 апреля 74 900 начинается рост 30 апреля — 6 мая?',
            forced_binary=False, numeric_allocation_not_requested=True),
        implementation_authorized=False, new_heuristic_proposed=False,
        limitation='This contrast does not justify removing all foreign LP/chop participants or requiring every native score to remain unchanged.')
    (OUT / 'contrast74900.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),
        failed=[k for k,v in checks.items() if not v],sha256=hashlib.sha256((OUT/'contrast74900.json').read_bytes()).hexdigest())))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
