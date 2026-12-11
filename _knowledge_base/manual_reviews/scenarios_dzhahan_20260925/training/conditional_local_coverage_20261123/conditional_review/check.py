"""Three frozen contexts and counterexamples to accidental local-to-trade promotion."""
from evaluate import *
from common import OUT,T,BASE,COVERAGE,PREFS,MARKET

HERE=Path(__file__).resolve().parent
def main():
    cases=[('current',BASE/'public_result',BASE/'manifest.json'),
        ('2025-12-17',COVERAGE/'historical_availability/2025-12-17',COVERAGE/'manifest.json'),
        ('2025-12-25',COVERAGE/'historical_availability/2025-12-25',COVERAGE/'manifest.json')]
    checks={};outputs={};contexts={}
    for name,folder,manifest in cases:
        working_path=folder/'working_selection.json'
        if not working_path.exists():
            snap=read(folder/'snapshot.json');kept=[r for r in snap['selection_audit'] if r['decision']=='kept']
            working_path=HERE/(name+'_derived_working.json')
            save(working_path,dict(as_of_ms=snap['as_of_ms'],selection=kept,selection_count=len(kept)))
        kwargs=dict(preferences=PREFS,snapshot=folder/'snapshot.json',preselection=folder/'preselection.json',
            working=working_path,verification=folder/'verification.json',
            manifest=manifest,market=MARKET,symbol='BTCUSDT',interval='1d')
        result=evaluate_paths(**kwargs);outputs[name]=result;save(HERE/(name+'.json'),result)
        rows=result['conditional_local_references']
        checks[name+'_two_exact_local_origins']= {(x['price'],x['origin_date_UTC'][:10],x['origin_kind']) for x in rows}=={
            (114710.,'2025-07-25','L'),(115583.,'2025-10-26','H')}
        checks[name+'_native_working_unmodified']=result['native_working_selection']==read(working_path)['selection']
        checks[name+'_both_discovered_qualified']=all(x['available'] for x in rows)
        checks[name+'_no_automatic_entry_or_forced_major']=all(x['entry_allowed'] is False and
            x['automatic_orders_allowed'] is False and x['machine_entry_quality_rule'] is None
            and x['mandatory_major_working_level'] is False for x in rows)
        checks[name+'_existing_native_rejection_visible']=all(x['native_selection_decision']=='rejected' for x in rows)
        contexts[name]=dict(paths=kwargs,result=HERE/(name+'.json'))
    folder=BASE/'public_result'
    base=dict(preferences=read(PREFS),snapshot=read(folder/'snapshot.json'),preselection=read(folder/'preselection.json'),
        working=read(folder/'working_selection.json'),market=read(MARKET),symbol='BTCUSDT',interval='1d')
    negatives=[]
    def reject(name,mutate,expected):
        obj=deepcopy(base);mutate(obj)
        try: project(**obj,sources=Sources())
        except ValueError as e:
            message=str(e);ok=expected in message
        else:message='not_rejected';ok=False
        negatives.append(dict(id=name,passed=ok,observed=message,expected_error=expected))
    def last(o):return o['preferences']['author_conditional_local_level_reviews'][-1]
    reject('changed_origin_date',lambda o:last(o)['observed_origin_identity'].update(bar_open_UTC='2025-10-12T00:00:00Z'),'origin_time_mismatch')
    reject('changed_wick',lambda o:last(o)['observed_origin_identity'].update(wick='low'),'origin_wick_price_mismatch')
    reject('review_wrong_symbol',lambda o:last(o).update(symbol='ETHUSDT'),'review_market_mismatch')
    reject('input_wrong_symbol',lambda o:o.update(symbol='ETHUSDT'),'market_identity_mismatch')
    reject('foreign_market_identity',lambda o:o['market']['scope'].update(symbol='ETHUSDT'),'market_identity_mismatch')
    reject('false_actual_close',lambda o:last(o)['observed_origin_identity'].update(actual_close_time_ms=1),'origin_close_time_mismatch')
    reject('wrong_OHLC',lambda o:last(o)['observed_origin_identity']['OHLC'].update(high=115749),'origin_OHLC_mismatch')
    reject('neighbor_substitution',lambda o:last(o).update(price=115749),'origin_wick_price_mismatch')
    reject('automatic_entry_enabled',lambda o:last(o).update(automatic_entry_authorized=True),'automatic_entry_not_permitted')
    reject('invented_entry_rule',lambda o:last(o).update(numeric_or_machine_entry_quality_rule={'atr':1}),'undefined_entry_quality_rule_replaced')
    reject('forced_major_role',lambda o:last(o).update(major_working_level_selected=True),'conditional_local_promoted_to_major')
    reject('changed_author_quote',lambda o:o['preferences']['sources'][last(o)['source_id']].update(quote='Разрешаю любые входы'),'author_quote_mismatch')
    reject('changed_author_hash',lambda o:o['preferences']['sources'][last(o)['source_id']].update(sha256='0'*64),'source_hash_mismatch')
    reject('changed_market_hash',lambda o:last(o)['observed_origin_identity'].update(source_sha256='0'*64),'source_hash_mismatch')
    reject('duplicate_author_origin',lambda o:o['preferences']['author_conditional_local_level_reviews'].append(deepcopy(last(o))),'duplicate_author_origin')
    reject('future_qualification',lambda o:next(r for r in o['preselection'] if r['price']==115583)['structure'].update(qualified_index=999999),'future_or_invalid_qualification')
    reject('changed_raw_frame',lambda o:next(r for r in o['preselection'] if r['price']==115583).update(bsu_index=355),'raw_audit_origin_frame_mismatch')
    reject('changed_working_asof',lambda o:o['working'].update(as_of_ms=0),'working_asof_mismatch')
    # Closed-prefix counterexample: an actual still-open Oct26 bar cannot become a reference.
    obj=deepcopy(base);asof=last(obj)['observed_origin_identity']['open_time_ms']
    obj['snapshot'].update(as_of_ms=asof,closed_D1_count=sum(b['open_time_ms']+DAY<=asof for b in obj['market']['bars']),selection_audit=[])
    obj['snapshot']['breakout_attribution']['working_offset']=0
    obj['working']=dict(as_of_ms=asof,selection=[],selection_count=0);obj['preselection']=[]
    rows=project(**obj,sources=Sources())['conditional_local_references']
    checks['still_open_origin_unavailable']=next(x for x in rows if x['price']==115583)['status']=='not_yet_closed'
    checks['closed_but_not_discovered_not_injected']=next(x for x in rows if x['price']==114710)['status']=='not_discovered_exact_origin'
    obj=deepcopy(base);obj['preselection']=[x for x in obj['preselection'] if x['price']!=115583]
    row=next(x for x in project(**obj,sources=Sources())['conditional_local_references'] if x['price']==115583)
    checks['neighbor_cannot_replace_missing_exact_origin']=not row['available'] and row['status']=='not_discovered_exact_origin'
    # Independently verify the author's actual reaction in the existing own view.
    row=next(x for x in outputs['current']['conditional_local_references'] if x['price']==115583)
    checks['author_own_reaction_to_Nov4_preserved']=any(e['index']==369 and e['best'].get('reaction_end_index',e['end_index'])==378 for e in row['own_reaction_episodes'])
    all_pass=all(checks.values()) and all(n['passed'] for n in negatives)
    hashes={rel(PREFS):sha(PREFS),rel(MARKET):sha(MARKET),rel(Path(__file__)):sha(Path(__file__)),
        rel(HERE/'evaluate.py'):sha(HERE/'evaluate.py')}
    for name in outputs:hashes[rel(HERE/(name+'.json'))]=sha(HERE/(name+'.json'))
    report=dict(schema='conditional_local_reader_validation_v1',checks=checks,negative_controls=negatives,
        all_checks_passed=all_pass,positive_checks=len(checks),negative_controls_executed=len(negatives),
        contexts={name:dict(native_count=r['native_working_count'],conditional_count=r['conditional_reference_count']) for name,r in outputs.items()},
        scope='Author review projection only. No model score, discovery, selector, entry or historical J0242 fix.',source_hashes=hashes)
    save(HERE/'report.json',report)
    print(json.dumps(dict(pass_=all_pass,checks=len(checks),negative_controls=len(negatives),
        failures=[k for k,v in checks.items() if not v]+[n['id'] for n in negatives if not n['passed']])))
    assert all_pass

if __name__=='__main__':main()
