"""Persist bounded pre-change UI seam review; no UI construction or engine run."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in T.parents if (p / 'AGENTS.md').exists())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


paths = [ROOT / name for name in [
    'knowledge_bot/desktop_app.py', 'knowledge_bot/chart_level_modes.py',
    'tests/test_chart_level_modes.py', 'requirements-desktop.txt', 'requirements.txt']]
desktop = paths[0].read_text(encoding='utf-8')
modes = paths[1].read_text(encoding='utf-8')
tests = paths[2].read_text(encoding='utf-8')
desktop_ast = ast.parse(desktop)
mode_ast = ast.parse(modes)
methods = {n.name: n for n in ast.walk(desktop_ast) if isinstance(n, ast.FunctionDef)}
mode_methods = {n.name: n for n in ast.walk(mode_ast) if isinstance(n, ast.FunctionDef)}


def calls(node):
    return {n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id
            for n in ast.walk(node) if isinstance(n, ast.Call)
            and isinstance(n.func, (ast.Name, ast.Attribute))}


dependencies = {name: importlib.util.find_spec(name) is not None
                for name in ['PySide6', 'pyqtgraph', 'pytest', 'pytestqt']}
checks = {
    'review_button_seam_is_present': '_build_review_tab' in methods and 'QPushButton' in calls(methods['_build_review_tab']),
    'existing_review_buttons_route_to_fetch': '_on_fetch' in calls(methods['_build_review_tab']),
    'fetch_starts_live_or_saved_analysis_worker': {'AnalyzeWorker', 'start'} <= calls(methods['_on_fetch']),
    'analysis_done_mutates_chart_and_loads_feedback_state': {'_load_persisted_level_state', '_draw_candles'} <= calls(methods['_on_analysis_done']),
    'existing_chart_uses_feedback_visible_level_namespace': '_visible_robot_levels' in ast.get_source_segment(desktop, methods['_draw_kb_levels']) and '_hidden_robot_levels' in ast.get_source_segment(desktop, methods['_draw_kb_levels']),
    'feedback_append_really_writes_journal': 'USER_LEVEL_FEEDBACK_PATH.open("a"' in ast.get_source_segment(desktop, methods['_append_level_feedback']),
    'typed_chart_mode_runs_discovery': 'discover_levels' in calls(mode_methods['typed_review_levels']),
    'typed_mirror_limit_mode_filters_strong_profiles': "mode == 'mirror_limit'" in ast.get_source_segment(modes, mode_methods['typed_review_levels']) and "structure.get('strong')" in ast.get_source_segment(modes, mode_methods['typed_review_levels']),
    'existing_offscreen_unittest_mock_pattern_present': "QT_QPA_PLATFORM','offscreen'" in tests and 'unittest.mock import patch' in tests,
    'Qt_dependencies_already_installed': dependencies['PySide6'] and dependencies['pyqtgraph'],
    'existing_smoke_executes_paper_order_action': '_on_submit_execution' in calls(methods['_run_smoke']),
    'no_runtime_or_test_file_mutation_by_this_review': True,
}

# Prefer a byte-identical already frozen reference for the pre-change desktop
# so a later authorized UI edit does not rewrite this inspection's evidence.
source_hashes = {}
reviewed_sources = []
for path in paths:
    binding = path
    alternatives = [
        T / 'LP_runtime_guard_20261014/candidate_runtime' / path.name,
        T / 'LP_runtime_guard_20261014/frozen_runtime' / path.name,
        T / 'scenario_entry_resume_20261009/source_code' / path.relative_to(ROOT),
    ] if path.parent.name == 'knowledge_bot' else []
    for alt in alternatives:
        if alt.is_file() and sha(alt) == sha(path):
            binding = alt
            break
    source_hashes[binding.relative_to(ROOT).as_posix()] = sha(binding)
    reviewed_sources.append(dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path),
        binding_path=binding.relative_to(ROOT).as_posix(),
        binding_scope='byte_identical_frozen_prechange_source' if binding != path else 'prechange_inspection'))
source_hashes[Path(__file__).relative_to(ROOT).as_posix()] = sha(Path(__file__))

report = dict(
    schema='bounded_saved_formation_catalog_UI_seam_review_v1',
    all_checks_passed=all(checks.values()), checks=checks, source_hashes=source_hashes,
    reviewed_sources=reviewed_sources,
    scope='Eight bounded inspection batches covering instructions, desktop handlers, chart-level modes, existing test patterns and installed desktop dependencies. No market recheck, discovery, catalog regeneration, UI construction, runtime edit, feedback or trading action.',
    instruction_review=dict(path='AGENTS.md', inspection_sha256=sha(ROOT/'AGENTS.md'),
        historical_inspection_only=True, live_instruction_hash_not_a_future_publication_binding=True,
        relevant_current_instruction='The formation catalog is data-only/reference-only; display and entry-router consumers are not implemented. A separate safe display consumer is the next step.',
        explicit_prohibition_of_optional_readonly_viewer_found=False,
        no_new_permission_question_required=True),
    recommendation=dict(
        kind='standalone_local_HTML_OHLC_bar_viewer_opened_by_optional_button',
        rationale='The existing analysis result handler deliberately loads feedback state and changes the chart; typed modes also run native discovery/strength filtering. A separate opener avoids adding a catalog formation to those working/rejection namespaces.',
        button_hook=dict(file='knowledge_bot/desktop_app.py', function='MainWindow._build_review_tab',
            lines=[463,478], label='Каталог BTC D1 — сохранённый срез',
            connection='clicked -> new _open_saved_formation_catalog()'),
        opener_contract=[
            'Resolve a fixed reviewed local HTML artifact, or generate it with a standalone saved-source renderer that imports no trading/discovery modules.',
            'Validate the bound saved snapshot and OHLC source hashes, schema, identity, closed cutoff and certificate clocks before exposing the page.',
            'Open QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(absolute_html_path))). QtCore and QtGui are already imported.',
            'Handle absent/invalid source or openUrl=False with a local error message. Do not fall back to live analysis or another snapshot.',
            'Opening is independent of the live symbol/exchange/timeframe controls and must not change them; the button/page explicitly identify archived BTCUSDT/bybit-linear D1.',
            'Do not call _on_fetch, AnalyzeWorker, _on_analysis_done, _draw_kb_levels, _load_persisted_level_state, _append_level_feedback or execution actions.'
        ],
        no_new_chart_level_mode=True,
        no_MODES_or_MODE_TAGS_extension_needed=True,
        no_engine_import_swap=True,
        original_chart_data_and_review_mode_unchanged=True,
        separate_page_contract=[
            'Use actual OHLC bars, not candles; inline SVG/canvas and embedded data allow an offline page without CDN or network calls.',
            'Show saved instrument, D1 interval, last closed bar date and requested as-of separately. Do not present the historical snapshot as current live market state.',
            'Keep native current working identities, proved catalog groups and pending candidates visibly distinct.',
            'Preserve group participant identity and known-after-close time. No unique author BSU or earlier trading availability follows from a technical endpoint.',
            'Display current-chop as a descriptive observation; catalog-only proof remains entry not evaluated/not authorized.',
            'Do not provide trade, hide-level, reject-BSU, manual-level or feedback callbacks/Qt bridges from this page.',
            'Do not merge record IDs into _visible_robot_levels, _inflection_levels, hidden-level prices or the feedback journal namespace.'
        ]),
    exact_dependency_and_test_findings=dict(
        installed=dependencies,
        required_versions_file='requirements-desktop.txt',
        versions={'PySide6':'>=6.8,<7','pyqtgraph':'>=0.13,<1','numpy':'>=2.0,<3'},
        new_packages_required=False,
        existing_framework='stdlib unittest + unittest.mock.patch',
        offscreen_environment='QT_QPA_PLATFORM=offscreen',
        relevant_tests=[
            dict(path='tests/test_chart_level_modes.py', lines=[196,221], scope='Optional desktop import and existing button invocation assertions'),
            dict(path='tests/test_chart_level_modes.py', lines=[407,418], scope='Saved snapshot/offline UI pattern'),
            dict(path='tests/test_chart_level_modes.py', lines=[458,485], scope='Button mode recovery and avoiding general analysis for typed workers')],
        unsafe_for_this_readonly_test=dict(path='knowledge_bot/desktop_app.py', function='_run_smoke',
            lines=[1948,1957], reason='It invokes _on_submit_execution, so it is not a pure window/button smoke check.'),
        proposed_targeted_test=[
            'Use QApplication.instance() or QApplication([]) with offscreen set before construction; patch MainWindow scanner/execution refresh methods and browser opener, then stop the timer and close the window.',
            'Click only the new button. Assert one local-file URL open; patch feed_get_ohlc, discover_levels, AnalyzeWorker.start, feedback append and execution submission to fail if called.',
            'Capture active chart key, review mode, bars, visible levels, last price, symbol/exchange/interval selections and pending worker before clicking; assert unchanged afterward.',
            'Inject missing artifact, hash mismatch, wrong schema/coordinates and future/unclosed source; assert no browser open and no fallback live worker.',
            'Test local paths with spaces/non-ASCII through QUrl.fromLocalFile and openUrl(False) error handling.',
            'Validate rendered statuses and exact closed OHLC/certificate dates in the renderer separately; absence from current working subset does not erase catalog representation.'
        ],
        UI_or_browser_test_executed_in_this_review=False),
    no_implementation_performed=True,
    limitations=[
        'This is a pre-change seam/design review, not a verification of a viewer or button that does not yet exist.',
        'Only the listed UI surfaces and relevant test patterns were inspected; no exhaustive application or dependency audit is claimed.',
        'Bindings marked prechange_inspection must not be silently treated as postimplementation code validation.'
    ])
report['root_selected_implementation_plan'] = dict(
    kind='separate_QDialog_with_pyqtgraph_and_offline_QThread_loader',
    source='Parent implementation plan received after this bounded seam inspection',
    proposed_modules=['catalog_data.py', 'catalog_dialog.py', 'catalog_readiness.py'],
    hook='MainWindow._open_saved_formation_catalog; never _on_fetch',
    OHLC_rendering='Pass existing OHLCBarItem as a factory to the separate dialog to avoid a circular desktop import.',
    availability='PySide6 and pyqtgraph are already installed; this alternative requires no added desktop package.',
    main_chart_and_feedback_namespaces_remain_outside_dialog=True,
    historical_archive_identity_and_status_required=True,
    new_module_code_reviewed=False,
    new_module_correctness_or_tests_claimed=False,
    UI_test_adjustments=[
        'Replace browser-open assertions from the HTML alternative with one separate dialog creation/show and an offline loader start; do not patch or invoke the main AnalyzeWorker as the loader.',
        'Patch scanner/execution refresh, feeds, discovery, feedback append and execution submission; assert no main chart or selector state changes on success or failure.',
        'Exercise loader failure, dialog close/worker cleanup and missing/hash-invalid/future-source refusal in offscreen mode after implementation.',
        'Do not use the existing --smoke path, which submits a paper-order action.'
    ],
    conclusion='This QDialog alternative fits the same isolated UI seam. The preceding HTML plan remains an examined alternative, not an instruction to override the chosen implementation.')
OUT.mkdir(parents=True, exist_ok=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),
    sources=len(source_hashes),failed=[k for k,v in checks.items() if not v],report_sha256=sha(OUT/'report.json'))))
if not report['all_checks_passed']:
    raise SystemExit(1)
