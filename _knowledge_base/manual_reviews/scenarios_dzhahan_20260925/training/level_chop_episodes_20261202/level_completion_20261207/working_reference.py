"""Consolidate the frozen chart register with subsequent author prices without dating later revisions retrospectively."""
from collections import Counter, defaultdict
from local_pair import HERE, STUDY, digest, read, save, utc
from departure_study import jobs
from levels import get_frame
from panels import chart_inputs
from chart_evaluation import price_at_y

VERIFIED_ROWS={(198,'1D'):308.5,(218,'1D'):241.5,(359,'1D'):163.5}

def main():
    charts,align,cases=chart_inputs()
    dated=jobs()
    source=HERE/'authored_prices.json'
    register=STUDY.parent/'level_checks_100plus/blue_working_levels.json'
    labels=read(source)['references']
    by_chart=defaultdict(list)
    for r in labels:by_chart[r['chart']].append(r)
    counts=defaultdict(Counter);records=[];newer=[];handled=0
    for key,item in dated.items():
        snapshot=get_frame(key,[key] if item['shared'] else [])
        selected=set(snapshot['variants']['native'])
        for assign in item['labels']:
            sid=assign['scenario'];case=cases[sid]
            assert snapshot['job']['at']==case['signal_d1_open_time_ms']
            for tf in ('1D','1H'):
                chart=charts[sid,tf];a=align[tf][sid]
                assert chart['image_sha256']==a['fingerprint']['source_sha256']
                rows=chart['lines'];direct=by_chart[chart['source']]
                assert all(v['chart_digest_verified']==chart['image_sha256'] for v in direct)
                revised=bool(direct and all(v['scope']=='revised_scenario_levels' for v in direct))
                if revised:
                    assert sid==57 and not a['accepted']
                    newer.append(dict(scenario=sid,market=chart['market'],tf=tf,prices=[v['price'] for v in direct],
                                      historical_assignment=None,chart=chart['source']))
                    handled+=len(direct)
                for line in rows:
                    c=counts[tf];c['original_lines']+=1
                    rec=dict(scenario=sid,market=chart['market'],snapshot=utc(snapshot['job']['at']),tf=tf,
                        chart=chart['source'],chart_sha256=chart['image_sha256'],y=line['y'],role=line['role'])
                    if a['accepted']:
                        lo,hi=sorted(price_at_y(a,line['y']+delta) for delta in (-1,1))
                        estimate=line['price_estimate']
                        assert lo<=estimate<=hi
                        rec.update(pixel_band=[lo,hi],estimated_price=estimate,native_in_pixel_band=any(lo<=p<=hi for p in selected))
                        c['original_one_pixel_evaluable']+=1
                        c['native_matches_original_one_pixel']+=rec['native_in_pixel_band']
                    if direct and not revised and (len(rows)==1 or VERIFIED_ROWS.get((sid,tf))==line['y']):
                        assert len(direct)==1
                        price=direct[0]['price'];handled+=1
                        if len(rows)>1:
                            # Verify the saved visual association is uniquely nearest on this chart.
                            assert min(rows,key=lambda v:abs(v['price_estimate']-price))['y']==line['y']
                        rec.update(price_source='explicit_author_price',working_price=price,native_at_exact_price=price in selected)
                        c['exact_author_evaluable']+=1;c['native_exact_author_matches']+=price in selected
                        if not a['accepted']:c['newly_evaluable_original_lines']+=1
                    elif a['accepted']:
                        rec.update(price_source='chart_axis_estimate',working_price=rec['estimated_price'])
                        c['estimate_only']+=1
                    else:
                        assert revised
                        rec.update(price_source='unpriced_original_revised_by_author',working_price=None)
                        c['unpriced_original']+=1
                    records.append(rec)
    assert handled==len(labels)
    assert len({r['scenario'] for r in records}|{sid for sid,tf in charts})==404 and len(charts)==808
    assert len({(r['scenario'],r['tf'],r['y']) for r in records})==len(records)
    totals=read(register)['line_occurrences']
    for tf,c in counts.items():
        assert c['original_lines']==totals[tf]==c['estimate_only']+c['exact_author_evaluable']+c['unpriced_original']
    save(HERE/'working_reference.json',dict(scenarios=len(cases),charts=len(charts),dated_cutoffs=len(dated),counts=counts,
        source_sha256={register.name:digest(register),source.name:digest(source)},revised_working_sets=newer,lines=records,
        scope='Evaluation-only register. Original one-pixel counts describe the frozen axis fit. Exact author-price matches are reported '
              'separately. Later BTC revisions have no historical assignment to the original blue lines. The selector never reads the targets.'))
    print(counts)

if __name__=='__main__':main()
