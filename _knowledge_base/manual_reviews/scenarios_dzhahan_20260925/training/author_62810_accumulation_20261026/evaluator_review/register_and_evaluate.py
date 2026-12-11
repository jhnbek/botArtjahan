"""Register v34 scoped author decisions and audit frozen saved selections only.

No discovery, selector, candidate, previous preferences, or saved input is edited.
J53 is an existing journal decision restored to evaluator coverage, not a new
author utterance or a price-wide runtime blacklist.
"""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
T = STAGE.parent
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').exists())
PARENT = T / 'author_one_ATR_spacing_20261026/source_preferences_v33.json'
PREFS = STAGE / 'source_preferences_v34.json'
REPLY = STAGE / 'author_reply.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
JOURNAL = ROOT / '_knowledge_base/user_level_feedback.jsonl'
REGISTRY = T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json'
EVALUATOR = T / 'remaining_strength_review_20261020/evaluate_working_targets.py'
LEGACY = T / 'confirmed_limit_strength_20261019/evaluate_working_targets.py'
NEW_ID = 'A20261026_62810_WEAK_ACCUMULATION_JUL03_AUG18'
J53_ID = 'J0053_APR02_88560_WORKING_REJECTION_RESTORED'
RESULTS = {
    'active_baseline': T / 'limit_group_quality_20261023/result',
    'contact_trial': T / 'contact_62810_resume_20261026/result',
    'priority_trial': T / 'contact_62810_resume_20261026/priority_experiment/result',
}
BINDINGS = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.resolve().relative_to(ROOT).as_posix()


def bind(path, expected=None):
    digest = sha(path)
    if expected is not None and digest != expected:
        raise AssertionError(('source_changed', rel(path), digest, expected))
    BINDINGS[rel(path)] = digest
    return digest


def read(path):
    bind(path)
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def origin_identity(bars, index, field):
    bar = bars[index]
    return dict(source_path=rel(MARKET), source_sha256=bind(MARKET),
        json_pointer=f'/bars/{index}', open_time_ms=bar['open_time_ms'],
        bar_open_UTC=datetime.fromtimestamp(bar['open_time_ms']/1000, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        actual_close_time_ms=bar['open_time_ms']+86400000,
        OHLC={k:bar[k] for k in ('open','high','low','close')},
        wick=field, observed_wick_price=bar[field], price_identity_exact=True)


def scoped_label(label_id, ident, sources, status, reasons, scope):
    return dict(id=label_id, type='author_scoped_exact_origin_working_selection_only',
        status=status, symbol='BTCUSDT', exchange='bybit', market='linear', interval='1d',
        price=ident['observed_wick_price'], bsu_date=ident['bar_open_UTC'][:10],
        wick='H' if ident['wick']=='high' else 'L', existence=None,
        existence_supervised=False, foundation_existence_label=None,
        independent_author_level_origin=None, working_selection=False, selection_label=0,
        author_source_ids=sources, observed_origin_identity=ident, reason_codes=reasons,
        label_scope=scope, raw_candidate_deletion_authorized=False,
        runtime_price_blacklist_authorized=False, universal_all_context_price_rejection=False,
        no_new_numeric_threshold=True, exact_working_selection_evaluation_eligible=True,
        author_unique_BSU_assigned_by_this_review=False)


def main():
    bind(Path(__file__))
    bind(HERE/'README.md')
    parent, reply, market, registry = [read(p) for p in (PARENT, REPLY, MARKET, REGISTRY)]
    journal_hash = bind(JOURNAL)
    journal = [json.loads(line) for line in JOURNAL.read_text(encoding='utf-8').splitlines() if line.strip()]
    original_line = json.loads(JOURNAL.read_text(encoding='utf-8').splitlines()[52])
    registered = next(r for r in registry if r['id']=='LEVEL-J0053')
    bind(JOURNAL, registered['author_source']['sha256'])
    assert registered['author_source']['line']==53
    assert original_line['price']==88560.1 and original_line['action']=='hide_robot_level'
    assert original_line['bsu']==registered['target']['bsu']
    assert original_line['bsu']['time'][:10]=='2025-04-02'
    assert reply['id']==NEW_ID and reply['identity']['reviewed_price']==62810.0
    assert reply['interpretation']['working_strong_set_selection_label']==0
    assert reply['interpretation']['raw_level_existence_rejected'] is False
    prefs=deepcopy(parent)
    prefs['parent_binding']={'path':rel(PARENT),'sha256':bind(PARENT)}
    prefs['version_note']='v34: exact 62810 strong-working rejection plus restored historical J53 April2 working guard; geometric existence remains unsupervised.'
    prefs['sources'][NEW_ID]=dict(path=rel(REPLY),sha256=bind(REPLY),json_pointer='/verbatim',quote=reply['verbatim'])
    prefs['sources'][J53_ID]=dict(path=rel(JOURNAL),sha256=journal_hash,line=53,
        source_kind='preserved_author_feedback_record',quote=original_line['reason_label'],
        quote_is_saved_reason_field_not_verbatim_chat=True)
    registry_id=J53_ID+'_REGISTRY'
    registry_index=registry.index(registered)
    prefs['sources'][registry_id]=dict(path=rel(REGISTRY),sha256=bind(REGISTRY),
        json_pointer=f'/{registry_index}',record_id='LEVEL-J0053')
    label62810=scoped_label(NEW_ID,origin_identity(market['bars'],598,'low'),[NEW_ID],
        'author_rejects_strong_working_quality_not_geometric_existence',
        ['reviewed_level_not_strong','large_move_does_not_prove_contacted_level_strength','channel_accumulation_context'],
        'Reviewed Jun12 62810 technical quote and Aug13 contact: exclude from the strong working set; no raw existence or ordinary-contact rejection, no unique author BSU assignment.')
    labelJ53=scoped_label(J53_ID,origin_identity(market['bars'],162,'high'),[J53_ID,registry_id],
        'restored_historical_exact_origin_working_rejection', ['inside_channel_or_market_noise'],
        'Restore J53 hide_robot_level for reviewed BTC D1 High2Apr2025 88560.1, review_mode=inflection. Not a new author decision, not a nearby December label, not an all-context price blacklist.')
    labelJ53['historical_requirement_restored']=True
    labelJ53['new_author_label']=False
    labelJ53['original_feedback_recorded_at']=original_line['recorded_at']
    labelJ53['original_review_mode']=original_line['review_mode']
    labelJ53['source_record_id']='LEVEL-J0053'
    prefs['author_scoped_origin_selection_reviews'].extend([label62810,labelJ53])
    prefs.setdefault('author_accumulation_context_reviews',[]).append(dict(
        id=NEW_ID+'_CONTEXT', author_source_ids=[NEW_ID], symbol='BTCUSDT',interval='1d',
        lower=62240.0,upper=65770.0,start_date_UTC='2026-07-03',end_date_UTC='2026-08-18',
        big_move_need_not_start_at_a_level=True,both_breakout_directions_possible=True,
        episode_attribution_numeric_rule_supplied=False,all_interior_levels_rejected=False,
        prior_contexts_not_rewritten=True))
    prefs['v34_extension']=dict(new_author_source=NEW_ID,restored_historical_guard=J53_ID,
        prior_constraints_preserved=True,existence_and_contact_labels_unchanged=True,
        candidate_or_runtime_changed=False,source_prices_are_evaluation_only=True,
        general_accumulation_detector_implemented=False,
        closed_question_id=reply['question_id'])
    write(PREFS,prefs);bind(PREFS)
    historical=dict(schema='restored_exact_historical_working_guard_v1',
        source_record=original_line,registry_record_id='LEVEL-J0053',
        registry_json_pointer=f'/{registry_index}',journal_line=53,
        source_hashes={rel(JOURNAL):journal_hash,rel(REGISTRY):bind(REGISTRY)},
        new_author_utterance=False,new_price_blacklist=False,
        existence_supervised=False,review_scope='BTCUSDT D1 High2Apr2025 88560.1; historical inflection review hide_robot_level')
    write(HERE/'historical_J53_source.json',historical);bind(HERE/'historical_J53_source.json')
    summaries={}
    evaluations={}
    for name, directory in RESULTS.items():
        output=HERE/name/'author_evaluation.json'
        cmd=[sys.executable,'-X','utf8','-B',str(EVALUATOR), '--preferences',str(PREFS),
            '--preselection',str(directory/'preselection.json'),'--snapshot',str(directory/'snapshot.json'),
            '--working-selection',str(directory/'working_selection.json'),
            '--preselection-offset','152','--symbol','BTCUSDT','--interval','1d','--output',str(output)]
        run=subprocess.run(cmd,cwd=ROOT,text=True,encoding='utf-8',capture_output=True)
        if run.returncode not in (0,1) or not output.exists(): raise RuntimeError(run.stdout+run.stderr)
        result=read(output);evaluations[name]=result
        assert run.returncode==(0 if result['passes_all_author_constraints'] else 1)
        for path,digest in result['source_hashes'].items():bind(ROOT/path,digest)
        old=result['legacy_evaluation'];over=result['selection_overrides_evaluation']
        summaries[name]=dict(passes_all_author_constraints=result['passes_all_author_constraints'],
            raw_count=len(read(directory/'preselection.json')),working_count=over['working_count'],
            failed_scoped_selection_ids=old['failed_scoped_selection_ids'],
            failed_unary_ids=old['failed_unary_ids'],failed_selection_override_ids=over['failed_selection_override_ids'],
            new_reviews=[r for r in old['scoped_selection_reviews'] if r['id'] in (NEW_ID,J53_ID)],
            evaluation_path=rel(output))
        print(name,json.dumps(summaries[name],ensure_ascii=False),flush=True)
    spec=importlib.util.spec_from_file_location('_v34_scoped_controls',LEGACY)
    evaluator=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluator)
    raw=read(RESULTS['active_baseline']/'preselection.json')
    snap=read(RESULTS['active_baseline']/'snapshot.json')
    work=read(RESULTS['active_baseline']/'working_selection.json')
    controls={}
    for name,index,price,target_id,expected in (
        ('return_62810_must_fail',598,62810.0,NEW_ID,False),
        ('return_exact_J53_must_fail',162,88560.1,J53_ID,False),
        ('December_origin_does_not_transfer_to_J53',424,88539.9,J53_ID,True)):
        s,w=deepcopy(snap),deepcopy(work)
        row=next(r for r in s['selection_audit'] if r['bsu_index']==index and r['price']==price)
        row['decision']='kept';row['reasons']=[]
        w['selection']=[deepcopy(r) for r in s['selection_audit'] if r['decision']=='kept']
        w['selection_count']=len(w['selection'])
        evaluated=evaluator.evaluate(prefs,deepcopy(raw),s,w,evaluator.Sources(ROOT),offset=152)
        checked=next(r for r in evaluated['scoped_selection_reviews'] if r['id']==target_id)
        controls[name]=dict(passed=bool(all(evaluated['integrity'].values()) and checked['passes'] is expected
            and checked['existence_pass'] is None),in_memory_only=True,target_review=checked,
            whole_evaluation_pass=evaluated['passes_all_author_constraints'])
    write(HERE/'controls.json',controls);bind(HERE/'controls.json')
    old_categories={k:v for k,v in parent.items() if k not in ('parent_binding','version_note','sources','author_scoped_origin_selection_reviews','author_accumulation_context_reviews')}
    checks=dict(
        direct_62810_reply_identity_and_strength_scope_verified=label62810['price']==62810.0 and label62810['existence'] is None,
        J53_primary_journal_and_registry_exact_identity_agree=original_line['price']==registered['target']['price'] and original_line['bsu']==registered['target']['bsu'],
        J53_registry_primary_journal_hash_verified=journal_hash==registered['author_source']['sha256'],
        both_labels_bind_exact_OHLC_identity=labelJ53['price']==88560.1 and label62810['observed_origin_identity']['OHLC']['low']==62810.0,
        all_parent_constraint_categories_unchanged=all(prefs[k]==v for k,v in old_categories.items()),
        all_old_scoped_reviews_unchanged=prefs['author_scoped_origin_selection_reviews'][:-2]==parent['author_scoped_origin_selection_reviews'],
        all_old_source_bindings_unchanged=all(prefs['sources'][k]==v for k,v in parent['sources'].items()),
        one_ATR_and_revoked_3_5_rules_preserved=all(prefs[k]==parent[k] for k in ('selection_overrides','author_asset_spacing_rules','revoked_author_rules')),
        no_raw_existence_or_runtime_blacklist_labels=all(r['existence'] is None and not r['raw_candidate_deletion_authorized'] and not r['runtime_price_blacklist_authorized'] for r in (label62810,labelJ53)),
        active_baseline_all_v34_pass=summaries['active_baseline']['passes_all_author_constraints'],
        contact_trial_old_override_failure_retained=not summaries['contact_trial']['passes_all_author_constraints'] and bool(summaries['contact_trial']['failed_selection_override_ids']),
        priority_trial_restored_J53_failure_exposed=not summaries['priority_trial']['passes_all_author_constraints'] and summaries['priority_trial']['failed_scoped_selection_ids']==[J53_ID],
        all_three_inputs_687_raw_20_working=all(r['raw_count']==687 and r['working_count']==20 for r in summaries.values()),
        all_three_currently_reject_62810=all(next(x for x in r['new_reviews'] if x['id']==NEW_ID)['passes'] for r in summaries.values()),
        meaningful_in_memory_controls_pass=all(r['passed'] for r in controls.values()),
        every_bound_input_still_matches=all(sha(ROOT/p)==h for p,h in BINDINGS.items()))
    report=dict(schema='v34_scoped_author_evaluator_review_v1',all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=BINDINGS,preferences_path=rel(PREFS),evaluations=summaries,
        controls_path=rel(HERE/'controls.json'),candidate_changes=False,native_replay_performed=False,
        experiment_promotion_allowed=False,active_baseline_result_unchanged=True,
        limitations=[
            'This evaluates saved selections, not discovery or reaction attribution; raw 62810 and its ordinary contacts are not rejected.',
            'J53 is a restored exact reviewed April2 identity, not a timeless price rule or a new author answer.',
            'Passing v34 does not prove accepted manual-region coverage, including the separate lost J104 area in the priority trial.',
            'Accumulation and move-ownership still require a general engineering mechanism; this label update adds no threshold or score change.'])
    write(HERE/'report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),preferences_sha256=sha(PREFS),report_sha256=sha(HERE/'report.json')),ensure_ascii=False))
    if not report['all_checks_passed']:raise AssertionError([k for k,v in checks.items() if not v])


if __name__=='__main__':main()
