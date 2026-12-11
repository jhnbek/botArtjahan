"""Bind current native results to the two explicitly supervised role groups.

Source labels are used only for assessment. No detector, score or trade is
changed. Historical mirror association is distinct from an ordinary touch.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'mirror_native_integration_20261023'
BOUND = {}

def bind(p):
    p = p.resolve()
    BOUND[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p

def read(p):
    return json.loads(bind(p).read_text(encoding='utf-8-sig'))

def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def run_evaluator(script, *args):
    result = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(bind(script)), *map(str,args)],
                            cwd=ROOT, capture_output=True, text=True, encoding='utf-8', check=True)
    return json.loads(result.stdout)

def assess_group(snapshot, raw, source):
    price = source['computational_reference_price']
    matches = [r for r in raw if r['price'] == price]
    decisions = [r for r in snapshot['selection_audit'] if r['price'] == price]
    checks = dict(unique_native_group=len(matches)==1, unique_native_decision=len(decisions)==1)
    if not all(checks.values()):
        return dict(checks=checks, all_checks_passed=False)
    row, decision = matches[0], decisions[0]
    profile = row['structure']
    closed_count = snapshot['closed_D1_count']
    offset = decision['bsu_index']-row['bsu_index']
    events = profile['events']
    certificate = profile.get('independent_mirror_formation') or {}
    group = certificate.get('formation_group') or {}
    checks.update(
        accepted_working_group_selected=decision['decision']=='kept',
        mirror_type_present=source['required_type'] in row['basis_tags'],
        technical_coordinate_not_unique_author_origin=profile.get('technical_price_endpoint_is_not_unique_author_BSU') is True,
        independent_group_known=certificate.get('existence_admission') is True and type(group.get('known_index')) is int and 0 <= group['known_index']+offset < closed_count,
    )
    for member in source['formation_members']:
        checks[member['date_UTC']+'_ordinary_formation_contact'] = any(
            e.get('index') == member['global_index']-offset and e.get('kind') == member['kind']
            and e.get('price') == member['wick_price'] and e.get('confirms_level') is True
            and not e.get('entry_context_only') and type(e.get('known_index')) is int
            and e['known_index']+offset < closed_count for e in events)
    typed = (profile.get('postformation_confirmations') or {}).get('evidence', [])
    for item in source['confirmations']:
        ident = item['identity']
        ordinary = item['role'] == 'ordinary_level_reinforcement'
        role = 'ordinary_confirmation' if ordinary else 'existing_level_false_breakout_validation'
        matches = [e for e in typed if e.get('index') == ident['global_index']-offset
                   and e.get('kind') == ident['kind'] and e.get('type') == role]
        checks[ident['date_UTC']+'_typed_role_and_clock'] = any(
            e.get('known_at_ms') == ident['actual_close_time_ms']
            and type(e.get('known_index')) is int and e['known_index']+offset < closed_count for e in matches)
        if ordinary:
            checks[ident['date_UTC']+'_native_ordinary_event'] = any(
                e.get('index') == ident['global_index']-offset and e.get('kind') == ident['kind']
                and e.get('confirms_level') and not e.get('entry_context_only') for e in events)
        else:
            checks[ident['date_UTC']+'_no_ordinary_or_invented_PnL'] = (
                all(e.get('successful_trade') is None and e.get('numeric_strength_bonus') is None for e in matches)
                and not any(e.get('index') == ident['global_index']-offset and e.get('kind') == ident['kind']
                            and e.get('confirms_level') for e in events))
    return dict(source_id=source['id'], checks=checks, all_checks_passed=all(checks.values()),
                price=price, decision=decision['decision'], global_offset=offset,
                source_group_is_not_replaced_by_earlier_algorithmic_pair=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, default=BASE/'integration/candidate/snapshot.json')
    parser.add_argument('--preselection', type=Path, default=BASE/'integration/candidate/preselection.json')
    parser.add_argument('--working-evaluation', type=Path, default=BASE/'integration/candidate/author_evaluation.json')
    parser.add_argument('--output-dir', type=Path, default=OUT/'current_role_evaluation')
    args = parser.parse_args()
    folder = args.output_dir.resolve()
    snapshot_path, raw_path = args.snapshot.resolve(), args.preselection.resolve()
    snapshot, raw = read(snapshot_path), read(raw_path)
    source_path = T/'author_71805_mirror_20261023/group_supervision.json'
    source = read(source_path)
    for binding in [source['source_binding']]:
        assert hashlib.sha256(bind(ROOT/binding['path']).read_bytes()).hexdigest() == binding['sha256']
    legacy = run_evaluator(T/'author_97963_roles_20261015/evaluate_roles.py',
                           '--snapshot',snapshot_path,'--preselection',raw_path)
    legacy_path = folder/'97963_ordinary_diagnostic.json'
    save(legacy_path,legacy)
    typed = run_evaluator(T/'mirror_availability_20261016/evaluate_typed_roles.py',
                          '--snapshot',snapshot_path,'--legacy-assessment',legacy_path)
    save(folder/'97963_source_typed_roles.json',typed)
    for p, digest in typed['checked_bindings'].items():
        assert hashlib.sha256(bind(ROOT/p).read_bytes()).hexdigest() == digest
    for p in [T/'author_97963_roles_20261015/prepare.py', T/'mirror_availability_20261016/prepare.py',
              T/'inflection_context_resume_20261015/candidate_own/engine/level_history.py']:
        bind(p)
    group = assess_group(snapshot,raw,source)
    save(folder/'71805_source_group.json',group)
    working = read(args.working_evaluation)
    snapshot_hash = BOUND[snapshot_path.relative_to(ROOT).as_posix()]
    old_bindings = working.get('source_hashes',{})
    checks = dict(
        exact_working_evaluation_snapshot_binding=old_bindings.get(snapshot_path.relative_to(ROOT).as_posix()) == snapshot_hash,
        existing_author_working_constraints_pass=working['passes_all_author_constraints'] is True,
        own97963_mirror_and_inflection=typed['all_required_types_observed'] and typed['own_origin_inflection_observed'],
        exact97963_origin_selected=typed['exact_origin_candidate_present'] and typed['selected'],
        historical_Nov13_relation_meets_source_role=typed['matches_source_typed_roles'],
        ordinary_contact_metric_kept_separate=typed['legacy_ordinary_assessment_pass'] is False and typed['legacy_evaluator_changed'] is False,
        no_historical_LP_bonus=typed['positive_LP_strength_granted'] is False,
        no_earliest_availability_claim=typed['earliest_actual_availability_claimed'] is False,
        native71805_group_roles_pass=group['all_checks_passed'],
    )
    bind(Path(__file__))
    result = dict(schema='current_source_typed_level_roles_v1', checks=checks,
        all_checks_passed=all(checks.values()), evaluated_source_groups=2,
        evaluated_sources=['author_97963_roles_20261015/role_supervision.json', source_path.relative_to(T).as_posix()],
        current_native_role_gap_97963=False if typed['matches_source_typed_roles'] else True,
        historical_false_ordinary_metric_is_not_a_missing_historical_relation=True,
        all_other_author_roles_coverage_claimed=False,
        detector_modified=False, scores_changed=False, selection_changed=False,
        overall_training_complete=False, source_hashes=BOUND)
    save(folder/'report.json',result)
    print(json.dumps(dict(checks=checks,role_groups=2,selection_changed=False),ensure_ascii=False))
    if not result['all_checks_passed']:
        raise SystemExit(1)

if __name__=='__main__':
    main()
