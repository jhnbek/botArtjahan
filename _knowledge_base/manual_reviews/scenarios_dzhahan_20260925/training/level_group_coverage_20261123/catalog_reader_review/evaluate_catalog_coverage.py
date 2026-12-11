"""Source-bound catalog reader v2; never discovers, selects or authorizes trades.

Read reviewed representative equivalence by dated ordinary-contact identities,
not proximity. Dispatch proof schemas independently from author-area mapping.
The frozen original source contract and producer checks remain unchanged.
"""
import argparse, ast, hashlib, importlib.util, json, math
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
T=HERE.parent.parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
OLD_PATH=T/'formation_catalog_20261029/evaluate_catalog_coverage.py'
ALIAS_PATH=T/'own_strength_selection_20261120/same_area_review/collateral_alias_review.json'
PN_PATH=T/'held_PN_catalog_20261030/evaluate_result.py'
ALIAS_REFERENCE=T/'own_strength_selection_20261120/result/snapshot.json'
DAY=86400000
ORDINARY_SCHEMA='independent_ordinary_limit_group_under_delayed_foreign_chop_v1'
PN_SCHEMA='independent_ordinary_held_limit_under_foreign_PN_chop_v1'
spec=importlib.util.spec_from_file_location('_frozen_catalog_reader_v1',OLD_PATH)
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
tree=ast.parse(PN_PATH.read_text(encoding='utf-8'))
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='pn_integrity')
namespace={'DAY':DAY,'PN_SCHEMA':PN_SCHEMA,'datetime':datetime,'math':math}
exec(compile(ast.Module(body=[fn],type_ignores=[]),str(PN_PATH),'exec'),namespace)
pn_integrity=namespace['pn_integrity']
read=old.read;sha=old.sha;timestamp=old.timestamp

def load_sources():
    source=read(old.SOURCE);aliases=read(ALIAS_PATH);mechanism=read(old.MECHANISM)
    checks={}
    bindings={}
    for artifact in [source,aliases,mechanism]:
        for rel,digest in artifact['source_hashes'].items():
            bindings[rel]=digest
            checks[rel]=sha(ROOT/rel)==digest
    assert all(checks.values()),'frozen_source_binding_changed'
    assert aliases['all_checks_passed'] and all(aliases['checks'].values())
    assert aliases['conclusion']['exact_old_quotes_mandatory'] is False
    reference=read(ALIAS_REFERENCE)
    # Derive an evaluator-only certificate binding from the exact snapshot
    # already reviewed by ALIAS_PATH. No source JSON or source contract changes.
    for pair in aliases['pairs']:
        origin=next(o for o in pair['origins'] if o['price']==pair['new_price'])
        ref=next(r for r in reference['selection_audit'] if r['price']==origin['price'] and r['bsu_index']==origin['bsu_index'])
        pair['_reviewed_foundation_certificates']={k:ref['origin_evidence'].get(k) for k in
            ['own_mirror_witness','independent_mirror_group_admission','separated_stopping_group']}
        assert any(pair['_reviewed_foundation_certificates'].values())
    market=read(old.MARKET)
    contract=old.source_contract(source,read(old.PRIMARY),read(old.FIXTURE),market)
    for p in [old.SOURCE,old.FIXTURE,old.MECHANISM,old.PRIMARY,old.MARKET,ALIAS_PATH,OLD_PATH,PN_PATH,Path(__file__)]:
        bindings[p.relative_to(ROOT).as_posix()]=sha(p)
    return source,aliases,market,contract,bindings

def real_endpoint(row,bars,kind=None):
    try:
        i=row['bsu_index'];k=kind or row.get('kind')
        return (type(i) is int and 0<=i<len(bars) and k in ('H','L')
            and timestamp(row['bsu_time'])==old.bar_open(bars[i])
            and type(row['price']) in (int,float) and math.isfinite(row['price'])
            and row['price']==bars[i]['high' if k=='H' else 'low'])
    except (KeyError,ValueError,TypeError,IndexError,OverflowError):return False

def native_kind(record,bars):
    """Older inflection-only catalog rows serialize kind=None; bind actual wick.

    Never repair an explicit contradictory kind. A nullable field is resolved
    only if the dated quote equals exactly one actual OHLC extreme.
    """
    if record.get('kind') is not None:return record['kind']
    try:
        i=record['bsu_index']
        if type(i) is not int or not 0<=i<len(bars):return None
        kinds=[k for k,f in [('H','high'),('L','low')] if record['price']==bars[i][f]]
        return kinds[0] if len(kinds)==1 else None
    except (KeyError,TypeError,IndexError):return None

def contact_check(event,bars,as_of):
    try:
        i=event['index'];k=event['kind'];known=event['known_index']
        return (type(i) is int and type(known) is int and 0<=i<=known<len(bars)
            and k in ('H','L') and timestamp(event['time'])==old.bar_open(bars[i])
            and timestamp(event['known_time'])==old.bar_open(bars[known])
            and event['price']==bars[i]['high' if k=='H' else 'low']
            and event['role'] in ('touch','near_touch')
            and event.get('confirms_level') is True
            and event.get('entry_context_only') is False
            and old.bar_open(bars[known])+DAY<=as_of)
    except (KeyError,ValueError,TypeError,IndexError,OverflowError):return False

def alias_review(pair,row,bars,as_of):
    checks={}
    try:
        profile=row['independent_strength']['profile']
        own=row['independent_strength']
        events=profile['events']
        endpoint=next(o for o in pair['origins'] if o['price']==row['price'] and o['bsu_index']==row['bsu_index'])
        checks['reviewed_origin_identity']=row['bsu_time']==endpoint['bsu_time'] and real_endpoint(row,bars,profile['kind'])
        checks['review_is_group_not_proximity']=pair['mapping_by_price_proximity_only'] is False and pair['new_exact_author_price_or_BSU_assigned'] is False
        checks['own_scope_and_current_clock']=(own['price']==profile['price']==row['price'] and own['origin_index']==profile['bsu_index']==row['bsu_index']
            and own['foreign_automatic_context_used'] is False and own['foreign_reaction_attribution_used'] is False
            and own['manual_constraints_retained'] is True and own['as_of_ms']==old.bar_open(bars[-1])+DAY<=as_of
            and own['observed_closed_at_ms']==old.bar_open(bars[-1])+DAY)
        expected=pair['shared_own_ordinary']
        members=[]
        for required in expected:
            matches=[e for e in events if (e.get('index'),e.get('kind'),e.get('price'),e.get('role'),e.get('known_index'))==
                (required['index'],required['kind'],required['price'],required['role'],required['known_index'])]
            valid=len(matches)==1 and contact_check(matches[0],bars,as_of)
            valid=valid and datetime.fromtimestamp(old.bar_open(bars[required['index']])/1000,timezone.utc).date().isoformat()==required['date']
            members.append({'required':required,'valid':valid})
        checks['all_reviewed_dated_ordinary_members_preserved']=bool(expected) and all(m['valid'] for m in members)
        # A current group association is checked without claiming that all its
        # later confirmations existed at the technical origin's historical date.
        checks['technical_origin_participates_in_reviewed_group']=any(e['index']==row['bsu_index'] and e['price']==row['price'] and e['kind']==profile['kind'] for e in expected)
        checks['native_foundation_is_not_missing_or_pending']=row['origin_evidence']['valid'] is True
        checks['reviewed_dated_foundation_proofs_and_clocks_preserved']=all(
            row['origin_evidence'].get(k)==v for k,v in pair['_reviewed_foundation_certificates'].items())
        proof_known=max(e['known_index'] for e in expected)
        error=None
    except (KeyError,ValueError,TypeError,IndexError,OverflowError,StopIteration) as exc:
        checks['well_formed']=False;members=[];proof_known=None;error=str(exc)
    return {'valid':all(checks.values()),'checks':checks,'member_reviews':members,
        'current_joint_signature_available_after_index':proof_known,
        'current_joint_signature_available_after_close_ms':old.bar_open(bars[proof_known])+DAY if proof_known is not None else None,
        'earliest_historical_group_or_trade_availability_claimed':False,'error':error}

def record_review(record,snapshot,bars,contract):
    cert=record.get('certificate') or {};schema=cert.get('schema')
    try:
        if schema==ORDINARY_SCHEMA:
            neutral={**contract,'required_joint_source_identity':[]}
            base=old.validate_record(record,bars,snapshot['as_of_ms'],snapshot['formation_catalog']['local_window_offset'],neutral)
            return {'schema':schema,'valid':base['valid'],'checks':base['checks'],'error':base['malformed_reason']}
        if schema==PN_SCHEMA:
            base=pn_integrity(record,snapshot,bars)
            return {'schema':schema,'valid':base['all_checks_passed'],'checks':base['checks'],'error':None}
        return {'schema':schema,'valid':False,'checks':{'recognized_certificate_schema':False},'error':'unknown_certificate_schema'}
    except (KeyError,TypeError,ValueError,IndexError,OverflowError) as exc:
        return {'schema':schema,'valid':False,'checks':{'well_formed':False},'error':str(exc)}

def evaluate(source,snapshot,market,contract,aliases):
    as_of=snapshot.get('as_of_ms');bars=[b for b in market['bars'] if old.bar_open(b)+DAY<=as_of]
    catalog=snapshot.get('formation_catalog',{});native=catalog.get('native_working_records',[])
    records=catalog.get('proved_formation_records',[]);audit=snapshot.get('selection_audit',[])
    checks={
        'catalog_schema':catalog.get('schema')=='formation_catalog_v1',
        'data_only_partial_no_permissions':catalog.get('data_only') is True and catalog.get('partial_coverage') is True and all(catalog.get(k) is False for k in ['entry_eligibility_evaluated','working_selection_authorized','strength_change_authorized','automatic_orders_allowed']),
        'original_coordinate_namespace':catalog.get('index_coordinates')=='original_supplied_bar_sequence',
        'closed_bar_count_matches':snapshot.get('closed_D1_count')==len(bars),
        'native_selection_evaluated':catalog.get('native_selection_evaluated') is True,
        'frozen_source_has_19_areas':len(source['historical_manual_rows'])==19,
        'no_duplicate_native_identity':len({(r.get('price'),r.get('bsu_index')) for r in native})==len(native),
        'no_duplicate_proved_record_id':len({r.get('record_id') for r in records})==len(records),
    }
    native_reviews=[]
    for rec in native:
        matching=[a for a in audit if a.get('price')==rec.get('price') and a.get('bsu_index')==rec.get('bsu_index') and a.get('bsu_time')==rec.get('bsu_time') and a.get('decision')=='kept']
        kind=native_kind(rec,bars)
        good=(real_endpoint(rec,bars,kind) and len(matching)==1 and rec.get('working_status')=='selected_by_existing_native_selector'
            and rec.get('evaluated_at_index')==len(bars)-1 and rec.get('evaluated_after_close_ms')==old.bar_open(bars[-1])+DAY<=as_of
            and rec.get('entry_eligibility_evaluated') is False and rec.get('automatic_orders_allowed') is False)
        native_reviews.append({'price':rec.get('price'),'bsu_index':rec.get('bsu_index'),'valid':good,
            'serialized_kind':rec.get('kind'),'verified_OHLC_kind':kind,
            'nullable_kind_resolved_from_unique_exact_wick':rec.get('kind') is None and kind is not None})
    checks['all_native_record_OHLC_identity_and_current_clocks']=all(r['valid'] for r in native_reviews)
    reviews=[{'record_id':r.get('record_id'),'price':r.get('price'),**record_review(r,snapshot,bars,contract)} for r in records]
    checks['all_proved_records_valid_by_their_schema']=all(r['valid'] for r in reviews)
    m08=[r for r,rev in zip(records,reviews) if rev['valid'] and rev['schema']==ORDINARY_SCHEMA and old.validate_record(r,bars,as_of,catalog.get('local_window_offset'),contract)['valid']]
    pairs={p['source_area_id']:p for p in aliases['pairs']}
    rows=[];alias_reviews=[]
    for original in source['historical_manual_rows']:
        item={'id':original['id'],'source_status':original['current_status'],'new_unique_author_BSU_assigned':False}
        if original['current_status'] in old.WITHDRAWN:
            rows.append({**item,'required':False,'represented_in_catalog':None,'represented_in_working_set':None,'basis':'superseded_current_requirement'});continue
        if original['id']==contract['area_id']:
            kept=any(a.get('decision')=='kept' and a.get('price')==r['price'] and a.get('bsu_index')==r['certificate']['technical_price_endpoint']['index'] for r in m08 for a in audit)
            rows.append({**item,'required':True,'represented_in_catalog':bool(m08),'represented_in_working_set':kept,
                'matched_record_ids':[r['record_id'] for r in m08],'basis':'reviewed_joint_source_identity_with_valid_ordinary_certificate','entry_authorized':False});continue
        allowed=[{'price':original['native_quote'],'bsu_time':original['native_origin_time'],'original_mapping':True}]
        pair=pairs.get(original['id'])
        if pair:
            allowed += [{**o,'original_mapping':False} for o in pair['origins'] if o['price']!=original['native_quote'] or o['bsu_time']!=original['native_origin_time']]
        observed=[]
        for identity in allowed:
            matches=[a for a in audit if a.get('price')==identity['price'] and a.get('bsu_time')==identity['bsu_time'] and a.get('decision')=='kept']
            for match in matches:
                ns=[(r,v) for r,v in zip(native,native_reviews) if r.get('price')==match['price'] and r.get('bsu_index')==match['bsu_index'] and r.get('bsu_time')==match['bsu_time']]
                if identity['original_mapping']:
                    kind=native_kind(ns[0][0],bars) if len(ns)==1 else (match.get('independent_strength',{}).get('profile') or {}).get('kind')
                    mapped=real_endpoint(match,bars,kind)
                else:
                    review=alias_review(pair,match,bars,as_of)
                    alias_reviews.append({'area_id':original['id'],'price':match['price'],'bsu_index':match['bsu_index'],**review})
                    mapped=review['valid']
                observed.append({'price':match['price'],'bsu_index':match['bsu_index'],'source_identity_valid':mapped,
                    'original_exact_source_mapping':identity['original_mapping'],'native_catalog_valid':mapped and len(ns)==1 and ns[0][1]['valid']})
        rows.append({**item,'required':True,'represented_in_catalog':any(x['native_catalog_valid'] for x in observed),
            'represented_in_working_set':any(x['source_identity_valid'] for x in observed),
            'basis':'original_mapping_or_source_reviewed_dated_group_representative','matches':observed,
            'earliest_historical_group_or_trade_availability_claimed':False,'entry_authorized':False})
    required=[r for r in rows if r['required']]
    missing=[r['id'] for r in required if not r['represented_in_catalog']]
    missing_working=[r['id'] for r in required if not r['represented_in_working_set']]
    valid=all(checks.values())
    return {'schema':'source_bound_multi_schema_catalog_coverage_v2','evaluation_valid':valid,'checks':checks,
        'historical_area_count':len(rows),'current_required_area_count':len(required),'represented_catalog_area_count':len(required)-len(missing),
        'missing_catalog_area_ids':missing,'all_author_areas_represented_in_catalog':valid and not missing,
        'represented_working_area_count':len(required)-len(missing_working),'missing_working_area_ids':missing_working,
        'all_author_areas_present_in_working_subset':valid and not missing_working,'rows':rows,
        'alias_reviews':alias_reviews,'native_record_reviews':native_reviews,'proved_record_reviews':reviews,
        'pending_candidates_ignored_for_representation':len(catalog.get('pending_candidates',[])),
        'working_absence_alone_is_methodology_failure':False,'validates_working_quality':False,
        'entry_authorization_evaluated':False,'all_385_semantically_reviewed':False,
        'certificate_geometry_recomputed_here':False,'source_contracts_modified':False,
        'limitations':['Frozen reviewed source identity mappings only; an unseen valid representative needs source review, not a negative author label.',
            'Proof integrity and source linkage are verified; geometry producers are not rerun.',
            'PN proof validity does not create an author-area mapping. Pending entries never satisfy proof or working coverage.',
            'Current technical quote and full joint-signature availability are distinct from earliest historical formation/trade admission.']}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--snapshot',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    source,aliases,market,contract,bindings=load_sources()
    result=evaluate(source,read(args.snapshot),market,contract,aliases)
    result['source_hashes']={**bindings,args.snapshot.resolve().relative_to(ROOT).as_posix():sha(args.snapshot)}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['evaluation_valid','represented_catalog_area_count','missing_catalog_area_ids','missing_working_area_ids']}))
    return 0 if result['all_author_areas_represented_in_catalog'] else 1
if __name__=='__main__':raise SystemExit(main())
