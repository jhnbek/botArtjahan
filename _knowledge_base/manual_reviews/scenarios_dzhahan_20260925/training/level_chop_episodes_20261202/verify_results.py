"""Verify the new level research artifacts and record the precise scope."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())


def read(path):
    return json.loads(path.read_bytes())


def binding(path):
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    before,after=(read(OUT/f'public_{v}.json') for v in ('before','after'))
    for field in ('market_hash','asof_ms','raw','bars','selected','prior_audit_hash'):
        assert before[field]==after[field]
    assert after['inspected'] and after['lines_with_episodes']>0
    controls=read(OUT/'prefix_checks.json')
    assert controls['mirror_identical'] and controls['wrong_PN_owner_rejected']
    assert controls['real_dates_requiring_independent_PN_proof']==['2025-08-11','2025-08-15']
    knowledge=read(T/'chop_contact_reinforcement_20261124/source_review/report.json')
    paths=[ROOT/r['path'] for r in knowledge['primary_evidence']]
    assert all(binding(p)['sha256']==r['sha256'] for p,r in zip(paths,knowledge['primary_evidence']))
    selected_sources=[]
    for prefix,line,claim in (
            ('c7ad8920',405,'Проторговка у проведённой линии усиливает уровень.'),
            ('83a8e3f4',293,'Остановка и возврат к уже существующему уровню видны при проторговке.'),
            ('677c1629',311,'Проторговка может усилить уже установленный уровень ПН-бара.'),
            ('c0688c4c',125,'Борьба у уровня может быть видна без отдельного чёткого подтверждающего бара.')):
        p=next(iter((ROOT/'knowledge/catalog/lectures').glob(prefix+'*/source_unit-'+
              ('0002' if prefix=='c7ad8920' else '0001' if prefix=='c0688c4c' else '0003')+'.md')))
        selected_sources.append(dict(**binding(p),line=line,reference=p.read_text(encoding='utf-8').splitlines()[line-1],claim=claim))
    pre=[read(OUT/f'local_before_{date}.json') for date in ('2025-09-30','2025-10-27')]
    closes=[read(OUT/f'local_at_close_{date}.json') for date in ('2025-10-01','2025-10-28')]
    for d in pre:
        assert all(r['found_before_open'] and not r['working_before_pattern'] for r in d['rows'])
    def roles(day,price,view):
        return [e['role'] for r in closes[day]['rows'] if r['price']==price for e in r[view]]
    assert roles(0,114710.,'observed_native_on_signal_D1')==['false_breakout']
    assert roles(1,116123.,'observed_native_on_signal_D1')==['chop']
    assert roles(1,116123.,'observed_own_on_signal_D1')==['false_breakout']
    local=read(OUT/'local_window.json')
    assert local['first_signal'] is None and local['minutes_checked_until_first_or_expiry']==1800
    assert local['public_parity_checks']==60 and local['daily_prerequisites']=={'long':1,'short':1}
    comparisons=[]
    for symbol in ('SOLUSDT','BNBUSDT','XRPUSDT'):
        x=read(OUT/f'{symbol}_2025-01-01_after.json')
        assert x['no_teacher_inputs'] and x['closed_bars']==366
        direct=x['direct_comparisons']
        comparisons.append(dict(symbol=symbol,raw=x['raw'],comparisons=len(direct),positive=sum(r['preferred'] for r in direct)))
    origins=[read(OUT/f'J0190_{date}.json') for date in ('2026-01-09','2026-01-10')]
    jan14=read(T/'origin_LP_credit_20261202/2026-01-14_all_contacts.json')
    tracked=next(r for r in jan14['audit'] if r['price']==92001.6)
    assert tracked['decision']=='kept'
    frame=[dict(asof=d['asof_utc'],target=next((x for x in d['matched'] if x['price']==92001.6),None),
                    selected_prior_prices=[x['price'] for x in d['matched'] if x['selected'] and x['price']!=92001.6]) for d in origins]
    assert frame[0]['target'] is None
    outcome=dict(experiment=OUT.name,digest_scope='full public selection audit with only the new evidence field removed',
        bars=after['bars'],candidates=after['raw'],same_working_selection=after['selected'],
        affected_evidence_only=after['lines_with_episodes'],all_old_audit_fields_identical=True,
        dated_sources=selected_sources,own_episode_checks='prefix_checks.json',conditional_local_window=local['first_signal'],
        local_minutes=local['minutes_checked_until_first_or_expiry'],local_selected_by_main_chart=False,
        historical_origin_windows=frame,January14_92001_selected=True,cross_market_transfer=comparisons,
        production_modified=False,new_entry_signals_or_profit_claimed=False,
        reproduction={p.name:binding(p)['sha256'] for p in OUT.glob('*.py')})
    (OUT/'report.json').write_text(json.dumps(outcome,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Verified',after['raw'],'candidates;',comparisons,frame)


if __name__=='__main__':
    main()
