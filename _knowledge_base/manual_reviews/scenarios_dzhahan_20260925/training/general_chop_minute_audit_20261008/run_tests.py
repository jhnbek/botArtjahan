"""Record focused integration tests and exact current production sources."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
MODULES = '''
test_scenario_author_atr test_author_piercing test_author_daily_atr
test_compression_review test_daily_uninterrupted_approach test_reviewed_confirmation_zone
test_daily_direction_guard test_active_scenario_model test_author_reverse_lp_atr_forwarding
test_author_model_features test_author_model_schema test_unified_setup_pipeline test_unified_setup_training
test_author_daily_piercing test_author_no_reaction_atr test_author_hourly_lp_atr
test_level_structure test_level_strength test_cross_level_origin
test_daily_prerequisite_ledger test_scenario_prerequisites
test_automatic_confirmation_zone test_reviewed_h1_lp_veto test_full_h1_zone_tie
test_reviewed_reverse_lp_atr test_retained_chop_breakout test_no_reaction_without_pn
test_scenario_close_at_extreme test_daily_false_breakout_pipeline
test_scenario_entry_execution test_scenario_prior_atr_chop
test_scenario_hourly_false_breakout test_pre_daily_reclaim
test_extended_confirmation_retest test_daily_tie_confirmation test_author_direction_tie
test_confirmation_zone_policy
test_lp_response_trace test_reviewed_chop_atr test_active_chop_revision
test_lp_chop_context test_automatic_chop_atr test_active_automatic_chop_revision test_rounding_review
'''.split()

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    command=[sys.executable,'-X','utf8','-m','unittest',*['tests.'+m for m in MODULES],'-v']
    sources=list((ROOT/'knowledge_bot').glob('*.py'))+[ROOT/'tests'/f'{m}.py' for m in MODULES]
    hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sources}
    start=time.monotonic()
    result=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log=OUT/'integration_tests.log';log.write_bytes(result.stdout)
    changed=[n for n,v in hashes.items() if sha(ROOT/n)!=v]
    match=re.search(rb'Ran (\d+) tests?',result.stdout)
    report=dict(command=command,exit_code=result.returncode,tests=int(match[1]) if match else None,
        duration_seconds=time.monotonic()-start,log_path=log.relative_to(ROOT).as_posix(),
        log_sha256=sha(log),code_sha256=hashes,source_changed_during_tests=changed,full_suite_rerun=False)
    (OUT/'integration_tests_verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(result.stdout.decode('utf8',errors='replace')[-3500:],flush=True)
    assert not changed,changed
    raise SystemExit(result.returncode)

if __name__=='__main__':main()
