"""Source-bound conditional local references. This reader never edits detector output."""
from pathlib import Path
from datetime import datetime
from copy import deepcopy
import argparse,hashlib,json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT, read, sha, rel, save
DAY=86400000

def require(ok, reason):
    if not ok: raise ValueError(reason)

def stamp(value):
    return int(datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()*1000)

def pointer(value, path):
    require(isinstance(path,str) and (not path or path.startswith('/')),'invalid_source_pointer')
    for token in path.split('/')[1:]:
        require(not re.search(r'~(?:[^01]|$)',token),'invalid_pointer_escape')
        key=token.replace('~1','/').replace('~0','~')
        if isinstance(value,list):
            require(bool(re.fullmatch(r'0|[1-9][0-9]*',key)) and len(key)<12,'invalid_pointer_index')
            require(int(key)<len(value),'pointer_index_outside_source')
            value=value[int(key)]
        else:
            require(isinstance(value,dict) and key in value,'source_pointer_missing')
            value=value[key]
    return value

class Sources:
    def __init__(self): self.bindings={}
    def load(self,path,expected=None):
        p=Path(path)
        if not p.is_absolute():p=ROOT/p
        p=p.resolve(); key=rel(p); actual=sha(p)
        require(expected is None or expected==actual,'source_hash_mismatch:'+key)
        self.bindings[key]=actual
        return read(p)

def project(*,preferences,snapshot,preselection,working,market,symbol,interval,sources):
    """Input objects may be copied for negative controls; source loads stay hash-checked."""
    scope=market.get('scope',{})
    require(scope.get('symbol')==symbol and scope.get('interval')==interval,'market_identity_mismatch')
    require(interval=='1d','unsupported_interval')
    asof=snapshot['as_of_ms']; bars=market['bars']
    closed=[b for b in bars if b['open_time_ms']+DAY<=asof]
    require(len(closed)==snapshot['closed_D1_count'],'closed_history_count_mismatch')
    require(working['as_of_ms']==asof,'working_asof_mismatch')
    offset=snapshot['breakout_attribution']['working_offset']
    require(type(offset) is int and 0<=offset<len(closed),'invalid_working_frame')
    audit=snapshot['selection_audit']
    kept=[x for x in audit if x['decision']=='kept']
    require(kept==working['selection'] and len(kept)==working['selection_count'],'working_output_mismatch')
    def raw_key(r):return (float(r['price']),stamp(r['bsu_time']),r.get('structure',{}).get('kind'))
    raw_by={raw_key(x):x for x in preselection}
    require(len(raw_by)==len(preselection),'duplicate_raw_identity')
    audit_by={(float(x['price']),stamp(x['bsu_time'])):x for x in audit}
    require(len(audit_by)==len(audit),'duplicate_audit_identity')
    references=[];seen=set()
    for review in preferences.get('author_conditional_local_level_reviews',[]):
        sid=review['source_id']; spec=preferences['sources'][sid]
        source=sources.load(spec['path'],spec['sha256'])
        require(pointer(source,spec['json_pointer'])==spec['quote'],'author_quote_mismatch')
        require(review.get('symbol')==symbol and review.get('interval')==interval,'review_market_mismatch')
        require(review.get('local_reference_allowed') is True,'local_permission_missing')
        require(review.get('automatic_entry_authorized') is False,'automatic_entry_not_permitted')
        require(review.get('numeric_or_machine_entry_quality_rule') is None,'undefined_entry_quality_rule_replaced')
        require(review.get('major_working_level_selected') in (False,None),'conditional_local_promoted_to_major')
        condition=review.get('entry_quality_requirement_verbatim')
        require(isinstance(condition,str) and condition.strip(),'missing_entry_condition')
        require(condition in spec['quote'],'entry_condition_not_in_author_quote')
        identity=review['observed_origin_identity']
        source_market=sources.load(identity['source_path'],identity['source_sha256'])
        require(source_market==market,'origin_market_history_mismatch')
        b=pointer(source_market,identity['json_pointer'])
        t=identity['open_time_ms'];wick=identity['wick']
        require(wick in ('high','low'),'invalid_origin_wick')
        require(t==b['open_time_ms']==stamp(identity['bar_open_UTC']),'origin_time_mismatch')
        require(identity['actual_close_time_ms']==t+DAY,'origin_close_time_mismatch')
        require(identity['OHLC']=={k:b[k] for k in ('open','high','low','close')},'origin_OHLC_mismatch')
        price=float(review['price'])
        require(price==b[wick]==identity['observed_wick_price'],'origin_wick_price_mismatch')
        if 'scope' in source:
            stated=source['scope']
            require(stated.get('symbol')==symbol and stated.get('interval') in ('D1',interval),
                'author_source_market_mismatch')
            require(stated.get('date')==b['open_time'][:10] and stated.get('kind','').lower()==wick
                and stated.get('observed_price')==price,'author_source_origin_mismatch')
        elif 'price' in source:
            require(source['price']==price and source.get('symbol')==symbol
                and source.get('interval')==interval,'author_source_origin_mismatch')
        key=(price,t,'H' if wick=='high' else 'L')
        require(key not in seen,'duplicate_author_origin');seen.add(key)
        row=dict(review_id=review['id'],source_id=sid,price=price,origin_time_ms=t,
            origin_date_UTC=b['open_time'],origin_kind=key[2],usage_role='conditional_local',
            author_source=spec['path'],author_source_sha256=spec['sha256'],
            condition_verbatim=condition,machine_entry_quality_rule=None,
            entry_allowed=False,automatic_orders_allowed=False,
            mandatory_major_working_level=False,not_automatically_discovered_from_author_price=True)
        if t+DAY>asof:
            row.update(status='not_yet_closed',available=False,native_selected=False)
            references.append(row);continue
        raw=raw_by.get(key)
        if raw is None:
            row.update(status='not_discovered_exact_origin',available=False,native_selected=False)
            references.append(row);continue
        ar=audit_by.get((price,t))
        require(ar is not None,'raw_origin_missing_from_audit')
        index=raw['bsu_index']+offset
        require(index==ar['bsu_index'] and 0<=index<len(closed),'raw_audit_origin_frame_mismatch')
        require(closed[index]['open_time_ms']==t and closed[index][wick]==price,'raw_origin_identity_mismatch')
        structure=raw['structure']
        require(structure['bsu_index']==raw['bsu_index'] and stamp(structure['bsu_time'])==t,'raw_structure_identity_mismatch')
        qualified=structure.get('qualified_index')
        available=bool(structure.get('strong')) and qualified is not None
        if qualified is not None:
            require(type(qualified) is int and 0<=qualified+offset<len(closed),'future_or_invalid_qualification')
        row.update(status='author_permitted_conditional_local_reference' if available else 'native_basis_not_qualified',
            available=available,origin_global_index=index,
            native_qualified_global_index=qualified+offset if qualified is not None else None,
            native_selected=ar['decision']=='kept',native_selection_decision=ar['decision'],
            native_selection_reasons=deepcopy(ar['reasons']),native_strength_score=ar['strength_score'],
            own_reaction_episodes=deepcopy(ar.get('independent_strength',{}).get('reaction_episodes',[])))
        references.append(row)
    return dict(schema='source_bound_conditional_local_review_v1',as_of_ms=asof,
        market_identity={k:scope[k] for k in ('exchange','market','symbol','interval')},
        native_working_count=working['selection_count'],native_working_selection=deepcopy(working['selection']),
        conditional_local_references=references,conditional_reference_count=len(references),
        available_conditional_reference_count=sum(x['available'] for x in references),
        automatic_orders_allowed=False,entry_validation_performed=False,
        is_recomputed_algorithm_output=False,all_author_constraints_evaluated=False,
        source_review_does_not_invent_entry_quality_rule=True)

def evaluate_paths(*,preferences,snapshot,preselection,working,verification,manifest,market,symbol,interval):
    sources=Sources(); bindings=sources.load(manifest)
    for p in (snapshot,preselection,verification):
        key=rel(p);require(key in bindings,'producer_manifest_missing_output:'+key)
        sources.load(p,bindings[key])
    # Some historical projections were emitted after the producer manifest.
    # They must still equal every kept row of the bound snapshot exactly.
    if rel(working) in bindings:sources.load(working,bindings[rel(working)])
    producer=sources.load(verification)
    require(producer['all_checks_passed'] is True,'producer_verification_failed')
    require(producer.get('source_hashes',{}).get(rel(market))==sha(market),'producer_market_binding_mismatch')
    for p,h in producer['source_hashes'].items():
        require(sha(ROOT/p)==h,'producer_source_changed:'+p)
        sources.bindings[rel(ROOT/p)]=h
    result=project(preferences=sources.load(preferences),snapshot=sources.load(snapshot),
        preselection=sources.load(preselection),working=sources.load(working),market=sources.load(market),
        symbol=symbol,interval=interval,sources=sources)
    sources.bindings[rel(Path(__file__))]=sha(Path(__file__))
    common_path=Path(__file__).resolve().parents[1]/'common.py'
    sources.bindings[rel(common_path)]=sha(common_path)
    result['source_hashes']=sources.bindings
    result['working_identity_validation']='manifest_and_exact_bound_snapshot' if rel(working) in bindings else 'exact_projection_of_bound_snapshot'
    result['input_checks_passed']=True
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('preferences','snapshot','preselection','working','verification','manifest','market','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--symbol',required=True);p.add_argument('--interval',required=True)
    a=vars(p.parse_args());output=a.pop('output');result=evaluate_paths(**a);save(output,result)
    print(json.dumps(dict(native=result['native_working_count'],conditional=result['conditional_reference_count'],
        available=result['available_conditional_reference_count'],entries_allowed=False)))
