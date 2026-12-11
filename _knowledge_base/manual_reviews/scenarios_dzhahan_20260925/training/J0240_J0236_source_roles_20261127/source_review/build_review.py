"""Read-only J0240 source reconstruction. No engine import, replay or PN run."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
DAY=86400000
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.resolve().relative_to(ROOT).as_posix()
def save(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def ref(p,pointer=None,line=None): return dict(path=rel(p),sha256=sha(p),json_pointer=pointer,line=line)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    journal_lines=journal.read_text(encoding='utf-8').splitlines()
    records={n:json.loads(journal_lines[n-1]) for n in (97,240,245,246)}
    prefs_path=T/'author_88560_group_20261124/source_preferences_v46.json'
    prefs=read(prefs_path)
    benchmark_path=T/'level_revision_20261013/history/benchmark.json'
    benchmark=read(benchmark_path)
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=read(market_path)['bars']
    excerpts=[]; sources={rel(p):sha(p) for p in (Path(__file__),journal,prefs_path,benchmark_path,market_path)}
    def add(p,kind,pointer=None,line=None,text=None,record=None,**more):
        sources[rel(p)]=sha(p)
        excerpts.append(dict(source=ref(p,pointer,line),source_kind=kind,exact_text=text,record=record,**more))
    for n,r in records.items():
        add(journal,'exact_preserved_journal_record_not_original_chat_transcript',line=n,record=r,
            source_line_sha256=hashlib.sha256(journal_lines[n-1].encode('utf-8')).hexdigest())
    direct=[('btc_historical_confirmations_20261013/author_instruction.json','exact_text'),
        ('author_origin_stop_20261014/author_instruction.json','exact_text'),
        ('origin_followthrough_20261015/author_instruction.json','exact_text'),
        ('close_based_inflection_20261015/author_rule.json','clarification_quote'),
        ('close_based_inflection_20261015/author_rule.json','global_scope_quote'),
        ('post_PN_continuation_20261020/author_reply.json','verbatim')]
    for name,key in direct:
        p=T/name; obj=read(p)
        add(p,obj.get('source_kind',obj.get('source','saved_direct_user_message')),'/'+key,text=obj[key])
    anchor_path=ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json'
    add(anchor_path,'preserved_structured_summary_not_verbatim_chat','/examples/6',record=read(anchor_path)['examples'][6])
    for i in (0,1,2,3): add(prefs_path,'derived_source_contract','/preferences/'+str(i),record=prefs['preferences'][i])
    for i in (78,186): add(benchmark_path,'derived_source_scope_and_supersession','/records/'+str(i),record=benchmark['records'][i])
    for key,limits in [('origin_quality',[(455,491)]),('history',[(57,87)]),('weak_internal',[(339,369),(397,405)])]:
        ctx=prefs['primary_contexts'][key]; p=ROOT/ctx['path'];lines=p.read_text(encoding='utf-8').splitlines()
        assert sha(p)==ctx['sha256']
        for lo,hi in limits:
            add(p,'primary_lecture_transcript',line=lo,text='\n'.join(lines[lo-1:hi]),line_end=hi,context_id=key)
    save(OUT/'primary_excerpts.json',dict(schema='J0240_primary_and_derived_sources_separated_v1',excerpts=excerpts))
    facts=[]
    for index in (91,209,210,217,258,311,312,314,324):
        bar=market[index]
        facts.append(dict(full_index=index,source=ref(market_path,'/bars/'+str(index)),
            open_time_ms=bar['open_time_ms'],open_time_UTC=datetime.fromtimestamp(bar['open_time_ms']/1000,timezone.utc).isoformat(),
            actual_close_time_ms=bar['open_time_ms']+DAY,OHLC={k:bar[k] for k in ('open','high','low','close')}))
    snapshots={
        'current':T/'J0242_quality_20261125/replays/current/snapshot.json',
        '2026-01-14':T/'J0242_quality_20261125/replays/2026-01-14/snapshot.json',
        '2025-12-17':T/'J0242_quality_20261125/december_selection/2025-12-17/trial/snapshot.json'}
    observations={};identity_checks=[]
    for date,p in snapshots.items():
        snap=read(p);sources[rel(p)]=sha(p);rows=[]
        for i,row in enumerate(snap['selection_audit']):
            if row['price'] not in (107421.7,107432.6): continue
            own=row['independent_strength']; profile=own['profile'];index=row['bsu_index'];bar=market[index]
            identity_checks.append(row['price']==bar['low'] and
                int(datetime.fromisoformat(row['bsu_time']).timestamp()*1000)==bar['open_time_ms'] and own['origin_index']==index)
            rows.append(dict(source=ref(p,'/selection_audit/'+str(i)),
                **{k:row.get(k) for k in ('price','bsu_index','bsu_time','decision','reasons','confirmed_inflection','representative_price','representative_bsu_time')},
                own_confirmed_inflection=own['confirmed_inflection'],own_mirror_pair=profile.get('mirror_pair'),
                own_origin_evidence=own['origin_strength_evidence'],
                source_role_preservation_observed=own['confirmed_inflection'] if row['price']==107432.6 else row['decision']=='rejected'))
        observations[date]=dict(snapshot=rel(p),as_of_ms=snap['as_of_ms'],rows=rows,
            interpretation='Source-role and representative preservation are separate from final working selection; these are saved observations, not fresh replay.')
    save(OUT/'dated_observations.json',dict(market_identity=dict(exchange='bybit',market='linear',symbol='BTCUSDT',interval='1d'),
        bars=facts,snapshots=observations,full_engine_runs=0,PN_runs=0))
    close_rule=read(T/'close_based_inflection_20261015/author_rule.json')
    may27=benchmark['records'][186];old97=benchmark['records'][78];p107=prefs['preferences'][3]
    checks=dict(journal240_exact_price_date=records[240]['price']==107421.7 and records[240]['bsu']['time'].startswith('2025-05-27'),
        journal240_whole_working_review=records[240]['review_mode']=='working_31_review' and may27['scope']=='line_origin',
        journal240_reasons_exact=records[240]['reason_codes']==['запиленный','нет_реакции'],
        journal240_no_invented_prose=records[240]['note']=='',
        journal240_active_no_supersession=may27['status']=='active' and may27['superseded_by']==[],
        journal246_aug29_origin_explicit='29 августа 2025' in records[246]['note'],
        journal246_manual_price_distinct_from_wick=records[246]['price']==107433.76267693672 and market[311]['low']==107432.6,
        journal245_retired_manual_line_distinct_from_may27=records[245]['price']==106655.4495030607,
        journal97_only_superseded_aug29_type=old97['scope']=='type' and old97['status']=='superseded' and old97['superseded_by']==['LEVEL-J0246'],
        may27_pair_is_inferred_not_direct=p107['status']=='inferred' and not p107['strict_pairwise_training_eligible'],
        july7_is_positive_support_not_negative_origin=prefs['preferences'][1]['status']=='unknown' and prefs['preferences'][1]['pairwise_label'] is None,
        close_rule_strict=close_rule['definition']=='Close[current] < Close[previous]' and close_rule['comparison']=='strict',
        aug30_lower_wick_but_higher_close=market[312]['low']<market[311]['low'] and market[312]['close']>market[311]['close'],
        sep1_LP_not_new_origin=close_rule['case_resolution']['September1']['new_origin_from_LP_wick'] is False,
        all_saved_identity_bindings_valid=all(identity_checks),
        current_pair_distinct_from_historical=observations['current']['rows'][0]['own_mirror_pair']==[210,217] and
            all(observations[x]['rows'][0]['own_mirror_pair']==[91,217] for x in ('2026-01-14','2025-12-17')),
        current_aug29_selected=next(x for x in observations['current']['rows'] if x['price']==107432.6)['decision']=='kept',
        historical_aug29_final_admission_not_passed=all(next(x for x in observations[date]['rows'] if x['price']==107432.6)['reasons']==['too_close_to_stronger_level'] for date in ('2026-01-14','2025-12-17')))
    guard=dict(status='proposed_audit_contract_not_engine_rule',
        input_contract=['Bind exchange/market/symbol/interval, full market hash and as-of; validate date+wick+price against OHLC.',
            'Translate local indices through the saved offset; dates and wick identities are canonical, raw indices alone are not.',
            'Validate ordinary/mirror/LP/chop roles and known clocks separately; missing role proof is unresolved, not an inferred ordinary contact.'],
        rejected_object=dict(date='2025-05-27',wick='L',price=107421.7,role='reviewed_candidate_origin',
            source='J0240',scope='whole reviewed working line anchored at May27; not all levels sharing its price or mirror pair',
            rule='A selected unchanged reviewed May27-origin object requires reconciliation with the saved rejection. Preserve newly material evidence and report an unresolved source scope rather than treating the old verdict as a perpetual blacklist.'),
        accepted_object=dict(date='2025-08-29',wick='L',price=107432.6,manual_line_price=107433.76267693672,
            role='author_assigned_trend_inflection_origin',sources=['J0246','2026-10-14 own stop','2026-10-15 close rule'],
            rule='Preserve the dated Aug29 origin and its independently bound inflection evidence. Do not reassign it to May27, July7, August30 or September1 merely because price/history is shared.',
            no_required_automatic_PN_tag=True),
        separate_outputs=['input_validation','reviewed_origin_rejection','accepted_origin_role_preserved','representative_choice_preserved','final_working_admission'],
        historical_boundary='On saved Jan14 and Dec17 Aug29 role/representative preservation can pass while final working admission is blocked by too_close_to_stronger_level. Report that rejection explicitly; do not call it historical positive selection PASS.',
        mirror_bridge='The current May20 H107292.4 -> May27 L107421.7 pair is contextual shared history. Historical profiles use Jan21 H -> May27 L. Neither one fixed pair nor all aliases of a pair is the source decision identity.',
        own_clock='Saved Aug29 origin evidence is at full index311, known324 (September11 bar close, September12 00UTC); this is a detector observation, not an author-supplied universal confirmation horizon. Do not move later September18/October10 evidence back to August29.',
        no_author_question_needed_now=True)
    negative_checks=[
        dict(case='same mirror core but Aug29 own dated inflection retained',expected='Do not transfer J0240 rejection; report final selection separately.'),
        dict(case='May27 replaced by May19 High107134.3',expected='No J0240 identity match; separate May19 explanation and source contract required.'),
        dict(case='copy Aug29 confirmed_inflection flag onto May27 without origin-bound evidence',expected='Invalid role bridge; a boolean or nearby price does not supply the dated Aug29 origin.'),
        dict(case='change date, wick side, market or exact price while preserving a nearby number',expected='Fail identity binding or classify as unmatched; no nearest-price matching.'),
        dict(case='delete shared mirror pair but exact reviewed May27 origin remains',expected='Do not invent a group match; direct-origin review remains separately scoped.'),
        dict(case='Jan21 historical mirror pair replaces current May20 pair',expected='Do not reject a valid historical role solely for differing from current geometry.'),
        dict(case='shift local/full indices without changing dated OHLC',expected='Same identity after verified offset; reject an unverified/mismatched offset.'),
        dict(case='known_index after snapshot cutoff or missing causal inflection evidence',expected='Role proof unavailable/invalid; no premature positive claim.'),
        dict(case='reactivate J0097 rejection after J0246',expected='Reject stale supersession handling; J0097 was type-only and superseded.'),
        dict(case='turn July7 support into a rejected origin or a mandatory separate stop',expected='Unsupported author label; July7 is positive history/accumulation with no direct negative origin verdict.'),
        dict(case='move Aug29 BSU to Sep1 LP wick or require Aug30 higher Low',expected='Fails author role and close-rule contract; preserve actual OHLC and distinguish LP from origin.'),
        dict(case='Aug30 close equals prior close',expected='Does not update lows; the author comparison is strict. This does not alone prove inflection.'),
        dict(case='Aug29 preserved as representative but rejected by final spacing',expected='Role result may pass; final_working_admission must remain rejected/blocked.'),
        dict(case='later independent formation or explicit supersession materially changes May27 object scope',expected='Preserve the evidence and request scope reconciliation; do not force a permanent old-price prohibition.')]
    save(OUT/'guard_contract.json',dict(contract=guard,negative_checks=negative_checks,negative_checks_status='specified_not_executed_here; parent implements independent evaluator'))
    for p in (OUT/'primary_excerpts.json',OUT/'dated_observations.json',OUT/'guard_contract.json'):
        sources[rel(p)]=sha(p)
    checks['all_bound_sources_unchanged']=all(sha(ROOT/p)==h for p,h in sources.items())
    report=dict(schema='J0240_dated_source_role_review_v1',all_checks_passed=all(checks.values()),checks=checks,source_hashes=sources,
        scope='Independent source reconstruction and saved-output inspection only; no candidate edits, full selection, discovery, PN or author question.',
        conclusion_ru='J0240 отклоняет рабочую линию с опорой Low27May107421.7. J0246 и поздние ответы подтверждают другую датированную опору Low29Aug107432.6 как излом. Общая старая зеркальная пара не превращает эти решения в запрет всей группы.',
        author_explicit=['J0240: working_31_review, запиленный/нет сильной реакции; note пустой.',
            'J0246: назначить БСУ29Aug; ручная линия107433.76267693672 привязана к фактическому Low107432.6.',
            'Oct13: May20 и July7 — исторические подтверждения Aug29.',
            'Oct14/15: Aug29 остановил падение/развернул движение; сравнение с May19 относится к High19May107134.3, не May27.',
            'Oct15: обновить лои = Close[current] < Close[previous] закрытых баров; Aug30 этого не сделал, Sep1 — LP.',
            'Oct20: July7 не назван отдельной остановкой отката; сохранены накопление после July2PN/July4LP и роль подтверждения.'],
        derived_or_model_only=['P107_MAY27 — separate negative plus later positive, status=inferred, pairwise_label=null; это не дословное прямое сравнение двух баров.',
            'Подробности о малых барах внутри канала и заменённой ручной линии находятся в структурированном summary anchor_size/examples/6; не выдавать их за отдельную исходную цитату J0240.',
            'Численные score/body/ATR, выбранная mirror_pair, правило same_area_qualified_origin и дата автоматического known324 — наблюдения модели, не новые авторские законы.',
            'Ни один не-понизившийся Close сам по себе не доказывает излом; автор не дал абсолютного приоритета любого излома, нового порога силы или запрета всех близких цен.'],
        supersession='J0246 отменяет ранний отказ J0097 по Aug29 (type/inflection). J0240 May27 остаётся отдельным active line_origin review. J0245 удалял106655.4495030607; не называть эту буквальную ручную замену удалением107421.7.',
        primary_KB_basis='Origin lecture455–491 separates historical origin from later confirmation. History lecture57–87 explicitly allows a current different level/type at an old price, strengthened by past history. Local-level lecture339–405 distinguishes weak local context without prohibiting every local level.',
        current_vs_historical='Current: May27 rejected as same_area_qualified_origin with Aug29 representative; Aug29 kept. Jan14/Dec17: same representative role preserved, Aug29 confirmed_inflection retained, but final Aug29 rejected too_close_to_stronger_level. Current pair[210,217] and historical pair[91,217] differ.',
        guard_contract=rel(OUT/'guard_contract.json'),primary_excerpts=rel(OUT/'primary_excerpts.json'),saved_observations=rel(OUT/'dated_observations.json'),
        no_new_author_question=True,engine_runs=0,PN_runs=0,full_historical_scope_completed=False,
        limitation='This report specifies audit negatives but does not execute the new machine guard or resolve historical spacing. Source review PASS is not final historical working admission PASS.')
    save(OUT/'report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),sources=len(sources),excerpts=len(excerpts),snapshot_scopes=list(observations)),ensure_ascii=False))

if __name__=='__main__': main()
