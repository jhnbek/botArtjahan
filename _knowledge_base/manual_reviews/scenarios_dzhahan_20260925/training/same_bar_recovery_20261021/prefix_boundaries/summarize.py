"""Summarize actual closed-prefix candidates and causal structural certificates."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
DAY=86400000
HASHES,CHECKS={},{}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):HASHES[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def check(k,v):CHECKS[k]=bool(v)


def clock(row,key='known_index'):
    k=row.get(key)
    return k if type(k) is int else None


def actual_origin_kind(row,raw,bars):
    bar=bars[row['bsu_index']]
    exact=[kind for kind,field in (('H','high'),('L','low')) if bar[field]==row['price']]
    if len(exact)==1:return exact[0]
    native=(raw.get('structure') or {}).get('kind')
    return native if native in exact else None


def certificate_set(row,raw,parent,bars,cutoff):
    result=[];origin=row['bsu_index'];kind=actual_origin_kind(row,raw,bars)
    if kind not in ('H','L'):return result
    def add(route,known,indices,evidence):
        if type(known) is not int or not 0<=origin<=known<cutoff:return
        indices=sorted(set(indices))
        if not indices or any(type(i) is not int or not 0<=i<=known for i in indices):return
        result.append(dict(route=route,price=row['price'],origin_index=origin,kind=kind,
            known_index=known,known_at_ms=bars[known]['open_time_ms']+DAY,
            proof_indices=indices,verified_prefix_closed_count=cutoff,
            excludes_disputed_contact=cutoff not in indices,origin_participates=origin in indices,
            evidence=deepcopy(evidence),does_not_authorize_strength_transfer=True))
    if parent:
        add('confirmed_own_PN',parent['known_index'],
            [origin,parent['known_index'],parent['evidence']['confirmation']['index']],parent)
    anchor=raw.get('inflection_check') or {}
    if anchor.get('status')=='confirmed':
        known=anchor.get('confirmation_index')
        add('confirmed_own_inflection',known,[origin,known],anchor)
    held=row.get('independent_held_limit_basis')
    if held:
        indices=[*held['indices'],held['known_index']]
        if 'ordinary_departure' in held:indices.append(held['ordinary_departure']['known_index'])
        add('independent_held_limit',held['known_index'],indices,held)
    evidence=row['origin_evidence']
    for reaction in evidence.get('own_reactions',[]):
        if reaction['index']!=origin:continue
        best=reaction['best'];known=best['known_index']
        add('closed_ordinary_own_reaction',known,[origin,known],reaction)
    group=evidence.get('dense_group')
    if group and origin in group.get('indices',[]):
        add('own_dense_stopping_group',group.get('known_index'),group['indices'],group)
    return result


def main():
    bind(Path(__file__));bind(OUT/'review.py')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars=market['bars'];previous=read(T/'native_breakout_attribution_20261021/april_remainder/review.json')
    current=read(T/'native_breakout_attribution_20261021/result/snapshot.json')
    primary=[]
    for passage in previous['primary_contexts']:
        if (passage['start_line'],passage['end_line']) not in ((455,491),(47,99),(35,59)):continue
        path=ROOT/passage['path'];lines=bind(path).read_text(encoding='utf8').splitlines()
        exact='\n'.join(lines[passage['start_line']-1:passage['end_line']])
        check('primary_'+str(len(primary))+'_exact_reopened',exact==passage['exact_context'])
        primary.append(dict(path=passage['path'],sha256=sha(path),start_line=passage['start_line'],
            end_line=passage['end_line'],exact_context=exact,supports=passage['supports'],limit=passage['limit']))
    author_paths=[T/'author_local_strength_20261019/author_reply.json',
        T/'confirmed_limit_strength_20261019/author_reply.json',
        T/'breakout_strength_attribution_20261020/author_reply.json',
        T/'foreign_contact_scope_20261014/author_instruction.json']
    for p in author_paths:read(p)
    summaries=[];all_certificates={};query_table=[];exported={}
    # Report-only retrieval targets. They are never inputs to public discovery
    # or to the generic certificate construction over every found candidate.
    queries={180:[83774.3,85150.,85211.1,86533.3,85007.7,86055.5],
             405:[83774.3,85124.4,85150.,85211.1,86533.3,85007.7,86055.5],
             331:[117896.7,117374.5]}
    for n in (180,405,331):
        folder=OUT/f'prefix_{n}'
        saved=read(folder/'summary.json');snapshot=read(folder/'snapshot.json')
        pre=read(folder/'preselection.json');pn=read(folder/'historical_PN_context.json')
        bind(folder/'all_PN_calls.json')
        for path,h in saved['source_hashes'].items():assert sha(ROOT/path)==h,path
        HASHES.update(saved['source_hashes'])
        check(f'prefix{n}_producer_and_source_checks_pass',saved['all_checks_passed'] and all(saved['checks'].values()))
        offset=pre['working_offset'];assert offset==0
        raw={x['price']:x for x in pre['levels']}
        audits={x['price']:x for x in snapshot['selection_audit']}
        retained={(x['index'],x['price'],x['kind']):x for x in pn['full_history_resolution']['retained_origins']}
        compact=[];certs=[]
        for row in snapshot['selection_audit']:
            lv=raw[row['price']];structure=lv['structure'];kind=actual_origin_kind(row,lv,bars)
            parent=retained.get((row['bsu_index'],row['price'],kind))
            certified=certificate_set(row,lv,parent,bars,n);certs.extend(certified)
            summary=dict(price=row['price'],origin_index=row['bsu_index'],origin_time=row['bsu_time'],kind=kind,
                native_structural_strong=structure.get('strong'),structural_qualified_index=structure.get('qualified_index'),
                kind_source='exact_origin_OHLC_extremum_with_native_kind_only_for_tie',
                decision=row['decision'],reasons=row['reasons'],strength_score=row['strength_score'],
                structural_certificates=certified,
                original_foundation_valid=row['origin_evidence']['original_foundation_valid'],
                own_mirror_witness=row['origin_evidence'].get('own_mirror_witness'),
                mirror_pair=structure.get('mirror_pair'),
                independent_held_limit_basis=row.get('independent_held_limit_basis'),
                confirmed_own_PN=deepcopy(parent),
                spacing_or_representative_context={k:row[k] for k in
                    ('representative_price','representative_bsu_time','stronger_price','gap_percent','neighbor_ATR_postfilter') if k in row},
                working_selection_known_at_ms=saved['cutoff_ms'],
                earliest_working_availability_established=False)
            compact.append(summary)
        write(folder/'structural_certificates.json',dict(schema='precontact_native_structural_certificates_v1',
            contact_index=n,cutoff_ms=saved['cutoff_ms'],certificates=certs,
            all_candidates=compact,selection_or_strength_transfer_authorized=False))
        bind(folder/'structural_certificates.json')
        all_certificates[str(n)]=certs
        producer_routes={'confirmed_own_PN','confirmed_own_inflection',
                         'independent_held_limit','closed_ordinary_own_reaction'}
        records=[]
        for candidate in compact:
            proofs=[x for x in candidate['structural_certificates'] if x['route'] in producer_routes]
            if not proofs:continue
            known=max(x['known_index'] for x in proofs)
            records.append(dict(price=candidate['price'],origin_index=candidate['origin_index'],
                kind=candidate['kind'],known_index=known,verification_known_index=n-1,
                source_closed_count=n,proof_indices=sorted({i for p in proofs for i in p['proof_indices']}),
                source_field='fresh_public_closed_prefix_independent_native_foundation',
                quality_certificate=dict(fresh_closed_prefix=True,independent_foundation_established=True,
                    prefix_last_index=n-1,types=sorted({p['route'] for p in proofs}),
                    working_selected=candidate['decision']=='kept',selection_reasons=candidate['reasons'],
                    native_strength_score=candidate['strength_score'],
                    structural_qualification_not_equal_working_quality=True,
                    original_valid_flag_alone_not_used=True),
                causal_verification=dict(passed=True,full_historical_PN_graph_reconstructed=True,
                    full_working_selection_recomputed=True,verification_known_index=n-1,
                    current_saved_PN_subset_used=False,earliest_availability_claimed=False),
                individual_foundation_proofs=proofs))
        exported[str(n)]=records
        check(f'prefix{n}_export_has_only_causal_explicit_foundations',all(
            r['origin_index']<=r['known_index']<=r['verification_known_index']<n
            and all(i<=r['known_index'] for i in r['proof_indices'])
            and r['quality_certificate']['types'] for r in records))
        check(f'prefix{n}_certificate_kinds_match_actual_origin_extremum',all(
            r['kind'] in ('H','L') and bars[r['origin_index']]['high' if r['kind']=='H' else 'low']==r['price']
            and all(p['kind']==r['kind'] for p in r['individual_foundation_proofs']) for r in records))
        for q in queries[n]:
            found=next((x for x in compact if x['price']==q),None)
            occurrence=[dict(index=i,kind=kind,open_time=b['open_time']) for i,b in enumerate(bars[:n])
                        for kind,field in (('H','high'),('L','low')) if b[field]==q]
            query_table.append(dict(contact_index=n,contact_date=bars[n]['open_time'][:10],
                price=q,native_raw_present=found is not None,actual_prior_exact_extrema=occurrence,
                candidate=found,
                absence_meaning=None if found else 'Not nominated by this actual precontact public discovery; not a negative author label and not proof no geometric quote-conditioned profile exists.'))
        nearest={}
        for q in queries[n]:
            nearest[str(q)]=dict(working=sorted([x for x in compact if x['decision']=='kept'],
                key=lambda x:(abs(x['price']-q),x['price']))[:3],
                structurally_certified=sorted([x for x in compact if x['structural_certificates']],
                key=lambda x:(abs(x['price']-q),x['price']))[:3])
        check(f'prefix{n}_all_certificates_closed_before_contact',all(
            x['origin_index']<=x['known_index']<n and x['known_at_ms']<=bars[n]['open_time_ms']
            and all(i<=x['known_index'] for i in x['proof_indices']) and x['excludes_disputed_contact'] for x in certs))
        check(f'prefix{n}_all_raw_and_audit_identities_equal',{(x['price'],x['bsu_index']) for x in pre['levels']}
              =={(x['price'],x['bsu_index']) for x in snapshot['selection_audit']})
        summaries.append(dict(contact_index=n,contact=bars[n],closed_count=n,
            runtime_seconds=saved['seconds'],raw_count=saved['raw_count'],working_count=saved['working_count'],
            displayed_count=saved['displayed_count'],working_offset=offset,
            retained_PN_count=len(retained),structural_certificate_count=len(certs),
            working_prices=sorted(x['price'] for x in compact if x['decision']=='kept'),
            nearest_report_retrieval_only=nearest,
            all_candidates_path=(folder/'structural_certificates.json').relative_to(ROOT).as_posix()))
    find=lambda n,q:next(x for x in query_table if x['contact_index']==n and x['price']==q)
    april=find(180,85150.)['candidate'];dec=find(405,85211.1)
    september=find(331,117896.7)['candidate']
    held=next(r for r in current['selection_audit'] if r['price']==85211.1)['independent_held_limit_basis']
    check('April85150_has_precontact_own_reaction_but_unresolved_chop',
          any(c['route']=='closed_ordinary_own_reaction' and c['known_index']==31 for c in april['structural_certificates'])
          and 'unresolved_chop' in april['reasons'])
    check('December85211_extremum_exists_but_raw_not_nominated',not dec['native_raw_present']
          and any(x['index']==398 and x['kind']=='L' for x in dec['actual_prior_exact_extrema']))
    check('December_later_held_basis_not_backdated',held['known_index']==421>405
          and not any(x['route']=='independent_held_limit' and x['price']==85211.1 for x in all_certificates['405']))
    check('September_accepted_line_own_PN_preexists_without_working_selection',
          september['decision']=='rejected' and any(x['route']=='confirmed_own_PN' and x['known_index']==291
          for x in september['structural_certificates']))
    check('December_PN_parents_exist_despite_comparative_selection',all(
          any(x['route']=='confirmed_own_PN' for x in find(405,q)['candidate']['structural_certificates'])
          and find(405,q)['candidate']['decision']=='rejected' for q in (85007.7,86055.5)))
    check('subject83774_no_independent_own_certificate_in_both_prefixes',all(
          not find(n,83774.3)['candidate']['structural_certificates'] for n in (180,405)))
    exported['_meta']=dict(schema='three_actual_prefix_native_foundation_catalogs_v1',
        producer='summarize.py over fresh public raw/audit/PN artifacts',
        explicit_diagnostic_cutoffs=[180,405,331],general_production_provider=False,
        author_prices_dates_or_labels_used_by_certificate_enumeration=False,
        mirror_geometry_or_original_valid_flag_alone_qualifies=False,
        density_only_route_exported=False,
        subject_own_foundation_lookup='Exact origin_index + price + kind in the corresponding cutoff catalog.',
        selection_rejected_spacing_and_chop_records_retained_with_reasons=True,
        interpretation='Independent causal structural evidence; not automatic working quality or authorization to transfer subsequent movement.',
        research_promotion_allowed=False,production_promotion_allowed=False)
    write(OUT/'certificates.json',exported);bind(OUT/'certificates.json')
    check('all_bound_sources_unchanged',all(sha(ROOT/p)==h for p,h in HASHES.items()))
    result=dict(schema='actual_precontact_boundary_qualification_comparison_v1',
        all_checks_passed=all(CHECKS.values()),checks=CHECKS,source_hashes=HASHES,
        prefixes=summaries,comparison_table=query_table,primary_contexts=primary,
        automatic_certificate_export=(OUT/'certificates.json').relative_to(ROOT).as_posix(),
        author_sources=[p.relative_to(ROOT).as_posix() for p in author_paths],
        current85211_hold_record_for_nonbackdating=held,
        findings=[
            'Actual public reconstruction succeeds on all three precontact cutoffs with fresh full historical PN; no current-retained subset or saved chain is used.',
            'April85150 has an independent ordinary own reaction known31 from origin21, yet unresolved_chop prevents working selection. Its geometric existence and its current working quality are separate facts.',
            'December85007.7 has ownPN known132 and ordinary own support;86055.5 has ownPN known394. Their current prefix working rejections are comparative selection, not absence of foundations.',
            '85211.1 is an actual November24 low398 but is not nominated by public discovery before Dec1. Its current held proof only completes421/Dec17 and cannot be backdated.',
            '86533.3 exists as a native mirror/profile but has no independent own structural certificate under the bounded routes here; it is rejected for no fast reaction and unresolved chop.',
            'Author-accepted117896.7 has a causal ownPN known291 before Sep18 despite not yet being selected working. A universal working-before-contact gate would exclude this accepted confirmation.',
            '83774.3 is raw but has no ownPN/confirmed inflection/independent hold/closed own reaction certificate at these two precontact snapshots. This is a case contrast, not a general mirror veto.',
            'No source here makes prior structural support alone the owner of all subsequent movement or overrides unresolved chop; a scoring consumer remains unproven.'],
        scope=dict(full_public_discovery_completed=True,full_historical_PN_recomputed=True,
            all_prices_automatically_discovered_before_report_queries=True,
            query_prices_only_for_comparison_not_discovery=True,
            no_new_author_labels=True,no_new_thresholds=True,
            no_earliest_availability_claim=True,structural_qualification_not_equal_working_quality=True,
            report_nearest_three_is_display_retrieval_not_selection_rule=True,
            current_active_candidate_unchanged=True),
        consumer_ready=False,research_promotion_allowed=False,production_promotion_allowed=False)
    write(OUT/'report.json',result)
    print(json.dumps(dict(all_checks_passed=all(CHECKS.values()),checks=len(CHECKS),
        failed=[k for k,v in CHECKS.items() if not v],bindings=len(HASHES),
        prefix_counts=[(s['contact_index'],s['raw_count'],s['working_count']) for s in summaries])))
    assert all(CHECKS.values())


if __name__=='__main__':main()
