"""Bounded read-only OHLC/reaction audit. Writes only beside this script."""
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'limit_group_quality_20261023'
DAY = 86400000
HASHES = {}


def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def read(p):
    return json.loads(bind(p).read_text(encoding='utf-8-sig'))


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def source_quote(path, lines):
    text = bind(ROOT / path).read_text(encoding='utf-8-sig').splitlines()
    return {'path': path, 'quotes': [{'line': n, 'exact_text': text[n-1]} for n in lines]}


def main():
    source_report = read(BASE / 'contact_62810/report.json')
    old = read(BASE / 'contact_62810/evidence.json')
    inputs = read(T / 'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    snapshot = read(BASE / 'result/snapshot.json')
    prefs = read(T / 'author_one_ATR_spacing_20261026/source_preferences_v33.json')
    accumulation = read(T / 'author_channel_accumulation_20261022/author_reply.json')
    continuation = read(T / 'weak_68839_continuation_20261020/author_reply.json')
    holding = read(T / 'separated_holding_rule_20261022/author_reply.json')
    registry = read(T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    journal_path = bind(ROOT / '_knowledge_base/user_level_feedback.jsonl')
    journal = [json.loads(s) for s in journal_path.read_text(encoding='utf-8-sig').splitlines() if s.strip()]

    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]
    name = '_62810_reaction_review'
    spec = importlib.util.spec_from_file_location(name, BASE/'candidate/__init__.py', submodule_search_locations=[str(BASE/'candidate')])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    modules = {n: importlib.import_module(name+'.engine.'+n) for n in [
        'level_discovery','level_structure','level_selection','independent_mirror_certificate',
        'reaction_credit_context','breakout_chain','breakout_attribution','breakout_path']}
    d,g,s,cert = (modules[n] for n in ['level_discovery','level_structure','level_selection','independent_mirror_certificate'])
    bars = [d.Bar(**b) for b in inputs['bars']]
    atrs = inputs['atrs']
    offset = inputs['global_offset']
    p = d.DiscoveryParams()
    gp = g.StructureParams(**inputs['structure_params'])
    ownp = cert.own_geometry_params(gp)
    profile = deepcopy(old['local_probe']['scoped_current_profile'])
    price, origin, contact = 62810.0, 446, 508
    chop = s.interaction_chopping(bars, price, profile['events'], atrs, p)
    contexts = s.stopping_contexts(bars, price, profile['events'], p, chop['runs'], origin_index=origin)
    episodes = s.ordinary_departures(bars,price,profile['events'],p,contexts=contexts)
    target = next(e for e in episodes if e['index']==contact)
    event = next(e for e in profile['events'] if e['index']==contact and e['kind']=='L')
    credited_start = modules['reaction_credit_context'].excluded_reaction_credit(bars,price,event,profile['events'],contexts[contact,'L'])
    attribution = snapshot['breakout_attribution']

    prefix_checks = []
    for end in range(contact,517):
        prefix = bars[:end+1]
        pp = cert.closed_params(ownp,end+1)
        # Own geometry ONLY: role chronology diagnostic, not a new all-owner admission.
        prof = g.level_profile(prefix,price,origin,'L',pp,atrs[:end+1])
        interaction = s.interaction_chopping(prefix,price,prof['events'],atrs[:end+1],p)
        context = s.stopping_contexts(prefix,price,prof['events'],p,interaction['runs'],origin_index=origin)
        ep = s.ordinary_departures(prefix,price,prof['events'],p,contexts=context)
        target_ep = [x for x in ep if x['index']<=contact<=x['end_index']]
        prefix_checks.append({'closed_through_local':end,'closed_through_global':end+offset,
            'available_at_UTC':iso(bars[end].open_time+DAY),
            'own_roles_after_Aug13':[{'local_index':e['index'],'global_index':e['index']+offset,
                'role':e['role'],'known_index_local':e['known_index'],'known_at_UTC':iso(bars[e['known_index']].open_time+DAY),
                'confirms_level':e['confirms_level']} for e in prof['events'] if e['index']>=contact],
            'target_episode':target_ep,
            'own_geometry_only_not_current_all_owner_admission':True})

    table=[]
    fixed_atr=event['atr']
    previous=price
    cumulative_path=0.
    for i in range(contact,517):
        b=bars[i]
        step=b.close-previous
        cumulative_path+=abs(step)
        roles=[e for e in profile['events'] if e['index']==i]
        table.append({'local_index':i,'global_index':i+offset,'date_UTC':iso(b.open_time)[:10],
            'available_at_UTC':iso(b.open_time+DAY),'OHLC':asdict(b),
            'scoped_own_roles':[e['role'] for e in roles],
            'signed_close_step_from_prior_close_or_level':step,
            'close_minus_62810':b.close-price,'close_minus_62810_divided_by_Aug13_ATR':(b.close-price)/fixed_atr,
            'cumulative_close_path_from_62810':cumulative_path,
            'entire_bar_strictly_above_62810':b.low>price,
            'close_above_author_upper_65770':b.close>65770})
        previous=b.close

    exact_reg=[x['id'] for x in registry if x.get('target',{}).get('price') in (price,62810.5)]
    exact_journal=[i+1 for i,x in enumerate(journal) if x.get('price') in (price,62810.5)]
    direct_sources=[]
    for fname in ('author_reply.json','author_instruction.json','author_confirmation.json','author_followup.json'):
        for path in T.glob('*/'+fname):
            try:content=json.loads(path.read_text(encoding='utf-8-sig'))
            except (ValueError,UnicodeError):continue
            quote=content.get('verbatim',content.get('exact_quote',''))
            if isinstance(quote,str) and any(term in quote.replace(' ','') for term in ['62810','62810.5','13августа','16августа','17августа']):
                direct_sources.append({'path':bind(path).relative_to(ROOT).as_posix(),'exact_quote':quote})

    primary=[source_quote('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',[603,609,635,641,647,661]),
        source_quote('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',[85,93,101]),
        source_quote('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',[21,27,33,137]),
        source_quote('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md',[643,649,669,677,691,697])]
    chart_manifest=read(OUT/'chart_manifest.json')
    for artifact in chart_manifest['artifacts']:bind(OUT/artifact)
    checks={
        'prior_contact_audit_passed':source_report['all_checks_passed'],
        'all_prior_audit_bindings_still_match':all(hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h for f,h in source_report['source_hashes'].items()),
        'local_global_offset_152':offset==152,
        'OHLC_source_slice_exact':all(all(getattr(b,k)==market[i+offset][k] for k in ('open','high','low','close')) and b.open_time==market[i+offset]['open_time_ms'] for i,b in enumerate(bars)),
        'daily_bars_contiguous':all(bars[i+1].open_time-bars[i].open_time==DAY for i in range(len(bars)-1)),
        'native_diagnostic_episode_exactly_reproduced':episodes==old['local_probe']['native_ordinary_reaction_episodes'],
        'native_Aug13_episode_distance_13_920577':abs(target['best']['distance_atr']-13.92057703363033)<1e-12,
        'entry_gain_zero_because_Aug14_step_negative':target['best']['entry_gain_excluded_atr']==0 and bars[509].close<bars[508].close,
        'own_chop_Aug16_Aug17_retained':all(any(e['index']==i and e['role']=='chop' for e in profile['events']) for i in [511,512]),
        'prefix_diagnostic_no_future_event_clocks':all(e['known_index_local']<=x['closed_through_local'] for x in prefix_checks for e in x['own_roles_after_Aug13']),
        'no_prior_body_continuation_credit_exclusion_at_Aug13':credited_start is None,
        'no_native_breakout_match_62810_or_Aug13':not any(x['origin_price']==price or x['origin_index']==660 for x in attribution['observations']),
        'native_exact_chain_screens_fail_at_Aug13_quote_and_actual_wick':all(modules['breakout_chain'].screen_origin(bars,contact,q,'L') is None for q in [price,62810.5]),
        'no_exact_62810_labels_in_registry_or_journal':not exact_reg and not exact_journal,
        'upper_boundary_body_cross_on_Aug19':bars[514].open<65770<bars[514].close,
        'Aug20_continuation_entirely_above_65770':bars[515].low>65770,
        'Aug18_whole_bar_above_line':bars[513].low>price,
        'not_claiming_Aug13_to_Aug15_monotonic_rebound':bars[509].close<bars[508].close and bars[510].close<bars[508].close,
        'episode_close_arithmetic_exact':abs((bars[516].close-price)/fixed_atr-target['best']['distance_atr'])<1e-12,
        'Aug16_LP_reclassified_to_chop_only_at_Aug17_close':any(e['global_index']==663 and e['role']=='false_breakout' for e in prefix_checks[3]['own_roles_after_Aug13']) and all(any(e['global_index']==idx and e['role']=='chop' and e['known_index_local']==512 for e in prefix_checks[4]['own_roles_after_Aug13']) for idx in [663,664]),
        'first_native_strong_episode_is_Aug19_close_after_upper_cross':not any(x['target_episode'] for x in prefix_checks[:6]) and bool(prefix_checks[6]['target_episode']),
        'chart_sources_and_artifacts_bound':chart_manifest['source_sha256']==hashlib.sha256((T/'author_71805_mirror_20261023/mirror_experiment/inputs.json').read_bytes()).hexdigest() and all(hashlib.sha256((OUT/f).read_bytes()).hexdigest()==h for f,h in chart_manifest['artifacts'].items()),
    }
    save('diagnostic.json',{'checks':checks,'all_checks_passed':all(checks.values()),
        'scope':'diagnostic_only_no_selector_no_fresh_full_PN_no_runtime_mutation',
        'index_coordinates':{'local_to_global_offset':offset,'technical_origin_global':598,'contact_global':660},
        'fixed_contact_prior_author_ATR':fixed_atr,
        'working_reaction_parameters':{k:v for k,v in asdict(p).items() if k.startswith('working_reaction_') or k.startswith('working_min_reaction_')},
        'native_scoped_episode_local':target,'own_interaction_runs_after_Aug13':[r for r in chop['runs'] if max(r['indices'])>=contact],
        'OHLC_and_close_arithmetic':table,'closed_prefix_own_geometry_observations':prefix_checks,
        'attribution_matched_identities':[{k:x[k] for k in ('origin_index','origin_price','kind')} for x in attribution['observations']],
        'arithmetic_segments_not_causal_credit':{
            'Aug13_close_minus_level':bars[508].close-price,
            'Aug13_close_minus_actual_low':bars[508].close-bars[508].low,
            'Aug16_close_minus_level':bars[511].close-price,
            'Aug17_positive_close_step':bars[512].close-bars[511].close,
            'Aug18_close_minus_level':bars[513].close-price,
            'Aug19_close_minus_Aug18_close':bars[514].close-bars[513].close,
            'Aug19_close_to_boundary_component':65770-bars[513].close,
            'Aug19_above_boundary_component':bars[514].close-65770,
            'Aug20_21_positive_close_steps':bars[516].close-bars[514].close,
            'Aug19_21_net_close_change':bars[516].close-bars[513].close,
            'whole_Aug13_to21_level_to_close':bars[516].close-price,
            'no_segment_is_approved_strength_allocation':True}})
    bind(OUT/'diagnostic.json')
    for module in list(modules.values()):bind(Path(module.__file__))
    for f in ['independent_limit_clock.py','level_evidence_strength.py','continuation_context.py','neighbor_spacing.py']:
        bind(BASE/'candidate/engine'/f)
    bind(Path(__file__))
    report={'all_checks_passed':all(checks.values()),'checks':checks,'source_hashes':HASHES,
        'scope':'independent bounded source/OHLC/reaction review; no active files changed; no new author price label or numerical rule',
        'main_conclusion':'13.920577 ATR is reproducible native close-path arithmetic after a scoped contact restoration, not established causal reaction credit for 62810. The path includes own LP/chop, a later move inside the named accumulation, its Aug19 upper-boundary cross and Aug20-21 continuation.',
        'author_sources':{'accumulation':accumulation,'Aug20_continuation':continuation,'separated_holding':holding},
        'primary_exact_quotes':primary,
        'chronology':[
            {'bar':'2026-08-13','global_index':660,'known_at_UTC':iso(bars[508].open_time+DAY),'finding':'Low62810.5 is an own touch to62810 and simultaneously foreign LP versus63232.7. Close63461.9 is651.9 above the quote. This supports a small observed rejection, not the later entire move. D1 cannot reconstruct intrabar high/low ordering.'},
            {'bars':'2026-08-14/15','finding':'Aug14 own LP low62505.1 closes63018.5; Aug15 near-touch low62883.3 closes63059.2. Neither close exceeds Aug13 close63461.9. Do not call the whole13-15 interval a sustained rebound.'},
            {'bars':'2026-08-16/17','known_at_UTC':iso(bars[512].open_time+DAY),'finding':'Own lows62676.4/62711.4 pierce62810; native own role is chop, known on Aug17 close. Aug17 rising close64498.1 occurs on that chop bar, not on the original touch.'},
            {'bar':'2026-08-18','known_at_UTC':iso(bars[513].open_time+DAY),'finding':'OHLC64498.1/65041.7/64007.6/64693.2 is wholly above62810. PrimaryKB permits later reconsideration after a whole one-side bar. That is not proof the old Aug13 event caused all later growth.'},
            {'bar':'2026-08-19','known_at_UTC':iso(bars[514].open_time+DAY),'finding':'Open64693.2 to Close69305 crosses author upper65770. Of this4611.8 close step,1076.8 is below/up to65770 and3535 above. This is descriptive arithmetic; no split is a sanctioned score cap.'},
            {'bars':'2026-08-20/21','known_at_UTC':iso(bars[516].open_time+DAY),'finding':'Aug20 low68875 is wholly above65770 and author specifically called growth here uninterrupted continuation when reviewing68839. Closes72992.3/78307.5 add9002.5 afterAug19. This does not label62810 weak or allocate all growth to65770.'}],
        'native_gap':{
            'ordinary_departures_lines':'204-297',
            'start_latch':'The Aug13 close651.9/1113.28=.585566973 crosses the existing .5ATR start latch immediately; later own chop is not entry_context_only and does not end the loop. All closes stay above62810. One ownLP has a negative close step, so positive LP gain deduction iszero. The ten-bar window therefore reachesAug21.',
            'closed_prefix_reclassification':'On close 16 Aug, its piercing is still a second own false_breakout, so repeated entry patterns end the older departure. At close 17 Aug, bars 16/17 are reclassified as chop, known at global 664 close. Their entry_context_only flag is false; the old-contact scan no longer encounters that second LP obstruction. Its first >=2 ATR native episode appears on close 19 Aug, after the 65 770 cross. This is a concrete LP-to-chop reclassification continuity risk, not a requirement for uninterrupted holding.',
            'pre_breakout_arithmetic':f'Before Aug19, the largest close displacement from 62810 is 1883.2 at Aug18 close, or {(bars[513].close-price)/fixed_atr:.12f} fixed Aug13 ATR. It does not meet the unchanged native 2ATR minimum. This is descriptive consumer behavior, not an author strength threshold or a sanctioned 1.69ATR credit.',
            'distance_is_not_raw_score':'The distance 13.920577 is not a direct 13.92-point strength bonus. The existing consumer caps its distance component at 4 before multiplying by efficiency, giving episode quality 3.6995040671269903. This cap does not establish causal attribution.',
            'continuation_guard_scope':'reaction_credit_context checks earlier body-cross continuation at the contact; it cannot partition a later episode that starts with a real rejection and later enters accumulation/breakout.',
            'breakout_guard_scope':'BreakoutAttribution.lookup is populated from technical level origins and an exact adjacent PN/LP/origin/next-bar pattern. Current saved matched origin is80092.3/global698 only. Aug13 is a later contact ofJune12 quote and does not satisfy that screen, even using actual wick62810.5. adjust() returnsNone, not a validated all-clear.',
            'partition_not_applicable_as_is':'breakout_path requires a near boundary at the contact close and crossing on the immediately following close. Here65770 is crossed six days later. Passing a teacher boundary or forcing this split would bypass existing proof/clock contracts.',
            'no_full_native_selection_change_authorized_by_this_review':True},
        'charts':{'preferred_three_panel':'62810_three_panel_OHLC.png','detail':'aug10_22_OHLC.png','overview':'jun12_aug22_overview_OHLC.png','manifest':'chart_manifest.json','visually_reviewed':True,'format':'OHLC bars; no candles; exact source prices; annotations in Russian'},
        'source_answer_status':{'registry_records':len(registry),'journal_records':len(journal),'exact62810_registry_labels':exact_reg,'exact62810_journal_labels':exact_journal,
            'direct_quote_scan':'one-stage-deep author_reply/instruction/confirmation/followup JSON verbatim/exact_quote fields only; absence is bounded, not proof about unavailable conversation history',
            'direct_matches':direct_sources,
            'already_answered':'Foreign LP does not revoke independent own-line contact; strong movement can begin between62240 and65770; Aug20 growth is not independent strength of68839; continuous holding is not mandatory.',
            'not_answered':'Which observed post-Aug13 phase, if any, author regards as strength specifically of62810; whether later independent post-chop reinforcement exists. No exact current working keep/remove label for62810.'},
        'question_recommendation':{
            'needed_for_author_confirmed_causal_allocation':True,'needed_to_repeat_own_contact_or_holding_rule':False,
            'proposed_question_RU':'На графике отмечены Low 12 июня 62 810 и Low 13 августа 62 810,5. Считаете ли вы 62 810 самостоятельным рабочим уровнем? Какие конкретные бары подтверждают его силу, учитывая проколы 14-го и 16–17-го и последующий рост с выходом выше 65 770? Описание накопления 62 240–65 770 сохраняем: оно может сочетаться с существованием этой линии.',
            'avoid_false_dichotomy':'A limit group can exist inside accumulation; existence and strength need not be exclusive choices. The question must not assert all growth belongs to65770 or that62810 was already author accepted.',
            'no_preselected_answer_or_new_numeric_penalty':True},
        'guard_expectations':[
            'Preserve exact own Aug13 contact, foreign63232.7LP evidence, ownAug14LP and Aug16/17chop as distinct typed facts.',
            'Do not turn own chop into an ordinary contact or grant its positive bar displacement as old-contact reaction without independent justification.',
            'Any later recovery must be separately evidenced and closed-time available; preserve possible post-chop recovery instead of a permanent all-future ban.',
            'Do not derive universal minimum bars, ATR cap, percentage haircut or mandatory continuous holding from this case.',
            'Do not transfer62846.8/68839 author rejections to62810 or assume accumulation boundaries own all subsequent movement.',
            'Keep existing author-confirmed1D1ATR stronger-neighbor comparison separate; no3.5% revival; no force-keep.',
            'No entry, TP/SL or PnL conclusion from this diagnostic.' ],
        'recommendation':'Keep the contact-role repair review separate from disputed strength credit. Do not promote unrestricted13.92ATR as source-backed independent strength; seek the narrow bar-specific assessment before a behavioral attribution decision. A future bounded own-chop interruption experiment is an engineering hypothesis requiring separate recovery controls, not an already author-confirmed universal rule.'}
    save('review.json',report)
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'check_count':len(checks),'bindings':len(HASHES),'failed':[k for k,v in checks.items() if not v],'report_sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest(),'direct_matches':len(direct_sources)},ensure_ascii=False))


if __name__=='__main__':
    main()
