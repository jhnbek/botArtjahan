"""Measure origin reaction credit on closed prefixes around the first own LP."""
import json
from run_review import OUT, T, Bar, DiscoveryParams
from candidate.engine.independent_strength import IndependentStrengthComparator
from candidate.engine.level_discovery import Level


def main():
    replay = T/'Dec25_replay_20261127/selection/trial'
    def read(name):
        return json.loads((replay/name).read_text(encoding='utf-8'))
    snapshot = read('snapshot.json')
    bars = [Bar(**b) for b in read('selector_context.json')['bars']]
    params = DiscoveryParams()
    calculator = IndependentStrengthComparator()
    hits = []
    for row in snapshot['selection_audit']:
        own = row.get('independent_strength') or {}
        start = row['bsu_index']
        for episode in own.get('reaction_episodes', []):
            best = episode['best']
            if best['index'] != start or best['stopping_context'].get('basis') != 'rejection_tail':
                continue
            end = best.get('reaction_end_index', best['known_index'])
            lp = [e for e in own['profile']['events'] if e['role'].startswith('false_breakout')
                  and e.get('entry_context_only') and min(e['indices']) > start and e['known_index'] <= end]
            if not lp:
                continue
            first = min(lp, key=lambda e: e['known_index'])
            subject = Level(row['price'], start, row['bsu_time'], 'support' if best['kind']=='L' else 'resistance')
            observations = []
            for idx in range(min(first['indices'])-1, end+1):
                prefix = bars[:idx+1]
                result = calculator.calculate(prefix, subject, params, as_of_ms=prefix[-1].open_time+86400000)
                event = next((e for e in result['reaction_episodes'] if e['best']['index']==start), None)
                role = next((e['role'] for e in result['profile']['events']
                             if e['index']==first['index'] and e['known_index']<=idx), None)
                observations.append(dict(through=idx, available_after_ms=prefix[-1].open_time+86400000,
                     origin_reaction=bool(event), distance_ATR=event['best']['distance_atr'] if event else None,
                     end_role_at_first_LP_bar=role))
            hits.append(dict(price=row['price'], origin_index=start, date=row['bsu_time'][:10], first_LP=first['indices'],
                      first_LP_known=first['known_index'], best_end=end, native_working=row['decision']=='kept',
                      native_turn=row['confirmed_inflection'], observations=observations))
    subject = next(x for x in hits if x['price']==91151.)
    aug = next(a for a in snapshot['selection_audit'] if a['price']==107432.6)
    results = dict(scope='Own rejection-tail origin episodes on the December 25 selection audit. Prefixes use ordinary own OHLC evidence only. Intraday path and actual trade results were not evaluated.',
        raw_count=len(snapshot['selection_audit']),
        own_views=sum(bool(r.get('independent_strength')) for r in snapshot['selection_audit']),
        matched_episodes=hits, January_old_origin_seen_before_LP=subject['observations'][0]['origin_reaction'],
        August29=dict(native_confirmed_turn=aug['confirmed_inflection'], native_decision=aug['decision'],
                      own_episode_origins=[e['best']['index'] for e in aug['independent_strength']['reaction_episodes']]),
        changes_live_selection=False)
    assert not results['January_old_origin_seen_before_LP']
    assert any(o['origin_reaction'] and o['through']>subject['first_LP_known'] for o in subject['observations'])
    assert results['August29']['native_confirmed_turn'] and aug['bsu_index'] not in results['August29']['own_episode_origins']
    assert any(x['native_working'] and x['native_turn'] for x in hits)
    (OUT/'origin_credit.json').write_text(json.dumps(results, indent=2)+'\n',encoding='utf-8')
    print('Matched',len(hits),'episodes. January 9 first qualified at index',
          next(o['through'] for o in subject['observations'] if o['origin_reaction']))

if __name__ == '__main__':
    main()
