"""Save the author's changed working choice, reusing the existing robot identity."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
OLD = T / 'author_89828_revision_20261029'
SOURCE = 'A20261029_KEEP_ROBOT88560_REMOVE_AUTHOR89828'
POS = 'A20261029_APR02_88560_WORKING_ACCEPTED'
NEG = 'A20261029_89828_WORKING_WITHDRAWN'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p):
    return p.relative_to(ROOT).as_posix()


def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    assert not (OUT / 'author_reply.json').exists(), 'Choice already saved'
    old_path = OLD / 'source_preferences_v37.json'
    before = read(old_path)
    prefs = deepcopy(before)
    guards = {**read(OLD / 'protected_inputs.json'), **read(OLD / 'manifest.json')}
    runtime = read(OLD / 'runtime_before.json')
    for path, digest in {**guards, **runtime}.items():
        assert sha(ROOT / path) == digest, path
    save(OUT / 'protected_inputs.json', guards)
    save(OUT / 'runtime_before.json', runtime)
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md', 'TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        source = ROOT / name if name.endswith('.md') else T / name
        target = OUT / 'source_checkpoint' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    reply = dict(id=SOURCE, source='direct_user_messages_in_current_conversation',
        verbatim='я передумал, нужно удалить мой авторсий уровень 89 828 и оставить уровень робота 88 560',
        clarification_verbatim='здесь сверять цену  ничего не надо, это же твой предложенный уровень',
        remove_current_author_price=89828.0, keep_existing_robot_price=88560.1,
        user_display_price='88 560', existing_identity_reused=True,
        new_price_or_bar_verification_performed=False, selection_only=True)
    save(OUT / 'author_reply.json', reply)
    prefs['parent_binding'] = dict(path=rel(old_path), sha256=sha(old_path))
    prefs['version_note'] = 'v38: explicit reversal; keep existing robot88560.1, withdraw author89828 from current working targets. No new price verification or scoring rule.'
    prefs['sources'][SOURCE] = dict(path=rel(OUT / 'author_reply.json'), sha256=sha(OUT / 'author_reply.json'),
        json_pointer='/verbatim', quote=reply['verbatim'], source_kind='direct_user_reply', verified_verbatim_chat=True)
    scoped = prefs['author_scoped_origin_selection_reviews']
    old_robot = next(r for r in scoped if r['id'] == 'J0053_APR02_88560_WORKING_REJECTION_RESTORED')
    old_author = next(r for r in scoped if r['id'] == 'A20261029_89828_NOV11_EXACT_WORKING_ORIGIN')
    for record in [old_robot, old_author]:
        prefs.setdefault('superseded_author_scoped_origin_selection_reviews', []).append(dict(
            record=deepcopy(record), superseded_by=SOURCE, scope='Current working choice explicitly reversed by author.'))
    prefs['author_scoped_origin_selection_reviews'] = [r for r in scoped if r not in [old_robot, old_author]]
    def current_label(record, identifier, chosen):
        return dict(id=identifier, type='author_scoped_exact_origin_working_selection_only',
            status='explicit_author_changed_working_choice', symbol='BTCUSDT', exchange='bybit', market='linear', interval='1d',
            price=record['price'], bsu_date=record['bsu_date'], wick=record['wick'],
            observed_origin_identity=deepcopy(record['observed_origin_identity']),
            existence=None, existence_supervised=False, foundation_existence_label=None,
            working_selection=chosen, selection_label=int(chosen), author_source_ids=[SOURCE],
            latest_author_source_id=SOURCE, supersedes_review_id=record['id'],
            exact_working_selection_evaluation_eligible=True, no_new_numeric_threshold=True,
            runtime_price_blacklist_authorized=False, raw_candidate_deletion_authorized=False,
            universal_all_context_price_rejection=False, existing_identity_reused_without_new_verification=True,
            label_scope='Explicit choice of the already discussed robot level over the withdrawn author line; historical observations retained.')
    prefs['author_scoped_origin_selection_reviews'] += [current_label(old_robot, POS, True), current_label(old_author, NEG, False)]
    old_manual = next(r for r in prefs['author_manual_working_level_reviews'] if r['id'] == 'A20261029_89828_EXACT_PRICE_COMPONENT')
    prefs.setdefault('superseded_author_manual_working_level_reviews', []).append(dict(
        record=deepcopy(old_manual), superseded_by=SOURCE, scope='Author withdrew this current working target.'))
    manual = dict(id='A20261029_88560_EXACT_PRICE_COMPONENT', type='author_manual_working_price_with_confirming_bars',
        status='price_component_of_existing_robot_selection', symbol='BTCUSDT', exchange='bybit', market='linear', interval='1d',
        author_price=88560.1, existence=True, working_selection=True, fixed_BSU_assigned=False,
        observed_origin_identity=None, author_source_ids=[SOURCE], confirmations=[],
        exact_origin_review_id=POS, component_does_not_deny_author_assigned_anchor=True,
        price_semantics='Existing robot price component only; exact origin bound separately. Earlier author-line confirmations are not transferred.')
    prefs['author_manual_working_level_reviews'] = [manual if r is old_manual else r for r in prefs['author_manual_working_level_reviews']]
    for area in prefs.get('author_historical_PN_area_reviews', []):
        if area.get('author_price') == 89828.0:
            area.update(current_working_target=False, working_target_withdrawn_by=SOURCE,
                historical_observation_retained=True, further_target_recovery_required=False)
    prefs['v38_extension'] = dict(source_id=SOURCE, keep_existing_robot_price=88560.1,
        withdrawn_current_author_price=89828.0, positive_review=POS, negative_review=NEG,
        previous88560_rejection_superseded=True, historical_source_quotes_unchanged=True,
        historical89828_recovery_task_cancelled=True, no_algorithm_activation=True,
        no_new_price_verification=True, no_new_threshold=True)
    save(OUT / 'source_preferences_v38.json', prefs)
    view = deepcopy(read(OLD / 'author_reviewed_working_targets.json'))
    view['targets'] = [r for r in view['targets'] if r['price'] != 89828.0]
    view['targets'].append(dict(price=88560.1, source=SOURCE, existing_robot_origin=deepcopy(old_robot['observed_origin_identity']),
        native_selected=False, author_selected=True, native_strength_score=None))
    view['targets'].sort(key=lambda r: r['price'])
    view.update(target_count=len(view['targets']), replaced_author_price=89828.0, corrected_author_price=88560.1,
        previous_author_view=rel(OLD / 'author_reviewed_working_targets.json'),
        source_hashes={rel(p): sha(p) for p in [old_path, OUT / 'author_reply.json', OUT / 'source_preferences_v38.json']})
    save(OUT / 'author_reviewed_working_targets.json', view)
    save(OUT / 'questions.json', dict(pending=[], new_questions_asked=0, choice_is_explicit=True))
    print('v38 and author working view saved; existing identity reused; no market-price verification.')


if __name__ == '__main__':
    main()
