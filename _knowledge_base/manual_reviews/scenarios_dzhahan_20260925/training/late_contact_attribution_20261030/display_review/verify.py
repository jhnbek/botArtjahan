"""Run the bounded archive/display suite and bind its exact runtime changes."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text('utf-8-sig'))

def main():
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen')
    command=[sys.executable,'-X','utf8','-B','-m','unittest','discover','-s','tests','-p','test_catalog*.py','-v']
    run=subprocess.run(command,cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8')
    log=run.stdout+run.stderr
    (OUT/'tests.log').write_text(log,encoding='utf-8')
    match=re.search(r'Ran (\d+) tests in ([\d.]+)s',log)
    before=read(STAGE/'runtime_before.json')
    changes=sorted(k for k,v in before.items() if sha(ROOT/k)!=v)
    allowed=['knowledge_bot/catalog_data.py','knowledge_bot/catalog_readiness.py']
    sys.path.insert(0,str(ROOT/'knowledge_bot'))
    from catalog_readiness import PN_HELD_SCHEMA,classify_catalog_entry_readiness
    sources={}
    observations=[]
    for case in ('result','prefix_replay/dec18'):
        path=T/'held_PN_catalog_20261030'/case/'snapshot.json'
        snapshot=read(path);sources[path.relative_to(ROOT).as_posix()]=sha(path)
        for record in snapshot['formation_catalog']['proved_formation_records']:
            observations.append({'case':case,'price':record['price'],'schema':record['certificate']['schema'],
                'source_known_at_ms':record['certificate']['known_at_ms'],
                'readiness':classify_catalog_entry_readiness(snapshot,record,as_of_ms=snapshot['as_of_ms'])})
    checks={
        'all_50_catalog_tests_pass':run.returncode==0 and match is not None and int(match.group(1))==50,
        'exactly_two_authorized_runtime_files_changed':changes==allowed,
        'main_desktop_and_dialog_unchanged':all(sha(ROOT/p)==before[p] for p in ('knowledge_bot/desktop_app.py','knowledge_bot/catalog_dialog.py')),
        'all_PN_proofs_pending_quality':all(o['readiness']['status']=='pending_working_quality' for o in observations if o['schema']==PN_HELD_SCHEMA),
        'old_current_M08_still_waits_on_own_chop':all(o['readiness']['status']=='wait_own_chop' for o in observations if o['schema']!=PN_HELD_SCHEMA),
        'all_display_results_refuse_trade_authority':all(o['readiness']['entry_allowed'] is False and o['readiness']['automatic_orders_allowed'] is False and o['readiness']['strategy_validation_accepted'] is False for o in observations),
        'known_clocks_preserved_in_display':all(o['readiness']['evidence_clock']['evidence_known_at_ms']==o['source_known_at_ms'] for o in observations),
        'readiness_does_not_recompute_source_geometry':all(o['readiness']['source_formation_recomputed'] is False for o in observations),
    }
    paths=[Path(__file__),OUT/'tests.log',STAGE/'runtime_before.json',STAGE/'allowed_runtime_changes.json',
        *(ROOT/p for p in allowed),ROOT/'tests/test_catalog_data.py',ROOT/'tests/test_catalog_readiness_PN.py',ROOT/'tests/test_catalog_dialog.py',
        T/'catalog_consumer_20261030/entry_review/readiness.py',T/'catalog_consumer_20261030/display_manifest.json',
        T/'formation_catalog_20261029/result/snapshot.json',
        T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json',
        T/'held_PN_catalog_20261030/candidate/engine/historical_PN_context.py',
        T/'held_PN_catalog_20261030/candidate/engine/held_PN_limit_group.py']
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    result={'schema':'PN_held_catalog_display_adapter_review_v1','all_checks_passed':all(checks.values()),'checks':checks,
        'tests':{'command':command,'return_code':run.returncode,'count':int(match.group(1)) if match else None,
            'seconds':float(match.group(2)) if match else None,'new_PN_tests':27,'legacy_data_tests':18,'offscreen_Qt_tests':5},
        'runtime_changes':changes,'runtime_manifest_count':len(before),'source_hashes':sources,'actual_readiness':observations,
        'implemented':[
            'Separate PN-held schema validator preserves existing delayed-group behavior.',
            'Native held pair requires its own clean_hold proof. Other ordinary members may have basis=None; Nov24 is not declared a solitary stopping foundation.',
            'Closed group/owner/departure clocks, exact record membership, count namespaces and single global-coordinate mapping are validated.',
            'Archive loader checks actual OHLC for own contacts, PN parent and suppressed contacts, even if an altered snapshot has a new matching file hash.',
            'Pending candidates are counted but never rendered as proved formations. All returned entry/strategy permissions remain false.',
            'Obsolete byte-copy test is replaced by exact legacy behavior comparison across23 frozen records at three evaluation instants.'
        ],
        'supported_parent_scope':{
            'in_window_parent_required_by_current_producer':True,
            'source':'candidate/engine/historical_PN_context.py:30 and held_PN_limit_group.NativePNOwnerReplay.validate',
            'meaning':'Full-history replay proves provenance of projected in-window PN parents; it does not project prewindow parents into this certificate family.',
            'adverse_fixture':'Real Dec18 proof with only window/count metadata changed to offset127 keeps the own group in-window but places parent126 outside. Reader explicitly rejects origin_index_outside_supported_catalog_window; this is not claimed to be native producer output.',
            'future_extension':'A broader producer contract permitting prewindow owners would require separate full-range parent validation and corresponding tests.'},
        'limitations':[
            'This is a saved archive display adapter. It validates serialization and OHLC identities, not a new independent replay of PN lineage, all-owner completeness or formation geometry.',
            'No strategy/H1/stop/room validator is connected. Formation evidence does not authorize working selection or trading.',
            'No source preference, live state, manifest pointer, desktop hook or chart rendering code was changed by this task.',
            'The existing manifest remains valid and displays its previous frozen archive. Parent controls publication of a new manifest.'
        ]}
    (OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':result['all_checks_passed'],'checks':len(checks),'tests':result['tests']['count'],'runtime_changes':changes,'report_sha256':sha(OUT/'report.json')}))
    return 0 if result['all_checks_passed'] else 1

if __name__=='__main__':raise SystemExit(main())
