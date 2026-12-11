"""Independent, read-only production PN callsite audit and bounded direct probes."""
from __future__ import annotations

import ast
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path[:0] = [str(ROOT), str(ROOT / 'knowledge_bot')]
sys.stdout.reconfigure(encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def main():
    paths = sorted((ROOT / 'knowledge_bot').glob('*.py'))
    before = {rel(p): sha(p) for p in paths}
    calls = []
    numeric_16 = []
    retired_calls = []
    subjects = {'is_paranormal_range', 'is_paranormal_body', 'paranormal_bar',
                'is_paranormal', 'prior_author_atr_observation',
                'prior_author_atr_for_bar', 'analyze_close_at_extreme'}
    for path in paths:
        source = path.read_text(encoding='utf-8-sig')
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = (node.func.id if isinstance(node.func, ast.Name)
                        else node.func.attr if isinstance(node.func, ast.Attribute) else '')
                if name in subjects:
                    row = dict(path=rel(path), line=node.lineno, callee=name,
                               expression=ast.get_source_segment(source, node))
                    calls.append(row)
                    if name == 'is_paranormal_body':
                        retired_calls.append(row)
            if isinstance(node, ast.Constant) and type(node.value) is float and node.value == 1.6:
                numeric_16.append(dict(path=rel(path), line=node.lineno,
                                       line_text=source.splitlines()[node.lineno-1]))

    from knowledge_bot.detector_prototype import is_paranormal_range, is_paranormal_body
    from knowledge_bot.paranormal_scale import prior_author_atr_observation
    from knowledge_bot.level_structure import paranormal_bar
    from knowledge_bot.train_market_scenario_models import load_prepared_cases, _check_hashes
    import scn002_strict_kb_backtest as strict
    import scn002_spec_driven_backtest as spec

    probes = []

    def check(name, passed, evidence=None):
        probes.append(dict(name=name, passed=bool(passed), evidence=evidence))

    def raises(name, fn, match):
        try:
            fn()
        except ValueError as exc:
            check(name, match in str(exc), str(exc))
        else:
            check(name, False, 'did_not_raise')

    check('central_exact_inclusive_boundary', is_paranormal_range(101.8, 100., 1.))
    check('no_market_size_tolerance_below_boundary', not is_paranormal_range(101.7999999, 100., 1.))
    check('large_price_genuinely_below_boundary', not is_paranormal_range(1e16+2, 1e16, 2.))
    check('zero_range_never_PN', not is_paranormal_range(100., 100., 1e-20))
    check('invalid_and_unknown_ATR_never_PN', all(not is_paranormal_range(118., 100., v)
        for v in (None, True, '10', float('nan'), float('inf'), 0., -1.)))
    raises('retired_body_API_does_not_reinterpret_open_close', lambda: is_paranormal_body(118,100,10), 'retired')

    day = 86_400_000
    week = 7*day
    monday = int(datetime(2023,1,2,tzinfo=timezone.utc).timestamp()*1000)
    weekly = [dict(open_time_ms=monday+i*week, open=101.,high=102.,low=100.,close=101.)
              for i in range(11)]
    w = prior_author_atr_observation(weekly,10)
    check('W1_Monday_phase_is_causal', w['status']=='known' and w['value']==2.
          and w['phase_ms']!=0 and max(w['source_close_times_ms'])==weekly[10]['open_time_ms'], w)
    subject_poison = copy.deepcopy(weekly)
    subject_poison[-1] = {'open_time_ms': weekly[-1]['open_time_ms'], 'high': object()}
    subject_poison.append(object())
    check('subject_and_future_OHLC_not_read_by_ATR_provider',
          prior_author_atr_observation(subject_poison,10)==w)
    check('W1_explicit_interval_equal', prior_author_atr_observation(weekly,10,interval_ms=week)==w)
    monthly = [dict(open_time_ms=int(datetime(2023,i+1,1,tzinfo=timezone.utc).timestamp()*1000),
                    open=101.,high=102.,low=100.,close=101.) for i in range(11)]
    m = prior_author_atr_observation(monthly,10)
    check('calendar_months_normalize_formula_only', m['status']=='known' and m['value']==2.
          and m['cadence']=='calendar_month_UTC' and m['formula_time_coordinates_normalized']
          and m['source_open_times_ms']==[b['open_time_ms'] for b in monthly[:10]]
          and m['source_close_times_ms']==[b['open_time_ms'] for b in monthly[1:]], m)

    damaged = {}
    damaged['short_warmup'] = (weekly[:10],9)
    gap = copy.deepcopy(weekly); gap[4]['open_time_ms'] += day
    damaged['one_missing_week_not_synthesized'] = (gap,10)
    bad = copy.deepcopy(weekly); bad[4]['high'] = float('nan')
    damaged['invalid_prior_OHLC'] = (bad,10)
    flat = copy.deepcopy(weekly); flat[4].update(open=100.,high=100.,low=100.,close=100.)
    damaged['zero_prior_range_no_fallback'] = (flat,10)
    missing = copy.deepcopy(weekly); missing[4].pop('open_time_ms')
    damaged['missing_prior_timestamp'] = (missing,10)
    for name, (bars,index) in damaged.items():
        result = prior_author_atr_observation(bars,index)
        check(name, result['status']=='unknown' and result['value'] is None
              and result['legacy_ATR_fallback_used'] is False, result)

    objs = [SimpleNamespace(open_time=b['open_time_ms'], **{k:b[k] for k in ('open','high','low','close')})
            for b in weekly]
    objs[-1] = SimpleNamespace(open_time=weekly[-1]['open_time_ms'], open=201.,high=203.6,low=200.,close=202.)
    check('level_PN_ignores_legacy_structural_ATR_argument',
          paranormal_bar(objs,10,.001,1) is True and paranormal_bar(objs,10,99999.,999) is True)
    check('level_PN_short_history_cannot_fallback', paranormal_bar(objs[1:],9,.001,1) is False)
    raises('strict_custom_threshold_cannot_override_class',
           lambda: strict.backtest_symbol('TEST',[],strict.Params(paranormal_atr_mult=1.6)), 'fixed_at_1_8')
    raises('spec_custom_threshold_cannot_override_class',
           lambda: spec.approach_features([],0,100,1,'long',spec.SpecParams(paranormal_atr_mult=2.0)), 'fixed_at_1_8')
    check('strict_default_empty_readonly_run', strict.backtest_symbol('TEST',[],strict.Params())==[])

    # Default must still reject historical features whose current producer changed.
    raises('corpus_default_remains_strict', lambda: load_prepared_cases(), 'prepared_source_changed')
    archive = OUT/'source_code'/'knowledge_bot'
    cases, preparation, provenance = load_prepared_cases(feature_code_root=archive)
    check('explicit_archived_producer_is_verified_and_marked', len(cases)==404
          and provenance['stored_features_are_historical'] is True
          and provenance['current_features_rebuilt_by_loader'] is False
          and provenance['explicit_historical_feature_code_root']==str(archive.resolve()),
          dict(cases=len(cases), feature_code_sha256=provenance['feature_code_sha256'],
               cases_sha256=provenance['cases_sha256']))
    raises('provenance_missing_required_hashes_rejected',
           lambda: _check_hashes(ROOT,{}, {'required.py'}), 'missing_required')
    raises('provenance_path_traversal_rejected',
           lambda: _check_hashes(ROOT,{'../outside.py':'0'*64}), 'outside_source_root')
    raises('provenance_wrong_digest_rejected',
           lambda: _check_hashes(ROOT,{'knowledge_bot/detector_prototype.py':'0'*64}), 'prepared_source_changed')

    after = {rel(p): sha(p) for p in paths}
    changed = [p for p in before if after[p]!=before[p]]
    check('production_sources_unchanged_during_audit', not changed, changed)
    check('no_current_retired_body_calls', not retired_calls, retired_calls)
    check('numeric_1_6_only_display_pen_width', all(r['path']=='knowledge_bot/desktop_app.py'
          and 'mkPen' in r['line_text'] for r in numeric_16), numeric_16)
    source_paths = [OUT/'author_instruction.json', ROOT/'AGENTS.md',
        ROOT/'knowledge/catalog/lectures/1627fea7259a92d6d338819aa97614453c9225eaab35c1762e19db2d34472b69/transcript_segment-0001.md',
        ROOT/'tests/corpus_fixture.py', OUT/'source_code/knowledge_bot/prepare_market_training.py']
    report = dict(schema='independent_current_PN_callsite_audit_v1',
        generated_at_utc=datetime.now(timezone.utc).isoformat(), audit_only=True,
        runtime_or_test_edits=False, broad_replay_executed=False,
        scope=dict(production_python_modules=len(paths), code_root='knowledge_bot',
            historical_archives_rewritten=False, feature_descriptors_are_not_PN_votes=True),
        author_rule='Full High-Low >= 1.8 author ATR known before the assessed bar; all current PN computations.',
        primary_context=dict(path=rel(source_paths[2]), lines=[69,150],
            range_definition_lines=[71,85], inclusive_PN_definition_lines=[125,143]),
        source_sha256={rel(p):sha(p) for p in source_paths},
        code_sha256=before, audit_script_sha256=sha(Path(__file__)),
        callsites=sorted(calls,key=lambda x:(x['path'],x['line'])),
        retired_body_calls=retired_calls, numeric_1_6_occurrences=numeric_16,
        probes=probes, counts=dict(probes=len(probes), passed=sum(p['passed'] for p in probes),
                                 direct_classifier_calls=sum(c['callee']=='is_paranormal_range' for c in calls)),
        source_changes_during_audit=changed,
        blocking_findings=[p['name'] for p in probes if not p['passed']],
        reviewed_dataflow=[
            'Level discovery, reinforced round origin and level-selection confluence delegate paranormal_bar; its compatibility ATR/lookback arguments do not normalize PN.',
            'Detector/approach/spec/strict PN uses prior_author_atr_observation or prior_author_atr_for_bar, not their other structural/risk ATR arguments.',
            'D1/H1 scenario PN uses closed_author_atr before each assessed open; legacy LP geometry does not change the PN denominator.',
            'Daily ledger supplies author prior closed D1 ATR to close-at-extreme even under explicitly requested historical geometry.',
            'The only current numeric 1.6 constant is desktop pen width. Retired body API raises and has no current production callers.',
            'Model body/range/impulse descriptors remain continuous; there is no numeric PN classifier in either frozen legacy feature extractor or author feature extractor.',
            'H1 accumulation exceptions affect premises, not PN class; directional wick remains separately <=10% of body. Explicit PN-withdrawal review remains versioned author supervision.',
            'W1 preserves exchange phase; calendar month arithmetic uses sequential formula coordinates but retains actual close provenance. Unknown prefixes cannot use legacy ATR.',
            'Explicit feature_code_root changes only the checked historical producer directory: cases/source/review/image/cache hashes, containment, feature schema and fixed-group checks still execute; default never auto-falls back.'
        ],
        limitations=[
            'This checks PN classification and its denominator, not every other historical structural/risk calculation in legacy CLI tools.',
            'Boolean compatibility wrappers fail closed (False) for unknown ATR; the shared observation retains status=unknown. They must not be treated as author-confirmed non-PN labels.',
            'The provider infers interval closure from ten contiguous opening timestamps; its API assumes bar cadence, not a separate external wall-clock clock. Current callers assess already observed bars/prefixes.',
            'Explicit archived corpus loading validates stored historical vectors; it does not recompute them or establish that current model weights have been refitted.',
            'Historical artifacts, labels, images, model acceptance, full-corpus execution and profitability were not modified or re-evaluated in this bounded audit.'
        ])
    target = OUT/'final_PN_callsite_audit.json'
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(path=rel(target),sha256=sha(target),counts=report['counts'],
                         blocking_findings=report['blocking_findings']),ensure_ascii=False))
    if report['blocking_findings']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
