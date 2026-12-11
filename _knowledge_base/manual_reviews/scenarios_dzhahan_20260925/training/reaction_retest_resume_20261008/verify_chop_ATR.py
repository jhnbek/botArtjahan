"""Focused reproducible verification of the source-reviewed chop family."""
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    owned=['knowledge_bot/scenario_reviewed_chop_atr.py','tests/test_reviewed_chop_atr.py']
    related=['knowledge_bot/scenario_author_atr.py','knowledge_bot/scenario_breakout_state.py',
             'knowledge_bot/daily_false_breakout_pipeline.py','knowledge_bot/scenario_prior_atr_chop.py',
             'knowledge_bot/scenario_setup_expiry.py','knowledge_bot/scenario_daily_direction_guard.py']
    hashes={name:digest(ROOT/name) for name in owned+related}
    for name in ('author_chop_ATR_instruction.json','review_inputs.json'):
        path=OUT/name
        hashes[path.relative_to(ROOT).as_posix()]=digest(path)
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromName('tests.test_reviewed_chop_atr'))
    log=OUT/'chop_ATR_tests.log'
    log.write_text(stream.getvalue(),encoding='utf-8')
    changes=[name for name,value in hashes.items() if digest(ROOT/name)!=value]
    report=dict(schema='reviewed_chop_ATR_family_verification_v1',
        created_utc=datetime.now(timezone.utc).isoformat(),tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),source_sha256=hashes,
        source_changes_during_tests=changes,log_sha256=digest(log),
        checks=['Actual causal chop first observed02:00 in185 and04:00 in307; old03/06 review clocks absent.',
                'Earlier quote equal to one H1ATR permits the reviewed direction; these synthetic quotes are unit probes, not claimed exchange observations.',
                'Both directions, no ongoing-hour high/low fill, missing quote waits, closed-prefix future poison parity.',
                'Later fullH1 alone cannot bypass pendingATR; an earlier observed chop remains evidenced.',
                'Exact source/market/D1/level/ledger/recount/authorATR/canonicalcycle checks.',
                'Original30hdeadline and canonical dedup; no-review exact parity and no input mutation.',
                'Explicit confirmation zone/retest preserves its own already-satisfied execution; its WAIT remains WAIT. Pending prior195 restriction cannot be bypassed by ATR.'],
        implementation_scope='Source-reviewed family selection; automatic observation/ATRtrigger. No new general no-reaction detector or D1vote.',
        historical_existing_files_modified_by_this_work=False,
        automatic_order_execution_allowed=False,
        full_corpus_and_real_M1_replay='Root-owned separate evaluation; not claimed by this focused report.')
    target=OUT/'chop_ATR_tests_verification.json'
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=target.relative_to(ROOT).as_posix(),sha256=digest(target),
        tests=result.testsRun,passed=result.wasSuccessful(),source_changes=changes)))
    if not result.wasSuccessful() or changes:
        raise SystemExit(1)


if __name__=='__main__':
    run()
