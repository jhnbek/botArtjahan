"""Source-only audit of touch and false-breakout reinforcement.

No market replay, detector changes, strategy inference or source mutation.
Writes only report.json in this new source_review directory.
"""
from pathlib import Path
import hashlib
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge/catalog').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
sources = {}


def load(path, parsed=True):
    raw = path.read_bytes()
    sources[path.relative_to(ROOT).as_posix()] = hashlib.sha256(raw).hexdigest()
    value = raw.decode('utf-8-sig')
    return json.loads(value) if parsed else value.splitlines()


def quote_fields(value, pointer=''):
    """Preserve exact source wording and pointers, without retyping Russian."""
    result = []
    if isinstance(value, dict):
        for k, v in value.items():
            p = pointer + '/' + str(k)
            if isinstance(v, str) and any(s in k.lower() for s in ('verbatim', 'quote', 'exact_text', 'answer')):
                result.append({'json_pointer': p, 'quote': v})
            elif isinstance(v, (dict, list)):
                result.extend(quote_fields(v, p))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            result.extend(quote_fields(v, pointer + '/' + str(i)))
    return result


def main():
    current_path = STAGE / 'author_answers.json'
    current = load(current_path)
    entry_path = STAGE / 'lp_entry_confirmation.json'
    entry = load(entry_path)
    prefs_path = STAGE / 'source_preferences_v41.json'
    prefs = load(prefs_path)
    mirror_path = T / 'author_71805_mirror_20261023/author_reply.json'
    mirror = load(mirror_path)
    supervision = load(T / 'author_71805_mirror_20261023/group_supervision.json')
    assessment_path = T / 'author_71805_mirror_20261023/group_assessment.json'
    assessment = load(assessment_path)
    verification_path = T / 'author_71805_mirror_20261023/confirmation_evidence/verification.json'
    verification = load(verification_path)
    independent_path = T / 'author_74900_quality_20261120/author_independent_strength.json'
    independent = load(independent_path)
    quality_path = T / 'author_74900_quality_20261120/author_instruction.json'
    quality = load(quality_path)
    local_path = T / 'author_116123_rejection_20261120/local_status_reply.json'
    local = load(local_path)
    chop_path = T / 'author_neighbor_chop_20261029/author_reply.json'
    chop = load(chop_path)
    period_path = T / 'author_neighbor_chop_20261029/period_confirmation.json'
    period = load(period_path)

    passage_specs = [
        ('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
         [79,87,95], 'Every additional contact at the same level reinforces it, regardless of the initial level type. This is a qualitative positive direction, not equal weight or a complete ranking formula.'),
        ('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',
         [493,499], 'Repeated contacts at the same price support a limit and strengthen an existing level. The passage supplies no universal counting window, fixed increment or automatic trade permission.'),
        ('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md',
         [65,71,77], 'Additional contacts and LP can change the relative quality of a mirror. The initial type hierarchy is not an immutable PN-over-every-group priority.'),
        ('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
         [557,563,579,587,593,603,609], 'Return after a false breakout, trading at a level, an actual stopped movement and clear strikes are distinct strengthening evidence. Stronger historical evidence is explicitly separated from immediate tradeability.'),
        ('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
         [123,129,135,143,149], 'Repeated through-piercing is not automatically a series of clear D1 confirmations. The lecture distinguishes level existence, current D1 confirmation and entry context; it does not erase the mirror merely because D1 is difficult to trade.'),
        ('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',
         [27,35,41,57,65], 'Underreaches and short false breakouts with a return can confirm the placement of an existing line. Confirmation and strengthening overlap but are not identical concepts or uniform scalar weights.'),
        ('00d0ea8bc60358b36eb8de36292e2cbfceac930309dd3fce34267774d0846d02/source_unit-0002.md',
         [615,621], 'The LP already confirmed and strengthened the level, while the subsequent outcome is not yet known. Generic geometric validation does not require measured trade profit; it also does not prove that every LP is a successful entry.'),
        ('012cef9f72cc8aa7b7279d8feafdee46645fda1f0b752fbde79a742651fc0920/source_unit-0001.md',
         [559,565,571,577,585], 'In this specific sequence, the false-breakout bar confirms the preceding line instead of becoming a new level at its own extreme. No universal ban on separately justified LP-tail levels follows.'),
        ('59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md',
         [275,281,287], 'Later independent contacts may justify a formerly isolated LP-tail coordinate; fresh holding can confirm a level after old chop. Preserve this exception and do not backdate the later proof.'),
    ]
    primary = []
    for relative, numbers, scope in passage_specs:
        path = ROOT / 'knowledge/catalog/lectures' / relative
        lines = load(path, False)
        primary.append({'path': path.relative_to(ROOT).as_posix(), 'scope': scope,
                        'passages': [{'line': n, 'quote': lines[n-1]} for n in numbers]})

    lp = next(x for x in assessment['confirmations'] if x['author_role'] == 'successful_false_breakout_validation')
    lp_observation = lp['observed'][0]
    group = assessment['formation']
    ordinary = next(x for x in assessment['confirmations'] if x['author_role'] == 'ordinary_level_reinforcement')
    current_quotes = quote_fields(current)
    # Current schemas belong to root. Review exact source pointers rather than
    # assuming a particular nested preference layout.
    pref_mentions = []
    def walk(value, pointer=''):
        if isinstance(value, dict):
            if any(value.get(k) in (114061.7,114710.0) for k in ('price','preferred_price','disfavored_price')):
                pref_mentions.append({'json_pointer': pointer, 'record': value})
            for k,v in value.items():
                if isinstance(v,(dict,list)): walk(v,pointer+'/'+str(k))
        elif isinstance(value,list):
            for i,v in enumerate(value):walk(v,pointer+'/'+str(i))
    walk(prefs)
    active_overrides = {r['price']: r for r in prefs['selection_overrides']}
    local114710 = next(r for r in prefs['author_optional_working_level_reviews'] if r['price'] == 114710.0)
    checks = {
        'new_direct_source_has_preserved_wording': bool(current_quotes),
        'latest_LP_confirmation_is_opportunity_not_profit': entry['LP_is_entry_opportunity_confirmation'] is True and entry['profitable_trade_outcome_or_win_rate_provided'] is False,
        'latest_LP_confirmation_has_no_numeric_or_ordinary_reaction_override': entry['numeric_weight_provided'] is False and entry['ordinary_reaction_credit_or_new_LP_tail_origin_authorized'] is False,
        'v41_contains_reviewed_local_pair': bool(pref_mentions),
        'v41_preserves_two_working_exclusions_without_existence_deletion': all(active_overrides[p]['selection_label'] == 0 and active_overrides[p]['foundation_existence_label'] is None for p in (116123.0,114061.7)),
        'v41_114710_remains_optional_local': local114710['working_selection_permitted'] is True and local114710['working_selection_required'] is False and local114710['usage_role'] == 'local',
        'source_71805_does_not_require_unique_origin': supervision['single_origin_required'] is False and supervision['designated_author_origin'] is None,
        'source_71805_pair_sufficient_before_later_LP': supervision['formation_sufficient_for_existence'] is True and group['known_index'] == 504 and lp_observation['index'] == 519,
        'March23_is_separate_ordinary_confirmation': ordinary['observed'][0]['type'] == 'ordinary_confirmation' and ordinary['observed'][0]['native_confirms_level'] is True,
        'March25_remains_LP_and_not_ordinary': lp_observation['type'] == 'existing_level_false_breakout_validation' and lp_observation['native_role'] == 'false_breakout' and lp_observation['native_confirms_level'] is False and lp_observation['native_entry_context_only'] is True,
        'LP_no_new_BSU_ordinary_vote_or_scalar_in_old_typed_observer': lp_observation['new_BSU_assigned'] is False and lp_observation['ordinary_structural_vote_added'] is False and lp_observation['numeric_strength_bonus'] is None,
        'geometric_LP_clock_is_its_own_return_close': lp_observation['known_index'] == 519 and lp_observation['known_at_ms'] == 1774483200000,
        'success_is_author_annotation_not_backtest': lp['successful_trade_author_label'] is True and lp['successful_trade_automatically_computed'] is False and lp_observation['successful_trade'] is None,
        'historical_producer_guards_verified': verification['all_checks_passed'] is True and verification['checks']['LP2_not_known_before_return_close'] is True and verification['checks']['duplicate_observations_deduplicated'] is True,
        'independent_strength_rule_preserves_own_roles': independent['native_own_LP_chop_geometry_preserved'] is True and independent['foreign_line_roles_must_not_suppress_own_confirmations'] is True,
        'LP_confirmation_does_not_authorize_automatic_entry': local['automatic_entry_authorized'] is False and local['numerical_entry_quality_rule_provided'] is False,
        'historical_noise_refusal_does_not_delete_geometric_existence': chop['working_exclusion']['geometric_existence_rejected'] is False,
        'primary_sources_are_actual_lecture_transcripts': all('/lectures/' in p['path'] and p['passages'] for p in primary),
    }
    report = {
        'schema': 'touch_LP_entry_quality_source_scope_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks,
        'scope': 'Bounded primary-KB and preserved-author audit. No numerical weights, trading strategy, detector, market identity or old files are changed.',
        'current_author_source': {'path': current_path.relative_to(ROOT).as_posix(), 'quotes': current_quotes},
        'latest_LP_entry_confirmation': {'path': entry_path.relative_to(ROOT).as_posix(),
                                         'json_pointer': '/verbatim', 'quote': entry['verbatim'],
                                         'meaning': 'An LP confirms that the level offered an entry opportunity. More such opportunities are positive comparative evidence. This does not report trade profit or win rate.'},
        'v41_relevant_records': pref_mentions,
        'primary_evidence': primary,
        'author_evidence': [
            {'path': mirror_path.relative_to(ROOT).as_posix(), 'json_pointer': '/quote', 'quote': mirror['quote'],
             'meaning': 'A mirror group exists without a unique strong origin; March 23 reinforces it and the successful March 25 LP is further validation.'},
            {'path': independent_path.relative_to(ROOT).as_posix(), 'json_pointer': '/verbatim', 'quote': independent['verbatim'],
             'meaning': 'Measure own level strength without suppression by another line. This does not relabel own LP/chop or waive current entry requirements.'},
            {'path': quality_path.relative_to(ROOT).as_posix(), 'json_pointer': '/verbatim', 'quote': quality['verbatim'],
             'meaning': '74900 versus 76053.9 supplies a qualitative comparison of reversals and holding, not merely raw contact counts. The newer every-touch rule retains these distinct quality facts.'},
            {'path': local_path.relative_to(ROOT).as_posix(), 'json_pointer': '/verbatim', 'quote': local['verbatim'],
             'meaning': '114710 may be a secondary local level under an excellent-entry condition. Stronger than the rejected neighbor does not mean unrestricted major-level entry.'},
            {'path': chop_path.relative_to(ROOT).as_posix(), 'json_pointer': '/verbatim', 'quote': chop['verbatim'],
             'scope': 'Use only the 63770 noise/no-reaction example, not the later superseded 88560-versus-90025 preference. Correct period is supplied by the separate confirmation below.'},
            {'path': period_path.relative_to(ROOT).as_posix(), 'exact_source_object': period,
             'meaning': 'The historical 63770 period was corrected to 2026; the original 2025 wording is retained as historical source only.'},
        ],
        '71805_role_and_clock_example': {
            'formation': group, 'ordinary_confirmation': ordinary,
            'LP_validation': lp,
            'important_old_report_scope': 'These are frozen 20261023 observer observations, not a claim that the current engine still lacks this level. Old active_native_candidate_present=false fields are historical and not reused as current state.',
            'success_clock': 'The return-bar geometry is known at March 25 close. Author-labelled successful entry is retrospective; no measured fill, stop, target, profit or eventual-success clock is inferred.'
        },
        'established_rule': {
            'qualitative_sign': 'An additional confirming own-level contact strengthens the existing level; this applies to all formation types.',
            'LP_validation': 'A recognized own LP/return can strengthen and validate an existing line even though it remains entry-context geometry, not an ordinary structural vote or a new origin at the sweep extreme.',
            'partial_order': 'Adding genuine confirmation to the same otherwise unchanged history is positive evidence. More LP entry opportunities are explicitly positive comparative evidence; the reviewed pair favors 114710 over 114061.7. None of these statements establishes a complete ordering of different histories by total count alone.',
            'entry_quality': 'An LP confirms an entry opportunity, per the latest direct answer. It is not a measured profitable trade or win rate; a stronger line is not automatically tradable now.',
            'independent_scope': 'Existing-level own strength must not be reduced because another line classifies the same bar as foreign LP/chop. Keep the compared line own roles and explicit manual restrictions.',
        },
        'implementation_boundaries': {
            'numeric_formula_in_sources': None,
            'equal_weight_per_touch_in_sources': False,
            'global_LP_count_first_order_in_sources': False,
            'trade_success_formula_in_sources': None,
            'new_touch_tolerance_or_time_window_in_sources': None,
            'one_LP2_as_two_successes_authorized': False,
            'LP_tail_body_as_ordinary_reaction_authorized': False,
            'new_BSU_at_LP_extreme_authorized': False,
            'blanket_all_LP_tail_origins_invalid': False,
            'automatic_entry_authorized': False,
            'engineering_prototype_scope': 'A reused existing coefficient, deduplication convention or count aggregation is an engineering hypothesis requiring broad regression controls. It must be reported separately from the direct positive sign and must not be source-certified by this report.',
            'typed_accounting': 'Preserve separate ordinary touch, LP pattern/return validation, actual stopping/holding and author-labelled successful-entry evidence. One physical LP2 scenario must not silently become two independent wins. Do not sum all through-bars as if the source had called each a clear confirmation.',
            'no_forced_profit_gate': 'The primary source says a geometric LP already strengthened a level while later outcome was unknown. Do not require measured trading profit merely to acknowledge LP validation.',
        },
        'question_status': {
            'ask_now': False,
            'reason': 'The October contacts strengthen 116123 while its working rejection remains; 114061.7 is also rejected in favor of local 114710. The LP-as-entry-opportunity meaning is now explicitly confirmed. None of these answered questions should be repeated.',
            'remaining_operational_unknowns': ['How to compare additional confirmations of different quality when their counts disagree.',
                                                'Operational entry execution and actual profit remain outside this level-quality answer; an LP does not need measured profit merely to count as the stated entry opportunity.',
                                                'A numeric mapping of those features to scores, if a complete scalar model is ultimately required.'],
            'conditional_question_only_after_a_real_conflicting_case': 'If a future concrete pair remains ambiguous because one line has more ordinary contacts and the other more LP entry opportunities, ask which evidence decides that actual pair. Do not ask again whether LP strengthens or request arbitrary score weights without a concrete contrast.',
            'not_a_user_blocker': True,
        },
        'limitations': ['Source-scope audit only; no prototype or all-candidate selection result is endorsed.',
                        'The word touch does not by itself define every geometric tolerance, event identity or deduplication policy.',
                        'Old primary discussions of accumulation and noisy chop have different current-entry contexts; neither is erased by a single scalar interpretation.'],
    }
    sources[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    checks['all_source_bindings_stable'] = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p,h in sources.items())
    report['all_checks_passed'] = all(checks.values())
    report['source_hashes'] = dict(sorted(sources.items()))
    OUT.mkdir(parents=True,exist_ok=True)
    target = OUT / 'report.json'
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),
                      'failed':[k for k,v in checks.items() if not v], 'sources':len(sources),
                      'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
