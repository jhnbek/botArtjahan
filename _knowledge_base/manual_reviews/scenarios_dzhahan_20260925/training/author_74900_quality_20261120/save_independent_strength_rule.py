"""Preserve the author's independent comparison rule and prepare its implementation."""
from datetime import datetime, timezone
import shutil
from common import *


def main():
    target = OUT / 'author_independent_strength.json'
    assert not target.exists(), 'The exact source is already preserved'
    source_id = 'A20261120_INDEPENDENT_LEVEL_STRENGTH'
    source = dict(
        id=source_id,
        verbatim='касание 15 сентября не должно подавляться и-за распила, когда мы сравниваем силу уровня, мы должны сравнивать их так, будто бы другого уровня не существует',
        source_kind='direct_user_instruction', verified_verbatim_chat=True,
        received_utc=datetime.now(timezone.utc).isoformat(),
        scope='Generic comparison of strength of existing levels',
        independent_strength=True,
        foreign_line_roles_must_not_suppress_own_confirmations=True,
        native_own_LP_chop_geometry_preserved=True,
        explicit_manual_constraints_preserved=True,
        no_required_foreign_owner_certificate_for_strength=True,
        applies_to_all_compared_levels_not_only_74900=True,
        numeric_threshold_changed=False,
        discovery_admission_trading_rules_not_redefined=True,
        own_strength_distinct_from_neighbor_selection=True,
        example=dict(symbol='BTCUSDT', interval='1d', level=74900.,
                     confirmation_day='2026-09-15', year_from_reviewed_history=2026))
    save(target, source)
    prefs_path = OUT / 'source_preferences_v39.json'
    prefs = read(prefs_path)
    prefs['sources'][source_id] = dict(path=rel(target), sha256=sha(target),
        json_pointer='/verbatim', quote=source['verbatim'], source_kind=source['source_kind'],
        verified_verbatim_chat=True)
    prefs.setdefault('author_strength_comparison_policies', []).append(dict(
        id='INDEPENDENT_OWN_LEVEL_STRENGTH', source_id=source_id,
        evaluate_each_level_without_other_level_roles=True,
        foreign_chop_does_not_cancel_own_contact=True,
        keep_own_LP_chop_and_manual_constraints=True,
        keep_closed_history_clock=True, round_bonus_not_duplicated=True,
        selection_spacing_is_separate=True, applies_generically=True))
    prefs['version_note'] += ' Generic strength comparison now explicitly ignores foreign-level suppression; own geometry remains.'
    prefs['v39_extension']['independent_strength_source_id'] = source_id
    save(prefs_path, prefs)
    assert not (OUT / 'candidate').exists(), 'Do not overwrite candidate work'
    shutil.copytree(BASE / 'candidate', OUT / 'candidate',
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    save(OUT / 'candidate_before.json', {p.relative_to(OUT/'candidate').as_posix():sha(p)
        for p in (OUT/'candidate').rglob('*.py')})
    save(OUT / 'candidate_parent.json', dict(path=rel(BASE/'candidate'),
        all_files_copied_before_edits=True, active_baseline_unchanged=True))
    print('Exact rule and generic policy saved; isolated candidate copied from active baseline.')


if __name__ == '__main__':
    main()
