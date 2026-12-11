"""Run the saved author identity and rejected-group checks against the full native audits."""
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from replay_clock import OUT, T, BASE, PLAN, read, digest, load_module


def main():
    suffix = load_module('native_replay', PLAN/'run_suffix.py')
    identity = load_module('identity', T/'episode_transition_quality_20261120/native_stop_review/evaluate_81787.py')
    group = load_module('role_bridge', T/'nested_boundary_quality_20261124/catalogue_review/evaluate_j0218_role_bridge.py')
    contract = identity.source_contract()
    assert contract['source_checks_passed']
    case = read(PLAN/'case_inputs_and_PN_coverage.json')['current']
    checks = {}
    for version, stage in [('before', BASE), ('after', OUT), ('spacing_last', OUT/'spacing_last')]:
        frame = read(OUT/f'2026-09-23_{version}.json')
        replay = suffix.frozen_suffix(stage/'candidate', case, {})
        audit = replay['audit']
        assert digest([(r['price'],r['bsu_time'],r['bsu_index']) for r in audit]) == frame['raw_identity_hash']
        assert [r['price'] for r in audit if r['decision']=='kept'] == frame['catalog']['native_working']
        gate = identity.evaluate_identity(dict(selection_audit=audit, as_of_ms=frame['as_of_ms']),contract)
        with TemporaryDirectory(dir=OUT) as scratch:
            audit_path = Path(scratch)/'selection_audit.json'
            audit_path.write_text(json.dumps(audit), encoding='utf-8')
            role = group.evaluate(audit_path)
        checks[version] = dict(accepted_origin=gate, J0218=role['status'],
                               raw_count=len(audit), verified_against_saved_run=True)
    assert checks['before']['accepted_origin']['passes_identity_selection_contract']
    assert all(v['J0218']=='PASS' for v in checks.values())
    output = dict(source_contract=contract, versions=checks)
    (OUT/'september_author_checks.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
