"""Closed-prefix replay of one existing origin; not native discovery/admission.

Uses the frozen IndependentStrengthComparator unchanged. No discovery, PN
producer, population selection, manual override, or trading API is invoked.
"""
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'author_90422_rejection_20261123'
CANDIDATE = BASE / 'candidate'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
SOURCE_REVIEW = T / 'conditional_local_coverage_20261123/next_group_review/report.json'
DAY = 86_400_000
PRICE = 89198.9
ORIGIN = 415
ORIGIN_TIME = '2025-12-11T00:00:00+00:00'
HASHES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    path = path.resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = sha(path)


def read(path):
    bind(path)
    return json.loads(path.read_text('utf-8-sig'))


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def compact_event(event):
    keys = ('index', 'time', 'kind', 'price', 'role', 'indices', 'known_index',
            'confirms_level', 'entry_context_only', 'atr', 'reaction_atr',
            'reaction_confirmed_index', 'reaction_confirmed_time')
    return {k: deepcopy(event[k]) for k in keys if k in event}


def clocks_in_bounds(value, count):
    """Validate all material bar-index proof clocks in the returned own view."""
    keys = {'index', 'known_index', 'confirmation_index', 'reaction_confirmed_index',
            'end_index', 'reaction_end_index', 'origin_index', 'bsu_index',
            'qualified_index'}
    failures = []

    def walk(item, path=''):
        if isinstance(item, dict):
            for key, child in item.items():
                if key in keys and child is not None:
                    if type(child) is not int or not 0 <= child < count:
                        failures.append({'path': path + '/' + key, 'value': child})
                walk(child, path + '/' + key)
        elif isinstance(item, list):
            for index, child in enumerate(item):
                walk(child, path + '/' + str(index))
    walk(value)
    return failures


def main():
    market_doc = read(MARKET)
    current = read(BASE / 'public_result/snapshot.json')
    historical_source = read(SOURCE_REVIEW)
    source_record = next(r for r in historical_source['groups'] if r['source_id'] == 'LEVEL-J0234')
    current_record = next(r for r in current['selection_audit'] if r['price'] == PRICE)
    code_roots = [CANDIDATE, ROOT / 'knowledge_bot',
                  T / 'level_chop_context_20261014', T / 'level_causal_lineage_20261014']
    # Snapshot before importing/executing; final reported code hashes are the
    # candidate tree plus actual imported repository dependencies.
    code_before = {p.resolve(): sha(p) for folder in code_roots for p in folder.rglob('*.py')}
    for path in CANDIDATE.rglob('*.py'):
        bind(path)
    bind(Path(__file__))
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                   str(T / 'level_causal_lineage_20261014')]
    name = '_J0234_closed_own_replay'
    spec = importlib.util.spec_from_file_location(name, CANDIDATE / '__init__.py',
                                                  submodule_search_locations=[str(CANDIDATE)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    discovery = importlib.import_module(name + '.engine.level_discovery')
    independent = importlib.import_module(name + '.engine.independent_strength')
    params = discovery.DiscoveryParams(working_selection=True)
    level = discovery.Level(price=PRICE, bsu_index=ORIGIN, bsu_time=ORIGIN_TIME, side='support')
    params_before, level_before = deepcopy(params), deepcopy(level)
    market = market_doc['bars']
    market_before = deepcopy(market)
    rows, complete = [], {}
    imported_sources = set()
    for day in range(1, 16):
        as_of = int(datetime(2026, 1, day, tzinfo=timezone.utc).timestamp() * 1000)
        observed = [r for r in market if r['open_time_ms'] + DAY <= as_of]
        bars = [discovery.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
                for r in observed]
        bars_before = deepcopy(bars)
        result = independent.IndependentStrengthComparator().calculate(bars, level, params, as_of_ms=as_of)
        complete[day] = result
        profile = result['profile']
        qualified = profile['qualified_index']
        evidence = result['origin_strength_evidence']
        rows.append({
            'as_of_utc': iso(as_of), 'as_of_ms': as_of,
            'closed_D1_count': len(bars), 'last_closed_index': len(bars) - 1,
            'last_closed_D1_open': iso(bars[-1].open_time),
            'observed_closed_at_ms': result['observed_closed_at_ms'],
            'all_input_bars_closed': all(b.open_time + DAY <= as_of for b in bars),
            'input_bars_unchanged': bars == bars_before,
            'structural_strong': profile['strong'],
            'qualified_index': qualified, 'qualified_time': profile['qualified_time'],
            'qualified_available_at_utc': iso(bars[qualified].open_time + DAY) if qualified is not None else None,
            'mirror_pair': profile['mirror_pair'],
            'structural_rejection_reasons': profile['rejection_reasons'],
            'currently_chopped': profile['currently_chopped'],
            'origin_strength_evidence': evidence,
            'own_score': result['score'],
            'reaction_episodes': result['reaction_episodes'],
            'own_events': [compact_event(e) for e in profile['events']],
            'stopping_contexts': result['stopping_contexts'],
            'material_clock_violations': clocks_in_bounds(result, len(bars)),
            'working_admission_authorized': result['working_admission_authorized'],
            'foreign_automatic_context_used': result['foreign_automatic_context_used'],
            'foreign_reaction_attribution_used': result['foreign_reaction_attribution_used'],
            'manual_constraints_retained': result['manual_constraints_retained'],
            'entry_permission': result['entry_permission'],
        })
    # A genuinely unclosed Jan13 bar supplied at Jan13 00:00 must be rejected,
    # rather than silently using its high/close to manufacture a reaction.
    cutoff13 = rows[12]['as_of_ms']
    invalid = [r for r in market if r['open_time_ms'] <= cutoff13]
    invalid_bars = [discovery.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
                    for r in invalid]
    unclosed_rejected = False
    try:
        independent.IndependentStrengthComparator().calculate(invalid_bars, level, params, as_of_ms=cutoff13)
    except ValueError as error:
        unclosed_rejected = 'closed daily bars' in str(error)
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename:
            path = Path(filename).resolve()
            if path in code_before:
                imported_sources.add(path)
                bind(path)
    first_qualification = next(r['as_of_utc'] for r in rows if r['structural_strong'])
    first_reaction = next(r['as_of_utc'] for r in rows if r['reaction_episodes'])
    jan13, jan14, jan15 = complete[13], complete[14], complete[15]
    first_episode = jan14['reaction_episodes'][0]
    jan3_context = next(c for c in complete[6]['stopping_contexts'] if c['index'] == 438 and c['kind'] == 'L')
    jan8_context = next(c for c in jan14['stopping_contexts'] if c['index'] == 443 and c['kind'] == 'L')
    checks = {
        'exact_origin_is_closed_low_11December': market[ORIGIN]['low'] == PRICE
            and iso(market[ORIGIN]['open_time_ms']) == ORIGIN_TIME,
        'fifteen_contiguous_daily_cutoffs': len(rows) == 15
            and all(b['as_of_ms'] - a['as_of_ms'] == DAY for a, b in zip(rows, rows[1:])),
        'all_inputs_closed_and_exact_prefix_length': all(r['all_input_bars_closed']
            and r['closed_D1_count'] == 436 + i for i, r in enumerate(rows)),
        'no_material_future_proof_index': not any(r['material_clock_violations'] for r in rows),
        'inputs_params_and_level_unchanged': market == market_before and level == level_before
            and params == params_before and all(r['input_bars_unchanged'] for r in rows),
        'structural_qualification_starts_6January': first_qualification == '2026-01-06T00:00:00+00:00'
            and complete[6]['profile']['qualified_index'] == 440,
        'structural_qualification_does_not_grant_reaction': complete[6]['reaction_episodes'] == []
            and jan3_context['basis'] is None and bool(jan3_context['formation_chop']),
        'Jan13_cutoff_still_has_no_ordinary_episode': jan13['reaction_episodes'] == [],
        'first_ordinary_reaction_at_Jan14_cutoff': first_reaction == '2026-01-14T00:00:00+00:00'
            and first_episode['index'] == 443 and first_episode['end_index'] == 448
            and first_episode['best']['known_index'] == 448,
        'first_episode_from_closed_Jan8_rejection_tail': jan8_context['basis'] == 'rejection_tail'
            and jan8_context['known_index'] == 443,
        'Jan14_market_bar_not_used_until_Jan15': rows[13]['last_closed_index'] == 448
            and jan15['reaction_episodes'][0]['end_index'] == 449,
        'unclosed_Jan13_input_rejected_by_existing_API': unclosed_rejected,
        'no_foreign_context_or_admission_authorization': all(not r['foreign_automatic_context_used']
            and not r['foreign_reaction_attribution_used'] and not r['working_admission_authorized']
            and not r['entry_permission'] and r['manual_constraints_retained'] for r in rows),
        'candidate_and_imported_common_sources_unchanged': all(sha(p) == code_before[p]
            for p in code_before if p in imported_sources or p.is_relative_to(CANDIDATE)),
        'all_bound_input_sources_unchanged': all(sha(ROOT / p) == value for p, value in HASHES.items()),
    }
    report = {
        'schema': 'J0234_fixed_origin_closed_January_own_replay_v1',
        'subject': {'price': PRICE, 'origin_index': ORIGIN, 'origin_time': ORIGIN_TIME, 'kind': 'L'},
        'source_J0234': {k: source_record[k] for k in ('source_id', 'source_price', 'source_note', 'source_origin', 'core')},
        'source_note_scope': 'The old dated group assessment is retained; this fixed-origin replay does not extend its negative label to every later nearby candidate.',
        'current_record_reference_only': {k: current_record[k] for k in ('price', 'bsu_index', 'bsu_time', 'decision', 'reasons', 'reaction_episodes')},
        'parameter_configuration': asdict(params),
        'rows': rows,
        'transition': {
            'structural_ready_after_close': '2026-01-05T00:00:00+00:00', 'structural_available_utc': first_qualification,
            'ordinary_available_utc': first_reaction, 'first_ordinary_episode': first_episode,
            'minimal_consecutive_cutoffs_utc': ['2026-01-13T00:00:00+00:00', '2026-01-14T00:00:00+00:00'],
            'parent_full_pipeline_cutoffs_utc': ['2026-01-06T00:00:00+00:00', '2026-01-14T00:00:00+00:00'],
            'parent_pair_scope': 'Compares structural-only qualification with later own ordinary-reaction evidence; full native selection must be evaluated separately.',
        },
        'checks': checks, 'all_checks_passed': all(checks.values()),
        'limitations': [
            'Fixed exact-origin comparative-strength replay, not native discovery, historical admission, representative selection, or a backtest.',
            'The exact existing Low11Dec/89198.9 is conditioned on deliberately; no current profile, current reaction, foreign owner, or selected-neighbor list is supplied to the replay API.',
            'The current snapshot and J0234 review are reference labels only, never API inputs. API inputs are freshly closed market prefixes, a bare existing Level, and unchanged DiscoveryParams(working_selection=True).',
            'Current final spacing rejection beside88560.1 cannot establish January selection. Native full-prefix discovery may have different foreign context, origins, population, and comparison results.',
            'Qualified_index440 is a structural clock; it is not an admission date. Current best end449 is later than first ordinary availability448.',
            'No new rule/threshold, manual override, production mutation, or author acceptance is introduced. No whole-corpus or profitability claim.',
        ],
        'engine_discovery_runs': 0, 'PN_producer_runs': 0, 'population_selector_runs': 0,
        'independent_API_calls': 16,
        'imported_repository_sources': sorted(p.relative_to(ROOT).as_posix() for p in imported_sources),
        'source_hashes': dict(sorted(HASHES.items())),
    }
    destination = OUT / 'report.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    print(json.dumps({'report': str(destination), 'checks': checks,
                      'qualification': first_qualification, 'reaction': first_reaction}, ensure_ascii=False))
    if not report['all_checks_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
