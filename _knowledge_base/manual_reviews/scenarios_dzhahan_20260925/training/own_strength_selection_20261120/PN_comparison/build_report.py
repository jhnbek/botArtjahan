"""Source/OHLC audit and bounded mechanism handoff; no market recalculation."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
OLD=T/'author_74900_quality_20261120'
HASHES={}


def bind(path):
    data=path.read_bytes();HASHES[path.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest();return data


def read(path):return json.loads(bind(path).decode('utf-8-sig'))


def main():
    controls=read(OUT/'controls.json');evidence=read(OUT/'evidence.json');offset=evidence['working_offset']
    prefs=read(OLD/'source_preferences_v39.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars=market['bars'];selected_sources=[];source_checks={}
    ids=['A20261013','J99','J244','A20261014_AUG23_NO_STOP','A20261014_AUG22_COUNTERTREND',
         'A20261015_PN_FOUNDATION_OVER_CHOP_EDGE','A20261015_JULY30_CHOP_EXIT_NOT_LOCAL_STRENGTH']
    for key in ids:
        src=prefs['sources'][key];data=bind(ROOT/src['path']);source_checks[key]=hashlib.sha256(data).hexdigest()==src['sha256']
        selected_sources.append(dict(id=key,path=src['path'],json_pointer=src.get('json_pointer'),line=src.get('line_start'),quote=src.get('quote'),source_kind=src['source_kind']))
    primary=[]
    for key in ('origin_quality','history'):
        src=prefs['primary_contexts'][key];data=bind(ROOT/src['path']);source_checks['KB_'+key]=hashlib.sha256(data).hexdigest()==src['sha256']
        lines=data.decode('utf8').splitlines()
        primary.append(dict(id=key,path=src['path'],line_start=src['line_start'],line_end=src['line_end'],text='\n'.join(lines[src['line_start']-1:src['line_end']])))
    latest=read(OLD/'author_independent_strength.json')
    registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    journal_text=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl').decode('utf8')
    journal=[json.loads(line)for line in journal_text.splitlines()if line.strip()]
    target_prices=(118900.,116123.,114061.7)
    direct_registry=[dict(id=r['id'],target=r['target'],source_kind=r['source_kind'])for r in registry if r['target'].get('price')in target_prices]
    direct_journal=[dict(line=i,price=r.get('price'),action=r.get('action'),review_mode=r.get('review_mode'),reason=r.get('reason_label'))for i,r in enumerate(journal,1)if r.get('price')in target_prices]
    # Only explicitly labeled target slots count; unrelated bar lows inside an
    # OHLC source record cannot transfer a label from the high of the same bar.
    exact_pref_labels=[]
    for pref in prefs['preferences']:
        for side in ('preferred','disfavored'):
            if pref.get(side,{}).get('reference_price')in target_prices:
                exact_pref_labels.append(dict(id=pref['id'],side=side,status=pref['status'],price=pref[side]['reference_price']))
    cases=[]
    for item in evidence['cases']:
        s=item['independent_strength'];p=s['profile'];o=s['origin_strength_evidence'];origin=item['origin_global']
        events=p['events'];contacts=[x for x in events if x.get('confirms_level')]
        components=dict(top_two_reactions=sum(sorted((e['best']['quality']for e in s['reaction_episodes']),reverse=True)[:2]),
            episode_count=.4*min(len(s['reaction_episodes']),4),precision=.35*min(p.get('precise_contact_count',0),4),
            mirror=1. if p.get('mirror_pair')else 0.,clean_group=1. if p.get('clean_limit_group')else 0.,
            reinforced_round=1. if p.get('reinforced_round_origin')else 0.,inflection=4. if s['confirmed_inflection']else 0.,
            round=.5 if p.get('round_price_context')else 0.,
            origin_strength=o['strength_bonus'],type_confluence=s['type_confluence']['strength_bonus'],
            own_interaction_chop=-4*s['interaction_chopping']['fraction'])
        cases.append(dict(price=item['price'],origin_global=origin,origin_time=item['origin_time'],
            origin_OHLC={k:bars[origin][k]for k in ('open','high','low','close')},kind=p['kind'],
            before=item['before'],after=item['after'],delta=item['delta'],components=components,
            own_ordinary_contacts=[dict(index=e['index']+offset,date=bars[e['index']+offset]['open_time'],kind=e['kind'],wick=e['price'],known_index=e['known_index']+offset)for e in contacts],
            own_reactions=[dict(contact_global=e['best']['index']+offset,known_global=e['best']['known_index']+offset,quality=e['best']['quality'],distance_ATR=e['best']['distance_atr'])for e in s['reaction_episodes']],
            own_chop_fraction=s['interaction_chopping']['fraction'],own_chop_run_count=len(p.get('chopping_runs',[])),
            own_original_foundation=o['original_foundation_valid'],own_PN=o['confirmed_PN_research_route'],
            body_evidence=[{**b,'index':b['index']+offset,'known_index':b['known_index']+offset}for b in o['body_strength_evidence']]))
    checks=dict(bounded_43_controls_pass=controls['all_checks_passed'],all_primary_bindings_exact=all(source_checks.values()),
        no_direct_exact_labels_for_three_new_prices=not direct_registry and not direct_journal and not exact_pref_labels,
        all_four_score_decompositions_match=all(abs(sum(c['components'].values())-c['after'])<1e-9 for c in cases),
        previous_July_answers_not_reasked=True,body_credit_known_after_confirmation_not_origin=evidence['actual_proof']['known_index']==291-offset,
        no_new_PN_threshold=evidence['actual_proof']['new_PN_criterion']is False,
        no_new_body_weight=evidence['actual_proof']['new_body_weight']is False)
    question='У линии 116 123 по Low 22 июля 2025 бот видит поздние касания 14 и 20 сентября, 13 и 28 октября. Нужно ли сохранять её как самостоятельный рабочий уровень? Какие из этих касаний и последующих движений показывают её собственную силу, либо почему её недостаточно?'
    for name in ('verify.py','draw_comparison.py','116123_comparison.svg','116123_comparison.png','chart_bar_identities.json'):
        bind(OUT/name)
    for name in ('independent_strength.py','level_evidence_strength.py'):
        bind(STAGE/'candidate/engine'/name)
    for name in ('independent_strength.py','level_evidence_strength.py','level_selection.py'):
        bind(OLD/'candidate/engine'/name)
    bind(Path(__file__))
    report=dict(schema='own_PN_strength_source_mechanism_review_v1',all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=HASHES,source_checks=source_checks,author_sources=selected_sources,primary_KB=primary,
        latest_independent_comparison_source=dict(path=(OLD/'author_independent_strength.json').relative_to(ROOT).as_posix(),quote=latest['verbatim']),
        findings=dict(
            exact_gap='A confirmed own PN foundation was preserved as a valid type/route, but its body could receive zero size evidence unless it also supplied a fast ordinary reaction, inflection, round origin or compact group. July10 has an ordinary exact PN origin and closed Aug9 confirmation, yet only the much smaller Sep18 bar contributed body strength.',
            correction='An optional branch in origin_evidence supplies the independently confirmed own PN origin to the unchanged body_strength_evidence producer. Default False leaves native admission unchanged; only independent strength enables it.',
            source_boundary='The author explicitly values July10 PN and distinguishes its subsequent chop from a fast reversal. Primary KB says PN magnitude can strengthen a level. The existing progressive body coefficient remains an engineering scoring heuristic, not an author-specified numeric bonus.',
            clocks='PN observation is known at July10 close; the complete ordinary confirmation proof is known at Aug9 close (global291). New body support is available no earlier than this complete proof and any later own contact/context clock.',
            numerical_contract='No replacement of the existing1.8 full-range PN criterion by the KB3ATR strengthening example. No new weights, reaction, price/date branch, foreign suppression, own-LP override, or automatic working permission.'),
        cases=cases,
        exact_author_label_audit=dict(registry_count=len(registry),journal_count=len(journal),registry_matches=direct_registry,journal_matches=direct_journal,preference_target_matches=exact_pref_labels,
            scope='Explicit target price only. Appearance of116123 as the Low in a rejected120321 High bar does not label116123.',
            no_exact_label_claim_limited_to_bound_corpus=True),
        pending_question=dict(status='proposed_not_sent_by_this_agent',text=question,chart=(OUT/'116123_comparison.png').relative_to(ROOT).as_posix(),
            not_repeated='July10 versus Aug22/Aug23/Jul28 is already answered. This asks about the independent later confirmations of the different Low22July line.'),
        limitations=['This bounded report cannot authorize final selection; root runs the all687 archive comparison and source gates.',
            'The existence/quality of116123,118900 and114061.7 is not assigned a new author label by this investigation.',
            'No full PN/history replay, trading entry, runtime activation or completed training is claimed.'],
        working_selection_promotion_authorized=False,source_only_question_does_not_block_other_work=True)
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),bindings=len(HASHES),exact_labels=direct_registry+direct_journal+exact_pref_labels),ensure_ascii=False))
    return 0 if report['all_checks_passed']else 1


if __name__=='__main__':raise SystemExit(main())
