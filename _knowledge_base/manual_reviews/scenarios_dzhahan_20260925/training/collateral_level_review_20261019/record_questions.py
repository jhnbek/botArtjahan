"""Persist the specific new bar question; do not infer an author answer."""
from datetime import datetime, timezone
from prepare_review import OUT, ROOT, read, write, sha

data = read(OUT / 'questions.json')
question = dict(
    id='BTC_104203_May15_late_confirmations_working_quality',
    status='asked_awaiting_author_reply', symbol='BTCUSDT', interval='1d',
    price=104203.9, origin_date_UTC='2025-05-15', wick='H',
    question='BTC, максимум 15 мая 2025 — 104 203,9 (синяя линия). Робот усиливает её касанием 14 июня и возвращениями 7 и 13 ноября. Соседнюю линию 104 167 от 6 ноября вы раньше назвали слабой локальной — этот ответ сохранён. А линию от 15 мая тоже исключаем из рабочего набора или поздние подтверждения делают её пригодной? Что здесь решающее?',
    chart=(OUT / 'charts/BTC_104203.png').relative_to(ROOT).as_posix(),
    chart_sha256=sha(OUT / 'charts/BTC_104203.png'), chart_path_relative_to='repository_root',
    answer=None, author_label_changed=False, existing_J197_answer_reasked=False,
    independent_work_can_continue=True,
)
if not any(q['id'] == question['id'] for q in data['pending'] + data['resolved']):
    data['pending'].append(question)
question = dict(
    id='BTC_100688_May12_long_LP_tail_working_quality',
    status='asked_awaiting_author_reply', symbol='BTCUSDT', interval='1d',
    price=100688., origin_date_UTC='2025-05-12', wick='L',
    question='BTC, минимум 12 мая 2025 — 100 688. Алгоритм считает этот бар ЛП старой линии 102 742,4; расстояние до хвоста — около одного дневного ATR. В базе для длинного хвоста предусмотрено исключение: по нему может появиться отдельный уровень. Позже, 21 июня, цена возвращается в эту область. Вы бы оставили 100 688 рабочим уровнем или считаете его слабым? Что определяет ваш выбор?',
    chart=(OUT / 'charts/BTC_100688.png').relative_to(ROOT).as_posix(),
    chart_sha256=sha(OUT / 'charts/BTC_100688.png'), chart_path_relative_to='repository_root',
    answer=None, author_label_changed=False, independent_work_can_continue=True,
    long_LP_tail_is_admissibility_not_automatic_strength=True,
)
if not any(q['id'] == question['id'] for q in data['pending'] + data['resolved']):
    data['pending'].append(question)
data.update(updated_utc=datetime.now(timezone.utc).isoformat(), new_questions_sent=2)
write('questions.json', data)
print({'new_questions_sent':2, 'total_pending':len(data['pending'])})
