"""Save the author's Oct26 explanation with exact dated identity and bounded scope."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREV = T/'channel_boundary_strength_20261123'

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()
def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    assert not (OUT/'author_reply.json').exists()
    for name in ['manifest.json', 'runtime_after.json', 'root_after.json']:
        for p,h in read(PREV/name).items(): assert sha(ROOT/p)==h, p
    roots = [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json', ROOT/'.gitignore']
    for p in roots:
        target = OUT/'source_checkpoint'/p.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(p.read_bytes())
    save(OUT/'root_before.json', {rel(p):sha(p) for p in roots})
    save(OUT/'runtime_before.json', read(PREV/'runtime_after.json'))
    save(OUT/'frozen_previous_stage.json', read(PREV/'manifest.json'))
    previous_question = read(PREV/'questions.json')['pending'][0]
    quote = 'не особо понял твой вопрос. Но можно сказать что хаи 26 октября являются уровнем, от которого пошел откат вниз до лоёв 4 ноября'
    record = dict(schema='author_dated_level_reaction_clarification_v1',
        id='A20261123_BTC_OCT26_LEVEL_REACTION_TO_NOV4',
        recorded_utc=datetime.now(timezone.utc).isoformat(),
        source='direct_user_message', verbatim=quote,
        in_reply_to=previous_question['id'], original_question=previous_question['question'],
        author_said_question_not_clear=True,
        author_confirmed=dict(level_exists=True, reaction_from='2025-10-26 High',
            reaction_to='2025-11-04 Low', direction='down', interval='D1', symbol='BTCUSDT'),
        analyst_identity_resolution=dict(price=115583.0, date='2025-10-26', kind='High',
            year_and_instrument_from_question=True, price_from_frozen_market_not_user_quote=True,
            distinct_from=dict(price=115749.0,date='2025-10-12',kind='High')),
        old_hypothesis=dict(end_prior_reaction_solely_at_Oct27_Oct28_chop='not_authorized_and_not_implemented'),
        not_specified=['working_or_local_usage', 'priority_over_neighbors', 'general_reaction_termination_rule',
            'revocation_of_historical_J0242_selection_rejection', 'trade_entry_or_profitability'],
        previous_scope_warning='The earlier question discussed115749; this reply names the Oct26 high. Do not merge dated origins by price proximity.',
        source_hashes={rel(PREV/'questions.json'):sha(PREV/'questions.json'),
            rel(PREV/'reaction_review/chart.png'):sha(PREV/'reaction_review/chart.png'),
            rel(PREV/'reaction_review/brief_sourcefacts.json'):sha(PREV/'reaction_review/brief_sourcefacts.json')})
    save(OUT/'author_reply.json', record)
    question_id = 'BTC_OCT26_2025_LEVEL_WORKING_OR_LOCAL'
    save(OUT/'questions.json', dict(
        resolved=[dict(id=previous_question['id'], status='resolved_specific_reaction_preserved_no_general_termination_rule',
            answer=quote, source='author_reply.json')],
        pending=[dict(id=question_id, status='asked_waiting_for_author',
            question='Уточню проще: уровень по хаю 26 октября 2025 оставляем на рабочем графике для поиска сделок или считаем его локальным, который можно учитывать только при очень хорошей ТВХ? Реакцию вниз до 4 ноября в обоих случаях сохраняю.',
            options=['Оставляем в рабочих уровнях','Только локальный, при очень хорошей ТВХ','Реакция есть, но линию не оставляем'],
            answer=None, dependency='final working-selection label, not existence or author reaction attribution')],
        no_response_is_not_confirmation=True))
    old_sources = read(PREV/'source_review/report.json')
    contexts = []
    for x in old_sources['primary_contexts']:
        if x['id'] in ['later_LP_confirmation','additional_contacts_strength','channel_relative_local_level']:
            p=ROOT/x['path']
            assert sha(p)==x['sha256']
            lines=p.read_text(encoding='utf-8').splitlines()
            contexts.append(dict(id=x['id'], path=x['path'], sha256=sha(p),
                line_start=x['line_start'],line_end=x['line_end'],
                excerpt='\n'.join(lines[x['line_start']-1:x['line_end']])))
    save(OUT/'primary_source_review.json', dict(
        schema='author_oct26_primary_context_review_v1', contexts=contexts,
        interpretation=['The direct author reply controls the reviewed Oct26 reaction.',
            'Existing KB separates local levels and stronger boundaries; existence does not itself resolve usage.',
            'Later confirmations and LP may strengthen existing lines; physical contacts are not deleted.',
            'No newly invented numerical threshold or blanket termination at any chop.'],
        implementation_changed=False, all_past_source_groups_reviewed=False))
    print(json.dumps(dict(author_reply_saved=True, previous_question_resolved=True,
        dated_price=115583.0, selection_role_pending=question_id), ensure_ascii=False))

if __name__=='__main__': main()
