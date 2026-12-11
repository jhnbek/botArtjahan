"""Pin and independently inspect completed replay outputs; reruns no tests."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent


def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p))


def main():
    review=load(OUT/'independent_review.json')
    assert review['all_independent_checks_passed'] and len(review['checks'])==19
    verification=load(OUT/'verification.json')
    assert verification['all_checks_passed']
    code=ROOT/'knowledge_bot/scenario_automatic_confirmation_zone.py'
    assert sha(code)==verification['new_module_sha256']=='0499d753e370f15aea2b8ff5893783f131622e389d88f8e028d4fb8629c64ca0'
    assert verification['script_sha256']==sha(OUT/'evaluate_automatic_zone.py')
    mismatches=[path for path,digest in verification['source_sha256'].items()if sha(ROOT/path)!=digest]
    assert not mismatches,mismatches
    minute=load(OUT/'minute_replay.json')
    by_id={r['scenario_id']:r for r in minute}
    assert len(minute)==len(by_id)==14 and sum(r['observations']for r in minute)==6480
    assert all(r['H1_aggregate_verified'] and r['opens_closes_only'] and not r['exchange_fill_claimed']for r in minute)
    assert {r['scenario_id']for r in minute if r['action_changes']}=={103}
    assert all(r['source_sha256'] in verification['source_sha256'].values()for r in minute)
    c103=by_id[103]
    assert len(c103['emitted_previous'])==len(c103['emitted_automatic'])==1
    old,new=c103['emitted_previous'][0],c103['emitted_automatic'][0]
    assert old['utc']=='2025-06-10T03:00:00+00:00' and old['price']==39.157
    assert new['utc']=='2025-06-10T03:29:00+00:00' and new['price']==38.917
    assert len(c103['action_changes'])==2
    assert old['old']['setup_cycle']==new['new']['setup_cycle']
    level=38.82816196834271
    distance_percent=(new['price']/level-1)*100
    assert .2<=distance_percent<=.3
    for sid,time in {195:'01:14',283:'01:03',260:'06:01',307:'06:01',173:'01:41',323:'10:10',159:'17:08',185:'03:22'}.items():
        assert by_id[sid]['emitted_automatic'][0]['utc'][11:16]==time,(sid,time)
        assert not by_id[sid]['action_changes']
    assert not by_id[129]['emitted_automatic']
    continuous=load(OUT/'continuous_30h.json')
    assert len(continuous)==124
    for sid in (103,129,195,283):
        rows=[r for r in continuous if r['scenario_id']==sid]
        assert [r['hours_after_D1']for r in rows]==list(range(31))
        at30=rows[-1]['automatic']
        assert at30['action']=='wait' and at30['setup_expiry']['expired']
        formed=rows[0]['automatic']['setup_expiry']['setup_known_at_ms']
        for r in rows:
            ex=r['automatic']['setup_expiry']
            assert ex['setup_known_at_ms']==formed and ex['deadline_ms']==formed+30*3_600_000
            assert not ex['confirmation_or_zone_resets_clock']
    cycle=load(OUT/'pending_cycle_corrections.json')
    assert len(cycle)==verification['pending_cycle_metadata_corrections']==56
    assert all(r['scenario_id']==283 and r['actions']=='wait' and r['clock_unchanged']
               and r['old_cycle']=='1753574400000:0x1.9de91ba85c3d6p+4:short'
               and r['new_cycle']=='1753574400000:0x1.9de91ba85c3d6p+4:long'for r in cycle)
    parity=load(OUT/'public_executor_parity.json')
    assert len(parity)==verification['exact_public_parity_checks']==229 and all(r['exact_match']for r in parity)
    assert not load(OUT/'boundary_report.json')['regressions']
    artifacts=[OUT/n for n in ('verification.json','minute_replay.json','continuous_30h.json',
        'pending_cycle_corrections.json','public_executor_parity.json','boundary_report.json','evaluate_automatic_zone.py')]
    review['final_replay_verification']=dict(status='pass',source_files_sha256_verified=len(verification['source_sha256']),
        artifacts=[ref(p)for p in artifacts],minute_observations=6480,minute_cases=14,
        affected_signal_case_ids=[103],
        accepted_103_shift=dict(previous_utc=old['utc'],previous_price=old['price'],
            automatic_utc=new['utc'],automatic_price=new['price'],distance_from_level_percent=distance_percent,
            direction='long',original_setup_cycle_preserved=True,
            reason='The new general author rule replaces the distant full-H1-close entry with the first observed0.2–0.3percent zone quote.03:29 is derived from exchange M1, not an additional author-specified minute.'),
        no_new_129_entry=True,other_13_cases_have_no_action_change=True,
        original_30h_continuous_observations=124,pending_cycle_metadata_corrections=56,
        cycle_correction_interpretation='All56records are283WAIT metadata canonicalization to the original LONG cycle. The previous independent fresh public check proves the waiting event does not change emitted_cycles or create another trade.',
        exact_public_parity_checks=229,new_tests_or_market_replays_run_by_this_finalizer=False,
        exchange_fills_claimed=False,profitability_recomputed=False,
        finalizer=ref(Path(__file__)))
    review['conclusion']='pass_for_reviewed_source_scope_public_execution_and_completed_6480_observation_replay'
    (OUT/'independent_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status='pass',source_files_verified=len(verification['source_sha256']),
                         observations=6480,accepted_103_entry='03:29 @38.917',cycle_metadata_corrections=56)))


if __name__=='__main__':main()
