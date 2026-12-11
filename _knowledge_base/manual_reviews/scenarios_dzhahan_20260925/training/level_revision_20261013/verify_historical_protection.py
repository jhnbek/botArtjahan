"""Verify the isolated helper; two BTC examples use explicitly reviewed origins."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time

STAGE=Path(__file__).resolve().parent
ROOT=next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(STAGE)]
from historical_protection import historical_false_breakouts,DAY

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,value):
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def excerpt(path,start,end):
    p=ROOT/path
    return dict(path=path,sha256=sha(p),line_start=start,line_end=end,
        exact_text='\n'.join(p.read_text('utf-8').splitlines()[start-1:end]))

def main():
    output=STAGE/'historical_protection_review'
    output.mkdir(exist_ok=False)
    protected={rel(p):sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    protected.update({rel(p):sha(p) for p in (STAGE.parent/'btc_levels_resume_20261009/candidate').rglob('*.py')})
    code={rel(STAGE/name):sha(STAGE/name) for name in
          ('historical_protection.py','test_historical_protection.py','verify_historical_protection.py')}
    test=subprocess.run([sys.executable,'-B','-X','utf8',str(STAGE/'test_historical_protection.py')],
        cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    (output/'tests.log').write_text(test.stdout+test.stderr,encoding='utf-8')
    assert test.returncode==0
    source=STAGE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    cutoff=read(STAGE.parent/'btc_levels_resume_20261009/candidate/PN_snapshot.json')['as_of_ms']
    rows=[r for r in read(source)['bars'] if r['open_time_ms']+DAY<=cutoff]
    def index(date):return next(i for i,r in enumerate(rows) if r['open_time'][:10]==date)
    # Reviewed origin assumptions are intentionally confined to this diagnostic.
    # They are not detector outputs or an automatic-origin evaluation.
    reviewed=[dict(index=index('2025-08-29'),kind='L',price=rows[index('2025-08-29')]['low'],
                   known_index=index('2025-08-29'),
                   evidence=dict(status='externally_reviewed_origin_assumption',
                       note='Earlier independent stops/reaction have been reviewed outside this helper.')),
              dict(index=index('2025-07-10'),kind='H',price=rows[index('2025-07-10')]['high'],
                   known_index=index('2025-08-09'),
                   evidence=dict(status='externally_reviewed_origin_assumption',
                       note='Reviewed July10 PN origin with Aug9 ordinary confirmation.'))]
    start=time.perf_counter()
    constraints,events=historical_false_breakouts(rows,reviewed,as_of_ms=cutoff)
    diagnostic=[]
    for supplied,target_date,kind in ((reviewed[0],'2025-11-11','H'),(reviewed[1],'2025-08-11','L')):
        target=index(target_date)
        matches=[e for e in events if e['index']==target and e['origin_index']==supplied['index'] and e['kind']==kind]
        assert len(matches)==1 and matches[0]['role']=='false_breakout'
        event=matches[0]
        before=historical_false_breakouts(rows[:target],[supplied])[1]
        assert not any(e['index']==target for e in before)
        at_close=historical_false_breakouts(rows[:target+1],[supplied])[1]
        assert event in at_close
        ordinary_crossings=[dict(index=i,bar=rows[i]) for i in range(supplied['known_index']+1,target)
            if (rows[i]['open']-supplied['price'])*(rows[i]['close']-supplied['price'])<0]
        diagnostic.append(dict(reviewed_origin=supplied,target_bar=rows[target],event=event,
            first_ordinary_body_crossing_after_origin_known=ordinary_crossings[0] if ordinary_crossings else None,
            source_support_scope='Geometry conditional on an externally supplied known origin; NOT autonomous detection.'))
    # For fixed already-verified origins, later observations cannot relabel an
    # event already known on an earlier closed prefix.
    for length in sorted({origin['known_index']+1 for origin in reviewed}|{294,312,386,len(rows)}):
        _,prefix=historical_false_breakouts(rows[:length],reviewed)
        assert prefix==[e for e in events if e['known_index']<length]
    poisoned=dict(open_time_ms=(cutoff//DAY+1)*DAY,open=None,high='future',low=-1,close=float('nan'))
    assert historical_false_breakouts(rows+[poisoned],reviewed,as_of_ms=cutoff)==(constraints,events)
    write(output/'reviewed_BTC_geometry.json',dict(schema='reviewed_origins_only_geometry_probe_v1',
        no_autonomous_origin_metrics=True,not_connected_to_detector=True,
        source=rel(source),source_sha256=sha(source),as_of_ms=cutoff,
        cases=diagnostic,closed_prefix_and_future_poison_passed=True,
        helper_runtime_seconds=time.perf_counter()-start))
    anchor=ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json'
    notes=dict(primary_sources=[
        excerpt('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',35,70),
        excerpt('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md',665,692)],
        author_anchor_review=dict(path=rel(anchor),sha256=sha(anchor),
            selected_principles=read(anchor)['principles'][2:4]),
        active_price_geometry_source=dict(path='knowledge_bot/scenario_author_piercing.py',
            sha256=sha(ROOT/'knowledge_bot/scenario_author_piercing.py'),
            threshold='Breakout at >=0.03 percent of original level price; no ATR noise allowance.'),
        interpretation=[
            'A historical boundary may later have mirror-side interaction; an ordinary crossing does not delete its price history.',
            'LP is context, not positive structural support and not a new origin merely because its wick is farther.',
            'The helper scans strictly after the independently supplied origin known_index.',
            'Single-bar LP is known at its close; two-bar LP only at the immediate returning close.',
            'Only genuinely pierced wick/time/side tuples are constrained. The other extreme and a nonpiercing return wick are untouched.'],
        limitations=[
            'Origin selection, ranking, retirement by a separately established replacement, and a generic strong-arriving-bar selector are NOT implemented.',
            'Caller-supplied known_index is an explicit trusted input, not proof produced by this helper.',
            'Exact-line opens/closes are left unresolved rather than assigned a side.',
            'No chop-frequency classifier is introduced: these are geometric LP interactions, not trade recommendations.',
            'participating_indices/event_indices include both context bars; indices/suppressed_contacts contain only actual pierced wicks. Existing consumers must be reviewed before connection.',
            'The two BTC known-origin examples are reviewed diagnostic inputs, not blind automatic discovery or profitability metrics.',
            'Old body1.6 PN text in anchor_size is superseded globally; this helper computes no PN or ATR.'],
        production_connected=False,origin_selector_status='explicitly_not_implemented')
    write(output/'source_notes.json',notes)
    for path,value in protected.items():assert sha(ROOT/path)==value,path
    for path,value in code.items():assert sha(ROOT/path)==value,path
    write(output/'verification.json',dict(all_checks_passed=True,tests_passed=13,
        test_exit_code=test.returncode,source_code_sha256=code,
        production_and_frozen_candidate_unchanged=True,protected_sha256=protected,
        artifacts_sha256={p.name:sha(p) for p in output.iterdir()},
        selector_complete=False,detector_connected=False))
    print(json.dumps(dict(tests_passed=13,reviewed_BTC_geometry_cases=2,
        helper_sha256=sha(STAGE/'historical_protection.py'),verification=rel(output/'verification.json'))))

if __name__=='__main__':main()
