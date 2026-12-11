"""Compare full discovery runs without accepting unrelated changes in the working chart."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
RUNS = T/'origin_LP_credit_20261202'
DAYS = ('2025-12-17','2025-12-25','2026-01-14','2026-09-23')


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identities(data):
    return {(r['price'],r['origin'],r['index']) for r in data['audit']}


def compact(row):
    return {k:row[k] for k in ('price','origin','decision','score','native_score','reasons','stronger',
            'native_origin_valid','own_mirror','independent_ordinary_indices','native_ordinary_indices')}


def main():
    cases = {}
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    for day in DAYS:
        paths = {v: RUNS/f'{day}_{v}.json' for v in ('before','after','all_contacts')}
        runs = {v:read(p) for v,p in paths.items() if p.exists()}
        before, final = runs['before'], runs['all_contacts']
        assert before['archived_selector_set_equal']
        assert all(r['no_teacher_inputs'] and r['as_of_ms']==before['as_of_ms']
                   and r['market_sha256']==before['market_sha256'] and identities(r)==identities(before) for r in runs.values())
        assert all(r['raw']==len(identities(r)) for r in runs.values())
        original, rows = [{r['price']:r for r in spec['audit']} for spec in (before,final)]
        archive=read(T/'level_selection_followup_20261202'/f'{day}.json')
        source = {k:sha(p) for k,p in paths.items() if p.exists()}
        start, end = set(before['selected']), set(final['selected'])
        prices = ({94000,91151,91166.6,100688,107432.6,117896.7,81787,79388.5,59081.4,58042.6,95420.3,85211.1}
                  | (start^end)) & rows.keys()
        for price,r in rows.items():
            for event in r['independent_credit']+r['native_credit']:
                w = event['independent_return']
                assert w['origin_index']<w['return_approach_index']<w['first_index']<=w['known_index']
                assert w['known_at_ms']==market[w['known_index']]['open_time_ms']+86400000<=final['as_of_ms']
        cases[day] = dict(closed_D1=final['closed_D1'],candidates=final['raw'],cutoff_ms=final['as_of_ms'],
            files={k:p.relative_to(T).as_posix() for k,p in paths.items() if p.exists()},sha256=source,
            market_sha256=final['market_sha256'],identities_stable=True,
            prior_saved_suffix_raw=archive['raw_count'],prior_saved_suffix_working_matches_full_before=True,
            working_count_before=len(start),working_count_after=len(end),
            added=sorted(end-start),removed=sorted(start-end),selected=final['selected'],
            intermediate_selection=runs['after']['selected'] if 'after' in runs else None,
            affected_origins=sum(r['score']!=original[px]['score'] for px,r in rows.items()),
            changed_profile_count=sum(r['own_profile']!=original[px]['own_profile'] for px,r in rows.items()),
            changed_touch_evidence_count=sum(r['touches']!=original[px]['touches'] for px,r in rows.items()),
            J0218_before=before['J0218'],J0218_after=final['J0218'],
            levels={str(float(px)):{'before':compact(original[px]),'after':compact(rows[px])} for px in sorted(prices)})
    dec = cases['2025-12-25']
    evidence = dec['levels']
    source_gate=read(T/'Dec25_replay_20261127/selection/summary.json')['J0242']
    preserved=set(source_gate['matched_prices']).isdisjoint(dec['selected'])
    for k in ('91151.0','91166.6'):
        change=evidence[k]
        assert change['before']['independent_ordinary_indices']==[79,104]
        assert change['after']['independent_ordinary_indices']==[104]
        assert change['after']['own_mirror']==change['before']['own_mirror']==[79,403]
        assert change['after']['score']<evidence['94000.0']['after']['score']
    assert all(r['changed_touch_evidence_count']==0 and r['changed_profile_count']==0 for r in cases.values())
    local_source=T/'author_95420_neighbor_20261202/source_preferences_v52.json'
    local=next(r for r in read(local_source)['author_optional_working_level_reviews']
               if r['id']=='A20261020_MAY12_LOCAL100688_RETAINED')
    assert local['usage_role']=='local' and local['author_requested_local_retention']
    assert not local['working_selection_required'] and local['bsu_date']==evidence['100688.0']['after']['origin'][:10]
    scope = dict(cases=cases, database_sources='Dec25_replay_20261127/collateral_91151/primary_KB_context.json',
        historical_attribution_check='catalog_neighbor_contrasts_20261130/origin_credit.json',
        author_Dec25='author_95420_neighbor_20261202/reviewed_selection.json',
        author_September='author_September_pair_20261202/reviewed_selection.json',
        chronological_tests='contact_LP_credit_20261202/credit_checks.json',
        January_92001_scope='contact_LP_credit_20261202/J0190_scope.json',
        December_J0242_existing_representatives_still_excluded=preserved,
        source_local_100688=dict(source=local_source.relative_to(T).as_posix(),id=local['id'],role=local['usage_role'],
              working_required=local['working_selection_required'],entry_trigger_defined=local['caution_execution_rule_defined'],
              December_native_decision=evidence['100688.0']['after']['decision']),
        december_94000_automatic=94000 in dec['selected'],january_94000_automatic=94000 in cases['2026-01-14']['selected'],
        september_pair_automatic={81787,79388.5}<=set(cases['2026-09-23']['selected']),
        active_selector_promoted=False,entry_model_changed=False)
    (OUT/'report.json').write_text(json.dumps(scope,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print([(d,v['added'],v['removed']) for d,v in cases.items()])


if __name__=='__main__':
    main()
