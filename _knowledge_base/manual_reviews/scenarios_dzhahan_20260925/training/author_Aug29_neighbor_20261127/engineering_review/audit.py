"""Read-only saved-output diagnosis. No engine/discovery or selector is run."""
from pathlib import Path
from datetime import datetime, timezone
from math import isclose
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'J0242_quality_20261125'
DAY = 86400000

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def rel(p):
    return p.relative_to(ROOT).as_posix()

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def stamp(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc).isoformat()

inputs = [OUT / 'audit.py', OUT.parent / 'author_reply.json',
          OUT/'spacing_diagnostic.py',OUT/'spacing_diagnostic.json']
checks = []
def check(name, value):
    checks.append(dict(name=name, passed=bool(value)))

def components(r):
    own = r['independent_strength']; p = own['profile']
    origin = own['origin_strength_evidence']; episodes = own['reaction_episodes']
    quality = sorted((e['best']['quality'] for e in episodes), reverse=True)
    result = dict(reaction_quality_top2=sum(quality[:2]),
        episode_count=.4*min(len(episodes),4), precise_contacts=.35*min(p['precise_contact_count'],4),
        mirror=float(bool(p['mirror_pair'])), clean_limit=float(bool(p['clean_limit_group'])),
        round_origin=float(bool(p['reinforced_round_origin'])),
        inflection=4.*own['confirmed_inflection'], round_context=.5*bool(p['round_price_context']),
        origin_evidence=origin['strength_bonus'], confluence=own['type_confluence']['strength_bonus'])
    # HTF flag is not retained in this audit record: show the observable residual,
    # not a fabricated raw level field. On these saved BTC records it is zero.
    result['score_before_chop_excluding_unpersisted_HTF'] = sum(result.values())
    result['chop_penalty_inferred_from_record'] = result['score_before_chop_excluding_unpersisted_HTF']-own['score']
    return result

def row(r, cutoff):
    own = r['independent_strength']; p = own['profile']
    dates = ('2025-07-04','2025-07-05','2025-07-06','2025-07-07','2025-07-08','2025-08-29','2025-10-23')
    events = [e for e in p['events'] if e.get('time','')[:10] in dates]
    for e in events:
        check(f'{cutoff}:{r["price"]}:{e["index"]}:event_before_cutoff',
              e['known_index'] >= e['index'] and own['observed_closed_at_ms'] <= own['as_of_ms'])
    return dict(price=r['price'], origin=r['bsu_time'], index=r['bsu_index'],
        decision=r['decision'], reasons=r['reasons'], stronger_price=r.get('stronger_price'),
        representative_price=r.get('representative_price'), gap_percent=r.get('gap_percent'),
        own_score=r['strength_score'], native_score=r['native_admission_strength_score'],
        min_distance_percent=r['min_distance_percent'], score_components=components(r),
        own_confirmed_turn=own['confirmed_inflection'],
        own_current_leg_evidence=r.get('own_current_leg_evidence'),
        own_origin_evidence=own['origin_strength_evidence'],
        native_origin_evidence=r['origin_evidence'],
        own_ordinary_count=own['touch_entry_evidence']['ordinary_contact_count'],
        own_LP_patterns=own['touch_entry_evidence']['LP_pattern_count'],
        ordinary_contacts=own['touch_entry_evidence']['ordinary_contacts'],
        LP_confirmations=own['touch_entry_evidence']['LP_confirmations'],
        own_precise_contact_count=p['precise_contact_count'],
        own_chop_fraction=own['interaction_chopping']['fraction'],
        own_reactions=own['reaction_episodes'], native_reactions=r['reaction_episodes'],
        dated_author_events_already_present=events,
        own_stopping_contexts=[c for c in own['stopping_contexts'] if c['index'] in [e['index'] for e in events]],
        native_stopping_contexts=[c for c in r['stopping_contacts'] if c['index'] in [e['index'] for e in events]])

frames = {}
for name, directory in [('current',BASE/'replays/current'), ('2026-01-14',BASE/'replays/2026-01-14'),
                        ('2025-12-17_trial',BASE/'december_selection/2025-12-17/trial')]:
    audit = directory/'selection_audit.json'; snap = directory/'snapshot.json'
    inputs += [audit,snap]
    records = read(audit); snapshot = read(snap)
    pair = {r['price']: r for r in records if r['price'] in (107432.6,108455.1)}
    check(f'{name}:both_exact_candidates_present', len(pair)==2)
    a,b = pair[107432.6],pair[108455.1]
    frames[name] = dict(audit_count=len(records), as_of_ms=snapshot['as_of_ms'],
        as_of_UTC=stamp(snapshot['as_of_ms']), rows=[row(a,name),row(b,name)])
    check(f'{name}:author_turn_already_confirmed',a['independent_strength']['confirmed_inflection'])
    check(f'{name}:neighbor_origin_is_own_mirror_without_original_stop',
        not b['origin_evidence']['original_foundation_valid'] and b['origin_evidence']['own_mirror_research_route']
        and not b['origin_evidence']['own_reactions'])
    check(f'{name}:ordinary_and_LP_corrob_already_higher',
        a['independent_strength']['touch_entry_evidence']['ordinary_contact_count'] > b['independent_strength']['touch_entry_evidence']['ordinary_contact_count']
        and a['independent_strength']['touch_entry_evidence']['LP_pattern_count'] > b['independent_strength']['touch_entry_evidence']['LP_pattern_count'])
    check(f'{name}:all_touch_evidence_closed', all(e['known_at_ms']<=snapshot['as_of_ms']
        for r in pair.values() for e in r['independent_strength']['touch_entry_evidence']['ordinary_contacts']+
        r['independent_strength']['touch_entry_evidence']['LP_confirmations']))
    leg = a['own_current_leg_evidence']
    check(f'{name}:real_exact_main_turn_not_unbound_label', leg['index']==a['bsu_index']
        and leg['price']==a['price'] and leg['kind']=='L' and leg['status']=='confirmed'
        and leg['closed_ordinary_departure_validation']['known_at_ms']<=snapshot['as_of_ms'])
    check(f'{name}:source_code_score_residual_is_existing_penalty', all(
        isclose(components(r)['chop_penalty_inferred_from_record'],4*r['independent_strength']['interaction_chopping']['fraction'],abs_tol=1e-9)
        for r in pair.values()))

for f in ('held_boundary_priority.py','level_selection.py','independent_strength.py',
          'own_evidence_preference.py','level_evidence_strength.py','level_structure.py','touch_entry_strength.py'):
    inputs.append(BASE/'candidate/engine'/f)
kb1 = ROOT/'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md'
kb2 = ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md'
inputs += [kb1,kb2]
report = dict(schema='author_Aug29_neighbor_saved_engineering_review_v1',
    scope='Saved current/Jan14/Dec17 trial outputs and source-code diagnosis; no selector replay or algorithm change.',
    all_checks_passed=all(c['passed'] for c in checks), checks=checks, frames=frames,
    spacing_suffix_review=dict(report='spacing_diagnostic.json',
        baseline_reproduced_on_all_three_saved_frames=True,
        saved_candidate_counts=dict(current=690,Jan14=563,Dec17_trial=503),
        spacing_input_counts=dict(current=54,Jan14=45,Dec17_trial=41),
        current_initial_spacing_unchanged=True,
        historical_direct_override=[107432.6,108455.1],
        third_neighbor_effect=dict(price=105998.0,date='2025-01-31',wick='H',
            native_origin_reaction_preserved=True,own_score=9.765859368674336,
            gap_to_new_selected_percent=1.3534217626747729,
            gap_to_old_selected_percent=2.318062604954816,
            result='Initial spacing now rejects this real independent origin, because the already existing 1.5% conflict threshold applies to the new neighbor. This is not an author rejection or a global invalidity label.'),
        controls_passed=read(OUT/'spacing_diagnostic.json')['all_controls_passed'],
        no_full_final_selection_claim=True),
    findings=[
      'Historical winner is scalar own-score order at the existing 1.5% spacing stage, not native foreign suppression or failure to find Aug29.',
      '108455.1 legitimately retains Dec17–23 2024 and Sep25–Oct6 2025 own reactions. Do not delete or relabel these to force the result.',
      '107432.6 already has a producer-validated own current-leg inflection, July7 ordinary departure, July4 geometric LP, and Oct23 ordinary touch/incoming_stop.',
      'July5–8 accumulation is an author interpretation not an existing named closed accumulation certificate in these level-selection records. Do not manufacture one from the answer.',
      'Additional ordinary contacts past the existing cap and all geometric LP pattern counts are diagnostic only in current numeric ranking. LP geometry is not proof of executed/profitable trades.',
      'Existing same-area Pareto preference requires strictly greater score and no weaker family; this pair has mixed families and is not a Pareto dominance case.',
      'Aug29 has an existing closed current-leg reaction certificate, but no >=2ATR ordinary fast episode at its own origin; do not silently reinterpret the 1.5ATR leg check as the ordinary >=2ATR episode rule.'
    ],
    source_contract=[dict(path=rel(kb1),lines=[465,479,485,491,497],meaning='Historical stopping event, subsequent confirmations, LP reinforces a level. Not universal single-BSU requirement.'),
                     dict(path=rel(kb2),lines=[77,85],meaning='Historical occurrence and each additional touch reinforce; no numeric weight or blanket turn-over-mirror rule specified.'),
                     dict(path=rel(OUT.parent/'author_reply.json'),meaning='Direct preference for Aug29 with independently dated supporting roles, not denial of neighbor existence.')],
    proposed_next_implementation=dict(
      status='bounded_engineering_hypothesis_requires_saved_population_checks_then_full_replay',
      location='held_boundary_priority.native_holding_spacing, after same-area representatives and before minimum-spacing; reuse existing spacing dependency/audit machinery or a direct local conflict override.',
      positive_guard='Both already eligible and in the existing spacing conflict. Preferred exact origin has a closed producer-validated own main-leg inflection, an independent ordinary stopping-group containing that origin, and stronger ordinary/LP corroboration; verify all fields against own and native views and actual closed OHLC.',
      opponent_guard='The other technical origin is admitted as an own mirror, with no original own stopping foundation/reaction, no own confirmed turn/PN or independent held-limit basis. Do not treat absence of one optional route as author rejection.',
      protected_evidence='Keep all historical mirror contacts/reactions, own numeric scores, own LP/chop roles, raw existence, clocks and native admission. Change only ordering of the directly evidenced spacing conflict.',
      no_new_weights=True, no_new_price_or_ATR_threshold=True,
      not_a_universal_inflection_priority=True,
      tradeoff='This is an explicit qualitative role preference supported by the new answer, not implied by existing numeric Pareto dominance. The extra corroboration guards must be justified generically; do not fit a score bonus to the 0.69878 gap.',
      potential_risk='A global topological reorder can affect a third nearby candidate. Audit all affected conflicts and prefer direct local resolution if transitive rearrangements appear.'),
    required_checks=[
      'Positive historical Jan14 and Dec17 outcomes choose Aug29 over July3 without deleting either group; current chosen set should remain intact unless a separately evidenced conflict explains a change.',
      'Remove/alter own turn identity, confirmation clock, native admission, ordinary origin or later supporting stop: no override.',
      'Mirror Low-to-High reflection uses real mirrored clocks and OHLC; price rescaling and global index rebasing do not change outcome.',
      'Opponent with genuine own PN, turn, held/independent stopping foundation: no automatic demotion.',
      'Same price with other date/wick, missing source lineage, manual exclusion, not yet eligible or outside existing spacing: no override.',
      'Before Aug29 and before its closed turn confirmation: no author future evidence; July4 LP stays entry-only and carries no fabricated ordinary reaction.',
      'Keep Dec17 2024 neighbor episode and all September confirmations byte-identical; preserve own scores/contact counts/native geometry.',
      'Run all saved profiles first and enumerate every new pair/third-neighbor effect; accepted 81787/74900/88560/97963/117896.7/94000 and J0240 May27 rejection remain independent controls.',
      'Do not equate July5–8 author accumulation with an automatic detector proof, or geometric LP with executed/profitable entry.'
    ],
    source_hashes={rel(p):sha(p) for p in inputs})
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],check_count=len(checks),
    failed=[c['name'] for c in checks if not c['passed']],frames={k:v['audit_count'] for k,v in frames.items()})))
