"""Persist the question actually sent, without inferring an author answer."""
from datetime import datetime, timezone
import json
from prepare_review import OUT, ROOT, PREVIOUS, sha, write

target = OUT / 'questions.json'
if target.exists():
    raise SystemExit('Question record already exists; preserve it and any later reply.')
chart = OUT / 'charts/BTC_April6_vs_author85211.png'
prior = PREVIOUS / 'pending_author_question.json'
question = (
    'BTC, дневной бар 6 апреля 2025: робот выбирает его максимум 83 774,3 '
    '(синяя линия). В расчёте учитываются поздние касания 20 апреля и 1 декабря. '
    'Рядом есть ваша линия 85 211,74 (оранжевая); ваше объяснение про нижние '
    'хвосты 24 ноября, 16 и 17 декабря уже сохранено. Вы оставили бы также '
    'линию робота 83 774,3? Если нет — почему именно бар 6 апреля не подходит '
    'для построения уровня?'
)
write('questions.json', {
    'schema': 'author_bar_comparison_questions_v1',
    'recorded_utc': datetime.now(timezone.utc).isoformat(),
    'user_instruction': 'продолжай работу дальше. Спрашивай почему я не выбираю те бары, '
                        'которые выбирает робот для построения. Я объясню',
    'questions': [{
        'id': 'BTC_83774_April6_vs_author85211_origin_quality',
        'status': 'asked_awaiting_author_reply', 'question': question,
        'chart': chart.relative_to(ROOT).as_posix(), 'chart_sha256': sha(chart),
        'robot_price': 83774.3, 'robot_origin_date_UTC': '2025-04-06',
        'robot_origin_kind': 'H', 'robot_author_label': 'unknown',
        'known_manual_price': 85211.738329556,
        'known_manual_sources': {'path': '_knowledge_base/user_level_feedback.jsonl',
                                 'lines': [107, 145]},
        'answer': None, 'rejection_assumed': False,
        'direct_preference_pair_assumed': False,
    }],
    'previous_pending_question': {
        'path': prior.relative_to(ROOT).as_posix(), 'sha256': sha(prior),
        'id': 'BTC_86099_April13_origin_quality', 'status': 'asked_awaiting_author_reply',
        'resent': False,
    },
    'elapsed_time_is_not_an_answer': True,
    'author_labels_changed': False,
})
print('New question saved; earlier 86099 question retained without duplication.')
