"""Read saved source/score evidence; no detector, selector or market replay."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import math

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in T.parents if (p/'AGENTS.md').exists())
BASE=T/'formation_catalog_20261029'
PREF=T/'author_88560_choice_20261029/source_preferences_v38.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


preferences=read(PREF)
snapshot_path=BASE/'result/snapshot.json'
raw_path=BASE/'result/preselection.json'
snapshot=read(snapshot_path)
raw={r['price']:r for r in read(raw_path)}
audit={r['price']:r for r in snapshot['selection_audit']}
offset=snapshot['breakout_attribution']['working_offset']


def row(price):
    native=raw.get(price,{})
    selected=audit.get(price,{})
    return dict(price=price,raw_present=bool(native),
        raw_origin_local=native.get('bsu_index'),
        origin_global=native['bsu_index']+offset if native else None,
        origin_time=native.get('bsu_time'),
        structural_score=native.get('structure',{}).get('strength_score'),
        working_score=selected.get('strength_score'),decision=selected.get('decision'),
        reasons=selected.get('reasons',[]))


pairs=[]
for source in preferences['preferences']:
    a,b=[row(source[k]['reference_price']) for k in ('preferred','disfavored')]
    available=a['structural_score'] is not None and b['structural_score'] is not None
    active=source.get('strict_pairwise_training_eligible') is True and source.get('pairwise_label')==1
    pairs.append(dict(id=source['id'],status=source['status'],active_strict_pair=active,
        exact_origin_evaluator_eligible=source['exact_origin_learning_eligible'],
        relation_scope=source['relation_scope'],source_ids=source['author_source_ids'],
        preferred=a,disfavored=b,both_exact_raw_scores_available=available,
        structural_order_reversed=(a['structural_score']<b['structural_score'] if available else None),
        working_order_reversed=(a['working_score']<b['working_score'] if available else None)))
save('preference_pairs.json',pairs)

annotations=[]
for field,items in preferences.items():
    if not ((field.startswith('author_') and isinstance(items,list)) or field=='selection_overrides'):
        continue
    for source in items:
        price=source.get('price',source.get('author_price',source.get('reviewed_price',
            source.get('reviewed_level',{}).get('price'))))
        label=source.get('working_selection',source.get('selection_label'))
        actual=row(price) if price is not None else None
        explicit=type(label) is bool or type(label) is int and label in (0,1)
        annotations.append(dict(field=field,id=source.get('id',source.get('source_id')),
            status=source.get('status'),exact_price=price,working_label=label,
            selection_required=source.get('working_selection_required'),
            selection_permitted=source.get('working_selection_permitted'),
            actual=actual,
            binary_selection_matches=(bool(actual and actual['decision']=='kept')==bool(label)
                                      if explicit and price is not None else None),
            nonbinary_annotations_not_converted_to_score_label=True))
save('annotation_inventory.json',annotations)


def features(price):
    a=audit[price];n=raw[price];p=n['structure'];e=a['origin_evidence']
    components=dict(
        best_two_episode_quality=sum(sorted((r['best']['quality'] for r in a['reaction_episodes']),reverse=True)[:2]),
        episode_count_bonus=.4*min(len(a['reaction_episodes']),4),
        precise_contacts=.35*min(p['precise_contact_count'],4),
        mirror=1.0 if p.get('mirror_pair') else 0.0,
        clean_limit=1.0 if p.get('clean_limit_group') else 0.0,
        reinforced_round_origin=1.0 if p.get('reinforced_round_origin') else 0.0,
        inflection=4.0 if a['confirmed_inflection'] else 0.0,
        round_price=.5 if p.get('round_price_context') else 0.0,
        higher_timeframe=1.0 if n['higher_timeframe_confirmed'] else 0.0,
        origin_evidence=e['strength_bonus'],type_confluence=a.get('type_confluence',{}).get('strength_bonus',0),
        interaction_chop_penalty=-4.0*a['interaction_chopping']['fraction'])
    return dict(**row(price),component_scope='existing_level_selection.py formula, no new weights',
        components=components,formula_total=sum(components.values()),
        original_foundation_valid=e['original_foundation_valid'],own_reactions=e['own_reactions'],
        reaction_episodes=a['reaction_episodes'],
        evidence_density=e['density_score'],evidence_arrival=e['arrival_strength_score'],
        evidence_body=e['body_strength_score'],
        held_basis=a.get('independent_held_limit_basis'),held_comparison=a.get('held_boundary_comparison'),
        native_group=e.get('separated_stopping_group'),
        raw_reaction_count=p['strong_reaction_count'],raw_precise_contacts=p['precise_contact_count'],
        raw_contact_count=p['contact_count'],raw_channels=len(p['channels']),
        raw_lifetime_chop_rate=p['lifetime_chop_rate_per_100_bars'])


details={str(price):features(price) for price in (85211.1,86099.0,83774.3,83755.3)}
save('working_score_components.json',details)
comparisons=[
    dict(id='A20261020_85211_DENSE_VS_86099_SPARSE',preferred=row(85211.1),other=row(86099.0),
        source_scope='Direct comparative strength of author area85211 and exact sparse86099; source assigns no unique85211BSU.',
        accepted_native_representative_is_not_new_author_anchor=True,working_score_inverted=True,
        working_selection_correct=True),
    dict(id='A20261019_APR6_EXISTS_WEAK_LOCAL',preferred=row(85211.1),other=row(83774.3),
        source_scope='Explicit positive author area versus weak local working line; exact numerical ranking was not specified.',
        working_score_inverted=True,working_selection_correct=True),
    dict(id='A20261019_DEC1_LP_TAIL_SINGLE_MOVE_INSUFFICIENT',preferred=row(85211.1),other=row(83755.3),
        source_scope='Context-bound comparison of held confirmation group versus one reviewed LP-tail move; not a universal prohibition of single bars.',
        working_score_inverted=True,working_selection_correct=True),
    dict(id='A20261028_114710_BOTH_NEIGHBORS',preferred=[row(117896.7),row(111968.0)],other=row(114710.0),
        source_scope='Proximity/exclusion versus both boundaries, not an explicitly supplied scalar-strength ordering.',
        working_score_inverted_with_upper_only=True,strict_strength_failure_inferred=False,
        working_selection_correct=True)]
save('source_comparisons_outside_exact_pairs.json',comparisons)

source_ids=['A20261020_CONTACT_DENSITY_AND_NEIGHBORS','A20261019_APR5_DEC1_LIMIT_STRENGTH',
            'A20261019_APR6_EXISTS_WEAK_LOCAL','A20261020_BREAKOUT_NOT_LOWER_WICK_STRENGTH',
            'A20261014_AUG23_NO_STOP']
sources=[];quotes=[]
for sid in source_ids:
    binding=preferences['sources'][sid];path=ROOT/binding['path'];value=read(path)
    assert sha(path)==binding['sha256']
    sources.append(path)
    quotes.append(dict(id=sid,path=binding['path'],sha256=sha(path),
        verbatim=value.get('verbatim',value.get('exact_user_answer',value.get('exact_text')))))
primary=next((ROOT/'knowledge/catalog/lectures').glob('c7ad*/source_unit-0001.md'))
primary_lines=primary.read_text(encoding='utf-8-sig').splitlines()
quotes.extend(dict(id='primary_limit_relative_strength',path=primary.relative_to(ROOT).as_posix(),
    line=i,verbatim=primary_lines[i-1]) for i in (663,669,683,697))
save('source_quotes.json',quotes)

legacy_path=BASE/'legacy_author_evaluation.json'
combined_path=BASE/'combined_author_evaluation.json'
target_path=BASE/'author_reviewed_working_targets.json'
legacy,combined,targets=read(legacy_path),read(combined_path),read(target_path)
eligible=[r for r in pairs if r['active_strict_pair']]
available=[r for r in eligible if r['both_exact_raw_scores_available']]
raw_reversed=[r['id'] for r in available if r['structural_order_reversed']]
work_reversed=[r['id'] for r in available if r['working_order_reversed']]
direct_labels=[r for r in annotations if r['binary_selection_matches'] is not None]
extra=set(r['price'] for r in audit.values() if r['decision']=='kept')-{r['price'] for r in targets['targets']}
checks=dict(all_24_preferences_accounted=len(pairs)==24,
    all_current_top_level_author_annotation_lists_accounted=
        len(annotations)==sum(len(v) for k,v in preferences.items() if
        (k.startswith('author_') and isinstance(v,list)) or k=='selection_overrides'),
    four_raw_structural_inversions=len(raw_reversed)==4,
    no_working_score_inversion_in_available_strict_pairs=work_reversed==[],
    current_explicit_numeric_working_labels_match=all(r['binary_selection_matches'] for r in direct_labels),
    existing_v38_evaluation_passes=legacy['passes_all_author_constraints'],
    role_strength_not_claimed_by_existing_evaluator=legacy['role_strength_annotations_evaluated'] is False,
    source_density_comparison_has_inverse_working_score=audit[85211.1]['strength_score']<audit[86099.0]['strength_score'],
    held_relation_keeps_author_group=audit[86099.0]['held_boundary_comparison']['preferred']==85211.1
                                   and audit[85211.1]['decision']=='kept',
    all_four_working_decompositions_match=all(math.isclose(r['formula_total'],r['working_score'],rel_tol=1e-12) for r in details.values()),
    Apr20_and_Dec1_positive_episodes_still_exported=[r['best']['index'] for r in audit[83774.3]['reaction_episodes']]==[180,405],
    bounded_breakout_screen_has_neither_reviewed_episode=not any(r['origin_index'] in (180,405) for r in snapshot['breakout_attribution']['screened']),
    all_18_reviewed_context_targets_selected=all(audit.get(r['price'],{}).get('decision')=='kept' for r in targets['targets']),
    one_unlabelled_native_extra_not_automatic_author_approval=extra=={90025.0},
    catalog_current_historical_coverage_separate_and_complete=combined['passes_all_author_constraints'])
paths=[PREF,snapshot_path,raw_path,legacy_path,combined_path,target_path,primary,*sources,
       BASE/'candidate/engine/level_structure.py',BASE/'candidate/engine/level_selection.py',
       BASE/'candidate/engine/held_boundary_priority.py',BASE/'candidate/engine/level_discovery.py',
       BASE/'candidate/engine/breakout_attribution.py',Path(__file__)]
paths.extend(OUT/name for name in ['preference_pairs.json','annotation_inventory.json','working_score_components.json',
                                 'source_comparisons_outside_exact_pairs.json','source_quotes.json'])
report=dict(schema='source_scoped_comparative_strength_audit_v1',all_checks_passed=all(checks.values()),checks=checks,
    source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in paths},
    counts=dict(preference_rows=len(pairs),strict_source_pairs=len(eligible),both_exact_raw_scores_available=len(available),
        raw_structural_inversions=len(raw_reversed),working_score_inversions_in_strict_pairs=len(work_reversed),
        annotation_rows=len(annotations),current_binary_price_labels=len(direct_labels)),
    raw_inversion_ids=raw_reversed,
    interpretation='Raw structure.strength_score and selection_audit.strength_score are different measures. Four raw inversions do not demonstrate a wrong working choice; all comparable strict-pair working scores and labels are ordered correctly.',
    remaining_mechanisms=[
        dict(id='held_group_vs_sparse_late_reaction',source_id='A20261020_85211_DENSE_VS_86099_SPARSE',
            finding='85211 represented by native85211.1 scores4.624151857 below86099=7.394785260. The dense held group has no fast reaction episode, despite independent ordinary held departure1.710021786ATR;86099 receives one Dec2-Dec3 episode2.902392421 plus later-contact arrival/body bonus3.225726173 with original_foundation_valid=false. The existing held-boundary relation fixes selection independently of scalar score.',
            safe_next_step='Keep selection and current weights; add source-scoped comparative evaluation for the author area/group versus sparse mirrors and expose the existing relation separately from numeric score. Do not invent a minimum contact count or maximum gap.'),
        dict(id='source_rejected_reaction_attribution_still_positive',source_ids=['A20261020_BREAKOUT_NOT_LOWER_WICK_STRENGTH','A20261019_APR5_DEC1_LIMIT_STRENGTH'],
            finding='83774 still receives Apr20-Apr22 quality4 from5.149195447ATR and Dec1-Dec3 quality4 from4.026750643ATR; entry_gain_excluded_atr=0 on both, and the source explicitly rejects these as sufficient independent strength. Its own original foundation remains false; salience rejects it.83755 retains Dec1 quality4/4.034707158ATR and original_foundation_valid=true, while same-area comparison currently removes it.',
            safe_next_step='Bounded causal attribution diagnostic for these already-answered episodes, preserving proved independent reactions and all accepted groups. Require a separately causal historical parent/area proof; never backdate the November85211.1 endpoint into April, globally veto foreign LPs, or assign the whole move to a neighbor by label.')],
    scope_limits=[
        'No unhandled current binary working-selection failure found among the reviewed v38 fields; this is not completion of the385-record corpus.',
        'The source-density comparison is area/group-scoped, not a new author-assigned exact85211.1 BSU or universal numeric ranking rule.',
        '114710 versus both neighbors is a proximity/relation decision; its score exceeding117896.7 alone is not newly labeled a strict strength failure.',
        'Old59081 keep_visible is superseded for current working selection by the later one-ATR removal; historical existence remains.',
        '89828 working target was withdrawn;90025 is an unlabelled extra, not a new positive/negative author decision.',
        '79423 is proved catalog-only; absent native scalar/working selection is not treated as failure or a request to waive chop.',
        '62240 source area may be represented by its independently verified current group; no nearby-label transfer or invented exact score is used.',
        'Unknown/inferred/superseded preference pairs remain diagnostic only.',
        'No runtime, candidate, state, weights, thresholds, labels or author questions changed; no market/discovery replay.'])
save('report.json',report)
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],counts=report['counts'],
                     failed=[k for k,v in checks.items() if not v],report_sha256=sha(OUT/'report.json'))))
if not report['all_checks_passed']:
    raise SystemExit(1)
