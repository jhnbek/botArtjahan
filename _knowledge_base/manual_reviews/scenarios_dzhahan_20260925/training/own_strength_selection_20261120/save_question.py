"""Record the concrete unanswered bar comparison without creating a label."""
from common import *

question = {
    'id': 'BTC_116123_JUL22_LOW_VS_117896_JUL10_HIGH',
    'status': 'asked_awaiting_author',
    'asked_via': 'request_user_input_async',
    'symbol': 'BTCUSDT', 'interval': '1d', 'bar_year': 2025,
    'candidate_price': 116123.0, 'candidate_origin_date': '2025-07-22',
    'candidate_origin_extreme': 'low', 'neighbor_price': 117896.7,
    'neighbor_origin_date': '2025-07-10', 'neighbor_origin_extreme': 'high',
    'text': 'BTC, 2025 год: робот предлагает линию 116 123 по минимуму 22 июля. '
            'Он видит подтверждения максимумами 14 и 20 сентября, 13 и 28 октября. '
            'Считаете её самостоятельным рабочим уровнем или исключаете? '
            'Что здесь решающее при сравнении с вашим уровнем 117 896,7 от 10 июля?',
    'chart': f'{OUT.name}/PN_comparison/116123_comparison.png',
    'source_review': f'{OUT.name}/PN_comparison/report.json',
    'no_prior_exact_author_label_found': True,
    'High_July22_120321_rejection_does_not_label_Low_July22_116123': True,
    'author_answer': None,
    'training_label_created': False,
    'independent_implementation_work_continues': True,
}
save(OUT/'questions.json', {'pending_questions': [question], 'resolved_questions': [],
    'already_resolved_not_reasked': ['74900_vs_76053.9', 'July10_PN_vs_Aug22_Aug23_July28']})
print('Pending question saved; no new author label.')
