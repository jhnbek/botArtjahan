"""Read-only explanation of three D1 LP changes; does not alter a trading rule."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import closed_prefix, DAY
from knowledge_bot.scenario_prerequisites import _closed_prefix, _prior_scales
from knowledge_bot.level_structure import StructureParams, penetration_limit, level_events
from knowledge_bot.scenario_author_atr import closed_author_atr


def main():
    sources = {}
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    def source(path):
        path = Path(path)
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
        return path
    def excerpt(relative, start, end, interpretation):
        path = source(ROOT / relative)
        return dict(path=relative, sha256=sha(path), lines=[start, end],
            quote='\n'.join(path.read_text(encoding='utf8').splitlines()[start - 1:end]),
            contextual_meaning=interpretation)
    comparisons = json.loads(source(OUT / 'daily_ledger_comparison.json').read_text(encoding='utf8'))
    captions = {
        271: dict(D1='17 мая 2026 bnb\n1) ложный пробой',
                  H1='закрытие дневки\nтвх: сразу после закрытия дневки'),
        202: dict(D1='9 июля 2025 ada\n1) закрытие возле уровня\n2) если не будет завтра реакции на лп, то берем в лонг'),
        364: dict(D1='15 февраля 2026 ldo\n1) ложный пробой\n2) подход к уровню пн баром'),
    }
    cases = load_prepared_cases(COLLECTION)[0]
    result = []
    for sid in [271, 202, 364]:
        c = next(c for c in cases if c['scenario_id'] == sid)
        source(COLLECTION / c['source_daily_cache'])
        source(COLLECTION / c['source_review_file'])
        history = closed_prefix(load_case_history(COLLECTION, c, 'daily'), c['signal_d1_open_time_ms'] + DAY, DAY)
        bars, level, index = _closed_prefix(history, c['level'], None)
        old = _prior_scales(bars)
        new = [None] * 10 + [closed_author_atr(history[j - 10:j], history[j]['open_time_ms'], interval_ms=DAY)['value']
                            for j in range(10, len(history))]
        row = next(r for r in comparisons if r['scenario_id'] == sid)
        kind = 'H' if sid == 202 else 'L'
        depth = history[-1]['high'] - level if kind == 'H' else level - history[-1]['low']
        values = {}
        for name, scales in [('legacy', old), ('author', new)]:
            tolerance = penetration_limit(bars, index, level, kind, scales[-1], StructureParams(), scales)
            assert abs(scales[-1] - row[name]['scale']) < 1e-12
            assert tolerance == .01 * scales[-1]  # No mirror extension in these three cases.
            values[name] = dict(scale=scales[-1], base_threshold=.01 * scales[-1], effective_threshold=tolerance,
                penetration_in_ATR=depth / scales[-1], strict_depth_exceeds_threshold=depth > tolerance,
                mirror_allowance_used=False,
                current_event_roles=[e['role'] for e in level_events(bars, level, StructureParams(), scales)
                                     if e['known_index'] == index and e['kind'] == kind],
                counts=row[name]['counts'], chosen_direction=row[name]['chosen_direction'],
                facts=[dict(id=f['prerequisite_id'], direction=f['direction']) for f in row[name]['facts']],
                near_close_geometry_qualifies=row[name]['near_level_close']['geometry_qualifies'],
                near_close_excluded_by_false_breakout=row[name]['near_level_close']['excluded_by_false_breakout'])
        images = []
        for timeframe, quote in captions[sid].items():
            image_path = COLLECTION / f'images/{"1D" if timeframe == "D1" else "1H"}_{sid}.jpg'
            source(image_path)
            images.append(dict(path=image_path.relative_to(ROOT).as_posix(), sha256=sha(image_path),
                verbatim_visible_caption=quote, evidence_kind='original_author_image_independently_viewed',
                new_chat_correction=False))
        result.append(dict(scenario_id=sid, market_symbol=c['market_symbol'], authored_direction=c['direction'],
            signal_D1_open_utc=datetime.fromtimestamp(c['signal_d1_open_time_ms'] / 1000, timezone.utc).isoformat(),
            original_image_date_differs_from_existing_exchange_alignment=(sid == 271),
            date_alignment_note='271 image says2026; saved prepared exchange anchor is2025. This review preserves that existing alignment, not a new date correction.' if sid == 271 else None,
            level=level, original_level_unchanged=True, source_images=images,
            signal_bar={k: history[-1][k] for k in ['open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close']},
            last_four_closes=[b['close'] for b in history[-4:]], penetration_price=depth,
            penetration_percent_of_level=depth / level * 100, variants=values))
    kb = [
        excerpt('knowledge/catalog/lectures/c84e0bcc0af70a25ae5673f33d150a4f6560b22269e46b36a14a1460832fde56/source_unit-0001.md', 497, 516,
            'LP1: an existing level is pierced and price returns/closes on the initial side in the same bar. No minimum ATR depth appears in this fragment.'),
        excerpt('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md', 37, 60,
            'Mirror-level contacts may differ slightly; this is level-confirmation context, not a universal LP1 cutoff.'),
        excerpt('knowledge/catalog/lectures/c61484c519b74cfad7c64cf72cbb222abf04b08471e1d585495271b6ac5af9e1/source_unit-0003.md', 401, 431,
            'A breakout breaks the BPU1/BPU2 limit picture; BPU2 may UNDERSHOOT the level by20% of the stop. This does not define minimum LP overshoot.'),
        excerpt('knowledge/catalog/lectures/416601167d01acf7eab435182d5ef50240c180511d18f14a9b683d7bac1a7fd3/source_unit-0003.md', 87, 119,
            '20% of calculated stop is an entry-order offset after limit bars. Example10%ATR stop implies2%ATR offset; do not convert it to a D1 LP filter.'),
    ]
    author_micro = excerpt('_knowledge_base/manual_reviews/strong_levels_algorithm_20260923/rule_clarification.json', 18, 23,
        'Saved explicit user confirmation permits small overshoot as luft in a reviewed level contact. The0.01ATR threshold is explicitly an unconfirmed numerical hypothesis.')
    implementation = [
        excerpt('knowledge_bot/level_structure.py', 1, 32, 'Numerical defaults are declared review heuristics; penetration_atr=0.01.'),
        excerpt('knowledge_bot/level_structure.py', 71, 91, 'The base threshold is penetration_atr*ATR; a separate historical exact-wick mirror exception may increase it.'),
        excerpt('knowledge_bot/level_structure.py', 260, 291, 'Strict opening/returned close side plus penetration threshold classify LP1; otherwise the bar can become an ordinary contact.'),
        excerpt('knowledge_bot/scenario_daily_prerequisite_ledger.py', 58, 83,
            'Near-close was already geometrically qualified in271; losing the LP removes its exclusion. Current code is implementation evidence, never primary KB.'),
    ]
    navigation = COLLECTION / 'training/author_correction_kb_alignment_20261007'
    nav_path = source(navigation / 'correction_context.py')
    spec = importlib.util.spec_from_file_location('correction_nav', nav_path)
    nav = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nav)
    try:
        nav.query(scenario=271)
        error = None
    except ValueError as exc:
        error = str(exc)
    checkpoint = source(OUT / 'source_checkpoint/scenario_daily_prerequisite_ledger.py')
    expected_hashes = set()
    def walk(value):
        if isinstance(value, dict):
            if value.get('path') == 'knowledge_bot/scenario_daily_prerequisite_ledger.py':
                expected_hashes.add(value.get('sha256'))
            for item in value.values(): walk(item)
        elif isinstance(value, list):
            for item in value: walk(item)
    for name in nav.FILES:
        walk(json.loads(source(navigation / name).read_text(encoding='utf8')))
    assert sha(checkpoint) in expected_hashes
    git = ['git', '-c', 'safe.directory=' + ROOT.as_posix()]
    commit = subprocess.check_output(git + ['rev-parse', 'b73b40d7'], cwd=ROOT, text=True).strip()
    historic = subprocess.check_output(git + ['show', commit + ':knowledge_bot/level_structure.py'], cwd=ROOT)
    assert b'penetration_atr: float = 0.01' in historic
    report = dict(schema='scale_sensitive_D1_LP_source_review_v1', cases=result,
        author_ATR_mandate=dict(status='current_user_explicitly_confirms_supplied_code_correct_and_required',
            evidence_scope='Current conversation clarification relayed by parent; not fabricated as a saved verbatim quote.',
            supplied_formula_must_be_retained=True, reverting_author_ATR_to_TR14_is_not_a_solution=True),
        primary_KB_context=kb, later_explicit_author_micro_penetration_context=author_micro,
        implementation_evidence=implementation,
        threshold_origin=dict(first_reachable_commit_containing_parameter=commit,
            historical_file='knowledge_bot/level_structure.py', blob_sha256=hashlib.sha256(historic).hexdigest(),
            provenance='Already introduced as numerical review heuristic; saved Sep23 record explicitly says threshold_is_user_confirmed=false.',
            constant='0.01*ATR', not_confirmed_author_minimum_LP_depth=True),
        navigation_integrity=dict(query_error=error, historical_expected_ledger_sha256=sorted(x for x in expected_hashes if x),
            matched_archived_ledger=dict(path=checkpoint.relative_to(ROOT).as_posix(), sha256=sha(checkpoint)),
            current_ledger_sha256=sha(ROOT / 'knowledge_bot/scenario_daily_prerequisite_ledger.py'),
            old_registry_not_silently_rebound_to_modified_code=True),
        findings=[
            dict(id='LP271', severity='author_context_conflict', summary='0.2455279479 penetration lies between old0.2292857143 and new0.274 threshold. Original author explicitly identifies LP; formula migration should not erase it.',
                 secondary_effect='Near-closeSHORT is enabled only because LP disappears; it was near under BOTH scales.'),
            dict(id='LP202', severity='recognized_caption_context', summary='New shallow SHORT LP matches caption reference to LP. Author LONG is conditional on no next-day reaction, not evidence that no SHORT LP existed.'),
            dict(id='LP364', severity='recognized_caption_context', summary='New LONG LP matches original LP caption; legacy classifier had missed this event.'),
            dict(id='NO_UNIVERSAL_ANY_DEPTH', severity='scope_limit', summary='Primary LP definition supplies no numerical minimum, but later explicit user confirmation preserves small overshoot as limit-contact luft. Thus any overshoot ALWAYS LP is not justified either.'),
        ],
        recommendation=dict(retain_author_ATR_formula=True,
            separate_D1_entry_pattern_evidence_from_level_confirmation_luft=True,
            author_271_LP_does_not_require_reconfirmation=True,
            do_not_change_shared_level_structure_threshold_blindly=True,
            do_not_replace_one_percent_by_two_percent_from_order_offset_lecture=True,
            preserve_reviewed_small_overshoot_limit_contacts=True,
            unresolved_general_boundary='Positive structure/context identifying permitted limit-contact micro-overshoot versus standalone D1 LP; no universally confirmed numeric threshold found in these related sources.',
            source_bound_271_evidence_is_available=True,
            no_claim_every_positive_price_epsilon_is_an_LP=True),
        source_sha256=sources, script_sha256=sha(Path(__file__)), runtime_modified=False,
        images_or_labels_modified=False, new_universal_trade_rule_introduced=False)
    (OUT / 'scale_sensitive_LP_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(dict(cases=len(result), report_sha256=sha(OUT / 'scale_sensitive_LP_review.json'),
                         source_count=len(sources), navigation_archive_verified=True)))


if __name__ == '__main__':
    main()
