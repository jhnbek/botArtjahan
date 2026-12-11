"""One authorized native pre-Aug10 PN/guard prefix; no selector or score mutation."""
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
DAY = 86400000
BOUND = {}


def read(p):
    BOUND[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return json.loads(p.read_text(encoding='utf-8-sig'))


def main():
    started = time.perf_counter()
    snapshot = read(T/'held_PN_catalog_20261030/result/snapshot.json')
    raw = read(T/'held_PN_catalog_20261030/result/preselection.json')
    market = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    rows = [b for b in market['bars'] if b['open_time_ms']+DAY <= snapshot['as_of_ms']]
    consumer = read(OUT/'mechanism_review/consumer_evidence.json')
    boundary = next(x['boundary'] for x in consumer['attribution']['observations']
                    if x['boundary']['price'] == 116288.2)
    prefs = read(T/'author_88560_choice_20261029/source_preferences_v38.json')
    prior_reply = read(T/'btc_historical_confirmations_20261013/author_instruction.json')
    registry = read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    journal_path = ROOT/'_knowledge_base/user_level_feedback.jsonl'
    BOUND[journal_path.relative_to(ROOT).as_posix()] = hashlib.sha256(journal_path.read_bytes()).hexdigest()
    journal = [json.loads(s) for s in journal_path.read_text(encoding='utf-8-sig').splitlines() if s.strip()]

    sys.path[:0] = [str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name = '_substitute_native_prefix_audit'
    spec = importlib.util.spec_from_file_location(name, OUT/'candidate/__init__.py', submodule_search_locations=[str(OUT/'candidate')])
    package = importlib.util.module_from_spec(spec); sys.modules[name] = package; spec.loader.exec_module(package)
    d = importlib.import_module(name+'.engine.level_discovery')
    g = importlib.import_module(name+'.engine.level_structure')
    late_module = importlib.import_module(name+'.engine.late_contact_attribution')
    bars = [d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in rows]
    owner = SimpleNamespace(full=bars, rows=rows, offset=0, lookup={}, refused={})
    late = late_module.LateContactAttribution(owner,d.DiscoveryParams())
    frame = late.guarded_prefix(292)
    if frame is None:
        raise RuntimeError('Native pre-Aug10 guard unresolved; do not infer PN availability')
    params = late.guarded_discovery_params[292]
    parent = next(o for o in params.research_PN_lineage_origins if o['price']==117896.7 and o['index']==261 and o['kind']=='H')
    profile = g.level_profile(bars[:292],117896.7,261,'H',*frame)
    audit = {x['price']:x for x in snapshot['selection_audit']}
    subject = audit[116288.2]
    episode = boundary['native_boundary_qualification']['evidence'][0]
    atr = episode['event']['atr']
    group = [e for e in next(x['structure'] for x in raw if x['price']==116288.2)['events']
             if e['index']+152 in [291,292] and e.get('confirms_level')]
    native_distance = (rows[295]['close']-116288.2)/atr
    direct_registry = [x['id'] for x in registry if x.get('target',{}).get('price')==116288.2]
    direct_journal = [i+1 for i,x in enumerate(journal) if x.get('price')==116288.2]
    checks = {
        'fresh_guarded_prefix_292_resolved': frame is not None,
        'only_one_native_PN_prefix': late.stats['PN_prefix_count']==1,
        'parent_117896_confirmed_before_Aug10_open': parent['PN']['confirmed'] is True and parent['known_index']==291 and parent['known_at_ms']==rows[292]['open_time_ms'],
        'confirmation_is_exact_Aug9_High117900': parent['evidence']['confirmation']['index']==291 and parent['evidence']['confirmation']['kind']=='H' and parent['evidence']['confirmation']['price']==rows[291]['high']==117900.,
        'confirmation_closed_prefix292_present': any(x['closed_count']==292 and x['cutoff_ms']==rows[292]['open_time_ms'] for x in parent['evidence']['prefix_checks']),
        'two_low_contacts_are_native_ordinary': len(group)==2 and all(x['kind']=='L' and not x.get('entry_context_only') for x in group),
        'qualification_uses_cleanhold_and_same_growth': episode['stopping_context']['basis']=='clean_hold' and episode['stopping_context']['hold_indices']==[291,292] and episode['indices']==[292] and episode['reaction_end_index']==295,
        'fresh_qualification_not_future_to_Sep18': boundary['known_index']==326<331 and episode['known_index']==295<331,
        'Aug10_body_crosses_preexisting_upper_boundary': rows[292]['open']<117896.7<rows[292]['close'],
        'Aug9_close_still_below_upper_boundary': rows[291]['close']<117896.7,
        'subsequent_closes_stay_above_through_scored_end': all(rows[i]['close']>117896.7 for i in range(292,296)),
        'saved_native_distance_arithmetic_matches': abs(native_distance-episode['native_episode']['best']['distance_atr'])<1e-12,
        'independent_held_basis_not_in_quality_certificate': [x['kind'] for x in boundary['native_boundary_qualification']['evidence']]==['native_ordinary_departure'],
        'historical_chop_not_hidden': bool(profile['chopping_runs']) and boundary['currently_chopped'] is True,
        'exact_price_has_no_direct_registry_or_journal_label': not direct_registry and not direct_journal,
        'prior_author_named_Aug9_upper_confirmation': '9 августа 2025' in prior_reply['exact_text'],
        'no_selection_run': True,
    }
    for key,module in list(sys.modules.items()):
        file=getattr(module,'__file__',None)
        if key.startswith(name) and file:
            p=Path(file)
            BOUND[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    primary = ROOT/'knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md'
    BOUND[primary.relative_to(ROOT).as_posix()] = hashlib.sha256(primary.read_bytes()).hexdigest()
    BOUND[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report = {
        'schema':'substitute_boundary_116288_causal_quality_trace_v1',
        'all_checks_passed':all(checks.values()),'checks':checks,
        'scope':{'one_fresh_native_PN_guard_prefix':292,'selector_run':False,'candidate_modified':False,'score_changed':False,'price_labels_changed':False,'global_veto_proposed':False},
        'fresh_pre_Aug10_parent':parent,
        'fresh_pre_Aug10_own_chopping_runs':profile['chopping_runs'],
        'native_guard_counts':{'events':len(params.automatic_origin_events),'constraints':len(params.automatic_origin_exclusions),'PN_origins':len(params.research_PN_lineage_origins)},
        'candidate_identity':{'price':116288.2,'technical_origin_index':291,'date':'2025-08-09','kind':'L','unique_author_BSU_assigned':False},
        'two_genuine_low_contacts':group,
        'qualification_boundary':boundary,
        'active_audit':subject,
        'OHLC': [{'full_bar_ordinal':i,**rows[i]} for i in [*range(288,301),326,327,330,331,332]],
        'diagnostic_distance_partition':{
            'author_prior_ATR_at_Aug10':atr,
            'native_quote_to_Aug13_close_ATR':native_distance,
            'native_quote_to_upper_boundary_ATR':(117896.7-116288.2)/atr,
            'actual_Aug10_low_to_upper_boundary_ATR':(117896.7-rows[292]['low'])/atr,
            'upper_boundary_to_Aug13_close_ATR':(rows[295]['close']-117896.7)/atr,
            'positive_close_steps_above_boundary_ATR':((rows[292]['close']-117896.7)+sum(max(0,rows[i]['close']-rows[i-1]['close']) for i in range(293,296)))/atr,
            'negative_close_steps_preserved_ATR':sum(min(0,rows[i]['close']-rows[i-1]['close']) for i in range(293,296))/atr,
            'this_is_arithmetic_not_replayed_adjusted_strength':True,
            'intrabar_order_or_exclusive_causal_owner_established':False},
        'source_review':{
            'registry_records_scanned':len(registry),'journal_records_scanned':len(journal),
            'exact_116288_registry_labels':direct_registry,'exact_116288_journal_labels':direct_journal,
            'prior_Aug9_statement':prior_reply['exact_text'],
            'statement_scope':'The named Aug9 bar supports the accepted upper117896 area together with Jul10; it does not explicitly judge the Low of that same bar.',
            'primary_path':primary.relative_to(ROOT).as_posix(),'primary_lines':[67,123,143],
            'primary_scope':'Two genuine same-side contacts can establish a limit; this does not prove exclusive ownership of all later movement or comparative superiority over another formed line.',
            'unknown':'No exact author judgment of Low9Aug116288.2 was found in385 registry records,246 directjournal rows and current v38. This bounded search is not an exhaustive allblob corpus audit.'},
        'conclusion':'The new quality certificate is chronologically valid, but its only reaction witness crosses an older independently confirmed upperPN line on the reaction-start bar. It therefore reuses the same unresolved attribution problem as positive evidence for the substitute. Two low contacts and later mirror remain genuine geometric evidence. Raw existence, working priority and ownership of Sep18 decline are distinct claims.',
        'proposed_question':{'status':'NOT_ASKED','new_contrast_not_repeat_upper_label':True,
            'text':'У бара 9 августа 2025 минимум116288,2, а 10 августа минимум116400. Робот видит здесь два удержания снизу и считает рост10–13августа сильной реакцией от этой опоры. Но10августа цена также пробила вверх уже подтверждённый117896,7. Нижнюю пару9–10августа вы считаете самостоятельной сильной опорой, или этот рост преимущественно относится к пробою верхнего уровня? Здесь уточняем именно нижние касания; подтверждение117896,7 максимумом9августа уже сохранено.'},
        'limitations':['Arithmetic does not establish intrabar chronology or exclusive attribution.','Known structuralPN proof does not automatically establish historical working selection.','No universal rule that every lower wick under a breakout is weak is inferred.'],
        'runtime_seconds':round(time.perf_counter()-started,3),'source_hashes':dict(sorted(BOUND.items()))}
    (HERE/'substitute116288.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checks':len(checks),'all_checks_passed':report['all_checks_passed'],'failed':[k for k,v in checks.items() if not v],'seconds':report['runtime_seconds']},ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
