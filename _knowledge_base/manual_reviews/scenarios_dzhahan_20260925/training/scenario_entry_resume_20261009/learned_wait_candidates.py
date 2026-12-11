"""Source and price diagnostics for three candidates; never creates trade labels."""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = OUT.parent
W = T / 'paranormal_range18_20261008'
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.prepare_market_training import DAY, HOUR

SOURCES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(path, expected=None):
    digest = sha(path)
    assert expected is None or digest == expected, str(path)
    SOURCES[path.relative_to(ROOT).as_posix()] = digest
    return path


def read(path):
    return json.loads(record(path).read_text(encoding='utf-8'))


def main():
    proof = read(OUT / 'learned_wait_H1_verification.json')
    for name, digest in proof['artifact_sha256'].items():
        record(OUT / name, digest)
    report = read(OUT / 'learned_wait_H1_report.json')
    outputs = read(OUT / 'learned_wait_H1_target_outputs.json')
    observations = read(OUT / 'learned_wait_H1_observations.json')
    prepared, _, provenance = load_prepared_cases(COLLECTION, feature_code_root=W / 'source_code/knowledge_bot')
    record(T / 'market_v2/cases.jsonl', provenance['cases_sha256'])
    cases = {c['scenario_id']: c for c in prepared}
    author_file = T / 'author_tvx_corrections_20260928.json'
    instructions = read(author_file)
    author_index, author74 = next((i, x) for i, x in enumerate(instructions['instructions']) if x.get('scenario_ids') == [74])
    scope74 = read(T / 'user_scope.json')['entry_overrides']['74']
    assert author_index == 7 and scope74['hour_utc'] == 4
    current_code = {p.relative_to(ROOT).as_posix(): sha(p) for p in (ROOT / 'knowledge_bot').glob('*.py')}
    assert current_code == proof['code_sha256'], 'runtime_changed_since_H1_scan'
    selected = []
    for sid, offsets in [(74, [4, 5]), (346, [0, 1, 2]), (380, [0, 1, 2])]:
        case = cases[sid]
        summary = next(x for x in report['results'] if x['scenario_id'] == sid)
        raw = outputs[str(sid)]
        ledger = raw['daily_prerequisite_ledger']
        h = load_case_history(COLLECTION, case, 'hourly')
        d = load_case_history(COLLECTION, case, 'daily')
        for tf in ('daily', 'hourly'):
            record(COLLECTION / case[f'source_{tf}_cache'], case[f'source_{tf}_cache_sha256'])
        for path, digest in case['source_images_sha256'].items():
            record(COLLECTION / path, digest)
        daily = next(b for b in d if b['open_time_ms'] == case['signal_d1_open_time_ms'])
        daily_atr = closed_author_atr(d, case['signal_d1_open_time_ms'], interval_ms=DAY)['value']
        level = case['level']
        start = summary['original_start_ms']
        quotes = []
        for offset in offsets:
            at = start + offset * HOUR
            bar = next(b for b in h if b['close_time_ms'] == at)
            obs = next(x for x in observations if x['scenario_id'] == sid and x['at_ms'] == at)
            atr = closed_author_atr(h, at, interval_ms=HOUR)['value']
            quotes.append(dict(known_at_ms=at, hour_offset=offset,
                closed_H1={k: bar[k] for k in ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')},
                signed_close_distance_percent=(bar['close'] - level) / level * 100,
                closed_author_H1_ATR=atr, signed_close_distance_H1_ATR=(bar['close'] - level) / atr,
                raw=obs['raw'], consumed=obs['consumed'], quote_kind='actual_closed_H1_close_not_intrabar_fill'))
        selected.append(dict(scenario_id=sid, symbol=case['market_symbol'], level=level,
            level_bounds=raw['automatic_confirmation_zone_selection']['level_bounds'],
            entry_resolution=case['entry_resolution'], annotation_anchor_review=summary['annotation_anchor_review'],
            label_cutoff_utc=summary['label_cutoff_utc'],
            original_signal_D1=daily, author_D1_ATR_before_signal_bar=daily_atr,
            D1_close_signed_distance_percent=(daily['close'] - level) / level * 100,
            D1_close_absolute_distance_prior_author_ATR=abs(daily['close'] - level) / daily_atr,
            near_level_close=ledger['near_level_close'], D1_counts=raw['prerequisite_majority']['counts'],
            counted_prerequisites=ledger['facts'],
            at_label_daily_breakout_continuation=raw['daily_breakout_continuation'],
            at_label_automatic_confirmation_zone=raw['automatic_confirmation_zone_selection'],
            at_label_model_readiness=raw['model_readiness'],
            quotes=quotes, raw_first_chronological_signal=summary['raw_first_chronological_signal'],
            first_same_direction_relation=summary['first_same_direction_relation'],
            source_images_sha256=summary['source_images_sha256']))
    c74, c346, c380 = selected
    c74.update(original_image_captions=dict(D1='15 марта 2026 sol / 1) закрытие на уровне',
        H1='открытие дневки / твх: сразу после пробоя уровня'),
        original_images_freshly_visually_inspected=True,
        later_author_correction=dict(path=author_file.relative_to(ROOT).as_posix(), json_pointer=f'/instructions/{author_index}',
                                     **author74),
        timing_authority='Explicit later author correction sets04:00; original image alone does not set that clock time.',
        strongest_candidate=True,
        finding='At explicit corrected04:00 the executor waits; the first sampled LONG is05:00 after a whole H1 beyond the band, one hour later.',
        geometry_explanation='D1 close92.29 exceeds the center92.2573334951 but remains inside upper band92.3002223253. Ledger center body-cross and execution full-band crossing are different conditions.',
        limits=['The04:00 close is0.945905% above the center, not within0.2–0.3%. The05:00 close is farther at1.444510%.',
                'A direct author timing mismatch is established; unrestricted permission for a far entry under every later rule is not established by this report.',
                'The195 prior-ATR-chop zone selector is not active at the04:00 target. No first whole-H1 confirmation is known then.',
                'Prepared approximate_decision flag remains in the frozen case; the separate exact author text is reported without relabelling it.'],
        next_bounded_step='Resolve center-versus-band and closed-break-versus-whole-H1 semantics against this explicit author correction; preserve prior approach/zone/D1 guards. Do not globally lower model thresholds.')
    c346.update(original_image_captions=dict(H1='накопление / закрытие дневки / твх: сразу после закрытия дневки'),
        original_images_freshly_visually_inspected=True, strongest_candidate=False,
        finding='Original immediate D1-close SHORT caption differs from the first sampled SHORT13h later.',
        limits=['The D1-close price53.28 is0.874745% ABOVE the level52.81798, on the incoming side for SHORT.',
                'Later proximity constraints may override the older immediate caption; this is not an unconditional missing-entry verdict.'],
        next_bounded_step='Clarify the source context of the immediate entry and its interaction with current proximity rules before treating13h as an error.')
    c380.update(original_image_captions=dict(
        D1='30 НОЯБРЯ2025 XLM / 1) ЗАКРУГЛЕНИЕ СВЕРХУ / 2) ЗАКРЫТИЕ РЯДОМ С УРОВНЕМ / 3) ЗАКРЫТИЕ НА ЛОЯХ / 4) ПРАКТИЧЕСКИ ОТСУТСТВУЕТ ХВОСТ СНИЗУ',
        H1='ЗАКРЫТИЕ ДНЕВКИ / ТВХ: ПОСЛЕ ТОГО КАК БУДЕТ ПРОЙДЕН1АТР НА ЧАСОВИКЕ ПОСЛЕ ПРОБИТИЯ УРОВНЯ'),
        original_images_freshly_visually_inspected=True, strongest_candidate=False,
        finding='No SHORT is emitted on the30h closed-H1 grid despite the explicitly captioned1ATR-breakout route and three current D1SHORT votes.',
        limits=['The00:00 positive label is a pre-hour proxy: its price remains ABOVE the level, so WAIT at that exact boundary is not a miss.',
                'By01:00 the close is1.641381H1ATR below the level, but3.173452% away. Actual first threshold crossing requires M1 replay; H1 low cannot establish entry time.',
                'The current general chop/1ATR supplement requires positive equal D1 counts; this case is0LONG:3SHORT. Do not erase that intended scope just to match the caption.'],
        next_bounded_step='Inspect the real first-hour M1 crossing and original1ATR entry-family context; keep daily direction and all prior-approach guards.')
    result=dict(schema='learned_wait_source_and_price_candidates_v1', runtime_changed=False, labels_changed=False,
        new_public_calls=0, model_sha256=report['model_sha256'], public_scan_cases=26, public_scan_calls=806,
        status_counts=report['status_counts'], strongest_candidate_id=74, candidate_ids=[74,346,380],
        no_same_direction_on_H1_grid=[r['scenario_id'] for r in report['results'] if r['first_same_direction_relation']=='no_same_direction_signal_on_closed_H1_grid'],
        important_non_candidate=dict(scenario_id=14, source='Parent freshly inspected original D1/H1 images',
            interpretation='The missing buyout context and current0:0 are not evidence of a pure model-readiness error; source context needs its own implementation first.'),
        candidates=selected, conclusion='Prioritize74 as the clearest explicit author-timing discrepancy; none of these diagnostics authorizes a new trade rule or labels allWAIT as missed entries.',
        signals_are_not_fills=True, primary_KB_scope='This report verifies captions, saved author correction, prices and current outputs. It does not derive a new trade rule from a generic lecture; root source review resolves rule semantics separately.',
        source_sha256=SOURCES, code_sha256=current_code,
        producer_sha256=sha(Path(__file__)))
    with (OUT/'learned_wait_candidates.json').open('x',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(dict(all_checks_passed=True, candidate_ids=[74,346,380], strongest_candidate_id=74,
                         report_sha256=sha(OUT/'learned_wait_candidates.json'))))


if __name__ == '__main__':
    main()
