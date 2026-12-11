"""Read-only source resolution: historical mirror versus foreign LP origin.

Writes only this diagnostic directory; original source/label/candidate unchanged.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
DAY=86_400_000


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}


def excerpt(identifier,path,first,last,meaning,limits):
    p=ROOT/path
    lines=p.read_text(encoding='utf-8').splitlines()
    return dict(id=identifier,authority='primary_lecture',**bind(p),line_start=first,line_end=last,
        exact_text='\n'.join(lines[first-1:last]),supported_meaning=meaning,limits=limits)


def record(identifier,path,pointer,value,authority):
    return dict(id=identifier,authority=authority,**bind(path),json_pointer=pointer,exact_saved_value=value)


RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
data=read(RAW)['bars']


def identity(i,kind):
    b=data[i]
    canonical=json.dumps(b,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    return dict(**bind(RAW),json_pointer=f'/bars/{i}',global_index=i,
        raw_bar_canonical_sha256=hashlib.sha256(canonical).hexdigest(),
        open_time_ms=b['open_time_ms'],actual_close_time_ms=b['open_time_ms']+DAY,
        date_UTC=datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat(),
        kind=kind,price=b['high' if kind=='H' else 'low'],
        OHLC={k:b[k] for k in ['open','high','low','close']})


def main():
    lecture=lambda directory,unit:f'knowledge/catalog/lectures/{directory}/source_unit-{unit:04}.md'
    contexts=[
        excerpt('P01_default_origin_prohibition_and_announced_exceptions',
            lecture('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8',2),655,679,
            'Original stop/level stays on the bar the next failed continuation could not close beyond. The lecturer immediately announces two exceptions to the LP-tail prohibition.',
            'This passage alone cannot prove permanent invalidity of the wick after future independent evidence. It does not authorize replacing the true origin by the longer tail.'),
        excerpt('P02_explicit_later_touch_exception',
            lecture('70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777',1),599,633,
            'A later additional touch at the short LP wick is explicitly the second exception. Before that touch the old parent remains the level; only after new evidence may the tail price be used.',
            'No numeric tolerance, general current LP-strength permission, full-history PN-parent invalidation or blanket automatic recovery is specified. Later author restrictions still apply in their scopes.'),
        excerpt('P03_bitcoin_future_confirmation_example',
            lecture('5acffb0221301ca34485e8864a41661db8fda1964de2e242c9d72e5f691b0515',1),81,99,
            'In a Bitcoin review, an unconfirmed LP tail cannot host the level; after subsequent bars strike that tail, using the tails becomes possible.',
            'This is not the present Nov13/Jan14 chart and supplies no proof that every similar geometric pair qualifies.'),
        excerpt('P04_future_touch_despite_prior_chop',
            lecture('59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4',2),269,287,
            'The lecturer distinguishes prior PN/LP/chop context from later additional touches establishing a currently relevant boundary at the old tail.',
            'Does not erase historical LP/chop or transfer its reaction to a new strength score. Multiple later confirmations are shown in this example.'),
        excerpt('P05_same_exception_repeated',
            lecture('c61484c519b74cfad7c64cf72cbb222abf04b08471e1d585495271b6ac5af9e1',1),553,569,
            'A formerly foreign LP tail can be used after another contact confirms that tail price.',
            'The nearby older teaching about LP itself strengthening a level must not override the later project instruction excluding LP strength.'),
        excerpt('P06_old_simple_tail_later_opposite_side_mirror',
            lecture('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8',3),75,91,
            'The first endpoint may have been only a tail; the mirror appears after a later opposite-side touch. The relation is later knowledge.',
            'This excerpt does not itself identify that old tail as LP. Combining it with P02 is an engineering synthesis, not a direct quote about this BTC pair.'),
    ]
    anchor=ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json'
    a=read(anchor)
    foreign=T/'foreign_contact_scope_20261014/author_instruction.json'
    f=read(foreign)
    foreign_q=T/'own_stop_selection_20261014/foreign_LP_question_context.json'
    q=read(foreign_q)
    accepted=T/'author_97963_roles_20261015/author_instruction.json'
    positive=read(accepted)
    supervision_path=T/'author_97963_roles_20261015/role_supervision.json'
    supervision=read(supervision_path)
    records=[
        record('A01a_Sep25_saved_origin_restriction',anchor,'/principles/2',a['principles'][2],
            'saved_assistant_record_of_author_explanation_not_verbatim_chat'),
        record('A01b_Sep25_saved_confirmation_strength_restriction',anchor,'/principles/3',a['principles'][3],
            'saved_assistant_record_of_author_explanation_not_verbatim_chat'),
        record('A02_Sep25_concrete_LP_origin_control',anchor,'/examples/0',a['examples'][0],
            'saved_assistant_record_of_author_explanation_not_verbatim_chat'),
        record('A03_Sep25_LP_does_not_move_Aug13_origin',anchor,'/examples/8',a['examples'][8],
            'saved_assistant_record_of_author_explanation_not_verbatim_chat'),
        record('A04_Oct14_foreign_LP_question',foreign_q,'/question',q['question'],'saved_question_bound_to_direct_answer'),
        record('A05_Oct14_direct_foreign_LP_confirmation_answer',foreign,'/exact_user_answer',f['exact_user_answer'],'direct_author_answer'),
        record('A06_Oct15_exact_Nov13_question',accepted,'/question',positive['question'],'saved_question_bound_to_direct_answer'),
        record('A07_Oct15_exact_Nov13_and_Jan14_positive',accepted,'/exact_user_answer',positive['exact_user_answer'],'direct_author_answer'),
        record('A08_preserved_positive_role_supervision',supervision_path,'/confirmations/0',supervision['confirmations'][0],
            'derived_exact_role_supervision_bound_to_direct_author_answer'),
    ]
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    journal_lines=journal.read_text(encoding='utf-8').splitlines()
    journal_records=[]
    for line_number in [82,110,91]:
        line=journal_lines[line_number-1]
        r=json.loads(line)
        journal_records.append(dict(**bind(journal),line=line_number,
            raw_line_utf8_sha256=hashlib.sha256(line.encode('utf-8')).hexdigest(),
            record={k:r[k] for k in ['recorded_at','action','price','bsu','review_mode','human_bsu_date',
                'note','human_explanation','human_confirmation_bars','reason_labels'] if k in r},
            authority='preserved_chart_feedback_fields_not_robot_generated_geometry'))
    context_path=T/'own_limit_scope_20261016/result/historical_PN_context.json'
    graph=read(context_path)
    full=graph['full_history_resolution']
    old_matches=lambda e:any(c['timestamp']==data[387]['open_time_ms'] and c['kind']=='L' for c in e['suppressed_contacts'])
    old_full=[e for e in full['events'] if old_matches(e)]
    old_local=[e for e in graph['events'] if old_matches(e)]
    parent=next(n for n in full['nodes'] if n['origin']['index']==34 and n['origin']['kind']=='H')
    pre_path=T/'own_limit_scope_20261016/result/preselection.json'
    target=next(r for r in read(pre_path) if r['price']==97963.2)
    native_foreign=[e for e in target['automatic_origin_exclusions'] if old_matches(e)]
    temporal_path=OUT.parent/'availability/summary.json'
    temporal=read(temporal_path)
    provenance=dict(source=bind(context_path),full_PN_foreign_events=old_full,
        projected_PN_foreign_events=old_local,
        parent_node={k:parent.get(k) for k in ['id','origin','status','accepted_known_index','accepted_known_at_ms','admission_history']},
        native_prior_origin_events=native_foreign,native_event_source=bind(pre_path),
        PN_event_is_algorithmic_evidence_not_new_author_label=True,
        parent_was_not_invalidated_or_removed_from_full_graph=True,
        projection_absence_does_not_prove_no_foreign_LP=True)
    findings={
        'source_resolution_status':'qualified_scope_distinction_supported_general_origin_recovery_unresolved',
        'default_rule':'Do not manufacture a new independent BSU from an LP wick merely because it extends farther; preserve the actual earlier origin and keep LP event strength/ordinary confirmation excluded.',
        'primary_exception':'The original lecture explicitly allows later qualifying evidence to change whether the old LP-tail price can be used; the prohibition is not stated as eternal disqualification of that price or tail.',
        'later_author_scope':'The Sep25 summary bans LP-driven origin/confirmation/strength. The Oct14 direct answer demonstrates that being LP relative to another line is not a universal whole-wick ban for own-line confirmation. It concerned a preexisting PN line, so it cannot by itself settle a later mirror.',
        'exact_case':'The Oct15 direct answer explicitly accepts Nov13 as confirmation of Jan14 and Jan14 as both mirror and inflection. It is later and more specific than the Sep25 summary; this positive remains unchanged even though full-history PN metadata identifies a foreign LP.',
        'inference':'A separate historical relation between an old tail and an already independently admitted later origin can preserve foreign LP provenance without conferring origin status or ordinary trading-event credit on that old tail. P02 plus P06 and the exact later author answer support this scoped interpretation. It is an engineering synthesis, not a newly quoted universal rule.',
        'unresolved':'These sources do not establish a complete automatic rule for every old LP tail, every LP2/chop endpoint, arbitrary tolerances, origin recovery, or comparative strength. Successful geometry alone is insufficient to claim a new general foundation rule.',
        'no_backdating':'The historical relation is evaluated only with both endpoints and an actually admitted later candidate available at that closed prefix. Jan19 native witness time and July raw availability remain distinct; no Jan19 live detection is claimed.',
    }
    guard=dict(status='source_supported_narrow_proposal_no_code_change',
        consumer='historical association annotation only on an already admitted later candidate',
        preserve=['Full foreign LP/chop event identities and parent provenance, including parents outside the working window.',
            'Explicit author exclusions and actual own-price geometry, including inclusive 0.03% piercing.',
            'No ordinary touch vote, no LP strength/reaction credit, no new BSU or PN parent, no reanchor.',
            'Actual closed-prefix admission cutoff distinct from internal native witness time.',
            'Original later independent basis must not be supplied by the new association itself.'],
        conditional_scope='A foreign LP event is retained as an attributed historical role; it does not alone impose a permanent veto on a no-score historical association with an already admitted later independent origin.',
        justification='The prohibited act is turning the LP event itself into a new origin or positive ordinary-event strength. The proposed observation is the later independent relation, not that act.',
        not_justified=['Silently ignoring the full-history event because its parent is outside the 18-month window.',
            'Deleting/invalidating 98979.9 merely to admit Nov13.',
            'Allowing all LP/chop tails as candidate origins.',
            'Reclassifying Nov13 as a normal touch or changing the price-piercing threshold.',
            'Calling generic LP2/chop exception universally author-approved.',
            'Encoding the target prices/dates in detector logic.'],
        empirical_status='A bounded observation implementation still needs separate negative controls and leakage checks. This source review itself does not validate an algorithm.')
    checks=[
        dict(name='direct_positive_still_requires_Nov13_confirmation',passed=supervision['confirmations'][0]['confirms_level'] is True),
        dict(name='latest_direct_answer_is_later_than_saved_blanket_summary',passed=positive['recorded_utc'][:10]>'2026-09-25' and '2026-09-25' in a['source']),
        dict(name='explicit_primary_later_touch_exception_found',passed='если в будущем появляется дополнительное касание' in contexts[1]['exact_text']),
        dict(name='ordinary_simple_tail_mirror_text_not_mislabeled_as_explicit_LP',passed='А это был просто хвост' in contexts[5]['exact_text']),
        dict(name='foreign_LP_is_preserved_in_full_graph',passed=len(old_full)==1 and old_full[0]['role']=='false_breakout' and old_full[0]['origin_price']==98979.9),
        dict(name='foreign_parent_still_admitted_without_expiry',passed=parent['status']=='retained' and len(parent['admission_history'])==1 and parent['admission_history'][0]['valid_until_at_ms'] is None),
        dict(name='projected_absence_does_not_cancel_full_event',passed=not old_local and bool(old_full)),
        dict(name='same_Nov13_also_has_native_foreign_chop_role',passed=any(e['role']=='chop' and e['origin_price']==101045.9 for e in native_foreign)),
        dict(name='exact_source_bar_identities_unchanged',passed=data[34]['high']==98979.9 and data[387]['low']==97931.0 and data[449]['high']==97963.2),
        dict(name='existing_temporal_diagnosis_passes',passed=temporal['all_checks_passed']),
        dict(name='author_instruction_source_hash_matches_supervision',passed=sha(accepted)==supervision['source_binding']['sha256']),
    ]
    bindings=[bind(ROOT/x['path']) for x in contexts]+[bind(x) for x in [anchor,foreign,foreign_q,accepted,supervision_path,journal,RAW,context_path,pre_path,temporal_path]]
    report=dict(schema='historical_foreign_LP_mirror_source_resolution_v1',recorded_UTC=datetime.now(timezone.utc).isoformat(),
        scope='Read-only source and frozen graph diagnosis. No candidate, original sources, labels, state, thresholds or runtime edits. No new question.',
        findings=findings,primary_contexts=contexts,author_records=records,journal_records=journal_records,
        identities=dict(foreign_parent=identity(34,'H'),historical_endpoint=identity(387,'L'),later_origin=identity(449,'H')),
        full_event_provenance=provenance,proposed_guard_scope=guard,temporal_source=bind(temporal_path),
        checks=checks,all_checks_passed=all(c['passed'] for c in checks),source_bindings=bindings,
        author_positive_preserved=True,automatic_detector_requirement_completed=False,candidate_changed=False,
        production_promoted=False,new_numeric_author_rule=False)
    (OUT/'source_resolution.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    summary=dict(schema='historical_foreign_LP_source_resolution_summary_v1',findings=findings,
        proposal=guard,checks_passed=sum(c['passed'] for c in checks),checks_total=len(checks),
        all_checks_passed=report['all_checks_passed'],report=bind(OUT/'source_resolution.json'))
    (OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':checks,
        'status':findings['source_resolution_status'],'report':summary['report']},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
