"""Bounded synthetic and real closed-prefix checks; writes this directory only."""
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
TRAINING = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from evidence import DAY, CERTIFICATE_SCHEMA, existing_level_confirmation_evidence as observe


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def event(index, role='touch', *, known=None, indices=None):
    lp = role.startswith('false_breakout')
    return dict(index=index, kind='H', price=100. if not lp else 102., role=role,
                indices=[index] if indices is None else indices,
                known_index=index if known is None else known,
                confirms_level=not lp and role != 'chop', entry_context_only=lp,
                contact_rule='close_wick' if not lp else None)


def synthetic_checks():
    values = [(102,103,100,101), (101,102,97,98), (98,100,97,99),
              (98,99,96,98), (98,100,97,99), (98,99,96,97),
              (98,102,97,99), (98,99,96,97), (98,102,97,101), (101,102,97,98)]
    bars = [dict(open_time=i*DAY, **dict(zip(('open','high','low','close'), row)))
            for i, row in enumerate(values)]
    cert = dict(schema=CERTIFICATE_SCHEMA, price=100., existence_admission=True,
                technical_price_endpoint=dict(index=0, kind='L', price=100.),
                formation_group=dict(contacts=[
                    dict(index=0,kind='L',price=100.,known_index=0,role='touch',contact_rule='close_wick'),
                    dict(index=2,kind='H',price=100.,known_index=2,role='touch',contact_rule='close_wick')],
                    crossing_index=1, known_index=2, known_at_ms=3*DAY,
                    unique_formative_bar_required=False),
                foreign_context_evidence=[dict(origin_price=105., role='chop')],
                prefix_checks=[dict(closed_count=3,pair_ordinary=True,crossing_known=True,
                                    all_foreign_provenance_known=True)])
    ordinary = event(4)
    lp = event(6,'false_breakout')
    lp2 = event(8,'false_breakout_two_bar',known=9,indices=[8,9])
    profile = dict(price=100., events=[ordinary,lp,lp2])
    original = deepcopy((bars,cert,profile))
    full = observe(bars,cert,profile,as_of_ms=10*DAY)
    checks = {}
    checks['synthetic_typed_ordinary_LP1_LP2'] = [x['type'] for x in full['evidence']] == [
        'ordinary_confirmation','existing_level_false_breakout_validation',
        'existing_level_false_breakout_validation']
    checks['synthetic_inputs_and_foreign_provenance_preserved'] = (
        (bars,cert,profile) == original
        and full['foreign_formation_context_preserved'] == cert['foreign_context_evidence'])
    checks['no_certificate_cannot_create_formation'] = not observe(
        bars,None,profile,as_of_ms=10*DAY)['evidence']
    unproved = deepcopy(cert); unproved['existence_admission'] = False
    checks['unproved_certificate_cannot_create_formation'] = not observe(
        bars,unproved,profile,as_of_ms=10*DAY)['evidence']
    forged = deepcopy(cert); forged['formation_group']['known_at_ms'] -= DAY
    checks['formation_close_clock_mismatch_rejected'] = observe(
        bars,forged,profile,as_of_ms=10*DAY)['status'] == 'unavailable'
    forged = deepcopy(cert); forged['prefix_checks'] = []
    checks['independent_prefix_certificate_required'] = observe(
        bars,forged,profile,as_of_ms=10*DAY)['status'] == 'unavailable'
    checks['profile_price_mismatch_rejected'] = observe(
        bars,cert,dict(price=101.,events=[ordinary]),as_of_ms=10*DAY)['status'] == 'unavailable'
    foreign = {**lp,'protected_origin_price':101.}
    checks['foreign_LP_does_not_validate_own_level'] = not observe(
        bars,cert,dict(price=100.,events=[foreign]),as_of_ms=10*DAY)['evidence']
    before = event(2,known=4)
    checks['preformation_contact_with_later_clock_rejected'] = not observe(
        bars,cert,dict(price=100.,events=[before]),as_of_ms=10*DAY)['evidence']
    chop = {**lp,'role':'chop','entry_context_only':False}
    checks['chop_cannot_be_laundered_by_duplicate_LP'] = not observe(
        bars,cert,dict(price=100.,events=[lp,chop]),as_of_ms=10*DAY)['evidence']
    repeated = observe(bars,cert,dict(price=100.,events=[ordinary,ordinary,lp,lp]),as_of_ms=10*DAY)
    checks['duplicate_observations_deduplicated'] = len(repeated['evidence']) == 2
    no_return = observe(bars[:9],cert,dict(price=100.,events=[lp2]),as_of_ms=9*DAY)
    early_clock = {**lp2,'known_index':8}
    checks['LP2_not_known_before_return_close'] = not no_return['evidence'] and not observe(
        bars,cert,dict(price=100.,events=[early_clock]),as_of_ms=10*DAY)['evidence']
    checks['LP2_available_at_actual_return_close'] = full['evidence'][-1]['known_at_ms'] == 10*DAY
    try:
        observe(bars,cert,profile,as_of_ms=10*DAY-1)
    except ValueError:
        checks['unclosed_input_bar_rejected'] = True
    else:
        checks['unclosed_input_bar_rejected'] = False
    with_gap = deepcopy(bars)
    for bar in with_gap[5:]:
        bar['open_time'] += DAY
    try:
        observe(with_gap,cert,profile,as_of_ms=11*DAY)
    except ValueError:
        checks['noncontiguous_prebar_sequence_rejected'] = True
    else:
        checks['noncontiguous_prebar_sequence_rejected'] = False
    raw_dicts = [{**bar,'open_time_ms':bar['open_time'],'open_time':'ISO timestamp display'}
                 for bar in bars]
    checks['raw_dictionary_millisecond_clock_precedes_display_string'] = (
        observe(raw_dicts,cert,profile,as_of_ms=10*DAY)['evidence'] == full['evidence'])
    dirty = deepcopy(profile)
    for e in dirty['events']:
        e.update(reaction_atr=999999.,reaction_confirmed_index=1000000,successful_trade=True)
    checks['future_aggregate_and_success_fields_ignored'] = (
        observe(bars,cert,dirty,as_of_ms=10*DAY)['evidence'] == full['evidence'])
    checks['no_numeric_bonus_new_BSU_or_trade_success'] = (
        all(x['numeric_strength_bonus'] is None and x['successful_trade'] is None
            and not x['ordinary_structural_vote_added'] and not x['new_BSU_assigned']
            for x in full['evidence']) and not full['strength_change_authorized']
        and not full['working_selection_authorized'] and not full['creates_formation'])
    # Reflect both price and candle geometry; LP directions must remain symmetric.
    reflected_bars = [dict(open_time=b['open_time'],open=200-b['open'],close=200-b['close'],
                           high=200-b['low'],low=200-b['high']) for b in bars]
    reflected_cert = deepcopy(cert)
    reflected_cert['technical_price_endpoint']['kind'] = 'H'
    for e in reflected_cert['formation_group']['contacts']:
        e['kind'] = 'L' if e['kind']=='H' else 'H'
        e['price'] = 200-e['price']
    reflected_profile = deepcopy(profile)
    for e in reflected_profile['events']:
        e['kind'] = 'L';e['price'] = 200-e['price']
    reflected = observe(reflected_bars,reflected_cert,reflected_profile,as_of_ms=10*DAY)
    checks['ordinary_and_LP_reflection_symmetry'] = (
        [(e['type'],e['known_index']) for e in reflected['evidence']]
        == [(e['type'],e['known_index']) for e in full['evidence']])
    return checks, full


def real_checks():
    baseline = TRAINING/'reaction_credit_scope_20261023'
    fixture = module(baseline/'prepare.py','_confirmation_fixture')
    c,_ = fixture.fixture(baseline/'candidate')
    geometry = importlib.import_module(c['d'].__package__+'.level_structure')
    cert_path = STAGE/'mirror_experiment/independent_mirror_certificate.py'
    certificate_module = module(cert_path,'_confirmation_independent_certificate')
    params = c['d'].structure_params(c['params'])
    atrs = geometry.atr_series(c['bars'],params.atr_period)
    seed = 470-c['offset']
    profile = geometry.level_profile(c['bars'],71805.2,seed,'L',
        certificate_module.own_geometry_params(params),atrs)
    first_certificate,reason = certificate_module.certificate_for_seed(
        c['bars'],seed,'L',params,atrs,geometry=geometry,profile=profile)
    assert first_certificate is not None, reason
    certificate,reason = certificate_module.certify_mirror_pair(
        c['bars'],seed,'L',504-c['offset'],params,atrs,geometry=geometry)
    assert certificate is not None, reason
    baseline_inputs = deepcopy((certificate,profile))
    records=[];raw_results={}
    for global_end in (517,518,519,520,521):
        end = global_end-c['offset']
        prefix = c['bars'][:end+1]
        # Fresh native own-price events at EACH prefix, not truncated full-future statistics.
        fresh = dict(price=71805.2,events=geometry.level_events(prefix,71805.2,
            certificate_module.own_geometry_params(params),atrs[:end+1]))
        result = observe(prefix,certificate,fresh,as_of_ms=prefix[-1].open_time+DAY)
        raw_results[global_end]=result
        records.append(dict(last_closed_global_index=global_end,
            available_at_ms=prefix[-1].open_time+DAY,
            result_global_indices=c['h'].rebase_bar_indices(result,c['offset'])))
    def selected(global_end,index,evidence_type):
        return [e for e in raw_results[global_end]['evidence']
                if e['index']==index-c['offset'] and e['type']==evidence_type]
    ordinary=selected(517,517,'ordinary_confirmation')
    lp=selected(519,519,'existing_level_false_breakout_validation')
    checks=dict(real_independent_certificate_exists=certificate['existence_admission'] is True,
        real_author_named_pair_independently_certified={e['index'] for e in certificate['formation_group']['contacts']}=={seed,504-c['offset']}
            and certificate['formation_group']['known_index']==504-c['offset'],
        real_Mar23_ordinary_confirmation_at_own_close=len(ordinary)==1
            and ordinary[0]['known_at_ms']==c['bars'][517-c['offset']].open_time+DAY,
        real_Mar25_LP_absent_before_close=not selected(518,519,'existing_level_false_breakout_validation'),
        real_Mar25_LP_present_at_first_closed_prefix=len(lp)==1
            and lp[0]['known_at_ms']==c['bars'][519-c['offset']].open_time+DAY,
        real_Mar25_LP_stable_after_Mar26_27=all(selected(end,519,'existing_level_false_breakout_validation')==lp for end in (520,521)),
        real_native_LP_role_and_zero_ordinary_vote_preserved=bool(lp) and lp[0]['native_role']=='false_breakout'
            and lp[0]['native_confirms_level'] is False and lp[0]['ordinary_structural_vote_added'] is False,
        real_successful_trade_not_inferred=bool(lp) and lp[0]['successful_trade'] is None,
        real_certificate_and_profile_not_mutated=(certificate,profile)==baseline_inputs)
    files=[cert_path,baseline/'prepare.py',baseline/'result/preselection.json',
           STAGE/'author_reply.json',STAGE/'lp_source_review.json',
           TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json',
           TRAINING/'level_chop_context_20261014/chop_context.py',
           ROOT/'knowledge_bot/scenario_author_piercing.py']+list((baseline/'candidate').rglob('*.py'))
    return checks,dict(certificate_global_indices=c['h'].rebase_bar_indices(certificate,c['offset']),
        earliest_algorithmic_certificate_global_indices=c['h'].rebase_bar_indices(first_certificate,c['offset']),
        prefix_results=records,observed_certificate_is_not_a_new_author_pair_label=True,
        author_named_sufficient_pair=['2026-02-04','2026-03-10'],
        certificate_pair_selection='The supplied author-named pair is independently certified by certify_mirror_pair. The earlier automatic certificate is separately retained and is not reassigned as the author pair or full-engine earliest availability.'),files


def main():
    frozen_report_hash=sha(STAGE/'lp_source_review.json')
    checks,synthetic=synthetic_checks()
    real,real_report,files=real_checks();checks.update(real)
    checks['frozen_LP_source_report_unchanged']=sha(STAGE/'lp_source_review.json')==frozen_report_hash
    checks['runtime_files_unchanged']=all(sha(ROOT/p)==h for p,h in read(STAGE/'runtime_before.json').items())
    report=dict(schema='typed_postformation_confirmation_verification_v1',
        all_checks_passed=all(checks.values()),checks=checks,
        synthetic_observations=synthetic,real_observations=real_report,
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in files+[OUT/'evidence.py',Path(__file__)]},
        scope='Observation-only consumer, independently certified existing mirror; no admission/selection/score/runtime integration.',
        author_success_annotation=dict(source='author_reply.json',date='2026-03-25',
            author_called_successful_entry=True,automatic_successful_trade=None,not_consumed_by_algorithm=True),
        numeric_bonus_created=False,new_BSU_created=False,production_promoted=False)
    (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),
                         failed=[name for name,passed in checks.items() if not passed])))
    assert report['all_checks_passed']


if __name__=='__main__':
    main()
