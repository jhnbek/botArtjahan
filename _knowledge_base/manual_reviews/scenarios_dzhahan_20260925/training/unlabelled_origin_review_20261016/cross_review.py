"""Independent bounded review of april_pair and winter_pair; writes only cross_review.json.

No PN discovery is called. The only native replay attaches channels to 4/5 saved
profiles. Chart pixels are reproduced in memory from frozen real OHLC and metadata.
The author's choice stays unknown; this script does not independently review its
author's separate april_mirror analysis.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import ast
import importlib
import importlib.util
import json
import math
import subprocess
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = OUT.parent
BASE = T / 'mirror_availability_20261016'
OLD = T / 'author_97963_roles_20261015/candidate_checks'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86400000
BINDINGS, CHECKS = {}, []


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def bind(path):
    path = Path(path)
    BINDINGS[path.relative_to(ROOT).as_posix()] = digest(path)
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def check(name, value, evidence=None):
    row = {'name': name, 'passed': bool(value)}
    if evidence is not None:
        row['evidence'] = evidence
    CHECKS.append(row)


def close(a, b):
    return math.isclose(a, b, rel_tol=0, abs_tol=1e-12)


def check_bindings(name, bindings):
    wrong = []
    for path, expected in bindings.items():
        actual = digest(ROOT / path)
        BINDINGS[path] = actual
        if actual != expected:
            wrong.append({'path': path, 'expected': expected, 'actual': actual})
    check(name, not wrong, {'count': len(bindings), 'mismatches': wrong})


def check_quotes(name, specifications):
    result = []
    for spec in specifications:
        spec = spec.get('preference_specification', spec)
        path = bind(ROOT / spec['path'])
        start = spec.get('line_start', spec.get('start_line'))
        end = spec.get('line_end', spec.get('end_line'))
        expected = next(spec[k] for k in ('excerpt', 'exact_context', 'context_read', 'text') if k in spec)
        actual = '\n'.join(path.read_text(encoding='utf-8').splitlines()[start - 1:end])
        result.append({'path': spec['path'], 'lines': [start, end],
                       'hash_matches': digest(path) == spec['sha256'], 'exact_quote_matches': actual == expected})
    check(name, all(x['hash_matches'] and x['exact_quote_matches'] for x in result), result)


def working_terms(row, audit):
    p = row['structure']
    episodes = audit['reaction_episodes']
    evidence = audit['origin_evidence']
    return {
        'reaction_quality': sum(sorted((e['best']['quality'] for e in episodes), reverse=True)[:2]),
        'episode_count': .4 * min(len(episodes), 4),
        'precise_contacts': .35 * min(p['precise_contact_count'], 4),
        'mirror': float(bool(p.get('mirror_pair'))),
        'clean_limit': float(bool(p.get('clean_limit_group'))),
        'round_origin': float(bool(p.get('reinforced_round_origin'))),
        'inflection': 4. * bool(audit['confirmed_inflection']),
        'round_price': .5 * bool(p.get('round_price_context')),
        'higher_timeframe': float(bool(row['higher_timeframe_confirmed'])),
        'stopped_movement': evidence['stopped_movement_score'],
        'density': evidence['density_score'], 'body': evidence['body_strength_score'],
        'type_confluence': audit['type_confluence']['strength_bonus'],
        'chop_penalty': -4. * audit['interaction_chopping']['fraction'],
    }


def main():
    april = read(OUT / 'april_pair/report.json')
    summary = read(OUT / 'april_pair/summary.json')
    winter = read(OUT / 'winter_pair/review.json')
    for p in ('april_pair/review_pair.py', 'winter_pair/review.py', 'render_bars.py', 'render_role_context.py'):
        bind(OUT / p)
    check_bindings('april_bound_sources_unchanged', april['source_bindings'])
    check_bindings('winter_bound_sources_unchanged', winter['checked_hashes'])
    check_bindings('baseline_candidate_preferences_labels_results_unchanged', read(OUT / 'source_bindings.json'))
    check_bindings('runtime_active_model_guard_unchanged', read(OUT / 'runtime_before.json'))
    check('april_summary_exact_subset', all(april[k] == v for k, v in summary.items()))
    check_quotes('april_primary_exact_source_contexts', april['source_contexts'])
    check_quotes('april_scope_author_primary_contexts', april['author_scope_instruction']['primary_KB_contexts'])
    check_quotes('winter_primary_exact_source_contexts', winter['author_evidence']['primary_contexts'])
    check_quotes('winter_exact_code_contexts', winter['code_evidence'])

    raw = read(RAW)['bars']
    current = read(BASE / 'result/snapshot.json')
    previous = read(OLD / 'baseline_snapshot.json')
    pre = {stage: {r['price']: r for r in read(path)} for stage, path in (
        ('old', OLD / 'baseline_preselection.json'), ('new', BASE / 'result/preselection.json'))}
    audits = {stage: {r['price']: r for r in snap['selection_audit']}
              for stage, snap in [('old', previous), ('new', current)]}
    closed = [r for r in raw if r['open_time_ms'] + DAY <= current['as_of_ms']]
    offset = audits['new'][90589.8]['bsu_index'] - pre['new'][90589.8]['bsu_index']
    check('closed701_local549_offset152_raw598_working25', len(closed) == 701 and offset == 152
          and len(closed[offset:]) == 549 and len(pre['new']) == 598
          and sum(r['decision'] == 'kept' for r in current['selection_audit']) == 25)
    check('april_closed_OHLC_hash', sha256(json.dumps(closed, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
          == april['closed_OHLC_rows_SHA256'])
    arithmetic = {}
    for stage in ('old', 'new'):
        arithmetic[stage] = {}
        for price in (83774.3, 84244., 90589.8, 90599.9):
            terms = working_terms(pre[stage][price], audits[stage][price])
            total = max(0, sum(terms.values()))
            arithmetic[stage][str(price)] = {'terms': terms, 'sum': total, 'saved': audits[stage][price]['strength_score']}
            check(f'{stage}_{price}_independent_working_sum', close(total, audits[stage][price]['strength_score']))
            if price in (83774.3, 84244.):
                check(f'{stage}_{price}_april_terms_exact', terms == april['replay'][stage][str(price)]['terms'])
                saved = april['saved_pair'][str(price)]['old' if stage == 'old' else 'current']
                check(f'{stage}_{price}_april_audit_identity', saved == audits[stage][price])
    delta = {k: arithmetic['new']['83774.3']['terms'][k] - arithmetic['old']['83774.3']['terms'][k]
             for k in arithmetic['new']['83774.3']['terms']}
    check('april_delta_sum', delta == april['score_delta'] and close(sum(delta.values()), april['total_score_delta'])
          and close(sum(delta.values()), audits['new'][83774.3]['strength_score'] - audits['old'][83774.3]['strength_score']), delta)
    check('april_unchanged_other_price_score', audits['new'][84244.]['strength_score'] == audits['old'][84244.]['strength_score'])
    check('april_origin_reactions_empty', all(audits['new'][p]['origin_evidence']['own_reactions'] == [] for p in (83774.3, 84244.)))
    check('april_new_reaction_only_Dec1', [e['index'] for e in audits['old'][83774.3]['reaction_episodes']] == [180]
          and [e['index'] for e in audits['new'][83774.3]['reaction_episodes']] == [180, 405])

    graph = read(BASE / 'result/historical_PN_context.json')
    full = graph['full_history_resolution']
    for i, role, parents in [(180, 'chop', {85007.7}), (405, 'false_breakout', {85007.7, 86055.5})]:
        events = [e for e in full['events'] if i in e.get('indices', [e['index']]) and e['kind'] == 'L']
        check(f'april_full_foreign_events_{i}', events == april['full_foreign_events'][str(i)]
              and {e['origin_price'] for e in events} == parents and all(e['role'] == role for e in events))
        check(f'april_closed_foreign_provenance_{i}', all(e['origin_known_at_ms'] <= closed[i]['open_time_ms']
              and e['known_at_ms'] == closed[e['known_index']]['open_time_ms'] + DAY for e in events))
    oldparent = next(n for n in full['nodes'] if n['origin']['price'] == 88560.1)
    check('old_Apr2_parent_suppressed_not_restore_candidate', oldparent['status'] == 'suppressed'
          and oldparent['active_parent'] is False and 88560.1 not in {r['price'] for r in full['retained_origins']})
    check('older_foreign_parents_outside_projection', all(not any(x['price'] == p for x in graph['retained_origins']) for p in (85007.7, 86055.5)))
    penetration_percent = (83774.3 - closed[405]['low']) / 83774.3 * 100
    check('Dec1_own_luft_below_003_percent', 0 < penetration_percent < .03, penetration_percent)

    for r in winter['records']:
        price = r['price']
        check(f'winter_{price}_saved_audits', r['old_selection'] == audits['old'][price] and r['current_selection'] == audits['new'][price])
        check(f'winter_{price}_structural_scores', r['old_structural_score'] == pre['old'][price]['structure']['strength_score']
              and r['current_structural_score'] == pre['new'][price]['structure']['strength_score'])
        check(f'winter_{price}_working_score_unchanged', audits['old'][price]['strength_score'] == audits['new'][price]['strength_score'])
        check(f'winter_{price}_origin_OHLC', r['origin']['OHLC'] == {k: closed[r['origin']['global_index']][k] for k in ('open','high','low','close')})
    chain = winter['channel_causal_chain']
    ch = chain['new_Jan4_price_channel']
    window = closed[offset + ch['start_index']:offset + ch['end_index'] + 1]
    counts = {str(p): sum(86252.6 <= b['close'] <= p for b in window) for p in (90589.8, 90599.9)}
    marginal = [offset + ch['start_index'] + j for j,b in enumerate(window) if 90589.8 < b['close'] <= 90599.9]
    check('winter_17_vs18_of30_from_raw_OHLC', len(window) == 30 and counts == {'90589.8':17,'90599.9':18}
          and counts == chain['inside_counts_out_of_30'] and marginal == [412] and closed[412]['close'] == 90598., counts)
    check('winter_threshold_exact_no_rounding', 17/30 < .60 <= 18/30)
    check('winter_channel_predates_Jan4_origin', offset + ch['end_index'] < audits['new'][90599.9]['bsu_index'])

    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(OUT)]
    package_name = '_independent_pair_crossreview'
    candidate = BASE/'candidate'
    spec = importlib.util.spec_from_file_location(package_name, candidate/'__init__.py', submodule_search_locations=[str(candidate)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[package_name] = package
    spec.loader.exec_module(package)
    st = importlib.import_module(package_name+'.engine.level_structure')
    discovery = importlib.import_module(package_name+'.engine.level_discovery')
    params = st.StructureParams()
    check('winter_actual_channel_threshold_060', params.channel_min_inside == .60)
    bars = [discovery.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in closed[offset:]]
    atrs = st.atr_series(bars,14)
    for name, stage, prices in [
        ('old_four_profiles','old',(86252.6,91254.5,90589.8,90599.9)),
        ('current_five_profiles','new',(86148.4,86252.6,91254.5,90589.8,90599.9)),
        ('current_without_86148_4_control','new',(86252.6,91254.5,90589.8,90599.9))]:
        profiles = [deepcopy(pre[stage][p]['structure']) for p in prices]
        for p in profiles:
            p['strength_score'] -= min(2,len(p['channels']))
            p['channels'] = []
        st.attach_channels(bars, profiles, params, atrs)
        actual = {str(p['price']): {'channels':p['channels'],'strength_score':p['strength_score'],
                  'priority':[v if v != float('inf') else 'positive_infinity' for v in st.profile_priority(p)]} for p in profiles}
        check('independent_bounded_channel_'+name, actual == chain['replay'][name])
    check('winter_structural_bonus_1_only_Jan4', pre['new'][90599.9]['structure']['strength_score'] - pre['old'][90599.9]['structure']['strength_score'] == 1
          and pre['new'][90589.8]['structure']['strength_score'] == pre['old'][90589.8]['structure']['strength_score'])
    check('winter_Dec13_rejected_same_area_not_spacing', audits['new'][90589.8]['reasons'] == ['same_area_qualified_origin']
          and audits['new'][90589.8]['representative_price'] == 90599.9 and audits['new'][90599.9]['decision'] == 'kept')

    journal_paths = [r['path'] for r in winter['author_evidence']['journal_archives_reread']]
    targets = (83774.3,84244.,90589.8,90599.9)
    hits = []
    for path in journal_paths:
        for i,line in enumerate(bind(ROOT/path).read_text(encoding='utf-8-sig').splitlines(),1):
            if line.strip():
                r = json.loads(line)
                if r.get('price') in targets and r.get('symbol') == 'BTCUSDT' and r.get('interval') == '1d':
                    hits.append({'path':path,'line':i,'record':r})
    check('scoped_eight_journal_archives_no_exact_pair_labels', len(journal_paths) == 8 and not hits, hits)
    for historic in winter['author_evidence']['historical_git_journals_reread']:
        content = subprocess.run(['git','show',historic['commit']+':'+historic['path']],cwd=ROOT,capture_output=True,check=True).stdout
        records = [json.loads(x) for x in content.decode('utf-8-sig').splitlines() if x.strip()]
        exact = [r for r in records if r.get('price') in targets and r.get('symbol') == 'BTCUSDT' and r.get('interval') == '1d']
        check('historical_journal_'+historic['commit'][:8], sha256(content).hexdigest() == historic['sha256'] and not exact)
    check('unknown_labels_preserved', april['author_status']['status'] == 'unknown'
          and set(winter['author_status'].values()) == {'unknown'}
          and all(r['direct_author_status']=='unknown' for r in april['author_status']['frozen_status_records']))
    check('nearby_labels_not_transferred', all(r['transfer_to_April_pair_permitted'] is False for r in april['author_status']['nearby_labels_not_transferred'])
          and winter['author_evidence']['nearby_90513_6_explicitly_not_transferred'][0]['record']['price'] == 90513.6)
    check('cause_not_author_error', winter['demonstrated_vs_unassessed']['confirmed_bug'] is None
          and winter['candidate_change_proposed'] is False and winter['author_label_change_allowed'] is False
          and 'no proven author-level wrong-choice' in april['findings']['error_status'])
    check('no_earliest_engine_availability_claim', winter['time_scope']['earliest_actual_full_engine_selection_proved'] is False
          and 'no actual historical discovery or earliest availability' in april['chronology_limit'])

    # Importing the renderer defines functions only; do not call its file-writing render().
    renderer = importlib.import_module('render_bars')
    from PIL import Image, ImageDraw
    env, chart_specs = {}, []
    tree = ast.parse((OUT/'render_bars.py').read_text(encoding='utf-8'))
    main_node = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    def literal(node):
        if isinstance(node,ast.Name): return env[node.id]
        if isinstance(node,(ast.List,ast.Tuple)): return [literal(x) for x in node.elts]
        return ast.literal_eval(node)
    for node in main_node.body:
        if isinstance(node,ast.Assign): env[node.targets[0].id] = literal(node.value)
        if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and getattr(node.value.func,'id',None)=='render':
            chart_specs.append([literal(x) for x in node.value.args])
    role_tree = ast.parse((OUT/'render_role_context.py').read_text(encoding='utf-8'))
    chart_specs += [[literal(x) for x in n.value.args] for n in role_tree.body if isinstance(n,ast.Expr)
                    and isinstance(n.value,ast.Call) and getattr(n.value.func,'id',None)=='render']
    chart_checks = []
    for name,title,panels in chart_specs:
        metadata = read(OUT/'charts'/f'{name}.json')
        png = bind(OUT/'charts'/f'{name}.png')
        check(name+'_source_and_image_hash', metadata['raw_sha256'] == digest(RAW) and metadata['chart_sha256'] == digest(png))
        fig=Image.new('RGB',(2400,1540),'white'); draw=ImageDraw.Draw(fig)
        boxes=[(25,100,1188,755),(1212,100,2375,755),(25,780,1188,1435),(1212,780,2375,1435)]
        generated=[renderer.panel(draw,box,*args) for box,args in zip(boxes,panels)]
        draw.text((35,25),title,font=renderer.font(32),fill='#172c44')
        draw.text((35,1470),'D1, UTC. Вертикаль — High–Low; слева — Open, справа — Close. '
                  'Линии алгоритма ещё не оценены автором.',font=renderer.font(22),fill='#526173')
        check(name+'_real_OHLC_pixel_reproduction', fig.tobytes() == Image.open(png).convert('RGB').tobytes())
        check(name+'_metadata_matches_renderer', json.loads(json.dumps(generated)) == metadata['panels'])
        for panel in metadata['panels']:
            expected = [i for i,b in enumerate(raw) if panel['start'] <= datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat() <= panel['end']]
            check(name+'_'+panel['start']+'_exact_historical_indices', expected == panel['bar_indices']
                  and all(raw[i]['open_time_ms']+DAY <= current['as_of_ms'] for i in expected))
        check(name+'_no_synthetic_data_or_added_author_label', metadata['synthetic_data'] is False and metadata['author_labels_added'] is False)
        chart_checks.append({'chart':name, 'role':'supplemental_foreign_role_context' if name=='BTC_foreign_role_context' else 'main_historical_OHLC_comparison',
                             'pixel_reproduction':'in_memory_no_files_written','panels':len(panels)})
    check('three_main_charts_and_one_supplement', len(chart_specs)==4
          and sum(c['role']=='main_historical_OHLC_comparison' for c in chart_checks)==3)
    check('reviewed_inputs_stayed_frozen_during_check', all(digest(ROOT/path)==expected
          for path,expected in BINDINGS.items()))
    check('instructions_use_prepublication_checkpoint', 'AGENTS.md' not in BINDINGS
          and (OUT/'source_checkpoint/AGENTS.md').relative_to(ROOT).as_posix() in BINDINGS)
    bind(Path(__file__))
    result = {'schema':'independent_bounded_pair_cross_review_v1',
        'reviewed_reports':['april_pair/report.json','april_pair/summary.json','winter_pair/review.json'],
        'not_independently_reviewed':['april_mirror analysis (same author as this cross-review)'],
        'scope':'Source hashes and exact excerpts, saved audit arithmetic, actual full-event identities, 4/5-profile channel replay, archived labels, protected baseline/runtime hashes, in-memory real-OHLC chart reproduction. No PN graph or full discovery rerun.',
        'all_checks_passed':all(c['passed'] for c in CHECKS), 'check_count':len(CHECKS), 'checks':CHECKS,
        'working_score_arithmetic':arithmetic, 'april_score_delta':delta,
        'winter_channel_counts':counts, 'winter_marginal_close_global_indices':marginal,
        'charts':chart_checks,
        'conclusions':{
            'april':'Score increase 6.803799301646578 is from newly credited Dec1 ordinary contact/episode under current projected context. Full ledger retains Apr20 foreign CHOP and Dec1 foreign LP1 identities. Deliberate old-parent projection differs from full context; this alone does not prove an author-level error or authorize blanket LP veto.',
            'winter':'Raw counts 17/30 versus18/30 cross existing0.60 channel threshold at Dec8 Close90598. New86148.4 channel partner frees86252.6; one channel bonus changes structural ranking to Jan4 while working scores remain unchanged. This is a reproduced ranking sensitivity, not a demonstrated author preference.',
            'author_status':'All four pair origins remain unknown; no neighboring author label is transferred.',
            'baseline':'Candidate, preferences, raw/result snapshots, saved PN graph, labels, runtime and active-model/LP-guard files match pre-review bindings.',
            'limits':'Bounded profile replays do not establish earliest whole-engine availability or validate a changed formula. No candidate/code/label change is authorized by this review. Generalization remains unresolved.'},
        'checked_hashes':BINDINGS}
    (OUT/'cross_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':result['all_checks_passed'],'checks':len(CHECKS),
                      'failed':[c for c in CHECKS if not c['passed']],'checked_hashes':len(BINDINGS)},ensure_ascii=False))
    assert result['all_checks_passed']


if __name__ == '__main__':
    main()
