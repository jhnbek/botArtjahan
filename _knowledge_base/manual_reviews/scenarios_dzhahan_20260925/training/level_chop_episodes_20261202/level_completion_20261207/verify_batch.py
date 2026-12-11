"""Audit the level-only evidence, causal cutoffs, and current registry without regenerating historical labels."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import argparse
import ast
import re
from local_pair import HERE, STUDY, TRAINING, DAY, HOUR, digest, read, save
from frames import ROOT
from PIL import Image

@lru_cache(maxsize=None)
def hash_of(file):return digest(file)

def source(rel,sha):
    file=ROOT/rel
    assert file.is_file() and hash_of(file)==sha,rel

def check_inputs():
    for cf,expected,key in [('local_pair_sources.json',1800,'count'),('ordinary_pair_sources.json',1440,'observations')]:
        for day in read(HERE/cf).values():
            assert day[key]==expected
            for r in day['sources'].values():source(r['file'],r['sha256'])
    lp=read(HERE/'local_pair_results.json')
    for r in lp['events']:
        if r['signal']:
            for path,sha in r['sources'].items():source(path,sha)
    ordinary=read(HERE/'ordinary_pair_results.json')
    for r in ordinary['episodes']:
        for path,sha in r.get('sources',{}).items():source(path,sha)
    labels=read(HERE/'working_reference.json')
    assert len({(r['scenario'],r['tf'],r['y']) for r in labels['lines']})==1265
    assert labels['scenarios']==404 and labels['charts']==808
    for r in labels['lines']:
        assert hash_of(TRAINING.parent/r['chart'])==r['chart_sha256']
        if r['price_source']=='explicit_author_price':assert r['working_price']>0
    exact=read(HERE/'decision_clock_levels.json')
    for row in exact['rows']:
        assert row['pre_signal_day']['clock']<=row['D1_snapshot']<=row['decision']
    for c in read(HERE/'primary_sources.json'):source(c['path'],c['sha256'])
    for row in read(HERE/'hourly_reactions.json')['rows']:
        source(row['H1']['file'],row['H1']['sha256'])
        reached=row['first_hour_closed_one_daily_ATR_from_both']
        if reached:assert row['first_hour_of_anchor_extreme']<=reached['open_time']
    for row in read(HERE/'independent_families.json')['controls']:
        for s in row['source_hashes'].values():source(s['file'],s['sha256'])
    # Signals from two setup families may coincide; only distinct level/time/side/price keys are counted.
    cues=read(HERE/'quality_evidence.json')
    seen={(r['at'],r['level'],r['side'],r['price']) for r in cues['new_distinct_signals']}
    assert len(seen)==len(cues['new_distinct_signals'])
    for r in cues['new_distinct_signals']:
        assert all(v['known_by'] is None or v['known_by']>=r['at'] for outcomes in r['outcomes'].values() for v in outcomes.values())
    for pair in cues['catalog'].values():
        assert all(v['first']['last_level_interaction'].get('prior_signals',0)==v['second']['last_level_interaction'].get('prior_signals',0)==0
                   for v in pair['timeline'][0]['families'].values())
    for f in HERE.glob('*.png'):
        with Image.open(f) as image:image.verify()
    for p in HERE.glob('*.py'):ast.parse(p.read_text(encoding='utf-8'))
    links=re.findall(r'\]\(([^)]+)\)',(HERE/'README.md').read_text(encoding='utf-8'))
    assert all((HERE/v).is_file() for v in links if '://' not in v),links
    return dict(verified_unique_source_files=hash_of.cache_info().currsize,chart_occurrences=len(labels['lines']),
                coverage=labels['counts'],readme_links=len(links),LP_public_API_comparisons=lp['public_vs_cached_decisions'],
                ordinary_public_API_comparisons=sum(r['public_checks'] for r in ordinary['episodes']),
                additional_author_entry_controls=len(read(HERE/'independent_families.json')['controls']))

def complete():
    counts=read(HERE/'departure_summary.json')
    assert counts['stats']['clocks']==403
    assert all(v['before']-v['lost']+v['gained']==v['after'] for v in counts['chart_lines'].values())
    recent=read(HERE/'recent_turns.json');assert recent['markets']==28 and recent['received_days']==1988
    early=read(HERE/'early_turns.json');assert len(early['markets'])==5
    for market, refs in early['markets'].items():
        plan = HERE/'early_turns'/(market+'_plan.json')
        replay = HERE/'early_turns'/(market+'_native.json')
        assert digest(plan) == refs['plan_sha256'] and digest(replay) == refs['replay_sha256']
        item = read(plan)['source']
        source((TRAINING.parent/item['source']).relative_to(ROOT), item['source_sha256'])
    other=read(HERE/'earlier_universe.json');seam=read(HERE/'joined_turn_history.json')
    assert other['remaining_unchecked_clocks']==0
    proof_file=HERE/'turn_group_geometry.json'
    proof=read(proof_file)
    assert proof['code_sha256']==digest(HERE/'turn_group_geometry.py')
    assert proof['control']['actual_positive'][0]['price']==107432.6
    from turn_group_geometry import independent_strength
    engine=Path(independent_strength.__file__).parent
    for filename,checksum in proof['implementation_sha256'].items():
        assert digest(engine/filename)==checksum
    for scope in (other,seam):
        phases=scope.get('results',scope.get('phases'))
        assert sum(phases.values())==scope['direct_candidate_checks']+scope['independent_group_certificates']
    inventory=read(HERE/'earlier_universe/inventory.json')
    eligible={v['item']['symbol'] for v in inventory if v['continuous_extension_possible']}
    assert set(other['markets'])==set(seam['markets'])==eligible
    for group,summary,name in [('earlier_universe',other,'markets'),('history_join',seam,'markets')]:
        for market,refs in summary[name].items():
            plan=HERE/group/(market+'_plan.json');native=HERE/group/(market+'_native.json')
            assert digest(plan)==refs['plan'] and digest(native)==refs['native']
            jobs=read(plan)['jobs'];replays=read(native)['rows']
            assert len({r['key'] for r in replays})==len(replays)==len(jobs)
            assert {r['key'] for r in replays}=={j['key'] for j in jobs}
            if jobs:
                record=proof['markets'][group][market]
                assert record['plan_sha256']==digest(plan)
                impossible=set(record['impossible_by_same_group'])
                assert all(r['key'] in impossible and r['proof_sha256']==digest(proof_file) for r in replays
                           if r['phase']=='independent_group_proved_absent')
                assert not any(v['verdict'] for r in replays if r['key'] in impossible for v in r['target_or_positive_pairs'])
            item=read(plan)['source'];source((TRAINING.parent/item['source']).relative_to(ROOT),item['source_sha256'])
            if group == 'history_join':
                joined = read(TRAINING.parent/item['source'])
                for part in ('earlier', 'later'):
                    ref = joined[part]
                    source((TRAINING.parent/ref['source']).relative_to(ROOT), ref['source_sha256'])
                earlier = read(TRAINING.parent/joined['earlier']['source'])['bars'][-364:]
                later = read(TRAINING.parent/joined['later']['source'])['bars'][:364]
                assert joined['bars'] == earlier + later
                assert earlier[-1]['close_time_ms'] == later[0]['open_time_ms']
    for f in (HERE/'earlier_universe').glob('*_verified_suffix.json'):
        for piece in read(f)['verified_parts']:assert digest(HERE/'market'/piece['file'])==piece['sha256']
    tests=read(HERE/'full_tests.json');assert tests['test_count'] and tests['exit_code']==0
    return dict(historical_checked_directly=other['direct_candidate_checks']+seam['direct_candidate_checks']+sum(early['phases'].values()),
                historical_checked_by_group_exclusion=other['independent_group_certificates']+seam['independent_group_certificates'],
                extra_early_dates=other['counts']['clocks'],changed_input_2024_dates=seam['counts']['clocks'],
                passing_tests=tests['test_count'],recent_markets=recent['markets'],recent_days=recent['received_days'],early_counts=early['counts'],
                early_stages=early['phases'],departure=counts['stats'])

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--complete',action='store_true');o=a.parse_args()
    checks=check_inputs()
    if o.complete:checks.update(complete())
    save(HERE/('verification.json' if o.complete else 'input_verification.json'),checks)
    print(checks['verified_unique_source_files'],checks['chart_occurrences'])
