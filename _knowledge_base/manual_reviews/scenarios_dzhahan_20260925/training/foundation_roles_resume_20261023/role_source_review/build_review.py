"""Read frozen sources; write only this independent source-review directory."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import sys

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'mirror_native_integration_20261023'
ROLES = T / 'author_97963_roles_20261015'
OLD = T / 'mirror_availability_20261016'
SNAP = BASE / 'integration/candidate/snapshot.json'
PRE = BASE / 'integration/candidate/preselection.json'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREF = T / 'author_mar2_noise_20261023/source_preferences_v32.json'
bindings = {}
checks = []


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def bind(p):
    p = p.resolve()
    key = p.relative_to(ROOT).as_posix()
    bindings[key] = sha(p)
    return key


def read(p):
    bind(p)
    return json.loads(p.read_text(encoding='utf-8-sig'))


def check(name, condition, detail=None):
    checks.append(dict(name=name, passed=bool(condition), detail=detail))
    assert condition, name


def write(name, value):
    path = OUT / name
    assert path.resolve().is_relative_to(OUT)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                               allow_nan=False) + '\n', encoding='utf-8')
    return path


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def run_json(script, *args):
    bind(script)
    result = subprocess.run(
        [sys.executable, '-X', 'utf8', '-B', str(script), *map(str, args)],
        cwd=ROOT, check=True, capture_output=True, encoding='utf-8')
    return json.loads(result.stdout)


source = read(ROLES / 'author_instruction.json')
target = read(ROLES / 'role_supervision.json')
resolution = read(ROLES / 'question_resolution.json')
prefs = read(PREF)
snapshot = read(SNAP)
profiles = read(PRE)
bars = read(RAW)['bars']
closed = [b for b in bars if b['open_time_ms'] + 86400000 <= snapshot['as_of_ms']]
author_close = read(T / 'close_based_inflection_20261015/author_rule.json')
contract = read(T / 'inflection_context_resume_20261015/research_contract.json')
primary_review = read(T / 'inflection_context_resume_20261015/primary_review.json')
prior_source = read(OLD / 'source_resolution/source_resolution.json')
availability = read(OLD / 'availability/summary.json')
new_lp = read(T / 'author_71805_mirror_20261023/author_reply.json')
new_foundations = read(BASE / 'author_independent_foundations.json')
for p in [ROLES / 'README.md', OLD / 'README.md',
          T / 'remaining_roles_resume_20261016/README.md',
          T / 'remaining_roles_resume_20261016/november_review/review.json',
          T / 'inflection_context_resume_20261015/own_origin/independent_review.json',
          T / 'remaining_BTC_origins_20261015/Jan14_origin_review.json',
          ROOT / '_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json',
          BASE / 'candidate/engine/level_discovery.py',
          BASE / 'candidate/engine/level_structure.py',
          BASE / 'candidate/engine/current_leg_context.py',
          BASE / 'candidate/engine/historical_mirror_observation.py',
          BASE / 'candidate/engine/historical_mirror_relation.py',
          ROLES / 'prepare.py', OLD / 'prepare.py',
          T / 'inflection_context_resume_20261015/candidate_own/engine/level_history.py',
          Path(__file__)]:
    bind(p)

check('author_exact_answer_binding',
      sha(ROOT / target['source_binding']['path']) == target['source_binding']['sha256'])
check('source_OHLC_binding', sha(RAW) == target['origin']['source_sha256'])
review_ref = prefs['author_level_role_reviews'][0]
check('v32_retains_exact_role_supervision_hash',
      review_ref['sha256'] == sha(ROLES / 'role_supervision.json'))
check('one_existing_selection_fact_not_new_pair',
      review_ref['selection_fact_id'] == target['selection_fact_id']
      and review_ref['new_pair_created'] is False
      and target['new_selection_fact_added'] is False)
check('closed_history_count', len(closed) == snapshot['closed_D1_count'] == 701)
check('source_scope_historical_mirror_not_ordinary_requirement',
      target['confirmations'][0]['role'] == 'author_confirmed_historical_mirror_contact')

# Execute unchanged saved evaluators. Explicit arguments prevent their historical
# no-argument writer from running. -B prevents bytecode writes outside OUT.
legacy = run_json(ROLES / 'evaluate_roles.py', '--snapshot', SNAP,
                  '--preselection', PRE)
legacy_path = write('legacy_ordinary_assessment.json', legacy)
typed = run_json(OLD / 'evaluate_typed_roles.py', '--snapshot', SNAP,
                 '--legacy-assessment', legacy_path)
typed_path = write('typed_role_assessment.json', typed)
bind(legacy_path)
bind(typed_path)
check('unchanged_legacy_ordinary_evaluator_retains_false',
      legacy['matches_all_reviewed_roles'] is False
      and legacy['confirmations'][0]['observed_confirms_level'] is False)
check('unchanged_source_typed_evaluator_passes', typed['matches_source_typed_roles'])
check('own_origin_inflection_not_replaced_by_later_reinforcement',
      typed['own_origin_inflection_observed'] is True)
check('both_source_required_types_present', typed['all_required_types_observed'])
check('current_raw_and_working_present',
      typed['exact_origin_candidate_present'] and typed['selected'])

entry = next(x for x in snapshot['selection_audit']
             if x['price'] == 97963.2 and x['bsu_index'] == 449)
profile = next(x for x in profiles if x['price'] == 97963.2
               and x['bsu_time'][:10] == '2026-01-14')
offset = 449 - profile['bsu_index']
inflection = profile['inflection_check']
relation = typed['confirmations'][0]['relation']
check('local_to_global_offset', offset == 152)
check('native_inflection_is_exact_Jan14_origin',
      inflection['price'] == 97963.2 and inflection['status'] == 'confirmed'
      and 'reinforcing_bsu' not in inflection)
check('native_inflection_constituent_clock',
      inflection['confirmation_index'] + offset == 454
      and relation['constituent_foundation_known_index'] == 454
      and relation['constituent_foundation_known_at_ms']
      == bars[454]['open_time_ms'] + 86400000)
check('historical_relation_current_asof_clock_not_Jan19',
      relation['known_index'] == 700
      and relation['known_at_ms'] == bars[700]['open_time_ms'] + 86400000
      and relation['known_at_ms'] <= snapshot['as_of_ms']
      and relation['availability_policy'] == 'current_closed_asof_no_earliest_claim'
      and relation['first_actual_full_engine_availability_known'] is False)
check('exact_source_pair_satisfied',
      (relation['old_index'], relation['old_kind'], relation['old_price'],
       relation['origin_index'], relation['origin_kind'], relation['quoted_price'])
      == (387, 'L', 97931.0, 449, 'H', 97963.2))
check('geometric_piercing_not_erased',
      relation['old_geometric_piercing_at_later_quote']['breakout_confirmed']
      and relation['old_geometric_piercing_at_later_quote']['author_breakout_percent'] == 0.03)
check('no_ordinary_contact_or_score_or_admission_from_relation',
      relation['ordinary_contact_at_quoted_price_granted'] is False
      and relation['positive_LP_strength_granted'] is False
      and relation['strength_bonus'] == 0
      and relation['foundation_or_PN_admission_changed'] is False
      and relation['entry_or_selection_changed'] is False)
foreign = relation['historical_role_sources_retained']
check('both_foreign_roles_retained',
      {(e['origin_price'], e['role']) for e in foreign}
      == {(101045.9, 'chop'), (98979.9, 'false_breakout')})
check('native_efficiency_exception_is_separate_June_contact',
      inflection['efficiency_exception_reason'] == 'historical_mirror'
      and inflection['mirror_confirmation']['index'] + offset == 243
      and inflection['mirror_confirmation']['index'] + offset != 387)
check('actual_prebar_detached_from_future_quote',
      bars[386]['low'] > 97963.2 and bars[387]['low'] < 97963.2
      and min(bars[387]['open'], bars[387]['close']) > 97963.2)

quotes = []


def field_quote(p, pointer, text, authority, meaning, limits):
    quotes.append(dict(path=bind(p), sha256=sha(p), json_pointer=pointer,
                       exact_quote=text, authority=authority,
                       supported_meaning=meaning, limits=limits))


def paragraph_quote(p, line, meaning, limits):
    lines = p.read_text(encoding='utf-8-sig').splitlines()
    exact = lines[line - 1]
    check('nonempty_primary_quote_' + str(len(quotes)), bool(exact))
    quotes.append(dict(path=bind(p), sha256=sha(p), line_start=line,
                       line_end=line, exact_quote=exact,
                       authority='primary_lecture_verbatim_repository_text',
                       supported_meaning=meaning, limits=limits))


field_quote(ROLES / 'author_instruction.json', '/exact_user_answer',
            source['exact_user_answer'], 'direct_author_answer',
            'Nov13 accepted as historical mirror confirmation; Jan14 has both mirror and own inflection roles.',
            'Specific existing reviewed level; no new universal tolerance, ordinary touch, or Nov13 BSU.')
journal_path = ROOT / '_knowledge_base/user_level_feedback.jsonl'
journal_lines = journal_path.read_text(encoding='utf-8-sig').splitlines()
journal = json.loads(journal_lines[109])
field_quote(journal_path, '/JSONL_line_110/human_explanation',
            journal['human_explanation'], 'preserved_chart_feedback_not_claimed_verbatim_chat',
            'Dates and dual Jan14 role already preserved on September23.',
            'Manual plotted price 97963.55158121476 is bound to actual H97963.2; not another label.')
quotes[-1]['line'] = 110
quotes[-1]['raw_line_utf8_sha256'] = hashlib.sha256(journal_lines[109].encode()).hexdigest()
lecture = ROOT / 'knowledge/catalog/lectures'
inflection_source = lecture / '44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md'
for line, meaning in [(611, 'Significant prior direction stops and reverses.'),
                       (637, 'Inflection includes meaningful opposite movement, not a one-bar pause.'),
                       (661, 'Original turn is distinguished from a following failed close beyond it.'),
                       (673, 'Default LP-tail prohibition immediately announces exceptions; original level is preserved before qualifying evidence.')]:
    paragraph_quote(inflection_source, line, meaning,
                    'No 2.5ATR, 0.55 efficiency, 20/60-bar universal requirement is stated here.')
mirror_source = lecture / '06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md'
paragraph_quote(mirror_source, 203, 'Historical opposite-side contacts may differ by a small luft.',
                'No numeric exception to the later exact author 0.03% boundary follows.')
paragraph_quote(mirror_source, 209, 'After crossing, a contact from the other side produces a mirror.',
                'No automatic working selection or numerical strength rule follows.')
for context in prior_source['primary_contexts']:
    if context['id'].startswith(('P02_', 'P06_')):
        p = ROOT / context['path']
        actual = '\n'.join(p.read_text(encoding='utf-8-sig').splitlines()
                           [context['line_start'] - 1:context['line_end']])
        check('source_resolution_primary_exact_' + context['id'],
              actual == context['exact_text'] and sha(p) == context['sha256'])
        quotes.append(dict(path=bind(p), sha256=sha(p),
                           line_start=context['line_start'], line_end=context['line_end'],
                           exact_quote=actual, authority='primary_lecture_verbatim_repository_text',
                           supported_meaning=context['supported_meaning'],
                           limits='Later evidence is required; this is not a numeric or universal LP-strength rule.'))
field_quote(T / 'close_based_inflection_20261015/author_rule.json',
            '/global_scope_quote', author_close['global_scope_quote'], 'direct_author_global_rule',
            'Updating lows means strictly lower Close than the immediately preceding closed bar.',
            'Wick prices, geometric piercing and ATR remain separately defined; high-side reflection is engineering.')
field_quote(T / 'author_71805_mirror_20261023/author_reply.json', '/quote', new_lp['quote'],
            'later_direct_author_case_resolution',
            'A successful later LP may qualitatively validate an already existing level.',
            '71805 case does not relabel Nov13 as ordinary or create quantified PnL; do not repeat old universal LP-never-confirms language.')
field_quote(BASE / 'author_independent_foundations.json', '/quote', new_foundations['quote'],
            'later_direct_author_general_rule',
            'Limit contacts, mirror contacts and PN can establish a visible level together or separately without a strong single origin.',
            'Current historical observer is a narrow implemented subset; its own-inflection requirement is not a universal author requirement.')

for identity in [target['origin'], target['confirmations'][0]['identity']]:
    b = bars[identity['global_index']]
    check('exact_OHLC_source_identity_' + identity['date_UTC'],
          b['open_time_ms'] == identity['open_time_ms']
          and b['high' if identity['wick'] == 'H' else 'low'] == identity['wick_price']
          and b['open_time_ms'] + 86400000 == identity['actual_close_time_ms'])

oh = []
for index in [386, 387, 388, 448, 449, 450, 451, 452, 453, 454, 455, 700]:
    b = bars[index]
    oh.append(dict(global_index=index, local_index=index-offset,
                   source_pointer=f'/bars/{index}', open_UTC=utc(b['open_time_ms']),
                   actual_closed_UTC=utc(b['open_time_ms']+86400000),
                   OHLC={k:b[k] for k in ('open','high','low','close')}))

engineering = [
    dict(parameters={'paranormal_lookback':20, 'reversal_lookahead':20},
         source='level_discovery.py:149-150,344-364,378',
         meaning='Incoming window and maximum subsequent confirmation search; not author-stated universal horizons.'),
    dict(parameters={'inflection_move_atr':2.5, 'inflection_min_efficiency':0.55},
         source='level_discovery.py:141-142,358-365,423-437',
         meaning='Numerical proxy for significant incoming/reverse move and path smoothness; historical mirror or two held retests can waive efficiency.'),
    dict(parameters={'inflection_context_lookback':60, 'contact_tol_atr':0.06},
         source='level_discovery.py:133,143,512-531',
         meaning='Broad range context and minimum extension; source supports context, not an absolute 60-day extreme.'),
    dict(parameters={'pivot_wing':3, 'min_touches':2},
         source='level_discovery.py:130,139,340,393,427,436',
         meaning='Fractal/minimum delay and repeated-hold exception; not a general requirement for every inflection.'),
    dict(parameters={'inflection_replacement_window':40,
                     'inflection_replacement_distance_atr':1.0},
         source='level_discovery.py:147-148,575-587',
         meaning='Lifecycle/replacement bounds for nearby turns, separate from source definition of inflection.'),
    dict(parameters={'strong_reaction_atr':1.5, 'reaction_bars':15},
         source='level_structure.py:28-29; current-leg/ordinary-departure routes',
         meaning='Existing alternative-route reaction gates, explicitly engineering in prior saved own-origin review; not the Jan14 2.5ATR branch.'),
    dict(parameters={'post_chop_reaction_atr':0.25},
         source='level_discovery.py:153,291-305',
         meaning='Historical native-mirror separation/cross-through margin plus shared contact geometry; no author numeric mandate.'),
    dict(parameters={'historical_pair_precision_and_overlap':'caller StructureParams'},
         source='historical_mirror_relation.py:33,53,69',
         meaning='Separate historical-association geometric caps; current limits 37.2764 price units and 86.355 overlap units are engineering, not a changed 0.03% piercing threshold.'),
]

relation_compact = {k:v for k,v in relation.items()
                    if k not in ['historical_role_sources_retained',
                                 'former_LP1_wick_later_confirmations',
                                 'old_geometric_piercing_at_later_quote']}
report = dict(
    schema='independent_97963_source_and_current_typed_role_review_v1',
    recorded_UTC=datetime.now(timezone.utc).isoformat(),
    scope='Read-only source audit and unchanged light evaluators; only role_source_review outputs written. No candidate, labels, root state, score, threshold, PN context or production edit.',
    baseline=BASE.relative_to(ROOT).as_posix(),
    conclusion=dict(
        source_typed_roles_completed_on_current_saved_slice=True,
        remaining_exact_case_native_gap=False,
        legacy_ordinary_contact_is_false_by_design=True,
        detector_change_supported_or_needed_by_this_audit=False,
        recommendation='Refresh current task/state binding as completed for this exact role case. Preserve typed relation and the false ordinary-contact result. Continue general alternative-foundation coverage separately.',
        initial_review_diagnostic_corrected='Inspecting only profile events suggested a remaining Nov13 gap. Inspecting the existing root historical_mirror_relations and unchanged typed evaluator resolves that false diagnosis.'),
    author_confirmed=dict(
        exact_answer=source['exact_user_answer'],
        origin=target['origin'],
        required_own_types=target['required_origin_types'],
        historical_confirmation=target['confirmations'][0],
        prior_journal_line_110=journal,
        fact_id=target['selection_fact_id'], new_fact_or_pair=False,
        scope_limits=source['not_inferred']),
    current_native=dict(
        snapshot_as_of_UTC=utc(snapshot['as_of_ms']), full_closed_bars=len(closed),
        working_window_offset=offset, candidate_price=entry['price'],
        decision=entry['decision'], score=entry['strength_score'],
        types=profile['basis_tags'], own_inflection=inflection,
        source_typed_evaluator_pass=typed['matches_source_typed_roles'],
        legacy_ordinary_evaluator_pass=legacy['matches_all_reviewed_roles'],
        relation=relation_compact,
        retained_foreign_roles=[{k:e.get(k) for k in
            ('index','kind','role','known_index','known_at_ms','origin_index',
             'origin_price','origin_known_index','confirms_level','context_source')}
            for e in foreign],
        old_geometric_piercing=relation['old_geometric_piercing_at_later_quote'],
        ordinary_event=legacy['confirmations'][0]['observed_events']),
    clocks=dict(
        historical_bar_available_UTC=utc(bars[387]['open_time_ms']+86400000),
        Jan14_bar_available_UTC=utc(bars[449]['open_time_ms']+86400000),
        native_confirmation_bar_open_UTC=utc(bars[454]['open_time_ms']),
        native_constituent_available_UTC=utc(bars[454]['open_time_ms']+86400000),
        current_relation_available_UTC=utc(relation['known_at_ms']),
        author_annotation_time_UTC=source['recorded_utc'],
        no_Jan14_or_Nov13_hindsight_in_creation_claim=True,
        no_earliest_full_engine_availability_claim=True,
        prior_saved_prefix_observations=availability['observations'],
        prior_prefix_scope='These are preserved Oct16 experiments, not a rerun of current mirror_native code. They refute equating internal Jan19 witness with actual full-engine admission; Jan20 absent, Jul13 absent, Jul14 raw-only then rejected in that experiment.',
        original_close_field_not_used_as_actual_close=True),
    exact_primary_quotes=quotes,
    numeric_engineering_assumptions=engineering,
    actual_author_rules_separate_from_engineering=[
        dict(rule='0.03% inclusive geometric piercing boundary unchanged',
             source='author_instruction.general_piercing_percent_unchanged and retained native piercing provenance'),
        dict(rule='Close[current] < Close[previous] for updates_lows; strict adjacent closed bars',
             source='close_based_inflection_20261015/author_rule.json'),
        dict(rule='Jan14 is mirror and inflection; Nov13 accepted for this reviewed historical relation',
             source='author_97963_roles_20261015/author_instruction.json')],
    coverage_limits=[
        'A satisfied source-typed observation does not give Nov13 an ordinary-contact vote, price-origin status, new BSU, numerical bonus or entry permission.',
        'The June22 native mirror efficiency exception and the specific author-required Nov13 historical relation are different evidence records.',
        'Do not transfer Jan14 high97963.2 author labels to same-bar low94509 or neighboring94000.',
        'The legacy ordinary evaluator remains unchanged and false; reporting only its false result or only v32 success would hide the actual role semantics.',
        'The narrow historical observer requires an independently admitted native own inflection and departure. This subset does not establish that every mirror requires a single strong origin; later author general foundations explicitly allow other routes.',
        'New successful-LP qualitative validation guidance supersedes universal wording that LP can never confirm an existing level. It does not invent a score or PnL for Nov13.',
        'No current heavy discovery replay or exhaustive earliest-date search was performed; source audit is bound to the frozen complete current snapshot and profiles.',
        'No general algorithm completeness, blind accuracy, profitability, or production promotion is claimed.'],
    source_OHLC_table=oh,
    checks=checks,
    all_checks_passed=all(c['passed'] for c in checks),
    source_hashes=bindings,
)
check('all_bound_sources_still_identical', all(sha(ROOT/p)==h for p,h in bindings.items()))
report['all_checks_passed'] = all(c['passed'] for c in checks)
write('review.json', report)
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],
                      checks=len(checks), bound_sources=len(bindings),
                      source_typed_pass=typed['matches_source_typed_roles'],
                      legacy_ordinary_pass=legacy['matches_all_reviewed_roles'],
                      report_sha256=sha(OUT/'review.json')), ensure_ascii=False))
