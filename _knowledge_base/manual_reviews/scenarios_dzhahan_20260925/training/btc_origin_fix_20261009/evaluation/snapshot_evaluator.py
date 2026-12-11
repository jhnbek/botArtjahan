"""Compare finished snapshots against author evidence; never import a detector.

The0.2% neighborhood is a display diagnostic. Negative origin and marker
identity checks require their separately specified exact coordinates/dates.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
from math import isfinite
from pathlib import Path
import argparse
import hashlib
import json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
DAY=86400000

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8'))
def write(p,obj):Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def numeric(value):
    if type(value) not in (int,float) or not isfinite(value) or value<=0:raise ValueError('invalid_price')
    return Decimal(str(value))
def price_key(value):return str(numeric(value).normalize())
def utc_date(value):
    if value is None:return None
    if type(value) is int:
        if value<0:raise ValueError('negative_timestamp')
        return datetime.fromtimestamp(value/1000,timezone.utc).date().isoformat()
    if not isinstance(value,str):raise ValueError('invalid_origin_date')
    if len(value)==10:return datetime.strptime(value,'%Y-%m-%d').date().isoformat()
    d=datetime.fromisoformat(value.replace('Z','+00:00'))
    if d.tzinfo is None:raise ValueError('origin_timestamp_requires_timezone')
    return d.astimezone(timezone.utc).date().isoformat()
def origin_date(row):return utc_date(row.get('bsu_time',row.get('origin_time',(row.get('bsu') or {}).get('time'))))
def identity(row):return (price_key(row['price']),origin_date(row))
def short(row):return dict(price=row['price'],origin_date=origin_date(row),decision=row.get('decision'),reasons=deepcopy(row.get('reasons',[])))
def near(a,b,fraction):return abs(numeric(a)-numeric(b))/numeric(b)<=Decimal(str(fraction))


def load_registry(path=None):
    obj=read(path or OUT/'author_registry.json')
    for name,digest in obj.get('source_sha256',{}).items():
        if sha(ROOT/name)!=digest:raise ValueError(('registry_source_changed',name))
    validate_registry(obj)
    return obj


def validate_registry(registry):
    if registry.get('schema')!='BTC_author_origin_evaluation_registry_v1':raise ValueError('unsupported_registry_schema')
    records=registry['records'];ids=[r['id'] for r in records]
    if len(ids)!=len(set(ids)):raise ValueError('duplicate_registry_identity')
    aliases={r.get('source_event_id',r['id']):r for r in records}
    for r in records:
        numeric(r['price'])
        if r['status'] not in ('active','superseded'):raise ValueError('invalid_registry_status')
        if r['kind'] not in ('positive_manual_line','negative_robot_origin','negative_confirmation_link'):raise ValueError('invalid_registry_kind')
        if r['kind']=='negative_robot_origin' and not r.get('origin_date'):raise ValueError('negative_origin_requires_date')
        if r.get('origin_date'):utc_date(r['origin_date'])
        for date in r.get('required_origin_dates',[]):utc_date(date)
        if r['kind']=='negative_confirmation_link':
            if type(r.get('rejected_bar_open_time_ms')) is not int:raise ValueError('negative_link_requires_bar_timestamp')
            if r.get('rejected_marker_kind') not in ('H','L'):raise ValueError('negative_link_requires_wick_side')
    for edge in registry.get('supersession_edges',[]):
        older=aliases.get(edge['older']);newer=aliases.get(edge['newer'])
        if not older or not newer or older['status']!='superseded' or newer['status']!='active':raise ValueError('invalid_supersession_edge')


def normalize_snapshot(snapshot,registry):
    """Selection audit covers distant levels; nearby output is kept separate."""
    if not isinstance(snapshot,dict):raise ValueError('snapshot_must_be_mapping')
    for field,expected in registry.get('instrument',{}).items():
        source=(snapshot.get('instrument') or snapshot.get('scope') or {})
        if field in source and source[field]!=expected:raise ValueError(('snapshot_market_mismatch',field))
    if snapshot.get('as_of_ms') is not None and snapshot['as_of_ms']!=registry['as_of_ms']:raise ValueError('snapshot_cutoff_mismatch')
    audit=snapshot.get('selection_audit')
    full_coverage=isinstance(audit,list)
    objects=audit if full_coverage else snapshot.get('levels',[])
    if not isinstance(objects,list):raise ValueError('invalid_snapshot_rows')
    candidates={}
    for row in objects:
        key=identity(row)
        if key in candidates:raise ValueError(('duplicate_snapshot_origin',key))
        value=deepcopy(row)
        if not full_coverage:value.setdefault('decision','kept')
        if value.get('decision') not in ('kept','rejected'):raise ValueError('unknown_selection_decision')
        candidates[key]=value
    audit_candidates=deepcopy(candidates)
    details={}
    for collection in ('all_levels','levels'):
        seen=set()
        for row in snapshot.get(collection,[]):
            key=identity(row)
            if key in seen:raise ValueError('duplicate_detailed_level_in_collection')
            seen.add(key);value=deepcopy(row)
            # Published nearby rows are already rebased and supersede the same
            # preselection object's diagnostic fields. Each source stays intact.
            offset=snapshot.get('all_levels_index_offset') if collection=='all_levels' else 0
            if offset is not None:
                if type(offset) is not int or offset<0:raise ValueError('invalid_detail_index_offset')
                times=registry.get('snapshot_history_binding',{}).get('global_bar_open_times_ms',[])
                i=row.get('bsu_index')
                if times and type(i) is int:
                    if not 0<=i+offset<len(times) or utc_date(times[i+offset])!=origin_date(row):raise ValueError('detail_index_offset_origin_mismatch')
            value['_evaluation_structure_index_offset']=offset
            details[key]=value
    for key,row in candidates.items():
        if key in details:
            for k,v in details[key].items():
                if k not in row:row[k]=v
    return dict(candidates=candidates,audit_candidates=audit_candidates,selected={k:v for k,v in candidates.items() if v['decision']=='kept'},
        nearby=[short(r) for r in snapshot.get('levels',[])],full_selection_coverage=full_coverage,
        source=snapshot)


def used_contacts(row,snapshot,registry):
    """Only explicitly credited structure; LP context alone never becomes credit."""
    times=registry.get('snapshot_history_binding',{}).get('global_bar_open_times_ms',[])
    index_binding=(bool(times) and snapshot.get('closed_D1_count')==len(times)
        and snapshot.get('last_closed_D1_open')==times[-1]
        and snapshot.get('as_of_ms')==registry['as_of_ms'])
    output=[];coverage=[]
    def extract(items,path,explicit_credit,index_offset):
        coverage.append(path)
        if not isinstance(items,list):raise ValueError('invalid_structural_contact_collection')
        for item in items:
            if item.get('entry_context_only') is True or str(item.get('role','')).startswith('false_breakout'):continue
            if item.get('confirms_level') is False:continue
            if not explicit_credit and item.get('confirms_level') is not True:continue
            stamp=item.get('bar_open_time_ms',item.get('open_time_ms',item.get('time')))
            if stamp is None and index_binding and index_offset is not None:
                i=item.get('index')
                if type(i) is int and 0<=i+index_offset<len(times):stamp=times[i+index_offset]
            if stamp is None:
                output.append(dict(date=None,kind=item.get('kind'),evidence_path=path,unresolved_timestamp=True));continue
            output.append(dict(date=utc_date(stamp),kind=item.get('kind'),evidence_path=path,unresolved_timestamp=False))
    if 'stopping_contacts' in row:extract(row['stopping_contacts'],'stopping_contacts',True,0)
    structure=row.get('structure')
    if isinstance(structure,dict) and 'events' in structure:extract(structure['events'],'structure.events',False,row.get('_evaluation_structure_index_offset'))
    if 'confirmation_links' in row:extract(row['confirmation_links'],'confirmation_links',False,row.get('_evaluation_structure_index_offset'))
    return dict(contacts=output,coverage_paths=coverage,global_index_binding=index_binding,
        completeness='partial_credited_contacts_only' if coverage else 'not_reported')


def score_snapshot(snapshot,registry):
    normalized=normalize_snapshot(snapshot,registry);selected=list(normalized['selected'].values())
    active=[r for r in registry['records'] if r['status']=='active']
    negative=[r for r in active if r['kind']=='negative_robot_origin']
    positive=[];negative_rows=[];links=[];fraction=registry['diagnostic_neighborhood_fraction']
    for record in active:
        if record['kind']=='positive_manual_line':
            matches=[r for r in selected if near(r['price'],record['price'],fraction)]
            required=record.get('required_origin_dates',[])
            correct=[r for r in matches if required and origin_date(r) in required]
            negative_neighbors=[dict(candidate=short(r),negative_id=n['id']) for r in matches for n in negative
                if identity(r)==(price_key(n['price']),n['origin_date'])]
            positive.append(dict(id=record['id'],price=record['price'],required_origin_dates=required,
                nearby_candidates=[short(r) for r in matches],required_origin_candidates=[short(r) for r in correct],
                historical_origin_candidates=[short(r) for r in matches if origin_date(r) in record.get('expected_origin_dates',[])],
                exact_saved_coordinate_candidates=[short(r) for r in selected if price_key(r['price'])==price_key(record['price'])],
                neighbors_with_active_negative_identity=negative_neighbors,
                price_neighborhood_found=bool(matches),required_origin_found=bool(correct) if required else None,
                status=('near_price_and_required_origin' if correct else 'near_price_wrong_or_unknown_origin' if matches and required
                    else 'near_price_origin_unconstrained' if matches else 'not_observed_in_full_selection' if normalized['full_selection_coverage'] else 'unknown_outside_nearby_output'),
                diagnostic_only=True))
        elif record['kind']=='negative_robot_origin':
            exact=[r for r in selected if identity(r)==(price_key(record['price']),record['origin_date'])]
            neighbor=[r for r in selected if near(r['price'],record['price'],fraction) and r not in exact]
            negative_rows.append(dict(id=record['id'],price=record['price'],origin_date=record['origin_date'],
                exact_rejected_origin_selected=bool(exact) if exact or normalized['full_selection_coverage'] else None,
                exact_matches=[short(r) for r in exact],nearby_other_identities=[short(r) for r in neighbor],
                nearby_not_counted_as_negative=True))
        else:
            exact=[r for r in selected if price_key(r['price'])==price_key(record['price'])]
            nearby=[r for r in selected if near(r['price'],record['price'],fraction) and r not in exact]
            evidence=[];possible=[];coverage=[]
            for row,strict in [(r,True) for r in exact]+[(r,False) for r in nearby]:
                c=used_contacts(row,snapshot,registry)
                coverage.append(dict(candidate=short(row),exact_level_coordinate=strict,**c))
                matching=[x for x in c['contacts'] if x['date']==utc_date(record['rejected_bar_open_time_ms']) and x['kind']==record['rejected_marker_kind']]
                if matching:(evidence if strict else possible).append(dict(candidate=short(row),contacts=matching))
            links.append(dict(id=record['id'],price=record['price'],bar_date=utc_date(record['rejected_bar_open_time_ms']),
                marker_kind=record['rejected_marker_kind'],exact_forbidden_link_reused=bool(evidence) if evidence else None,
                definite_reuse_evidence=evidence,nearby_level_link_diagnostics=possible,evidence_coverage=coverage,
                no_reuse_not_claimed_from_missing_or_partial_evidence=True,
                rejected_level_BSU_is_not_the_rejected_marker=True))
    return dict(full_selection_coverage=normalized['full_selection_coverage'],
        selected_count=len(selected),all_candidate_count=len(normalized['candidates']),
        nearby_output=normalized['nearby'],positive_manual_lines=positive,negative_robot_origins=negative_rows,
        negative_confirmation_links=links,
        summary=dict(positive_areas_with_diagnostic_neighbor=sum(x['price_neighborhood_found'] for x in positive),
            required_origins_observed=sum(x['required_origin_found'] is True for x in positive),
            exact_rejected_origins_selected=sum(x['exact_rejected_origin_selected'] is True for x in negative_rows),
            exact_forbidden_link_reuses=sum(x['exact_forbidden_link_reused'] is True for x in links)),
        unmentioned_candidates_not_labeled_negative=True)


def evaluate(before,after,*,registry=None):
    """Pure comparison after snapshots exist; no prices ever reach discovery."""
    registry=load_registry() if registry is None else deepcopy(registry)
    validate_registry(registry)
    before=read(before) if isinstance(before,(str,Path)) else before
    after=read(after) if isinstance(after,(str,Path)) else after
    a=score_snapshot(before,registry);b=score_snapshot(after,registry)
    # Compare the same published selection fields. Extra contact evidence made
    # available only for one snapshot is coverage, not an algorithmic delta.
    ai=normalize_snapshot(before,registry)['audit_candidates'];bi=normalize_snapshot(after,registry)['audit_candidates']
    changes=[]
    for key in sorted(set(ai)|set(bi),key=lambda k:(Decimal(k[0]),k[1] or '')):
        old=ai.get(key);new=bi.get(key)
        if old!=new:
            fields=sorted(k for k in set(old or {})|set(new or {}) if (old or {}).get(k)!=(new or {}).get(k))
            changes.append(dict(identity=dict(price=key[0],origin_date=key[1]),before=short(old) if old else None,
                after=short(new) if new else None,changed_fields=fields,
                selection_changed=(old or {}).get('decision')!=(new or {}).get('decision')))
    risks=[];diagnostic_losses=[];improvements=[]
    for old,new in zip(a['positive_manual_lines'],b['positive_manual_lines']):
        assert old['id']==new['id']
        if old['required_origin_found'] is True and new['required_origin_found'] is not True:
            risks.append(dict(kind='previously_observed_required_author_origin_lost',id=new['id'],
                conditional_on_diagnostic_price_neighborhood=True,before=old,after=new))
        elif old['price_neighborhood_found'] and not new['price_neighborhood_found']:
            diagnostic_losses.append(dict(kind='positive_neighborhood_no_longer_observed',id=new['id'],
                not_exact_origin_correctness_claim=True,before=old,after=new))
        if new['required_origin_found'] is True and old['required_origin_found'] is not True:
            improvements.append(dict(kind='required_origin_newly_observed_within_diagnostic_neighborhood',id=new['id']))
    for family,flag,kind in [('negative_robot_origins','exact_rejected_origin_selected','newly_selected_explicitly_rejected_origin'),
                              ('negative_confirmation_links','exact_forbidden_link_reused','newly_observed_forbidden_confirmation_link')]:
        for old,new in zip(a[family],b[family]):
            assert old['id']==new['id']
            if new[flag] is True and old[flag] is not True:
                risks.append(dict(kind=kind,id=new['id'],before=old,after=new,
                    previous_absence_proven=old[flag] is False))
    return dict(schema='BTC_author_origin_snapshot_evaluation_v1',scope='evaluation_only_no_detector_inputs',
        before=a,after=b,all_candidate_changes=changes,critical_review_findings=risks,
        all_candidate_changes_scope='raw_selection_audit_before_detail_enrichment',
        diagnostic_positive_losses=diagnostic_losses,origin_coverage_gains=improvements,
        critical_review_count=len(risks),automatic_quality_score=None,optimization_target=None,
        limitations=['0.2% is a diagnostic match band, not author acceptance or a detector threshold.',
            'Nearby prices with different BSU dates remain different identities.',
            'No inferred labels for unmentioned candidates; missing/partial contact evidence is unknown.',
            'A rejected marker link does not reject the entire level or its original BSU.',
            'Review findings require source interpretation; no automatic model promotion.'])


def main():
    p=argparse.ArgumentParser();p.add_argument('--before',required=True);p.add_argument('--after',required=True)
    p.add_argument('--output',required=True);args=p.parse_args()
    output=Path(args.output)
    if output.exists():raise FileExistsError('Refusing to overwrite evaluation report')
    result=evaluate(args.before,args.after)
    result['source_sha256']={str(Path(v).resolve().relative_to(ROOT).as_posix()):sha(Path(v)) for v in (args.before,args.after,OUT/'author_registry.json')}
    result['code_sha256']={Path(__file__).relative_to(ROOT).as_posix():sha(Path(__file__))}
    write(output,result);print(json.dumps(dict(critical_review_count=result['critical_review_count'],
        changes=len(result['all_candidate_changes']),before=result['before']['summary'],after=result['after']['summary'])))


if __name__=='__main__':main()
