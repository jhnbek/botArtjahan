"""Record the author's new comparison before testing ordinary origin strength."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'author_97963_roles_20261015'
PREVIOUS = T/'PN_history_resume_20261016'
Q = T/'level_chop_context_20261014'
RAW = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, data):
    path = OUT/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    checkpoint = OUT/'source_checkpoint'
    checkpoint.mkdir(exist_ok=False)
    for path in [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', ROOT/'.gitignore',
                 T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(path, checkpoint/path.name)
    shutil.copytree(PREVIOUS/'mirror_candidate', OUT/'candidate',
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    inputs = [RAW, BASE/'source_preferences_v12.json', BASE/'role_supervision.json',
              PREVIOUS/'mirror_result/snapshot.json', PREVIOUS/'mirror_result/preselection.json',
              PREVIOUS/'pending_author_question.json', PREVIOUS/'comparison_108955/chart_facts.json',
              PREVIOUS/'independent_history_review.json',
              ROOT/'_knowledge_base/user_level_feedback.jsonl']
    inputs.extend((PREVIOUS/'mirror_candidate').rglob('*.py'))
    write('source_bindings.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs})
    runtime = [*(ROOT/'knowledge_bot').glob('*.py'), T/'ACTIVE_SCENARIO_MODEL.json',
               T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in runtime})
    quote = ('у уровня от 16 июня нету сильной реакции от уровня и это видно (разве там есть '
             'сильное начало движения? нету.)\n\nя вижу всего лишь два бара, которые совпадают '
             'с этим уромнем.\n\nа у ровня от 29 авугста мы видим сильное движение цены от этого уровня')
    write('author_instruction.json', dict(
        schema='author_reaction_priority_comparison_v1', recorded_utc=datetime.now(timezone.utc).isoformat(),
        source_kind='direct_user_reply_to_pending_comparison', quote=quote,
        answered_question_id='BTC_Jun16_later_mirror_vs_Aug29',
        preceding_question=read(PREVIOUS/'pending_author_question.json')['question'],
        context_binding=dict(symbol='BTCUSDT', interval='1d', year=2025,
                             weak_origin=dict(date='2025-06-16', wick='high', price=108955.5),
                             strong_origin=dict(date='2025-08-29', wick='low', price=107432.6),
                             dates_and_prices_bound_from_preceding_question_not_verbatim_quote=True),
        interpretation=dict(
            stronger_neighbor='August29 origin with strong movement away',
            weaker_neighbor='June16 matching bars without strong beginning of movement',
            comparative_selection_resolved=True,
            two_matching_bars_is_author_observation_not_universal_maximum_contact_count=True,
            later_mirror_does_not_overturn_this_comparison=True,
            no_global_ban_on_limit_or_mirror_levels=True,
            no_new_body_ATR_distance_duration_or_score_threshold=True),
        supplied_to_detector=False, supplied_to_evaluator=True))
    write('question_resolution.json', dict(status='resolved_by_author',
        question_id='BTC_Jun16_later_mirror_vs_Aug29', source='author_instruction.json',
        previous_question_path=(PREVIOUS/'pending_author_question.json').relative_to(ROOT).as_posix(),
        previous_question_preserved_as_history=True, pending_questions=[],
        general_reaction_detector_still_requires_validation=True))
    print('Author reply, checkpoint and isolated candidate saved.', flush=True)


if __name__ == '__main__':
    main()
