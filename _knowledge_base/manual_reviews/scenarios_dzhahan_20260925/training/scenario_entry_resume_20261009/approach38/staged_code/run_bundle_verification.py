"""Capture the staged bundle tests and unchanged dependency regression log."""
import hashlib
import io
import json
from pathlib import Path
import sys
import time
import unittest

STAGED=Path(__file__).resolve().parent
OUT=STAGED.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
COLLECTION=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925'
TRAINING=COLLECTION/'training'
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(STAGED))
sys.dont_write_bytecode=True


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name,data):
    with (OUT/name).open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')


def main():
    began=time.perf_counter()
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    sources={}
    for path in [OUT/'author_resolution.json',OUT/'direction_review_inputs.json',
            OUT.parent/'source_code/knowledge_bot/scenario_daily_prerequisite_ledger.py',
            TRAINING/'general_chop_minute_audit_20261008/direction_review_inputs.json',
            TRAINING/'general_chop_minute_audit_20261008/accumulation_review_inputs.json']:
        sources[path.relative_to(ROOT).as_posix()]=sha(path)
        if path.name.endswith('inputs.json'):
            mapping=json.loads(path.read_text(encoding='utf-8'))
            for review in mapping.values():
                for child in review.get('reviews',[review]):
                    source=ROOT/child['source_ref']
                    if not source.is_file():source=COLLECTION/child['source_ref']
                    assert sha(source)==child['source_sha256']
                    sources[source.relative_to(ROOT).as_posix()]=sha(source)
    test_modules=['test_daily_prerequisite_review_bundle','tests.test_reviewed_approach',
        'tests.test_compression_review','tests.test_rounding_review',
        'tests.test_daily_uninterrupted_approach']
    tests={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'tests').glob('test_*.py')
           if p.stem in {name.split('.')[-1] for name in test_modules}}
    tests[(STAGED/'test_daily_prerequisite_review_bundle.py').relative_to(ROOT).as_posix()]=sha(STAGED/'test_daily_prerequisite_review_bundle.py')
    buffer=io.StringIO()
    suite=unittest.defaultTestLoader.loadTestsFromNames(test_modules)
    result=unittest.TextTestRunner(stream=buffer,verbosity=2).run(suite)
    exact_output=buffer.getvalue()
    with (OUT/'bundle_tests.log').open('x',encoding='utf-8',newline='') as f:
        f.write(exact_output)
    changes=[name for name,digest in {**code,**sources,**tests}.items() if sha(ROOT/name)!=digest]
    staged_sha=sha(STAGED/'scenario_daily_prerequisite_ledger.py')
    verification=dict(all_checks_passed=result.wasSuccessful() and not changes,
        tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        command=[str(Path(sys.executable).relative_to(ROOT)),'-B',str(Path(__file__).relative_to(ROOT))],
        suite_modules=test_modules, exit_code=0 if result.wasSuccessful() and not changes else 1,
        elapsed_seconds=time.perf_counter()-began, staged_ledger_sha256=staged_sha,
        production_ledger_sha256=code['knowledge_bot/scenario_daily_prerequisite_ledger.py'],
        code_sha256=code, test_sha256=tests, source_sha256=sources,
        source_changes=changes, exact_log_sha256=sha(OUT/'bundle_tests.log'),
        staged_producer_sha256=sha(Path(__file__)), production_files_modified=False)
    write('bundle_tests_verification.json',verification)
    if not verification['all_checks_passed']:
        print(exact_output)
        raise SystemExit(1)
    write('bundle_implementation.json',dict(
        schema='staged_D1_prerequisite_bundle_implementation_v1', production_installed=False,
        proposed_input=dict(schema='author_D1_prerequisite_reviews_v1',reviews=['individually source-bound rounding/compression/approach reviews']),
        top_level_keys=['schema','reviews'], children_must_be_nonempty_list=True,
        one_child_per_registered_schema=True, nested_or_unknown_children_rejected=True,
        dispatch_order=['compression','rounding','approach'],
        existing_single_and_None_outputs_preserved=True,
        each_child_validated_by_existing_validator=True,
        source_bytes_verified_in_tests=True,
        source_bytes_verification_in_production='Caller must traverse all reviews and verify each source_ref/source_sha256; runtime validators retain their existing structural source contract.',
        factual_38_check=dict(rounding_preserved=True, generic_compression_unchanged=True,
            PN_class=True, H1_accumulation=True, PN_expected_pullback_vote=False,
            long_uninterrupted_approach_distinct_SHORT=True, previous_counts=dict(long=2,short=1),
            bundle_counts=dict(long=2,short=2), automatic_vote_requires_matching_explicit_review=True),
        new_trade_thresholds=False, new_entry_permissions=False, model_or_label_changes=False,
        staged_files={p.name:sha(p) for p in STAGED.glob('*.py')},
        tests_verification_sha256=sha(OUT/'bundle_tests_verification.json')))
    print(json.dumps(dict(all_checks_passed=True,tests_run=result.testsRun,
                         staged_ledger_sha256=staged_sha,report_sha256=sha(OUT/'bundle_implementation.json'))))


if __name__=='__main__':
    main()
