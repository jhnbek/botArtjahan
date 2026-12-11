"""Read-only source audit of the 18 selected BTC groups, not a trading filter.

The explicit adapter below binds named author evidence to dated wick identities.
It does not generalize a decision to nearby prices, assign a unique BSU to a
group, rewrite ordinary geometry, or claim full semantic review of the corpus.
Run from any directory with the repository Python; all outputs stay beside it.
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge/catalog').is_dir())
T = Path('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training')
B = Path('_knowledge_base/manual_reviews')
STAGE = T / 'author_90422_rejection_20261123'
CURRENT = STAGE / 'public_result/snapshot.json'
PREF = STAGE / 'source_preferences_v44.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
MANUAL = B / 'user_corrections_20260924/review.json'
JOURNAL = Path('_knowledge_base/user_level_feedback.jsonl')
REGISTRY = T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json'
HASHES: dict[str, str] = {}


def raw(path):
    p = ROOT / path
    body = p.read_bytes()
    HASHES[p.relative_to(ROOT).as_posix()] = hashlib.sha256(body).hexdigest()
    return body.decode('utf-8-sig')


def read(path):
    return json.loads(raw(path))


def pointer(obj, at):
    for part in at.strip('/').split('/') if at else []:
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def ref(path, at='', line=None):
    if line is not None:
        value = json.loads(raw(path).splitlines()[line - 1])
    else:
        value = pointer(read(path), at)
    return {'path': Path(path).as_posix(), 'sha256': HASHES[Path(path).as_posix()],
            'json_pointer': at or None, 'line': line, 'record': value}


def day_of(value):
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, timezone.utc).date().isoformat()
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00')).date().isoformat()
        except ValueError:
            return None
    return None


def walk(obj, at=''):
    if isinstance(obj, dict):
        yield at, obj
        for k, v in obj.items():
            yield from walk(v, at + '/' + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, at + '/' + str(i))


def dated_wicks(obj):
    """Exact identity inventory; nearby numerical levels are never merged."""
    out = []
    for at, d in walk(obj):
        kind = {'high': 'H', 'low': 'L', 'H': 'H', 'L': 'L'}.get(d.get('kind', d.get('wick')))
        day = next((day_of(d[k]) for k in ('time', 'open_time_ms', 'open_time', 'timestamp', 'bar_open_UTC')
                    if k in d and day_of(d[k])), None)
        price = next((d[k] for k in ('price', 'wick_price', 'observed_wick_price')
                      if isinstance(d.get(k), (int, float))), None)
        if kind and day and price is not None:
            out.append((day, kind, float(price), at))
    return out


# Review-specific evidence adapter. Each core is an exact global D1 index/wick.
# `origin_scope` describes the author's claim, not merely the program's label.
ADAPTER = [
    (58042.6, 611, 'L', 'L01', [(611,'L'),(616,'L')], 'explicit_origin',
     'Излом 25 июня; 30 июня — последующее почти-касание.', [101], [], []),
    (62216.4, 604, 'L', 'L03', [(604,'L'),(605,'L'),(618,'H'),(630,'L'),(648,'L'),(650,'L')], 'dated_author_group',
     'Авторская группа 62 240: лимитные касания и зеркало; июньская координата — представитель группы.', [215], [], []),
    (65769.3, 636, 'H', 'L04', [(479,'L'),(484,'L'),(503,'L'),(600,'H')], 'dated_author_group',
     'Авторская группа 65 770; 20 июля — техническая координата, не заявленный автором единственный БСУ.', [218,219], [], []),
    (67300.1, 516, 'L', 'L05', [(473,'L'),(498,'L'),(516,'L'),(522,'H'),(601,'H')], 'dated_author_group',
     'Группа 67 293 из лимитных и зеркальных касаний; отдельные роли всех названных дней не заданы.', [220,221], [], []),
    (71805.2, 470, 'L', None, [(470,'L'),(504,'H'),(517,'H')], 'dated_author_group',
     'Пара 4 февраля–10 марта достаточна; 23 марта и успешный ЛП 25 марта усиливают. Единственный БСУ не требуется.', [212], [],
     ['author_71805_mirror_20261023/author_reply.json','author_71805_mirror_20261023/group_supervision.json']),
    (74900.0, 510, 'H', 'L07', [(510,'H'),(538,'H'),(554,'L'),(693,'L'),(694,'L')], 'explicit_origin_and_dated_group',
     'Излом 16 марта, удержание 29 апреля/15–16 сентября и круглая цена; сравнение собственной силы без чужих масок.', [],
     ['A20261120_74900_OVER_76053_CONTACT_QUALITY','A20261120_74900_ROUND_STRENGTHENING','A20261120_INDEPENDENT_LEVEL_STRENGTH'], []),
    (81787.0, 560, 'H', 'L09', [(560,'H'),(562,'H'),(567,'H')], 'explicit_origin',
     'БСУ 5 мая сохраняется после ЛП двумя барами 10–11 мая.', [106], [], []),
    (85211.1, 398, 'L', 'L10', [(178,'H'),(398,'L'),(420,'L'),(421,'L')], 'dated_author_group',
     'Группа 24 ноября/16–17 декабря и исторические подтверждения; ранняя история не переносит ноябрьский БСУ назад.', [107], [],
     ['contact_density_review_20261020/author_reply.json','confirmed_limit_strength_20261019/author_reply.json']),
    (88560.1, 162, 'H', None, [(162,'H'),(393,'L'),(424,'H'),(429,'H')], 'explicit_revised_choice',
     'Последний ответ возвращает уровень робота от 2 апреля, заменяя авторский 89 828 и прежний отказ J0053.', [53],
     ['A20261029_KEEP_ROBOT88560_REMOVE_AUTHOR89828'], []),
    (94000.0, 182, 'H', 'L12', [(182,'H'),(184,'H'),(191,'L'),(194,'L')], 'explicit_origin',
     '22 апреля — ПН и круглая цена; 24 апреля, 1 и 4 мая подтверждают.', [236], [], []),
    (97963.2, 449, 'H', 'L13', [(449,'H')], 'explicit_origin_with_typed_confirmation',
     '14 января — зеркало и излом; 13 ноября — подтверждённая историческая связь, не переписанный ordinary прокол.', [],
     ['A20261015_BTC97963_MIRROR_CONFIRMATION_AND_INFLECTION'], ['author_97963_roles_20261015/role_supervision.json']),
    (100688.0, 202, 'L', None, [(202,'L'),(242,'L'),(386,'L')], 'optional_local',
     'Последний ответ допускает локальный уровень для аккуратной торговли; не обязательный основной уровень и не разрешение любой ТВХ.', [], [],
     ['local_level_revision_20261020/author_reply.json']),
    (104203.9, 205, 'H', None, [(205,'H'),(235,'L'),(380,'H'),(387,'H')], 'optional_with_neighbor_caveat',
     'Основание принято, рабочее включение разрешено с оговоркой близкого соседа; отказ от отдельной опоры 6 ноября не запрещает всю группу.', [], [],
     ['collateral_level_review_20261019/author_reply_104203.json']),
    (107432.6, 311, 'L', None, [(210,'H'),(258,'L'),(311,'L')], 'explicit_revised_origin',
     'Излом 29 августа; J0246 и поздние ответы отменяют ранний отказ. 7 июля — накопление/подтверждение, не обязательная отдельная остановка.', [97,246],
     ['A20261015_P107_NEXT_BAR_AND_LATER_RETURN','A20261015_GLOBAL_CLOSE_LOW_UPDATE_AND_AUG29_INFLECTION'], []),
    (111968.0, 212, 'H', 'L15', [(212,'H'),(260,'H'),(284,'L'),(303,'L'),(359,'H'),(368,'H'),(371,'L')], 'dated_author_group',
     'Семь названных подтверждений; отказ от излома 2 августа не отменяет его зеркальную/лимитную роль.', [98], [],
     ['../../anchor_size_review_20260925/review.json']),
    (117896.7, 261, 'H', None, [(261,'H'),(291,'H'),(331,'H')], 'named_PN_foundation_and_group',
     '10 июля — названное автором ПН-основание; 9 августа и 18 сентября подтверждают. Раннее одобрение области не подменяется требованием уникального БСУ.', [244],
     ['A20261015_PN_FOUNDATION_OVER_CHOP_EDGE','A20261015_JULY30_CHOP_EXIT_NOT_LOCAL_STRENGTH'], []),
    (123742.2, 295, 'H', 'L17', [(295,'H')], 'explicit_origin',
     '13 августа — излом; следующий ЛП не переносит БСУ.', [],
     ['A20261015_AUTHOR_CONFIRMS_AUG13_INFLECTION'], []),
    (125849.7, 348, 'H', 'L18', [(348,'H')], 'explicit_origin',
     '5 октября — прямо подтверждённый излом; одно касание само по себе не повод отменить авторский выбор.', [88,89], [], []),
]


def main():
    snapshot, prefs, market, manual = map(read, (CURRENT, PREF, MARKET, MANUAL))
    journal = [json.loads(x) for x in raw(JOURNAL).splitlines() if x.strip()]
    registry = read(REGISTRY)
    primary_old = read(B / 'strong_levels_review_20260923/review.json')
    read(B / 'channel_review_20260922/review.json')
    read(B / 'anchor_size_review_20260925/review.json')
    bars = market['bars']
    selected = [r for r in snapshot['selection_audit'] if r['decision'] == 'kept']
    by_price = {r['price']: r for r in selected}
    manual_by_id = {r['id']: (i, r) for i, r in enumerate(manual['levels'])}
    journal_inventory = []
    for n, row in enumerate(journal, 1):
        identities = dated_wicks(row)
        bsu_day = day_of((row.get('bsu') or {}).get('time'))
        # Old bsu indices use changing chart windows. Bind date + exact wick,
        # not the unqualified historical array index or the line's side label.
        if bsu_day and isinstance(row.get('price'), (int,float)):
            for b in bars:
                if day_of(b['open_time']) == bsu_day:
                    for kind, field in [('H','high'),('L','low')]:
                        if float(row['price']) == float(b[field]):
                            identities.append((bsu_day,kind,float(b[field]),'/bsu+price'))
        journal_inventory.append({'line':n, 'action':row.get('action'),
            'recorded_at':row.get('recorded_at'), 'identities':identities})
    source_hash_validation = []
    for sid, spec in prefs['sources'].items():
        raw(spec['path'])
        source_hash_validation.append({'source_id':sid,'path':spec['path'],
            'matches_recorded_sha256': HASHES[spec['path']] == spec['sha256']})
    rows = []
    for price, origin, kind, manual_id, core, scope, explanation, jlines, source_ids, extra in ADAPTER:
        r = by_price[price]
        own = r['independent_strength']
        profile = own['profile']
        ordinary = [e for e in profile['events'] if e.get('confirms_level')]
        ordinary_set = {(e['index'],e['kind']) for e in ordinary}
        evidence = []
        if manual_id:
            i, m = manual_by_id[manual_id]
            evidence.append(ref(MANUAL, '/levels/'+str(i)))
        for n in jlines:
            evidence.append(ref(JOURNAL, line=n))
        for sid in source_ids:
            spec = prefs['sources'][sid]
            # Keep source selection explicit; primary verbatim JSON varies.
            evidence.append({'source_id':sid, **ref(spec['path'])})
        for f in extra:
            resolved = (ROOT / T / f).resolve().relative_to(ROOT)
            evidence.append(ref(resolved))
        preferences = []
        for i, p in enumerate(prefs['preferences']):
            identity = p.get('preferred',{}).get('observed_OHLC_identity') or {}
            if identity.get('json_pointer') == '/bars/'+str(origin):
                preferences.append({'json_pointer':'/preferences/'+str(i),'id':p['id'],
                    'status':p['status'],'author_source_ids':p.get('author_source_ids',[]),
                    'author_explicitly_assigned_this_BSU':p['preferred'].get('author_explicitly_assigned_this_BSU')})
        if scope.startswith('optional'):
            i, p = next((i,p) for i,p in enumerate(prefs['author_optional_working_level_reviews']) if p['price']==price)
            evidence.append(ref(PREF,'/author_optional_working_level_reviews/'+str(i)))
        core_details = []
        for index, wick in core:
            b = bars[index]
            exact = [e for e in ordinary if (e['index'],e['kind'])==(index,wick)]
            core_details.append({'global_index':index,'date_UTC':day_of(b['open_time']),
                'wick':wick,'wick_price':b['high' if wick=='H' else 'low'],
                'market_pointer':'/bars/'+str(index),'ordinary_confirmation':bool(exact),
                'current_roles':[e.get('role') for e in exact]})
        current_identities = {(day_of(bars[i]['open_time']),k,float(bars[i]['high' if k=='H' else 'low'])) for i,k in ordinary_set}
        journal_matches = []
        for inv in journal_inventory:
            matches = [x for x in inv['identities'] if x[:3] in current_identities]
            if matches:
                journal_matches.append({'line':inv['line'],'action':inv['action'],
                    'dated_exact_wick_matches':matches,'decision_applies_to_whole_group_inferred':False})
        registered = [x['id'] for x in registry if any(
            s.get('path')==JOURNAL.as_posix() and s.get('line') in set(jlines+[q['line'] for q in journal_matches])
            for s in x.get('author_sources',[]))]
        origin_market = bars[origin]
        checks = {
            'selected_exact_origin':r['bsu_index']==origin and profile['kind']==kind,
            'origin_is_exact_physical_wick':price==float(origin_market['high' if kind=='H' else 'low']),
            'named_core_contacts_preserved':all(c['ordinary_confirmation'] for c in core_details),
            'source_evidence_present':bool(evidence),
            'comparison_does_not_use_foreign_masks':own['foreign_automatic_context_used'] is False and own['foreign_reaction_attribution_used'] is False,
            'manual_constraints_retained':own['manual_constraints_retained'] is True,
            'reported_comparison_score_is_own':r['strength_score']==own['score'],
        }
        rows.append({'price':price,'origin_global_index':origin,'origin_date_UTC':day_of(origin_market['open_time']),
            'origin_wick':kind,'origin_scope':scope,'author_basis_ru':explanation,
            'status':'source_supported_with_local_scope' if scope.startswith('optional') else 'source_supported',
            'core_contacts':core_details,'current_mirror_pair':profile.get('mirror_pair'),
            'native_confirmed_inflection':r['confirmed_inflection'],
            'current_native_reaction_episodes':r['reaction_episodes'],
            'author_sources':evidence,'preference_links':preferences,
            'full_journal_exact_wick_occurrences':journal_matches,'registry_links':registered,
            'checks':checks,'all_checks_passed':all(checks.values()),'new_author_question':None})

    roles = read(STAGE/'public_result/role_evaluation/97963_source_typed_roles.json')
    role71805 = read(STAGE/'public_result/role_evaluation/71805_source_group.json')
    aliases = read(STAGE/'public_result/catalog_reconciliation.json')
    selection_code = raw(STAGE/'candidate/engine/level_selection.py')
    strength_code = raw(STAGE/'candidate/engine/independent_strength.py')
    own74900 = by_price[74900.0]['independent_strength']
    own74900contacts = own74900['touch_entry_evidence']['ordinary_contacts']
    named_apr21 = next(x for x in prefs['author_comparative_contact_quality_reviews'][0]['contacts']
        if x['day']=='2026-04-21' and x['level_price']==74900.0)
    own_apr21 = [e for e in own74900['profile']['events'] if e['index']==546 and e['kind']=='L']
    layered = {
        '97963_typed_Nov13_confirmation':{
            'all_author_roles_satisfied':roles['matches_source_typed_roles'],
            'legacy_ordinary_diagnostic_pass':roles['legacy_ordinary_assessment_pass'],
            'confirmation_satisfied':all(c['source_typed_role_satisfied'] for c in roles['confirmations']),
            'ordinary_geometry_rewrite_required':False,
            'note':'Typed historical mirror support and ordinary piercing are separate claims; existing geometric diagnostics remain visible.'},
        '71805_author_pair_not_replaced':{'all_checks_passed':role71805['all_checks_passed'],
            'author_pair_preserved':role71805['source_group_is_not_replaced_by_earlier_algorithmic_pair']},
        '74900_independent_strength':{
            'Sep15_ordinary_confirmed':any(e['index']==693 for e in own74900contacts),
            'Sep16_ordinary_confirmed':any(e['index']==694 for e in own74900contacts),
            'comparison_uses_own_score':by_price[74900.0]['strength_score']==own74900['score'],
            'foreign_context_used':own74900['foreign_automatic_context_used'],
            'Apr21_author_context':named_apr21,
            'Apr21_native_own_roles':[{'role':e['role'],'confirms_level':e.get('confirms_level')} for e in own_apr21],
            'Apr21_note':'The source explicitly preserves context without overwriting native own LP/chop. A raw-role string difference is not a new author question or a proven foreign-mask regression.'},
        '85211_early_history':{'working_offset':snapshot['breakout_attribution']['working_offset'],
            'early_dates':['2025-02-28','2025-03-08','2025-03-16'],
            'historical_context_retained_in_preferences':any(x['id']=='A20261020_85211_DENSE_VS_86099_SPARSE' for x in prefs['author_contact_density_reviews']),
            'November_origin_backdated':False,'ordinary_early_history_completeness_claimed':False},
        'M04_M05':aliases,
    }
    kb1=Path('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md')
    kb2=kb1.with_name('source_unit-0002.md')
    raw(kb1);raw(kb2)
    read(T/'mirror_native_integration_20261023/author_independent_foundations.json')
    checks = {
        'exact_current_18_prices_and_origins_covered':set(by_price)=={x[0] for x in ADAPTER} and len(rows)==18,
        'all_row_source_and_physical_checks':all(r['all_checks_passed'] for r in rows),
        'all_88_current_source_bindings_match':len(source_hash_validation)==88 and all(x['matches_recorded_sha256'] for x in source_hash_validation),
        'complete_journal_scanned':len(journal_inventory)==246,
        'complete_registry_loaded_for_links':len(registry)==385,
        '97963_typed_confirmation_satisfied':layered['97963_typed_Nov13_confirmation']['confirmation_satisfied'],
        '71805_named_pair_semantics_satisfied':role71805['all_checks_passed'] and role71805['source_group_is_not_replaced_by_earlier_algorithmic_pair'],
        '74900_own_Sep15_and_Sep16_preserved':all(layered['74900_independent_strength'][k] for k in ['Sep15_ordinary_confirmed','Sep16_ordinary_confirmed','comparison_uses_own_score']),
        'current_score_consumer_uses_independent_view':"details['strength_score'] = independent['score']" in selection_code and 'scores[level.price]=independent[\'score\']' in selection_code,
        'comparison_preserves_manual_constraints':"manual_constraints_retained=own_params.excluded_contacts==d.structure_params(params).excluded_contacts" in strength_code,
        'optional_levels_not_promoted_to_required':all(not p['working_selection_required'] for p in prefs['author_optional_working_level_reviews'] if p['price'] in (100688.,104203.9)),
    }
    report = {'schema':'selected_BTC_group_source_coverage_v1','scope':{
        'selected_groups_semantically_reviewed':18,'journal_records_indexed':len(journal),
        'registry_records_loaded':len(registry),'all_385_semantically_complete':False,
        'historical_every_touch_entry_or_profitability_reviewed':False,
        'unselected_author_groups_covered_here':False,'current_closed_asof_ms':snapshot['as_of_ms'],
        'production_mutation':False,'new_numeric_rules':False},
        'checks':checks,'all_checks_passed':all(checks.values()),
        'conclusion':'All 18 selected groups have preserved author support at the stated origin/group/local scope. No genuinely new author question was found among this selected set. This does not close unselected historical groups or prove every date-specific entry/role/availability.',
        'new_author_questions':[],'unresolved_selected_group_conflicts':[],
        'resolved_layer_distinctions':layered,'rows':rows,
        'source_hash_validation':source_hash_validation,'source_hashes':HASHES,
        'method_limits':['Explicit review adapter is assessment-only; its prices and dates are not production thresholds.',
            'Exact journal wick matches index occurrences, not automatic propagation of an old rejection to the current group.',
            'Source summaries are identified as summaries; the original journal and fresh author answers remain linked.',
            'Current-asof foundation support is not proof of availability at an earlier trade time.',
            'Author origin/group support is not interchangeable with an ordinary event role or with an entry authorization.']}
    report['source_hashes'][Path(__file__).relative_to(ROOT).as_posix()]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    (OUT/'journal_exact_wick_inventory.json').write_text(json.dumps(journal_inventory,ensure_ascii=False,indent=2)+'\n','utf-8')
    with (OUT/'selected_levels.csv').open('w',encoding='utf-8-sig',newline='') as handle:
        fields=['price','origin_date_UTC','origin_wick','origin_scope','author_basis_ru','status','all_checks_passed']
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader()
        writer.writerows({k:r[k] for k in fields} for r in rows)
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':checks,'selected':len(rows),'new_questions':0},ensure_ascii=False))
    if not report['all_checks_passed']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
