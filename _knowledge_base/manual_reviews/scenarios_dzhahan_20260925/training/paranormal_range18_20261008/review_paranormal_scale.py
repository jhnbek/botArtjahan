"""Independent bounded PN range/provider checks after the final code freeze."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.detector_prototype import is_paranormal_range,is_paranormal_body
from knowledge_bot.paranormal_scale import prior_author_atr_observation
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.level_structure import paranormal_bar

paths=[ROOT/'knowledge_bot'/name for name in ('detector_prototype.py','paranormal_scale.py',
       'level_structure.py','scenario_author_atr.py')]+[Path(__file__),OUT/'author_instruction.json']
sources={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
DAY=86400000
bars=[SimpleNamespace(open_time=(20000+i)*DAY,open=100.,high=105.,low=95.,close=102.) for i in range(21)]
bars[-1]=SimpleNamespace(open_time=20020*DAY,open=110.,high=120.,low=100.,close=111.)
obs=prior_author_atr_observation(bars,20)
assert obs['status']=='known' and obs['value']==10.
rows=[dict(open_time_ms=b.open_time,close_time_ms=b.open_time+DAY,
           open=b.open,high=b.high,low=b.low,close=b.close) for b in bars[10:20]]
assert closed_author_atr(rows,bars[20].open_time,interval_ms=DAY)['value']==obs['value']
changed=deepcopy(bars);changed[-1].high=float('nan');changed[-1].close=-123
changed.append(SimpleNamespace(open_time=bars[-1].open_time+DAY,high=float('nan')))
assert prior_author_atr_observation(changed,20)==obs
assert paranormal_bar(bars,20,1e9) is True
assert paranormal_bar(bars,20,.000001) is True
assert is_paranormal_range(118.,100.,10.)
assert not is_paranormal_range(117.999,100.,10.)
assert not is_paranormal_range(100.,100.,10.)
assert not is_paranormal_range(1e20,1e20,1.)
assert not is_paranormal_range(1e20,1e20-16384,12000.)
for mutant in ('gap','zero','nan'):
    bad=deepcopy(bars)
    if mutant=='gap':bad[15].open_time+=DAY
    elif mutant=='zero':bad[15].open=bad[15].high=bad[15].low=bad[15].close=100.
    else:bad[15].high=float('nan')
    unavailable=prior_author_atr_observation(bad,20)
    assert unavailable['status']=='unknown' and unavailable['value'] is None
    assert unavailable['legacy_ATR_fallback_used'] is False
assert prior_author_atr_observation(bars,9)['status']=='unknown'
try:is_paranormal_body(100.,130.,10.)
except ValueError as e:assert 'retired' in str(e)
else:raise AssertionError('Old body API remained operational')
assert is_paranormal_range(2795.19,2588.66,99.994)
checks=dict(provider_matches_direct_author_Pine_formula=True,
    only_ten_prior_closed_bars_used=True,subject_and_future_OHLC_ignored=True,
    caller_legacy_structural_ATR_cannot_change_PN=True,
    exact_range18_boundary_and_below=True,zero_and_subthreshold_width_at_large_price_fail=True,
    missing_gap_zero_invalid_history_unknown_no_fallback=True,
    retired_body_API_cannot_silently_reinterpret_arguments=True,
    case38_range_is_PN_independent_of_pullback_vote=True)
assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in sources.items())
report=dict(schema='independent_bounded_PN_range_provider_review_v1',all_checks_passed=True,
    checks=checks,source_sha256=sources,
    findings=[
      'Author ATR is calculated before the assessed bar, independently of a potentially old structural ATR argument.',
      'Missing or malformed prior history yields explicit unknown provider metadata; callers never fall back to a supplied legacy denominator.',
      'The provider infers a regular observed cadence and supports UTC calendar months by formula-only index normalization; actual source timestamps stay in evidence.',
      'Pure is_paranormal_range returns a boolean; it does not itself claim unknown provenance or grant a directional vote. Provider status must remain available for auditing missing history.',
      'Zero-width and subthreshold/huge-price edges found during review must fail. Decimal-string price geometry matches the existing piercing convention and does not add a tolerance based on the absolute price.',
      'This bounded provider review does not replace all-caller inventory, full public replay or model feature parity.'
    ],runtime_changed=False,automatic_order_execution_allowed=False)
target=OUT/'paranormal_scale_independent_review.json'
with target.open('x',encoding='utf-8',newline='\n') as f:
    json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(dict(all_checks_passed=True,checks=len(checks),sha256=hashlib.sha256(target.read_bytes()).hexdigest())))
