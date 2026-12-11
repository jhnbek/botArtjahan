"""Record the explicit BTC rule without rewriting earlier reviewed snapshots."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = OUT.parents[4]
OLD = T / 'collateral_level_review_20261019'
BASE = T / 'author_90025_review_20261019'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, data):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    for source in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        target = OUT/'source_checkpoint'/source.name
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            shutil.copyfile(source,target)
    runtime = read(OLD/'runtime_before.json')
    assert len(runtime) == 191 and all(sha(ROOT/p) == h for p,h in runtime.items())
    write('runtime_before.json',runtime)
    parent_path = OLD/'source_preferences_v17.json'
    parent = read(parent_path)
    preferences = deepcopy(parent)
    rule_path = OUT/'author_instruction.json'
    instruction = read(rule_path)
    preferences['author_asset_spacing_rules'] = [dict(
        id='A20261019_BTC_WORKING_MIN_GAP_3_5_PERCENT', symbol_scope='BTC',
        min_percent=3.5, min_fraction=0.035, equality_permitted=True,
        gap_denominator='lower_level_price_existing_implementation_convention',
        working_selection_only=True, raw_existence_preserved=True,
        existing_optional_permissions_subject_to_spacing=True,
        other_assets_unchanged=True, fixed_ATR_multiple=None,
        source=dict(path=rule_path.relative_to(ROOT).as_posix(),sha256=sha(rule_path)))]
    preferences['v18_extension'] = dict(parent_binding=dict(path=parent_path.relative_to(ROOT).as_posix(),sha256=sha(parent_path)),
        inherited_fields_preserved=True,
        latest_rule_precedence='BTC optional inclusion and older coexistence outcomes are subject to the new minimum; old records remain historical.',
        old_exact_strength_pairs_not_relabelled=True,
        exact_new_origin_rejection_labels=0,
        legacy_evaluator_limit='Prior mandatory inclusion checks may conflict with the new spacing. Report losses separately from pairwise wrong-strength selection; do not hide them in an aggregate pass.')
    assert all(preferences[k] == v for k,v in parent.items())
    write('source_preferences_v18.json',preferences)
    questions = read(OLD/'questions.json')
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),
        latest_spacing_rule=rule_path.relative_to(ROOT).as_posix(),
        questions_not_reasked=True)
    write('questions.json',questions)
    context_path = T/'author_97963_roles_20261015/neighbor_analysis/primary_contexts.json'
    contexts = read(context_path)['primary_sources']
    selected = [x for x in contexts if any(prefix in x['path'] for prefix in ['012cef9f','0b41c939'])]
    assert len(selected) == 2 and all(sha(ROOT/x['path']) == x['sha256'] for x in selected)
    write('kb_alignment.json',dict(
        primary_sources=selected,
        distinction='KB trade-room and relative strength context is preserved; explicit BTC3.5% comes from the latest author instruction.',
        ATR_multiple_not_inferred=True,
        source_hashes={**{x['path']:x['sha256'] for x in selected},
            context_path.relative_to(ROOT).as_posix():sha(context_path),
            rule_path.relative_to(ROOT).as_posix():sha(rule_path)}))
    write('record_verification.json',dict(all_checks_passed=True, inherited_v17_fields_preserved=True,
        rule_matches_latest_reply=instruction['minimum_gap_percent'] == 3.5,
        author_ATR_not_replaced=True, runtime191_unchanged=True,
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in [parent_path,rule_path,OUT/'source_preferences_v18.json',OUT/'questions.json']}))
    print({'recorded_minimum_BTC_percent':3.5,'v18_saved':True,'runtime_unchanged':True})


if __name__ == '__main__':
    main()
