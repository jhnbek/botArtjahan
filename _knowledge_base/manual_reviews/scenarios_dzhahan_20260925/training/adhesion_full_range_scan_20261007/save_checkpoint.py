"""Save the completed full-range retrieval and source-backed label recovery."""
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json

ROOT=Path.cwd()
OUT=Path(__file__).resolve().parent
T=OUT.parent


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def run():
    before=read(OUT/'previous_checkpoint/TRAINING_STATE.json')
    for name,checksum in before['artifacts_sha256'].items():
        path=OUT/'previous_checkpoint/NEXT_MODEL_TASKS.json' if name=='NEXT_MODEL_TASKS.json' else T/name
        assert sha(path)==checksum,name
    for name,checksum in before['latest_continuation_code_sha256'].items():assert sha(ROOT/name)==checksum,name
    report=read(OUT/'report.json')
    recovered=read(OUT/'source37_review.json')
    feature37=read(OUT/'source37_features.json')
    sources,code={},{}
    for document in (report,recovered,feature37,read(OUT/'existing_source_inventory.json')):
        for name,checksum in document['source_sha256'].items():
            assert sha(ROOT/name)==checksum,name
            assert name not in sources or sources[name]==checksum
            sources[name]=checksum
        for name,checksum in document['code_sha256'].items():
            assert sha(ROOT/name)==checksum,name
            code[name]=checksum
    for p in (ROOT/'tests/test_adhesion_retrieval.py',OUT/'check_boundary_separation.py',Path(__file__).resolve()):
        code[p.relative_to(ROOT).as_posix()]=sha(p)
    separation=read(OUT/'boundary_separation.json')
    assert separation['can_one_upper_distance_cutoff_keep_source37_and_exclude_withdrawn_ETH'] is False
    for name,checksum in separation['sources_sha256'].items():assert sha(OUT/name)==checksum,name
    log=(OUT/'tests.log').read_text(encoding='utf-8')
    assert 'Ran 34 tests' in log and log.rstrip().endswith('OK')
    with gzip.open(OUT/'ranked_windows.jsonl.gz','rt',encoding='utf-8') as stream:
        count=0
        for line in stream:
            row=json.loads(line)
            assert row['label'] is None and row['adhesion_confirmed'] is None and row['probability'] is None
            assert row['split']=='train'
            count+=1
        assert count==report['new_windows']==28294
    references=read(OUT/'references.json')
    labels=[dict(id=r['id'],start_ms=r['description']['start_ms'],known_at_ms=r['description']['known_at_ms'],
        H1_count=r['description']['selected_bar_count'],label=True,
        evidence='references.json',evidence_key=r['id'],origin='previously_confirmed_author_example') for r in references]
    labels.append(dict(id='scenario37',scenario_id=37,start_ms=recovered['start_ms'],known_at_ms=recovered['known_at_ms'],
        H1_count=4,label=True,evidence='source37_review.json',origin='source_caption_and_existing_market_alignment',
        new_author_reply=False,used_as_retrieval_reference=False))
    assert len(labels)==6 and sum(r['H1_count'] for r in labels)==18
    write(OUT/'training_label_view.json',dict(schema='adhesion_source_backed_labels_v1',
        positive_windows=labels,negative_windows=[],unknown_retrieved_windows=count,
        boundary_constraints=[dict(example_id='ETH_20260725',retained_UTC='2026-07-25T14:00:00Z/2026-07-25T16:00:00Z',
            excluded_bar_UTC='2026-07-25T16:00:00Z/2026-07-25T17:00:00Z',
            source='../adhesion_examples_20261006/author_correction_ETH.json',generic_negative_label=False)],
        existing_entry_direction_training_labels_changed=False,used_to_fit_new_model=False,
        independent_validation_examples=0,automatic_order_execution_allowed=False))
    verification=dict(source_sha256=sources,code_sha256=code,
        previous_artifacts_verified=len(before['artifacts_sha256']),
        previous_code_files_verified=len(before['latest_continuation_code_sha256']),
        compressed_rows_verified=count,tests_passed=34,test_log_sha256=sha(OUT/'tests.log'),
        independent_readonly_review=dict(blocking_findings=0,all_rows_and_queues_recomputed=True,
            twelve_prefix_future_checks_recomputed=True),
        source37_prefix_and_future_invariance=True,source37_image_and_chart_visually_reviewed=True,
        artifacts_sha256={p.name:sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='verification.json'})
    write(OUT/'verification.json',verification)
    now=datetime.now(timezone.utc).isoformat()
    progress=dict(directory=OUT.name,report=OUT.name+'/report.json',verification=OUT.name+'/verification.json',
        retrieval_module='knowledge_bot/scenario_adhesion_retrieval.py',windows=count,train_cases=267,
        validation_windows=0,test_windows=0,fixed_reference_count=5,
        old_top100_retained=16,old_diverse_queue_exact_windows_retained=0,
        source_recovered_positive_ids=[37],total_positive_windows_available=6,total_positive_H1=18,
        label_view=OUT.name+'/training_label_view.json',source37_chart=OUT.name+'/source37_OHLC.png',
        source37_used_as_prototype=False,remaining_train_source_boundaries_unknown=10,
        negative_windows_labelled=0,single_distance_threshold_insufficient=True,
        boundary_diagnostic=OUT.name+'/boundary_separation.json',
        automatic_adhesion_classifier_validated=False,model_weights_fitted=False,
        trading_runtime_changed=False,profit_replayed=False)
    validation=dict(command='.venv/Scripts/python.exe -m unittest tests.test_adhesion_retrieval tests.test_adhesion_full_range tests.test_scenario_adhesion_features -v',
        run=34,failures=0,errors=0,exit_code=0,result='OK',log=OUT.name+'/tests.log',
        log_sha256=sha(OUT/'tests.log'),full_suite_rerun=False)
    state,tasks=read(T/'TRAINING_STATE.json'),read(T/'NEXT_MODEL_TASKS.json')
    for value in (state,tasks):
        value['updated_utc']=now
        value['latest_adhesion_full_range_scan']=progress
        value['latest_focused_tests']=validation
        value['current_revision_validation']=validation
        value['current_revision_full_suite_rerun']=False
        value['overall_goal_complete']=False
        value['latest_adhesion_structure_research']['superseded_by_full_range_scan']=OUT.name+'/report.json'
        value['pending_author_examples']['source_recovered_positive_examples']=[dict(scenario_id=37,
            label_source='source_caption_and_existing_market_alignment',evidence=OUT.name+'/source37_review.json')]
    for task in tasks['tasks']:
        if task['id']=='resolve_model_errors':
            task['next_focus']=('Validate full-bar sequence and group boundaries; fixed-reference similarity alone fails '
                'source37 versus withdrawn ETH third-bar constraint. Six positive windows available; recover remaining '
                'ten train source boundaries only where explicit. Do not manufacture A/B/C labels or touch thresholds. '
                'PN264 disagreement, accumulation and general entry-family routing remain open.')
            task['latest_adhesion_full_range_scan_report']=OUT.name+'/report.json'
            task['latest_adhesion_label_view']=OUT.name+'/training_label_view.json'
            task['pending_author_question']=tasks['pending_author_examples']
    state['previous_state_archive_before_full_range_scan']=OUT.name+'/previous_checkpoint/TRAINING_STATE.json'
    state['latest_continuation_code_sha256'].update(code)
    write(T/'NEXT_MODEL_TASKS.json',tasks)
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()]=sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json']=sha(T/'NEXT_MODEL_TASKS.json')
    write(T/'TRAINING_STATE.json',state)
    assert all(sha(T/name)==checksum for name,checksum in state['artifacts_sha256'].items())
    assert all(sha(ROOT/name)==checksum for name,checksum in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        continuation_files_verified=len(state['latest_continuation_code_sha256']),
        labelled_positive_windows=len(labels),tests=34),indent=2))


if __name__=='__main__':run()
