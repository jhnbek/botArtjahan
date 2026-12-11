"""Bounded independent checks of the staged, inactive review helper."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites

module_path=OUT/'pending_implementation/scenario_rounding_review.py'
expected='6b37b866535d8503b9ef016ae66c182c8170e039a26c376fde40c96ad50216bc'
assert hashlib.sha256(module_path.read_bytes()).hexdigest()==expected
spec=importlib.util.spec_from_file_location('knowledge_bot._independent_pending_rounding',module_path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
source=OUT/'author_rounding38_context.json'
data=json.loads(source.read_text(encoding='utf8'))
binding=deepcopy(data['proposed_review_binding'])
review={**binding,'schema':module.SCHEMA,'confirmed':True,'explicit_author_supervision':True,
    'supports_direction':'long','source_ref':source.relative_to(ROOT).as_posix(),
    'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
    'source_quote':data['original_image']['quote']}
args=dict(review=review,bars=deepcopy(binding['binding_daily_bars']),level=binding['level'],
    signal_daily_open=binding['signal_daily_bar']['open_time_ms'],cutoff=binding['known_at_ms'],
    market_symbol=binding['market_symbol'],market_category=binding['market_category'])
before=deepcopy(args)
fact=module.reviewed_rounding_fact(**args)
assert fact['direction']=='long' and fact['prerequisite_id']=='D1.parabolic_rounding'
assert not any(k in fact for k in ['action','execution_signal','scenario_id','paranormal'])
assert args==before
changed=deepcopy(args);changed['bars'][0]['high']+=.0001
try:module.reviewed_rounding_fact(**changed)
except ValueError as e:assert 'OHLC_mismatch' in str(e)
else:raise AssertionError('Earlier binding bar mismatch was accepted')
changed=deepcopy(args);future=deepcopy(changed['bars'][-1])
future['open_time_ms']+=86400000;future['close_time_ms']+=86400000;changed['bars'].append(future)
try:module.reviewed_rounding_fact(**changed)
except ValueError as e:assert 'closed_prefix' in str(e)
else:raise AssertionError('Future entry-day bar was accepted')
changed=deepcopy(args);changed['cutoff']-=1
try:module.reviewed_rounding_fact(**changed)
except ValueError as e:assert 'closed_signal_D1' in str(e)
else:raise AssertionError('Before-D1-close review was accepted')
assert module.reviewed_rounding_fact(**{**args,'review':None}) is None
facts=data['current_unmodified_ledger']['facts']
without_PN=count_prerequisites(facts+[fact,deepcopy(fact)],args['cutoff'])
assert without_PN['counts']=={'long':2,'short':1}
assert without_PN['duplicate_facts_not_counted']==1
hypothetical_PN=dict(prerequisite_id='D1.paranormal_approach',direction='short',
    confirmed=True,known_at_ms=args['cutoff'])
with_PN=count_prerequisites(facts+[fact,hypothetical_PN],args['cutoff'])
assert with_PN['counts']=={'long':2,'short':2}
checks={
    'real_author_image_source_bound_fact_only':True,
    'input_immutability':True,
    'earlier_bound_bar_corruption_rejected':True,
    'entry_day_future_bar_rejected':True,
    'before_D1_close_rejected':True,
    'no_review_no_automatic_detection':True,
    'distinct_compression_rounding_with_duplicate_dedup':True,
    'PN_context_choice_changes_majority_and_is_not_set_by_helper':True}
paths=[module_path,OUT/'pending_implementation/test_rounding_review.py',source,OUT/'pn38_source_check.json',
    ROOT/'knowledge_bot/scenario_prerequisite_majority.py',Path(__file__)]
report=dict(schema='staged_rounding_context_independent_review_v1',all_checks_passed=all(checks.values()),
    checks=checks,production_activation_approved=False,
    activation_blocker='Author clarification of the older PN38 annotation is pending; this review approves only the bounded source-binding mechanism, not2:1 or suppression of SHORT.',
    findings=[
      'No runtime scenario-ID condition, numeric curvature detector, new entry permission or new PN assertion.',
      '20bars bind the manual reviewed context and are not a universal author pattern length.',
      'Exact market, category, level, closed D1 timestamp and every bound OHLC are validated; malformed or future supervision fails closed.',
      'Source_ref/SHA/quote syntax is checked here; source bytes and author attribution remain caller/publisher responsibilities as documented. This is an explicit reviewed-input API, not an independent source reader.',
      'Current8focused tests and independent8checks do not replace integration/public replay after installation; ledger dispatch and inactive mappings are outside this staged file.'
    ],source_sha256={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
    runtime_changed=False,labels_changed=False,automatic_order_execution_allowed=False)
assert hashlib.sha256(module_path.read_bytes()).hexdigest()==expected
out=OUT/'independent_pending_rounding_review.json'
with out.open('x',encoding='utf8') as stream:json.dump(report,stream,ensure_ascii=False,indent=2);stream.write('\n')
print(json.dumps({'all_checks_passed':report['all_checks_passed'],'production_activation_approved':False,
    'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}))
