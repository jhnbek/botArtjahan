"""Bind the completed bounded run and exact native integration diff; no replay."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'formation_catalog_20261029/candidate'
NEW=OUT.parent/'candidate'

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    path=OUT/'report.json';report=json.loads(path.read_text('utf-8'))
    before={p.relative_to(BASE).as_posix():digest(p) for p in BASE.rglob('*.py')}
    after={p.relative_to(NEW).as_posix():digest(p) for p in NEW.rglob('*.py')}
    changed=sorted(p for p in before if before[p]!=after.get(p))
    added=sorted(set(after)-set(before))
    old=(BASE/'engine/level_discovery.py').read_text('utf-8')
    expected=old.replace("formation_catalog_context=dict(as_of_ms=as_of_ms, is_daily=history['is_daily']),",
        "formation_catalog_context=dict(as_of_ms=as_of_ms, is_daily=history['is_daily'],\n            full_bars=bars[:offset+len(recent)], window_offset=offset),")
    catalog=json.loads((OUT/'dec18_catalog_local.json').read_text('utf-8'))
    coordinate=json.loads((OUT/'coordinate_fixture.json').read_text('utf-8'))
    checks=report['checks']
    checks.update(
        exact_candidate_change_scope=changed==['engine/formation_catalog.py','engine/level_discovery.py'] and added==['engine/held_PN_limit_group.py'],
        discovery_only_forwards_catalog_context=expected==(NEW/'engine/level_discovery.py').read_text('utf-8'),
        snapshot_serializer_byte_unchanged=before['snapshot.py']==after['snapshot.py'],
        previous_certificate_producer_byte_unchanged=before['engine/delayed_limit_group.py']==after['engine/delayed_limit_group.py'],
        native_scoring_and_selector_byte_unchanged=all(before[k]==after[k] for k in ['engine/level_selection.py','engine/level_structure.py','engine/historical_PN_context.py']),
        all_bound_run_sources_current=all(digest(ROOT/k)==v for k,v in report['source_hashes'].items()),
        all_new_catalog_proofs_are_data_only=all(r['certificate']['existence_proof_only'] is True and r['certificate']['working_selection_authorized'] is False and r['certificate']['strength_change_authorized'] is False for r in catalog['proved_formation_records']),
        all_new_certificate_indices_have_explicit_containing_namespace=all(r['certificate']['index_coordinates']=='inherit_containing_formation_catalog' for r in catalog['proved_formation_records']),
    )
    for p in [Path(__file__),OUT/'certificate.json',OUT/'coordinate_fixture.json',OUT/'dec18_catalog_local.json',
              BASE/'engine/level_discovery.py',BASE/'engine/formation_catalog.py',BASE/'snapshot.py']:
        report['source_hashes'][p.relative_to(ROOT).as_posix()]=digest(p)
    report['integration_diff']={'changed':changed,'added':added,'unchanged_original_python_files':len(before)-len(changed),
        'native_discovery_mutation':'Only forward full_bars/window_offset to existing catalog observer context.',
        'new_route':'Enumerate local singleton PN chop suppressed OHLC seeds, independently re-prove own held groups and every PN owner on complete closed prefix.',
        'coordinate_rule':'Proofs and source associations remain local until existing recursive rebase exactly once. Full owner prefix counts are explicitly named counts, not indices.',
        'source_scope':'Full history revalidates in-window parents; prewindow parents are not introduced as native masks or seeds.',
        'thresholds_added':False,'author_prices_or_dates_used_in_producer':False,
        'new_working_or_entry_permission':False}
    report['dec18_results']={'native_event_count':catalog['enumeration']['automatic_event_count'],
        'held_PN_proposals':catalog['enumeration']['held_PN_chop']['proposed_seed_count'],
        'held_PN_proved':catalog['enumeration']['held_PN_chop']['proved_count'],
        'held_PN_pending':catalog['enumeration']['held_PN_chop']['pending_count'],
        'legacy_pending':catalog['enumeration']['delayed_prior_origin']['proposed_seed_count'],
        'additional_proof_is_not_an_author_label':True,
        'proofs':[{'price':r['price'],'technical_endpoint':r['certificate']['technical_price_endpoint'],
            'formation_group':r['certificate']['formation_group'],'known_index':r['certificate']['known_index'],
            'known_at_ms':r['certificate']['known_at_ms']} for r in catalog['proved_formation_records']]}
    report['reproduction_commands']=['python -X utf8 -B mechanism_review/verify.py','python -X utf8 -B mechanism_review/finalize.py']
    report['full_public_regression_scope']='Separate parent-owned current/Dec18/Dec17 public runner; this report does not claim those outcomes.'
    report['all_checks_passed']=all(checks.values())
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'source_count':len(report['source_hashes']),'report_sha256':digest(path)}))
    if not report['all_checks_passed']:raise SystemExit(1)

if __name__=='__main__':main()
