"""Check what is lost when nearby price candidates are scored only on common contacts."""
from collections import Counter, defaultdict
from frames import HERE, load_frames, read, save
from price_check import contact_keys, rebound_keys


def compare_sets(native, candidate, extract):
    left, right = extract(native), extract(candidate)
    return dict(native=len(left), candidate=len(right), lost=sorted(left-right), added=sorted(right-left))


def choose(suggestions):
    owners = Counter(p for alternatives in suggestions.values() for p in alternatives)
    return {k: next(iter(v)) for k, v in suggestions.items() if len(v)==1 and owners[next(iter(v))]==1}


def run(frames, destination=HERE):
    base = read(destination / 'price_comparisons.json')
    indices = {f['tag']: {r['price']:r for r in f['rows']} for f in frames}
    candidates = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    details = []
    for pair in base['comparisons']:
        for observation in pair['observations']:
            tag = observation['frame']
            native, new = pair['native'], pair['candidate']
            if observation['preferred'] != new:
                continue
            rows = indices[tag]
            contacts = compare_sets(rows[native], rows[new], contact_keys)
            rebounds = compare_sets(rows[native], rows[new], rebound_keys)
            keep = dict(original=True, contact_count=contacts['candidate']>=contacts['native'],
                        retain_rebound_dates=not rebounds['lost'])
            for rule, ok in keep.items():
                if ok:
                    candidates[tag][rule][native].add(new)
            details.append(dict(frame=tag, native=native, candidate=new, contacts=contacts, rebounds=rebounds,
                                native_reasons=rows[native]['reasons'], candidate_reasons=rows[new]['reasons'], eligible=keep))
    result = []
    for f in base['frames']:
        moves = {}
        for rule in ('original','contact_count','retain_rebound_dates'):
            m = choose(candidates[f['frame']][rule])
            trial = (set(f['native'])-m.keys()) | set(m.values())
            assert len(trial) == len(f['native'])
            moves[rule] = [dict(native=k,trial=v) for k,v in sorted(m.items())]
        assert moves['original'] == f['proposed_replacements']
        result.append(dict(frame=f['frame'],cutoff=f['cutoff'],moves=moves))
    report = dict(cases=base['unique_geometry_pairs'],observations=base['pair_observations'],
        method='Evaluate two additional guards on each eligible pair before resolving any ambiguity. '
               'Counts concern independent line histories of ordinary contacts and validated reaction episodes. '
               'Alternative checks designed after inspecting the WLD and BTC examples, not held-out validation.',
        frames=result,candidates_with_initial_pairwise_preference=details)
    save(destination/'coverage.json',report)
    for f in result: print(f)
    return report


if __name__=='__main__':
    run(load_frames())
