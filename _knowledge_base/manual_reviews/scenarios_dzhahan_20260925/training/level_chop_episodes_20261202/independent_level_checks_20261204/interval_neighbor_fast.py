"""End targeted replays once the actual native candidate or either of its required turn roles is absent."""
from functools import lru_cache
from inspect import getsource
from pathlib import Path
from unittest.mock import patch
from entry_cases import DAY,HERE,digest,read,save
from candidate.engine import level_selection
import interval_neighbor_check as basic

ORIGINAL=basic.one
NATIVE_SELECT=level_selection.select_working_levels


class SelectionObserved(Exception):
    def __init__(self,records,phase):
        self.records=records
        self.phase=phase


@lru_cache(maxsize=1)
def observer_code():
    source=getsource(NATIVE_SELECT)
    marker='        records[level.price]=details'
    assert source.count(marker)==1
    boundary=source[:source.index(marker)].count('\n')+1
    # Both roles must still be present when the rival comparison is called.
    # A future native implementation assigning either field later requires revalidation.
    import ast
    tree=ast.parse(source)
    for node in ast.walk(tree):
        if (isinstance(node,ast.Subscript) and node.lineno>boundary and isinstance(node.ctx,ast.Store)
                and isinstance(node.slice,ast.Constant)):
            assert node.slice.value not in ('own_current_leg_evidence','confirmed_inflection','independent_strength')
    return compile(source.replace(marker,marker+'\n        observe_native_record(level,details)'),'<dated_role_checks>', 'exec')


def one(m,job):
    targets={(s['origin'],s['price']) for s in job['subjects']};at=job['at']
    original_discovery=basic.discover_author_daily_levels
    native=level_selection.select_working_levels;phases=[];target_rows=[]
    def capture(bars,levels,params,audit=None,**kwargs):
        if bars[-1].open_time+DAY!=at:
            return native(bars,levels,params,audit=audit,**kwargs)
        raw={(lv.bsu_time[:10],lv.price) for lv in levels} & targets
        if not raw:raise SelectionObserved([], 'no_exact_generated_target')
        seen=set();eligible=False
        def inspect(lv,row):
            nonlocal eligible
            k=lv.bsu_time[:10],lv.price
            if k not in raw:return
            assert k not in seen
            seen.add(k);target_rows.append(row)
            own=row['independent_strength']
            predicate_ready=(row['confirmed_inflection'] and own['confirmed_inflection']
                             and (row.get('own_current_leg_evidence') or {}).get('status')=='confirmed')
            eligible=eligible or predicate_ready
            if seen==raw and not eligible:
                raise SelectionObserved(target_rows,'native_or_independent_turn_role_missing')
        scope={**native.__globals__,'observe_native_record':inspect}
        exec(observer_code(),scope)
        local=[] if audit is None else audit
        scope[native.__name__](bars,levels,params,audit=local,**kwargs)
        assert seen==raw
        raise SelectionObserved(local,'full_selector')
    def observe(*args,**kwargs):
        try:
            return original_discovery(*args,**kwargs)
        except SelectionObserved as done:
            phases.append(done.phase)
            return dict(selection_audit=done.records)
    with patch.object(basic,'discover_author_daily_levels',observe),patch.object(level_selection,'select_working_levels',capture):
        row=ORIGINAL(m,job)
    if phases:
        assert len(phases)==1
        if phases[0]!='full_selector':
            assert not row['target_or_positive_pairs']
            row['all_pair_calls']=None
        row['phase']=phases[0]
    row['instrumentation_sha256']=digest(Path(__file__))
    return row


def validate():
    refs=['BTCUSDT_2025-10-27','LTCUSDT_2025-10-19','1000PEPEUSDT_2025-03-30']
    checks=[]
    for key in refs:
        record=read(HERE/'transfer_witnesses'/(key+'.json'));j=record['job']
        targets=[w['origin'] for w in j['witnesses']] or [dict(origin='2025-08-29',price=107432.6)]
        roles={(r['origin'],r['price']) for r in targets}
        result=one(j,dict(key=key,at=j['at'],subjects=targets))
        earlier=[r for r in record['directed_native_checks'] if (r['challenger']['origin'],r['challenger']['price']) in roles or r['outcome']]
        if result['phase']=='full_selector':
            assert result['all_pair_calls']==len(record['directed_native_checks'])
            assert [(r['price'],r['rival'],r['verdict']) for r in result['target_or_positive_pairs']]==[
                (r['challenger']['price'],r['incumbent']['price'],r['outcome']) for r in earlier]
            expected=[{**{k:v for k,v in r.items() if k!='native_turn'},'turn':r['native_turn']} for r in record['subjects']]
            if not key.startswith('BTC'):assert result['target_rows']==expected,(key,result['target_rows'],expected)
        else:
            assert not any(r['outcome'] for r in earlier)
            if result['phase']=='no_exact_generated_target':assert not record['subjects']
            if result['phase']=='native_or_independent_turn_role_missing':
                assert {r['price'] for r in result['target_rows']}=={r['price'] for r in record['subjects']}
        positive=sum(bool(p['verdict']) for p in result['target_or_positive_pairs'])
        assert positive==int(key.startswith('BTC'))
        checks.append(dict(key=key,phase=result['phase'],all_recorded_comparisons=len(record['directed_native_checks']),positive=positive))
    save(HERE/'interval_neighbor_fast_controls.json',dict(checks=checks,source_sha256=digest(Path(__file__))))
    print(checks)


if __name__=='__main__':validate()
