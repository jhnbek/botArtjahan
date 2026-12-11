"""Bounded independent audit of finished qualified snapshots; no engine calls."""
from pathlib import Path
from decimal import Decimal
from copy import deepcopy
import hashlib
import json

H=Path(__file__).resolve().parent;S=H.parent;T=S.parent
ROOT=next(p for p in H.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf8'))
def rel(p):return p.relative_to(ROOT).as_posix()
def row(snapshot,price):return next(x for x in snapshot['selection_audit'] if x['price']==price)
def compact(x):return {k:deepcopy(x.get(k)) for k in ('price','bsu_time','decision','reasons','strength_score','stronger_price','gap_percent',
    'representative_price','representative_bsu_time','confirmed_inflection','clean_contact_count','origin_evidence','type_confluence','channel_context','reaction_episodes','stopping_contacts')}

def main():
    frozen={p:sha(p) for p in H.glob('*') if p.is_file() and p.name not in ('qualified_independent_review.json','review_qualified.py')}
    bp=T/'btc_levels_resume_20261009/candidate/PN_snapshot.json';qp=S/'qualified_experiment/snapshot.json'
    dp=S/'qualified_experiment/preselection.json';b=read(bp);q=read(qp);details=read(dp)
    report=read(H/'qualified_complete_evaluation.json');benchmark=read(H/'benchmark.json');inventory=read(H/'inventory.json')
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl';events=[json.loads(x) for x in journal.read_text('utf8').splitlines()]
    binding=read(S/'qualified_experiment/code_binding.json')
    code_checks={path:sha(S/path)==digest for path,digest in binding.items()}
    report_checks={path:sha(ROOT/path)==digest for path,digest in report['source_sha256'].items()}
    assert all(code_checks.values()) and all(report_checks.values())
    data_source=ROOT/benchmark['snapshot_history_binding']['source']['path'];bars=read(data_source)['bars']
    allbars={x['open_time_ms']:x for x in bars};times=benchmark['snapshot_history_binding']['global_bar_open_times_ms']
    def evidence_bar(i):
        bar=allbars[times[i]]
        return dict(global_index=i,**{k:bar.get(k) for k in ('open_time','open_time_ms','open','high','low','close')})
    def source_event(n):
        x=events[n-1]
        return dict(path=rel(journal),sha256=sha(journal),line=n,
            saved_fields={k:x.get(k) for k in ('action','price','review_mode','bsu','note','reason_labels','human_confirmation_bars','human_false_breakouts')})
    bydetail={(x['price'],x['bsu_time']):x for x in details}
    cases=[]
    m09b=row(b,81787.0);m09q=row(q,81787.0);r09=row(q,80607.9)
    assert m09b['decision']=='kept' and m09q['stronger_price']==80607.9 and r09['decision']=='kept'
    assert abs((m09b['strength_score']-m09q['strength_score'])-m09b['origin_evidence']['density_score'])<1e-10
    cases.append(dict(id='M09',finding='confirmed_chosen_author_origin_lost',author_sources=[source_event(106),source_event(11)],
        before=compact(m09b),after=compact(m09q),replacement_before=compact(row(b,80607.9)),replacement_after=compact(r09),
        bars=[evidence_bar(i) for i in (395,560,562,565,566,567)],
        geometry='81787.0 is the 2026-05-05 origin. 80607.9 is the 2025-11-21 origin; 1.4627598535627475% apart, below unchanged 1.5% spacing.',
        mechanical_cause='81787 lost only the 1.308983218164009 noncontiguous dense-group bonus (May5/May12); 80607.9 gained 1.0 confluence bonus from limit+mirror alongside inflection. Their score order reversed.',
        source_meaning='J106 explicitly keeps May5 BSU and treats May10/11 as a two-bar false breakout. Historical stops need not be one dense group, but deleting density must not erase independently justified stopping evidence.',
        replacement_authority='J11 rejects the exact price 80607.9 but lacks BSU/scope; cannot convert it into a proved rejection of this Nov21 origin. Loss of explicit M09 is independently established.',
        recommendation='Review separate historical stopping/confirmed-origin strength and spacing priorities; do not restore a fabricated dense group or hardcode M09.'))
    m17b=row(b,120321.0);m17q=row(q,120321.0);r17=row(q,119844.9)
    assert m17b['decision']=='kept' and m17q['stronger_price']==119844.9 and r17['decision']=='kept'
    assert abs(row(b,119844.9)['strength_score']/r17['strength_score']-.75)<1e-12
    cases.append(dict(id='M17',finding='explicit_saved_author_line_no_longer_selected_origin_not_exclusively_specified',
        author_sources=[source_event(148),source_event(47),source_event(48)],before=compact(m17b),after=compact(m17q),
        replacement_before=compact(row(b,119844.9)),replacement_after=compact(r17),bars=[evidence_bar(i) for i in (266,267,273,274,278,279,294)],
        geometry='120321.0 / Jul22 and 119844.9 / Jul28 are 0.39726346302596593% apart; the spacing winner changes.',
        mechanical_cause='120321 loses noncontiguous Jul22/Aug12 dense bonus 1.081475374578824, plus 0.1635692392710776 in selected body-strength contribution. 119844.9 keeps the same ordinary-reaction evidence but loses its former 0.75 channel penalty; score becomes4.403077969389182 vs4.024886437295401.',
        source_meaning='J148 explicitly moves the saved manual line to120321 and lists Jul15/16/23 confirmations. It does not impose Jul22 as exclusive BSU. Thus this is a definite saved-line coverage regression, not proof that an exclusive author Jul22 origin was lost.',
        replacement_authority='J47 rejects inflection at119844.9/Jul28. Current replacement is limit_level/strong_movement_stop with no confirmed inflection, so it does not violate that type-only objection. The author-approved120321 still disappears.',
        recommendation='Compare source-backed independent historical confirmations and channel/spacing interactions; do not promote the higher engineering score as author correctness.'))
    negative=row(q,62505.1)
    assert negative['decision']=='kept' and negative['bsu_time'].startswith('2026-08-14')
    cases.append(dict(id='LEVEL-J0216',finding='remaining_explicitly_rejected_origin_selected_unchanged',author_sources=[source_event(215),source_event(216)],
        before=compact(row(b,62505.1)),after=compact(negative),bars=[evidence_bar(i) for i in (604,605,630,633,648,650,661)],
        geometry='Same62505.1/2026-08-14 is retained. Its two counted reaction episodes begin Jul17 and Aug14; the saved Aug14 departure is14.29176087546349ATR before quality capping.',
        source_meaning='J216 points to J215: prefer the62240 boundary supported by Jun18/19,Jul14,Aug1/3. The rejection is of this candidate origin, not a new threshold for all nearby prices.',
        neighboring_candidate_decisions=[compact(x) for x in q['selection_audit'] if 62180<=x['price']<=62280],
        recommendation='Resolve why the source-backed62240 contacts fail weak_price_origin while62505.1 survives; cannot claim all rejections fixed.'))
    old=row(q,101045.9);new=row(q,101046.0);nd=bydetail[(new['price'],new['bsu_time'])]
    assert old['decision']=='rejected' and old['reasons']==['same_area_qualified_origin']
    assert new['bsu_time'].startswith('2025-06-06') and not new['confirmed_inflection'] and not nd['inflection_check']
    assert 'inflection' not in nd['basis_tags']
    keys=('price','bsu_time','basis_tags','inflection_check','entry_events','automatic_origin_exclusions')
    cases.append(dict(id='LEVEL-J0096',finding='rejected_type_not_selected_due_to_real_origin_and_type_change_not_only_point_one_shift',author_sources=[source_event(96)],
        before=compact(row(b,101045.9)),old_origin_after=compact(old),replacement_before=compact(row(b,101046.0)),replacement_after=compact(new),
        replacement_detail={k:nd.get(k) for k in keys},bars=[evidence_bar(i) for i in (227,353)],
        price_delta='0.1',price_delta_percent=float(Decimal('0.1')/Decimal('101045.9')*100),
        same_BSU=False,old_BSU='2025-10-10',new_BSU='2025-06-06',old_type='inflection',new_types=nd['basis_tags'],
        mechanical_cause='Qualified representative selection runs before spacing. Both profiles have one exact price vote and no dense group/precise mirror. June profile strength5.989029535864979 exceeds October5.9126436781609195; profile_priority chooses June despite lower working score.',
        source_meaning='J96 rejects the Oct10 inflection for insufficient strong reaction; it does not explicitly reject every limit line in that price area. Current June limit is not positively approved by this source.',
        residual_caution='The new June limit still counts Oct10 as an ordinary contact/reaction and retains a prior-origin LP association referencing Oct10. Absence of a selected inflection is proved; independent correctness of all inherited reaction credit is not proved.'))
    # Sensitivity audit: the evaluator must not celebrate tiny price changes on
    # an unchanged rejected origin. No arbitrary tolerance is promoted to rule.
    shifted=[]
    for r in benchmark['records']:
        if r['status']!='active' or r['kind'] not in ('negative_type','negative_robot_origin'):continue
        for c in q['selection_audit']:
            if c['decision']!='kept' or c['bsu_time'][:10]!=r.get('origin_date') or c['price']==r['price']:continue
            gap=abs(Decimal(str(c['price']))-Decimal(str(r['price'])))/Decimal(str(r['price']))
            if gap<=Decimal('.002'):
                shifted.append(dict(source_id=r['id'],kind=r['kind'],source_price=r['price'],candidate_price=c['price'],origin_date=r['origin_date'],
                    gap_fraction=str(gap),basis_tags=bydetail[(c['price'],c['bsu_time'])].get('basis_tags')))
    assert not shifted
    inputs=[bp,qp,dp,H/'qualified_complete_evaluation.json',H/'benchmark.json',H/'inventory.json',H/'primary_contexts.json',
        S/'baseline_details/preselection.json',S/'qualified_experiment/code_binding.json',data_source,journal]
    related=('LEVEL-J0106','LEVEL-J0148','LEVEL-J0096','LEVEL-J0215','LEVEL-J0216')
    contexts={x['id']:dict(context_ids=x['primary_context_ids'],primary_evidence=x['primary_evidence']) for x in inventory['records'] if x['id'] in related}
    result=dict(schema='qualified_level_candidate_independent_review_v1',scope='read_only_bounded_finished_snapshot_review',
        selected_count=sum(x['decision']=='kept' for x in q['selection_audit']),cases=cases,
        exact_identity_sensitivity=dict(same_origin_selected_shifted_prices_within_diagnostic_0_2_percent=shifted,
            no_current_same_origin_rounding_evasion_found=True,
            general_limitation='Exact identity can miss a price perturbation on the same origin; report same-date near-price/type sensitivity separately. Do not equate0 exact violations with complete author correctness.'),
        primary_context=contexts,reported_summary=report['after']['summary'],
        independently_verified_checks=dict(source_hashes=all(report_checks.values()),candidate_code_hashes=all(code_checks.values()),
            M09_explicit_origin_regression=True,M17_saved_line_loss=True,remaining_J216_exact_violation=True,
            J96_genuine_different_origin_and_type=True,same_origin_price_shift_sensitivity=True),
        quality_claim='Mixed results: two author-line regressions and one persistent exact-origin rejection. No overall accuracy or promotion conclusion.',
        source_sha256={rel(p):sha(p) for p in inputs},code_sha256={rel(S/p):d for p,d in binding.items()},
        review_script_sha256=sha(Path(__file__)),source_and_previous_reports_unchanged=all(sha(p)==d for p,d in frozen.items()),
        engine_rerun=False,production_changes=False)
    assert result['source_and_previous_reports_unchanged']
    dst=H/'qualified_independent_review.json'
    if dst.exists():raise FileExistsError(dst)
    dst.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps(dict(report=rel(dst),sha256=sha(dst),kept=result['selected_count'],checks=result['independently_verified_checks'])))

if __name__=='__main__':main()
