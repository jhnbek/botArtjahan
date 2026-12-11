"""Cheap independent source-proof probes; never recomputes PN or selection."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[6]
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def fixture():
    full = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    context = read(T / 'contact_62810_resume_20261026/priority_experiment/result/historical_PN_context.json')['full_history_resolution']
    profile = next(x['structure'] for x in read(T / 'limit_group_quality_20261023/result/preselection.json') if x['price'] == 88560.1)
    return dict(full_bars=full, local_bars=full[152:], offset=152,
                resolution=context, as_of_ms=context['as_of_ms'], profiles=[profile])

def target(result):
    return [x for x in result['associations'] if x['contact']['full_bar_ordinal'] == 162
            and x['owner']['full_parent_ordinal'] == 131]

def parent(f):
    return next(x for x in f['resolution']['retained_origins'] if x['index'] == 131 and x['kind'] == 'L')

def event(f):
    return next(x for x in f['resolution']['events'] if x['origin_index'] == 131
                and x['role'] == 'false_breakout_two_bar' and x['indices'] == [161, 162])

def run():
    helper = load(T / 'author_62810_accumulation_20261026/J53_review/ledger_proposal.py', 'ledger_probes')
    f = fixture()
    cases = []
    def probe(name, mutate):
        x = copy.deepcopy(f)
        mutate(x)
        try:
            result = helper.build_foreign_role_ledger(**x)
            cases.append(dict(name=name, target_count=len(target(result)),
                              refusals=result['inventory']['refusals_by_reason']))
        except Exception as exc:
            cases.append(dict(name=name, exception_type=type(exc).__name__, exception=str(exc)))
    probe('valid_native', lambda x: None)
    probe('malformed_native_time', lambda x: x['profiles'][0]['events'][0].update(time='not-an-ISO-time'))
    probe('forged_profile_price', lambda x: x['profiles'][0].update(price=88560.2))
    probe('prefix_before_confirmation', lambda x: parent(x)['evidence'].update(prefix_checks=[
        dict(closed_count=132, cutoff_ms=x['full_bars'][131]['open_time_ms']+86400000, contact_found=True)]))
    probe('PN_confirmed_string_false', lambda x: parent(x)['PN'].update(confirmed='false'))
    probe('pending_LP2_confirmation', lambda x: parent(x)['evidence'].update(contact_LP2_resolution_deferred=True))
    probe('future_context_completion', lambda x: parent(x)['evidence'].update(context_completion_known_index=163))
    probe('blocked_resolution', lambda x: x['resolution'].update(blocked_external_late_reclassification=True))
    probe('resolution_asof_before_event', lambda x: x['resolution'].update(as_of_ms=x['full_bars'][161]['open_time_ms']+86400000))
    (OUT/'probe_results.json').write_text(json.dumps(cases, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(cases, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    run()
