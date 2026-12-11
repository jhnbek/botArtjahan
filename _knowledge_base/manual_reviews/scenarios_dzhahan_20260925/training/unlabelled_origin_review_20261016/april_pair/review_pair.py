"""Bounded, read-only replay of two frozen BTC profiles; no graph discovery.

Run from repository root: .venv/Scripts/python.exe -X utf8 -B <this-file>
Only this directory's report.json and summary.json are written.
"""
from copy import deepcopy
from dataclasses import asdict, fields, replace
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import importlib
import importlib.util
import json
import math
import re
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'AGENTS.md').exists())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE = T / 'mirror_availability_20261016'
OLD = T / 'author_97963_roles_20261015/candidate_checks'
C = BASE / 'candidate'
DAY = 86400000
PRICES = (83774.3, 84244.0)
BINDINGS = {}


def bind(path):
    path = Path(path)
    BINDINGS[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8'))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def dump(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014')]
NAME = '_bounded_april_pair'
spec = importlib.util.spec_from_file_location(NAME, C / '__init__.py', submodule_search_locations=[str(C)])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
d = importlib.import_module(NAME + '.engine.level_discovery')
s = importlib.import_module(NAME + '.engine.level_selection')
st = importlib.import_module(NAME + '.engine.level_structure')
hist = importlib.import_module(NAME + '.engine.level_history')
scale = importlib.import_module(NAME + '.author_scale')
from knowledge_bot.scenario_author_piercing import classify_level_piercing
from knowledge_bot.scenario_author_atr import closed_author_atr


def main():
    current = read(BASE / 'result/snapshot.json')
    previous = read(OLD / 'baseline_snapshot.json')
    oldpre = read(OLD / 'baseline_preselection.json')
    newpre = read(BASE / 'result/preselection.json')
    context = read(BASE / 'result/historical_PN_context.json')
    full = context['full_history_resolution']
    raw = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    rows = [r for r in raw if r['open_time_ms'] + DAY <= current['as_of_ms']]
    bars = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.0) for r in rows]
    local, window = hist.daily_level_history(bars, interval='1d', as_of_ms=current['as_of_ms'])
    offset = window['start_index']
    assert offset == 152 and len(bars) == 701 and len(local) == 549
    atrs = st.atr_series(local, d.DiscoveryParams().atr_period)
    oldp = d.DiscoveryParams(**read(OLD / 'baseline546_params.json'))
    oldaud = {r['price']: r for r in previous['selection_audit']}
    newaud = {r['price']: r for r in current['selection_audit']}
    pre = {'old': {r['price']: r for r in oldpre}, 'new': {r['price']: r for r in newpre}}
    pnew = d.DiscoveryParams(research_PN_lineage_origins=tuple(context['retained_origins']))

    def assess(row, p):
        level = d.Level(**deepcopy(row))
        profile = level.structure
        # Only this profile's source events can affect its frozen ordinary contacts.
        own_events = tuple(row['automatic_origin_exclusions'])
        constraints = tuple((c['timestamp'], c['kind'], c['price']) for e in own_events for c in e.get('suppressed_contacts', []))
        p = replace(p, automatic_origin_events=own_events, automatic_origin_exclusions=constraints)
        chop = s.interaction_chopping(local, level.price, profile['events'], atrs, p)
        contexts = s.stopping_contexts(local, level.price, profile['events'], p, chop['runs'], origin_index=level.bsu_index)
        episodes = s.ordinary_departures(local, level.price, profile['events'], p, contexts=contexts)
        evidence = s.origin_evidence(local, level, profile, contexts, episodes, p, chop['runs'])
        confluence = s.level_type_confluence(local, level, profile)
        terms = dict(reaction_quality=sum(sorted((e['best']['quality'] for e in episodes), reverse=True)[:2]),
            episode_count=0.4 * min(len(episodes), 4), precise_contacts=0.35 * min(profile['precise_contact_count'], 4),
            mirror=1.0 if profile.get('mirror_pair') else 0.0,
            clean_limit=1.0 if profile.get('clean_limit_group') else 0.0,
            round_origin=1.0 if profile.get('reinforced_round_origin') else 0.0,
            inflection=4.0 if level.inflection_check.get('status') == 'confirmed' else 0.0,
            round_price=0.5 if profile.get('round_price_context') else 0.0,
            higher_timeframe=1.0 if level.higher_timeframe_confirmed else 0.0,
            stopped_movement=evidence['stopped_movement_score'], density=evidence['density_score'],
            body=evidence['body_strength_score'], type_confluence=confluence['strength_bonus'],
            chop_penalty=-p.working_interaction_chop_penalty * chop['fraction'])
        score = max(0.0, sum(terms.values()))
        return dict(score=score, terms=terms, contexts=[dict(index=i, kind=k, **v) for (i,k),v in contexts.items()],
            episodes=episodes, origin_evidence=evidence, confluence=confluence, chop=chop)

    replay = {}
    checks = {}
    for version, p in [('old', oldp), ('new', pnew)]:
        replay[version] = {}
        for price in PRICES:
            result = assess(pre[version][price], p)
            saved = (oldaud if version == 'old' else newaud)[price]
            checks[f'{version}_{price}_score_matches'] = math.isclose(result['score'], saved['strength_score'], abs_tol=1e-12)
            replay[version][str(price)] = hist.rebase_bar_indices(result, offset)
    delta = {k: replay['new']['83774.3']['terms'][k] - replay['old']['83774.3']['terms'][k]
             for k in replay['new']['83774.3']['terms']}
    ablated = deepcopy(pre['new'][83774.3])
    ablated['structure']['events'] = [deepcopy(e) for e in pre['old'][83774.3]['structure']['events']]
    ablated['structure']['precise_contact_count'] = pre['old'][83774.3]['structure']['precise_contact_count']
    ablated['basis_tags'] = pre['old'][83774.3]['basis_tags'][:]
    ablation = assess(ablated, pnew)
    checks['restoring_old_event_mask_recovers_old_score'] = math.isclose(ablation['score'], oldaud[83774.3]['strength_score'], abs_tol=1e-12)

    selected_indices = [126,130,131,132,152,161,162,163,164,165,166,167,168,177,178,179,180,181,182,185,394,402,403,404,405,406,407]
    ohlc = []
    for i in selected_indices:
        row = rows[i]
        inputs = [dict(open_time_ms=r['open_time_ms'], close_time_ms=r['open_time_ms'] + DAY,
                       open=r['open'], high=r['high'], low=r['low'], close=r['close']) for r in rows[i-10:i]]
        author = closed_author_atr(inputs, row['open_time_ms'], interval_ms=DAY)
        a = scale.author_atr_at(bars, i)
        assert math.isclose(a, author['value'], abs_tol=1e-12)
        ohlc.append(dict(global_index=i, local_index=i-offset, open_UTC=utc(row['open_time_ms']), closed_at_UTC=utc(row['open_time_ms']+DAY),
            **{k:row[k] for k in ['open','high','low','close']}, prior_author_ATR=a,
            body_ATR=abs(row['close']-row['open'])/a, range_ATR=(row['high']-row['low'])/a,
            PN=(row['high']-row['low']) >= 1.8*a,
            input_rows_SHA256=sha256(json.dumps(inputs, sort_keys=True, separators=(',',':')).encode()).hexdigest(),
            author_ATR_audit=author))
    events = {str(i): [e for e in full['events'] if i in e.get('indices', [e['index']]) and e['kind']=='L'] for i in [180,405]}
    proof = []
    for i in [180,405]:
        for e in events[str(i)]:
            projected = hist.rebase_bar_indices(deepcopy(e), -offset)
            guard = st.independent_foreign_confirmation(local, 83774.3, projected, d.structure_params(pnew), atrs)
            proof.append(dict(global_index=i, foreign_origin_price=e['origin_price'], foreign_origin_index=e['origin_index'],
                foreign_origin_known_UTC=utc(e['origin_known_at_ms']), foreign_event_known_UTC=utc(e['known_at_ms']),
                projected_parent_present=any(r['price']==e['origin_price'] for r in context['retained_origins']),
                accepted_foreign_LP_exception_result=guard,
                own_line_piercing=classify_level_piercing(83774.3, rows[i]['low'], 'short')))
    nodes = [r for r in full['nodes'] if r['origin']['price'] in [83774.3,88560.1,85007.7,86055.5]]
    role_audit = [r for r in full['contact_role_audit'] if r['origin_index']==166 and r['price']==83774.3]
    ledger = [r for r in full['causal_state_ledger'] if r.get('node_id') in {n['id'] for n in nodes}]

    preferences = read(T / 'author_reaction_priority_20261016/source_preferences_v13.json')
    primary = []
    for key in ['origin_quality','history','weak_internal']:
        v=preferences['primary_contexts'][key]
        # Preference context format is frozen; retain the complete source specification.
        primary.append(dict(name=key, preference_specification=v))
    queue = read(BASE / 'next_level_review_queue.json')
    contexts = next(r for r in queue['entries'] if r['price']==83774.3)['primary_KB_contexts']
    for record in contexts:
        source=record['primary_source']; path=bind(ROOT/source['path'])
        text=path.read_text(encoding='utf-8').splitlines()
        primary.append(dict(**source, exact_context='\n'.join(text[source['line_start']-1:source['line_end']])))
    scope_instruction = read(T/'foreign_contact_scope_20261014/author_instruction.json')
    changed = read(T/'author_reaction_priority_20261016/changed_origins_review.json')
    journal_path=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
    journal=[json.loads(line) for line in journal_path.read_text(encoding='utf-8').splitlines()]
    exact=[]; nearby=[]; exact_date_origins=[]
    for line,r in enumerate(journal,1):
        if r.get('price') in PRICES: exact.append(dict(line=line, record=r))
        origin_date=r.get('structure',{}).get('bsu_time') or r.get('bsu_time')
        if origin_date and origin_date[:10] in ['2025-04-05','2025-04-06']:
            exact_date_origins.append(dict(line=line, price=r.get('price'), bsu_time=origin_date,
                action=r.get('action'), label=r.get('label'), reason=r.get('reason_label'), note=r.get('note')))
        if r.get('price') in [83755.3,84254.3,84288.]:
            nearby.append(dict(line=line, price=r['price'], origin_date=r.get('structure',{}).get('bsu_time'),
                action=r.get('action'), label=r.get('label'), review_mode=r.get('review_mode'), reason=r.get('reason_label'), note=r.get('note'),
                transfer_to_April_pair_permitted=False))
    registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    exact_pattern=re.compile(r'(?<![\d.])(?:83774[.,]3|84244(?:[.,]0)?)(?![\d.])')
    def scalar_hits(value, pointer=''):
        result=[]
        if isinstance(value,dict):
            for k,v in value.items(): result+=scalar_hits(v,pointer+'/'+str(k))
        elif isinstance(value,list):
            for i,v in enumerate(value): result+=scalar_hits(v,pointer+'/'+str(i))
        elif isinstance(value,(str,int,float)) and exact_pattern.search(str(value)):
            result.append(dict(json_pointer=pointer,value=value))
        return result
    registry_hits=scalar_hits(registry)
    checks['no_exact_journal_price_label'] = not exact
    checks['no_exact_registry_price_label'] = not registry_hits
    checks['old_parent_events_are_preknown'] = all(e['origin_known_at_ms'] <= rows[int(i)]['open_time_ms']
        for i,events_here in events.items() for e in events_here)
    checks['Apr20_full_event_is_chop'] = any(e['role']=='chop' and e['origin_price']==85007.7 for e in events['180'])
    checks['Dec1_two_full_foreign_LP1_sources'] = len(events['405'])==2 and all(e['role']=='false_breakout' for e in events['405'])
    checks['current_PN_scope_does_not_admit_mirror_exception'] = all(r['accepted_foreign_LP_exception_result'] is None for r in proof)
    checks['own_Dec1_luft_not_breakout'] = not classify_level_piercing(83774.3, rows[405]['low'], 'short')['breakout_confirmed']
    checks['local_and_full_ATR_match_at_pair_contacts'] = all(math.isclose(atrs[i-offset], scale.author_atr_at(bars,i), abs_tol=1e-12) for i in [165,166,178,179,180,405])
    checks['latest_v13_pair_scores_preserved'] = all(next(r for r in read(T/'author_reaction_priority_20261016/result/snapshot.json')['selection_audit'] if r['price']==p)['strength_score']==newaud[p]['strength_score'] for p in PRICES)
    for p in [117896.7,97963.2,59081.4]:
        assert p in newaud
    for module in list(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path and Path(path).suffix=='.py' and (C in Path(path).resolve().parents or 'knowledge_bot' in Path(path).parts or T/'level_chop_context_20261014' in Path(path).resolve().parents): bind(Path(path).resolve())
    for path in [C/'engine/historical_PN_context.py', C/'engine/level_history.py', OUT.parent/'source_checkpoint/AGENTS.md', Path(__file__)]:bind(path)
    report=dict(schema='bounded_April_pair_read_only_review_v1', scope='Two frozen profiles only. No full graph rerun, candidate edit, state edit, new author label or first-availability claim.',
        as_of_UTC=utc(current['as_of_ms']), index_scope='Report replay/OHLC indices global; frozen source profiles local offset152.', window=window,
        saved_pair={str(p):dict(old=oldaud[p],current=newaud[p]) for p in PRICES}, replay=replay, score_delta=delta,
        total_score_delta=sum(delta.values()), old_event_mask_ablation=dict(score=ablation['score'],reason='Sensitivity only, not a proposed correction or author verdict.'),
        pair_gap_price=84244-83774.3, pair_gap_percent=(84244/83774.3-1)*100, configured_spacing_percent=1.5,
        closed_OHLC_rows_SHA256=sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        OHLC_ATR=ohlc, full_foreign_events=events, full_nodes=nodes, historical_ledger=ledger, contact_role_audit=role_audit,
        chronology=[dict(event='Apr5 High84244 origin', index=165, available_after_close_UTC=utc(rows[165]['open_time_ms']+DAY)),
            dict(event='Apr6 High83774.3 origin',index=166,available_after_close_UTC=utc(rows[166]['open_time_ms']+DAY)),
            dict(event='84244 ordinary mirror witness in current saved local profile',index=178,available_after_close_UTC=utc(rows[178]['open_time_ms']+DAY)),
            dict(event='83774.3 mirror witness in current saved local profile; full context calls Apr20 foreign chop',index=180,available_after_close_UTC=utc(rows[180]['open_time_ms']+DAY)),
            dict(event='83774.3 April working reaction best quality',index=182,available_after_close_UTC=utc(rows[182]['open_time_ms']+DAY)),
            dict(event='84244 April working reaction best quality',index=185,available_after_close_UTC=utc(rows[185]['open_time_ms']+DAY)),
            dict(event='Dec1 own-line contact and foreign LP1 closed',index=405,available_after_close_UTC=utc(rows[405]['open_time_ms']+DAY)),
            dict(event='Dec1 structural reaction threshold confirmed',index=406,available_after_close_UTC=utc(rows[406]['open_time_ms']+DAY)),
            dict(event='Dec1 working reaction best quality confirmed',index=407,available_after_close_UTC=utc(rows[407]['open_time_ms']+DAY))],
        chronology_limit='Evidence times in the saved as-of profile; no actual historical discovery or earliest availability has been proved in this two-profile replay.',
        own_vs_foreign_geometry=proof,
        old_Dec1_event=next(e for e in pre['old'][83774.3]['structure']['events'] if e['index']==253),
        new_Dec1_event=next(e for e in pre['new'][83774.3]['structure']['events'] if e['index']==253),
        source_contexts=primary, author_scope_instruction=scope_instruction,
        author_status=dict(exact_journal_matches=exact, exact_registry_scalar_hits=registry_hits, exact_date_journal_origins=exact_date_origins,
            frozen_status_records=[r for r in changed['records'] if r['price'] in PRICES], nearby_labels_not_transferred=nearby,
            exhaustive_new_audit=False, status='unknown'),
        findings=dict(proven='The score delta is wholly explained by the newly credited Dec1 contact and ensuing episode, not stronger credit to the Apr6 origin body.',
            code_cause='Full-history PN resolution suppresses Apr2 High88560.1 under March2 Low85007.7. Projection drops both older outside-window parents, so Dec1 loses the former LP2 mask but receives neither actual full-history LP1 source in its local scoring profile.',
            own_origin='Apr6 has PN geometry, but full PN node is pending: later tested confirmations are foreign chop/LP. Its current ordinary-mirror admission uses Apr20, which is CHOP of March2 in the full event ledger (contact_role_audit uses the broader suppressed_LP_wick label). This does not establish a globally clean independent mirror.',
            origin_strength='Neither April origin receives its own body or own reaction score. Apr5 tail/ATR0.1432 is below0.2; its arrival0.5227 shortcut is vetoed because Apr4 High84736 already traded beyond84244. Apr6 tail/ATR0.09587 and arrival0.11103 pass neither stop threshold. Its large body1.76843ATR is not credited. No confirmed inflection in either profile.',
            foreign_scope='Dec1 low is only 19 below 83774.3 (own luft 0.0226799866%, below 0.03%); foreign LP1 is not a universal ban. Oct14 author accepted an own preexisting PN retest despite another-line LP1. Current exact-PN/same-kind guard does not admit this opposite-side mirror case.',
            error_status='Proven provenance/consumer scope mismatch; no proven author-level wrong-choice or universally forbidden positive credit. Configured old-origin projection is deliberate. Extending/removing strength requires a criterion for this mirror case.',
            unresolved_criterion='Can the Apr6 PN-price/Apr20 opposite-side mirror be independently established when Apr20 is foreign CHOP, and later strengthened by Dec1 own-line luft although Dec1 is foreign LP1 of preknown outside-window parents? If allowed, what reaction/body/limit strength is attributable to the own line? No universal answer or exact pair label found. This exceeds the same-kind preconfirmed PN scope of the Oct14 exception.',
            admissible_narrow_next_step='Attach full foreign-event provenance as score-neutral diagnostic to the existing contact. Preserve own geometry and independent-admission evidence separately. Do not automatically remove the origin, add old parent levels, alter the 18 month window, transfer nearby rejection, or convert this observation to ordinary strength.',
            required_future_controls=['117896.7/Sep18 author-approved preexisting same-kind PN confirmation must remain valid','97963.2/Nov13 historical relation remains score0 and cannot become ordinary LP strength','59081.4 own June5/June24 limit remains valid but does not acquire fabricated fast reaction','Own LP, LP2/chop, explicit rejection, unknown provenance and future events retain their guards']),
        protected_baseline={str(p):newaud[p] for p in [117896.7,97963.2,59081.4]}, checks=checks,
        all_checks_passed=all(checks.values()), source_bindings=BINDINGS)
    dump('report.json',report)
    brief={k:report[k] for k in ['schema','score_delta','total_score_delta','findings','checks','all_checks_passed']}
    dump('summary.json',brief)
    print(json.dumps(brief,ensure_ascii=False,indent=2))
    assert report['all_checks_passed']


if __name__=='__main__':main()
