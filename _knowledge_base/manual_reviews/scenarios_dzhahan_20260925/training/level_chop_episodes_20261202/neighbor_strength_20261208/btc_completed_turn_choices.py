"""Compare both D1 selectors on every dated BTC author-preference observation."""
from collections import Counter
from pathlib import Path

from archived_line_rejections import current_sets
from candidate_validation import HERE, digest, read
from combined_daily_validation import algorithm
from current_BTC_pair_choices import state, verified_quiet_panel
from december_selection import publish_record


def compare():
    observations = HERE / 'BTC_pair_origin_decisions.json'
    queue_file = HERE / 'dated_turn_panel_queue.json'
    original = read(observations)
    queue = read(queue_file)['dates']
    quiet = verified_quiet_panel()
    versions = {name: algorithm(name)[1] for name in ('trial', 'visits', 'confirmed_returns')}
    clocks = {}
    selected = {}
    for key in sorted({item['key'] for item in original['rows']}):
        previous = current_sets(key, quiet, versions)['working']
        proof = HERE / 'dated_turn_transfer' / (key + '.json')
        if proof.is_file():
            native = read(proof)
            assert native['configuration']['algorithm'] == versions['confirmed_returns']
            following = set(native['working'])
            assert sorted(following - previous) == native['changes']['working_added']
            assert sorted(previous - following) == native['changes']['working_removed']
            clocks[key] = dict(method='native', receipt=digest(proof))
        else:
            assert queue[key]['status'] in {'no_geometric_witness', 'no_matching_origin_in_verified_audit'}
            following = previous
            clocks[key] = dict(method=queue[key]['status'])
        selected[key] = previous, following

    pairs = set()
    changed = []
    transitions = Counter()
    direct_baseline = set()
    for item in original['rows']:
        key, pair = item['key'], item['pair']
        preferred, other = item['prices']
        previous, following = selected[key]
        before, after = state(previous, preferred, other), state(following, preferred, other)
        assert before == item['outcome'] and (key, pair) not in pairs
        pairs.add((key, pair))
        transitions[before + ' -> ' + after] += 1
        if before != after:
            changed.append(dict(key=key, pair=pair, prices=item['prices'], before=before, after=after))
        if item['direct_competitor']:
            direct_baseline.add(pair)
    assert len(clocks) == original['eligible_clocks'] and len(pairs) == original['counts']['observations']
    result = dict(clocks=clocks, distinct_pairs=len({p for _,p in pairs}), pair_dates=len(pairs),
                  transitions=transitions, changes=changed, direct_baseline_pairs=sorted(direct_baseline),
                  files={f.name:digest(f) for f in (observations,queue_file,Path(__file__))},
                  scope='Historical author preference reproduced in the D1 working set, including prices outside the original view. Repeated dates share the same author judgement.')
    publish_record(HERE / 'BTC_all_dated_turn_choices.json', result)
    print(len(clocks), transitions, len(changed), sorted(direct_baseline), flush=True)


if __name__ == '__main__':
    compare()
