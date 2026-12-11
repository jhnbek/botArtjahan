"""Audit author labels for origin ranking; no detector or model is imported.

Only the author's dated origin identifies a bar. Chart clicks are retained
separately from that bar's observed wick. No proximity search invents origins.
"""
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
H=T/'level_revision_20261013/history'
BENCH=H/'benchmark.json'
JOURNAL=ROOT/'_knowledge_base/user_level_feedback.jsonl'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf8'))
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def decimal(x):return Decimal(str(x))
def price_key(x):return str(decimal(x).normalize())
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False)
def unique(items):return list({canonical(x):x for x in items}.values())
def resolve_pointer(value,pointer):
    for k in pointer.strip('/').split('/') if pointer else []:
        k=k.replace('~1','/').replace('~0','~')
        value=value[int(k)] if isinstance(value,list) else value[k]
    return value

# These are source-locator bindings, not discovery exceptions or features.
# The date is explicitly named as an origin/inflection by the cited review;
# historical confirmation-only dates are deliberately absent.
MANUAL_BINDINGS={
    'M01':('2026-06-25','low','author_chosen_origin'),
    'M02':('2026-06-05','low','accepted_origin_not_exclusive'),
    'M07':('2026-03-16','high','accepted_historical_inflection_origin_not_exclusive'),
    'M09':('2026-05-05','high','author_chosen_origin'),
    'M12':('2025-04-22','high','author_chosen_origin'),
    'M13':('2026-01-14','high','accepted_historical_mirror_and_inflection_origin_not_exclusive'),
    'M14':('2025-08-29','low','latest_author_chosen_origin'),
    'M18':('2025-08-13','high','author_chosen_origin'),
    'M19':('2025-10-05','high','accepted_historical_inflection_origin_not_exclusive'),
}
TYPED_ACCEPTED={'LEVEL-S0002':'low','LEVEL-S0003':'low','LEVEL-S0009':'high','LEVEL-S0097':'high'}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    before={rel(p):sha(p) for p in H.iterdir() if p.is_file()}
    b=read(BENCH);inv=read(H/'inventory.json');imap={r['id']:r for r in inv['records']}
    source_checks=[];sources={rel(BENCH):sha(BENCH),rel(H/'inventory.json'):sha(H/'inventory.json'),rel(JOURNAL):sha(JOURNAL)}
    def verify(source):
        path=ROOT/source['path'];actual=sha(path);assert actual==source['sha256'],source['path']
        sources[rel(path)]=actual
        if source.get('json_pointer') is not None:resolve_pointer(read(path),source['json_pointer'])
        start=source.get('line_start',source.get('line'))
        if start:assert 1<=start<=len(path.read_text('utf8').splitlines())
        source_checks.append(dict(path=rel(path),sha256=actual,locator_verified=True))
    for p,d in b['source_sha256'].items():assert sha(ROOT/p)==d
    history=b['snapshot_history_binding'];verify(history['source'])
    data_path=ROOT/history['source']['path'];raw=read(data_path)
    bars=[x for x in raw['bars'] if x['open_time_ms']+86400000<=b['as_of_ms']]
    assert [x['open_time_ms'] for x in bars]==history['global_bar_open_times_ms']
    bydate={x['open_time'][:10]:(i,x) for i,x in enumerate(bars)}
    decisions=[];members=[];missing=[]
    def source_bundle(record):
        refs=deepcopy(record.get('source_evidence',[]))
        refs += [deepcopy(x['source']) for x in record.get('source_context',[])]
        for s in refs:verify(s)
        return unique(refs)
    def bind(record,date,wick,polarity,basis,refs):
        i,bar=bydate[date];actual=bar[wick]
        assert bar['low']<=bar['open']<=bar['high'] and bar['low']<=bar['close']<=bar['high']
        if record['kind']!='positive_manual_line':assert decimal(record['price'])==decimal(actual)
        # Explicit date already chosen by source. This check merely catches a
        # reversed wick binding; it is not a numeric acceptance neighborhood.
        other='high' if wick=='low' else 'low'
        assert abs(decimal(record['price'])-decimal(actual))<abs(decimal(record['price'])-decimal(bar[other]))
        identity=dict(**b['instrument'],wick_price=actual,origin_date=date,wick_kind='L' if wick=='low' else 'H')
        member=dict(source_record_id=record['id'],polarity=polarity,binding_basis=basis,identity=identity,
            source_saved_price=record['price'],saved_price_semantics='chart_coordinate' if record['kind']=='positive_manual_line' else 'recorded_observed_origin_price',
            source_to_wick_delta=str(decimal(record['price'])-decimal(actual)),
            observed_bar=dict(global_index=i,json_pointer=f'/bars/{i}',open_time_ms=bar['open_time_ms'],
                close_known_at_ms=bar['open_time_ms']+86400000,open=bar['open'],high=bar['high'],low=bar['low'],close=bar['close'],
                source=history['source']),
            source_evidence=refs,saved_author_wording=record.get('saved_author_wording'),
            primary_context_ids=record.get('primary_context_ids',[]),
            interpretation='Author reviewed usefulness/selection of this origin at the frozen historical chart; not a universal all-time label.',
            alternative_origins_not_implicitly_negative=True,original_PN_words_not_numeric_PN_labels=True)
        members.append(member)
        return member
    for record in b['records']:
        refs=source_bundle(record);kind=record['kind'];rid=record['id']
        decision=dict(source_record_id=rid,source_kind=kind,source_status=record['status'],source_evidence=refs,
            source_price=record['price'],origin_date=record.get('origin_date'),primary_context_ids=record.get('primary_context_ids',[]),
            eligible_for_whole_line_origin_target=False)
        if record['status']!='active':
            decision.update(eligibility='excluded_superseded',reason='A later author decision overrides this scope; never train the retired polarity.')
        elif kind=='negative_robot_origin':
            date=record['origin_date'];_,bar=bydate[date]
            wicks=[k for k in ('high','low') if decimal(bar[k])==decimal(record['price'])]
            assert len(wicks)==1,(rid,wicks)
            member=bind(record,date,wicks[0],0,'explicit_whole_candidate_origin_rejection',refs)
            decision.update(eligibility='eligible_exact_negative_origin',eligible_for_whole_line_origin_target=True,identity=member['identity'],
                source_scope=record.get('scope'),scope_basis=record.get('scope_reason','explicit_structured_origin_objection'),
                rule='Only this observed price+date+wick at source snapshot; no price-region or permanent rejection.')
        elif kind=='positive_manual_line' and rid in MANUAL_BINDINGS:
            date,wick,basis=MANUAL_BINDINGS[rid]
            assert date in record.get('expected_origin_dates',[])
            # Origin roles in preserved source, rather than arbitrary closest
            # dates from the discovery engine, supply this binding.
            authored=any(x['record'].get('bsu_date')==date or any(t.get('date')==date and ('bsu' in t.get('role','')) for t in x['record'].get('touches',[]))
                for x in record.get('source_context',[]))
            if rid=='M14':authored=record['source_event_id']=='LEVEL-J0246' and '29 августа 2025' in record['saved_author_wording']['note']
            assert authored,(rid,'missing_author_origin_role')
            member=bind(record,date,wick,1,basis,refs)
            decision.update(eligibility='eligible_exact_positive_origin',eligible_for_whole_line_origin_target=True,identity=member['identity'],
                required_origin_for_old_snapshot_evaluation=record.get('required_origin_dates',[]),
                positive_does_not_make_date_exclusive=True)
        elif kind=='positive_typed_origin' and rid in TYPED_ACCEPTED:
            # Explicit accept/keep/retain words are checked through their exact
            # source pointers, not inferred from the mere presence of a type.
            values=[resolve_pointer(read(ROOT/s['path']),s['json_pointer']) for s in refs if s.get('json_pointer')]
            actions={v.get('decision',v.get('action')) for v in values if isinstance(v,dict)}
            assert actions & {'accept_inflection','keep_as_weaker_confirmed_level','retain_inflection'},(rid,actions)
            member=bind(record,record['origin_date'],TYPED_ACCEPTED[rid],1,'source_explicit_accept_keep_or_retain_origin',refs)
            decision.update(eligibility='eligible_exact_positive_origin',eligible_for_whole_line_origin_target=True,identity=member['identity'],
                not_automatic_conversion_from_type=True,accepted_source_actions=sorted(actions))
        elif kind=='positive_typed_origin':
            assert rid=='LEVEL-S0004','new_typed_record_requires_scope_review'
            decision.update(eligibility='unresolved_source_inconsistency',
                conflicting_target=dict(price=record['price'],origin_date=record['origin_date']),
                conflicting_explanation=record['saved_author_wording'],
                reason='Structured target says74919.6/Sep15, but saved rationale explains Mar16 inflection and Apr29 confirmation near74900. Latest manual/context validates Mar16, not a new Sep15 target.',
                authority='Parent source review requires withholding inconsistent Sep15 label; do not resolve by detector geometry.',
                possible_related_positive='M07',whole_line_label=None)
            missing.append(deepcopy(decision))
        elif kind=='positive_manual_line':
            decision.update(eligibility='area_only_origin_unbound',saved_area_price=record['price'],
                required_information='An author-chosen/accepted BSU date plus source-bound observed High/Low, or an explicit area-level learning design.',
                reason='Named confirmations are not automatically chosen origins. No all-history nearest-wick or0.2% search is used to manufacture a target.',
                saved_context=record.get('source_context',[]),whole_line_label=None)
            missing.append(deepcopy(decision))
        else:
            reasons={
                'negative_type':('excluded_type_only','Rejects a type/category, not usefulness of every line at that origin.'),
                'negative_confirmation_link':('excluded_marker_only','Rejects a level-to-bar confirmation link; does not reject the line or all uses of this bar.'),
                'unresolved_historical_deletion':('excluded_unknown_scope_or_origin','No source-bound origin/scope recovered from archives; unknown is not negative.'),
                'restore_scope_event':('excluded_restore_event','Reinstates a prior decision scope; not a new independent positive label.')}
            category,reason=reasons[kind];decision.update(eligibility=category,reason=reason)
        decisions.append(decision)
    groups=defaultdict(list)
    for x in members:groups[canonical(x['identity'])].append(x)
    facts=[]
    for _,items in sorted(groups.items()):
        assert len({x['polarity'] for x in items})==1,('conflicting_active_origin_polarities',items)
        identity=items[0]['identity'];polarity=items[0]['polarity']
        digest=hashlib.sha256(canonical(identity).encode()).hexdigest()[:20]
        facts.append(dict(id=('POS-' if polarity else 'NEG-')+digest,identity=identity,label=polarity,
            label_scope='reviewed_origin_selection_at_frozen_chart',snapshot_as_of_ms=b['as_of_ms'],
            source_record_ids=sorted(x['source_record_id'] for x in items),
            source_evidence=unique([s for x in items for s in x['source_evidence']]),
            primary_context_ids=sorted({s for x in items for s in x['primary_context_ids']}),
            member_bindings=items,one_fact_one_training_weight=True,annotations_are_retrospective=True,
            annotation_publication_time_is_not_market_feature=True))
    counts=Counter(x['eligibility'] for x in decisions);fact_counts=Counter('positive' if x['label'] else 'negative' for x in facts)
    assert fact_counts=={'positive':9,'negative':66},fact_counts
    assert counts['eligible_exact_positive_origin']==13 and counts['eligible_exact_negative_origin']==80
    assert counts['excluded_type_only']==48 and counts['excluded_marker_only']==20 and counts['excluded_unknown_scope_or_origin']==26
    assert len(missing)==11 and all(x['source_record_id']!='LEVEL-S0004' for x in members)
    assert not any(x['source_record_id']=='LEVEL-J0097' for x in members)
    assert any(x['source_record_id']=='LEVEL-J0240' and x['identity']['origin_date']=='2025-05-27' for x in members)
    assert any(x['source_record_id']=='M14' and x['identity']['origin_date']=='2025-08-29' for x in members)
    assert all(sha(ROOT/p)==d for p,d in before.items()),'history_changed'
    result=dict(schema='author_level_origin_label_eligibility_v1',evaluation_only=True,training_performed=False,
        source_snapshot=dict(as_of=b['as_of'],as_of_ms=b['as_of_ms'],market=b['instrument'],closed_D1_count=len(bars)),
        source_record_counts=dict(Counter(x['kind'] for x in b['records'] if x['status']=='active')),
        eligibility_counts=dict(counts),deduplicated_fact_counts=dict(fact_counts),facts=facts,decisions=decisions,
        limits=['No unknown/unmentioned origins become negative.',
            'No type/marker-only objection is promoted into a whole-line negative.',
            'All source references survive exact identity deduplication; repeated records are not independent samples.',
            'Manual chart coordinates remain source metadata; observed wick identity is derived only after an explicit author origin date.',
            'PN wording does not override current author-ATR/range1.8 classification.',
            'All labels come from one reviewed BTC chart/history. They are not a blind sample; tiny folds cannot establish market generalization.',
            'Group related source/price-area episodes before splitting; exact deduplication alone does not prevent neighboring-history leakage.',
            'These labels do not assert an origin was knowable at its own bar close; features need their own causal evidence availability.'],
        excluded_conflicting_record='LEVEL-S0004',source_sha256=sources,source_locator_checks=unique(source_checks),
        immutable_history_sha256=before,immutable_history_unchanged=True,code_sha256={rel(Path(__file__)):sha(Path(__file__))},
        checks=dict(all_80_negative_records_exactly_match_observed_wick=True,no_opposite_polarity_same_identity=True,
            author_origin_role_verified_before_manual_wick_binding=True,source_inconsistent_S4_withheld=True,
            retired_J97_excluded_and_J240_distinct_from_M14=True,all_source_hashes_and_locators_verified=True))
    missing_result=dict(schema='author_origin_missing_bindings_v1',records=missing,
        other_excluded_counts={k:v for k,v in counts.items() if k.startswith('excluded_')},
        instruction='Do not fill these gaps from candidate detector choices or make unmentioned alternatives negative.',
        source_sha256={rel(BENCH):sha(BENCH),rel(H/'inventory.json'):sha(H/'inventory.json')})
    for name,obj in [('label_eligibility.json',result),('missing_bindings.json',missing_result)]:
        p=OUT/name
        if p.exists():raise FileExistsError('do_not_overwrite_frozen_audit:'+name)
        p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps(dict(facts=dict(fact_counts),source_decisions=len(decisions),counts=dict(counts),output_sha256=sha(OUT/'label_eligibility.json'))))

if __name__=='__main__':main()
