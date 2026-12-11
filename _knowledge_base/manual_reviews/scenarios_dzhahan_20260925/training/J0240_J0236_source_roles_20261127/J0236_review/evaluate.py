"""Source consistency only: neither an engine filter nor a group blacklist."""
from datetime import datetime, timezone
DAY=86400000

def iso(t):return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
def identity(r):return r.get('price'),r.get('bsu_time'),r.get('kind')
def author_role(row,contract):
    if identity(row)==tuple(contract['negative_identity']):return 'known_rejected_working_object'
    if identity(row)==tuple(contract['positive_identity']):return 'author_supported_foundation'
    return 'not_labelled_by_this_contract'

def evaluate(bundle):
    checks=[];market=bundle['market'];contract=bundle['contract']
    def add(name,ok):checks.append(dict(name=name,passed=bool(ok)))
    def event(e,label,count):
        i=e.get('index');k=e.get('known_index');kind=e.get('kind')
        valid=type(i) is int and 0<=i<count and kind in ('H','L')
        add(label+'.closed_index',valid)
        if not valid:return
        b=market[i]
        add(label+'.dated_wick',e.get('time')==iso(b['open_time_ms']) and abs(e.get('price',-1)-b['high' if kind=='H' else 'low'])<1e-7)
        add(label+'.availability',type(k) is int and i<=k<count)
    for frame in bundle['frames']:
        name=frame['name'];count=frame['closed_count'];offset=frame['raw_offset'];rows=frame['rows']
        add(name+'.closed_history',count==sum(b['open_time_ms']+DAY<=frame['as_of_ms'] for b in market))
        subject=next((r for r in rows if r['price']==contract['negative_identity'][0]),None)
        positive=next((r for r in rows if r['price']==contract['positive_identity'][0]),None)
        add(name+'.Apr27_raw_audit_existence',bool(subject and subject.get('raw_present') and subject.get('audit_present')))
        if subject:
            add(name+'.Apr27_exact_author_identity',author_role(subject,contract)=='known_rejected_working_object')
            add(name+'.Apr27_working_rejected',subject.get('decision')=='rejected')
        add(name+'.94000_raw_audit_existence',bool(positive and positive.get('raw_present') and positive.get('audit_present')))
        if positive:
            add(name+'.94000_exact_identity',author_role(positive,contract)=='author_supported_foundation')
            add(name+'.94000_author_supported',positive.get('author_role')=='author_supported_foundation')
            if name=='current':add(name+'.94000_current_working',positive.get('decision')=='kept')
        for row in rows:
            label=name+'.'+str(row['price'])
            add(label+'.author_role_scoped_by_identity',row.get('author_role')==author_role(row,contract))
            if not row.get('audit_present'):
                add(label+'.absent_is_not_negative',row.get('author_role')=='not_labelled_by_this_contract');continue
            i=row['bsu_index'];kind=row['kind']
            add(label+'.raw_audit_identity',row.get('raw_present') and row['raw_bsu_index']+offset==i and row['raw_kind']==kind and row['raw_bsu_time']==row['bsu_time'])
            if not (type(i) is int and 0<=i<count):add(label+'.origin_in_history',False);continue
            add(label+'.exact_origin_wick',kind in ('H','L') and row['bsu_time']==iso(market[i]['open_time_ms']) and row['price']==market[i]['high' if kind=='H' else 'low'])
            for key in ('own_events','native_events'):
                for n,e in enumerate(row[key]):event(e,label+'.'+key+'.'+str(n),count)
            cert=row.get('certificate')
            if row['price'] in contract['mirror_exact_quotes']:
                add(label+'.existence_retained',bool(cert and cert.get('existence_admission') is True))
                if cert:
                    group=cert['formation_group'];cs=group['contacts'];known=group['known_index'];ep=cert['technical_price_endpoint']
                    for n,e in enumerate(cs):event(e,label+'.formation.'+str(n),count)
                    add(label+'.complete_formation_clock',bool(cs) and type(known) is int and max(c['known_index'] for c in cs)<=known<count)
                    if type(known) is int and 0<=known<count:add(label+'.known_close',group['known_at_ms']==market[known]['open_time_ms']+DAY)
                    add(label+'.no_earliest_engine_claim',cert.get('earliest_full_engine_availability_claimed') is False)
                    add(label+'.certificate_endpoint',ep['index']==i and ep['kind']==kind and ep['price']==row['price'] and ep['time']==row['bsu_time'])
                    sources=cert.get('foreign_context_evidence',[]);add(label+'.foreign_sources_preserved',bool(sources))
                    for n,s in enumerate(sources):
                        pi=s.get('origin_index');pk=s.get('origin_known_index');sk=s.get('known_index')
                        add(label+'.sourceclock.'+str(n),type(pi) is int and type(pk) is int and type(sk) is int and 0<=pi<=pk<s['index']<=sk<count)
                        if type(sk) is int and 0<=sk<count:
                            normalized=next((v for v in cert.get('normalized_foreign_clocks',[]) if v.get('index')==s['index'] and v.get('known_index')==sk and v.get('origin_index')==pi and v.get('origin_known_index')==pk),None)
                            actual_close=market[sk]['open_time_ms']+DAY
                            add(label+'.normalized_sourceclock.'+str(n),bool(normalized and normalized.get('known_at_ms')==actual_close and normalized.get('origin_known_at_ms')==market[pk]['open_time_ms']+DAY))
                            if 'known_at_ms' in s:add(label+'.sourceclose.'+str(n),s['known_at_ms']==actual_close)
                            else:add(label+'.legacy_sourceclose_proof.'+str(n),bool(normalized and normalized.get('normalized_from_verified_OHLC_indices') is True and s['time']==iso(market[s['index']]['open_time_ms']) and s.get('known_time')==iso(market[sk]['open_time_ms'])))
        if name=='current' and subject:
            i=contract['January_contact_index']
            own=next((e for e in subject['own_events'] if e['index']==i and e['kind']=='L'),None)
            native=next((e for e in subject['native_events'] if e['index']==i and e['kind']=='L'),None)
            add('Jan18.touch_own_native',bool(own and native and own['confirms_level'] and native['confirms_level'] and own['role']=='touch' and native['role']=='touch'))
            if own and native:
                add('Jan18.not_backdated',own['known_index']==native['known_index']==i)
                distance=(market[i]['close']-subject['price'])/own['atr']
                add('Jan18.weak_reaction_actual_OHLC',abs(own['reaction_atr']-distance)<1e-10 and market[i+1]['close']<subject['price'])
            add('Jan18.no_new_author_negative',bundle['January_observation']['new_author_negative_label'] is False)
    add('earlier_proof_not_erased',bundle['chronology']['earlier_pair_observed_in_saved_prefixes'] is True and bundle['chronology']['current_pair_is_first_historical_admission'] is False)
    add('no_group_blacklist',bundle['contract']['unknown_aliases_are_negative'] is False)
    return dict(passed=sum(c['passed'] for c in checks),failed=sum(not c['passed'] for c in checks),checks=checks)
