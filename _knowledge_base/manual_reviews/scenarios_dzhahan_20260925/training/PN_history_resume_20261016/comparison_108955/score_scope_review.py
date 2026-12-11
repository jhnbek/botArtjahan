"""Record score evidence and a negative control; do not tune the selector."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import OUT, ROOT, read, sha, write


def main():
    facts = read(OUT/'comparison_108955/chart_facts.json')
    targets = {row['price']: row for row in facts['targets']}
    june, august = [targets[p]['current_selection'] for p in [108955.5, 107432.6]]
    june_arrival = next(c['arrival_atr'] for c in june['stopping_contacts'] if c['index'] == 237)
    august_arrival = next(c['arrival_atr'] for c in august['stopping_contacts'] if c['index'] == 311)
    assert june_arrival < 0 and august_arrival < 0
    own = june['origin_evidence']['own_reactions']
    assert own and own[0]['best']['index'] == 237
    assert not june['confirmed_inflection'] and august['confirmed_inflection']
    pre = next(row for row in read(OUT/'mirror_result/preselection.json')
               if row['price'] == 108955.5)
    bindings = {s['path']: s['sha256'] for s in facts['sources'].values()}
    bindings[(OUT/'comparison_108955/chart_facts.json').relative_to(ROOT).as_posix()] = sha(
        OUT/'comparison_108955/chart_facts.json')
    assert all(sha(ROOT/path) == digest for path, digest in bindings.items())
    write('comparison_108955/score_scope_review.json', dict(
        schema='bounded_score_observations_and_counterexample_v1',
        scope='diagnosis_only_no_new_author_label_or_detector',
        completed_by='root', algorithm_changed=False, source_bindings=bindings,
        current_scores=dict(June16=june['strength_score'], August29=august['strength_score']),
        own_reaction=own,
        later_reaction=[e for e in june['reaction_episodes'] if e['best']['index'] == 340],
        negative_arrival_counterexample=dict(June16=june_arrival, August29=august_arrival,
            blanket_negative_arrival_veto_is_not_supported=True,
            reason='The existing short close-based measure is negative for both compared origins.'),
        current_origin_roles=dict(June16_confirmed_inflection=False, August29_confirmed_inflection=True),
        profile_channels_local_window_indices=pre['structure'].get('channels', []),
        selection_channel_context=june.get('channel_context'),
        selection_later_channel_confirmation_context=june.get('later_channel_confirmation_context'),
        selection_channel_origin_attribution=june.get('channel_origin_attribution'),
        primary_KB_context=facts['primary_KB_context'],
        confirmed_source_limits=[
            'J50 rejects the exact June16 origin in inflection review mode.',
            'J200 is a distinct September27 origin and is not a June16 author note.',
            'Local-channel classification does not by itself authorize rejecting every local level.',
            'A numerical score is an engineering ranking, not an author-confirmed stronger-level label.'
        ],
        next_work=[
            'Resolve the sent scope question about later mirror evidence versus the August29 main origin.',
            'Trace structural channel attribution using actual main movement boundaries, not negative arrival alone.',
            'Evaluate a justified general change against all exact pairs and protected origins before promotion.'
        ],
        no_new_general_numeric_threshold=True, no_price_blacklist=True,
        candidate_acceptable_for_promotion=False))
    print('Score evidence and negative control saved; selector unchanged.', flush=True)


if __name__ == '__main__':
    main()
