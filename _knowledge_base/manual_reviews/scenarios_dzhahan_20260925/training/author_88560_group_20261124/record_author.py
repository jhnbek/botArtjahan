"""Save the author's group explanation without rewriting previous labels or roles."""
from common import *
from datetime import datetime, timezone
from copy import deepcopy

quote = 'уровнем его делает бар от 2 апреля 2025, 19 , 25 ноября 2025., 22,23 января 2026 Наличие лп, например:  5 и 7 декабря ,'
source_id = 'A20261124_BTC88560_GROUP_CONTACTS_AND_LP'
dates = ['2025-04-02', '2025-11-19', '2025-11-25', '2026-01-22',
         '2026-01-23', '2025-12-05', '2025-12-07']
bars = read(MARKET)['bars']
observations = []
for date in dates:
    index, bar = next((i, b) for i, b in enumerate(bars)
        if datetime.fromtimestamp(b['open_time_ms']/1000, timezone.utc).date().isoformat() == date)
    observations.append(dict(date=date, source_path=rel(MARKET), source_sha256=sha(MARKET),
        json_pointer=f'/bars/{index}', index=index, open_time_ms=bar['open_time_ms'],
        available_after_close_ms=bar['open_time_ms']+DAY,
        OHLC={k:bar[k] for k in ['open','high','low','close']},
        author_role='LP_reinforcement' if date in dates[-2:] else 'group_confirmation',
        year_inferred_from_context=date in dates[-2:]))
reply = dict(id=source_id, recorded_utc=datetime.now(timezone.utc).isoformat(),
    verbatim=quote, symbol='BTCUSDT', interval='1d', price=88560.1,
    answered_question='BTC88560_APR2_FOREIGN_LP2_ORIGIN_ROLE',
    explanation='Уровень подтверждён совокупностью указанных баров и ложных пробоев.',
    observations=observations,
    scope=dict(group_basis_confirmed=True, mandatory_single_strong_origin=False,
        old_PN_85007_rejected_by_author=False, foreign_LP2_cancelled=False,
        own_chop_reclassified_as_ordinary=False, all_confirmations_equal_weight=False,
        January_contacts_available_before_January=False,
        unconditional_working_admission_from_any_group=False,
        trading_entry_or_profit_confirmed=False),
    role_reconciliation=dict(January_22_23_author_reinforcement=True,
        January_22_23_current_geometric_role='chop',
        author_reinforcement_distinct_from_ordinary_contact=True,
        automatic_strength_consumer_for_chop_reinforcement='not_implemented'))
save(OUT/'author_reply.json',reply)
prefs=deepcopy(read(PREFS))
prefs.setdefault('author_group_confirmation_reviews',[]).append(dict(
    id=source_id,symbol='BTCUSDT',interval='1d',price=88560.1,
    source_path=rel(OUT/'author_reply.json'),source_sha256=sha(OUT/'author_reply.json'),
    observations=observations,scope=reply['scope'],role_reconciliation=reply['role_reconciliation']))
prefs['v46_extension']=dict(source=rel(OUT/'author_reply.json'),
    source_sha256=sha(OUT/'author_reply.json'),previous=rel(PREFS),previous_sha256=sha(PREFS),
    new_binary_labels=0,group_explanation_recorded=True,old_labels_preserved=True)
save(OUT/'source_preferences_v46.json',prefs)
save(OUT/'questions.json',dict(resolved=[dict(id=reply['answered_question'],
    answer_source=rel(OUT/'author_reply.json'),status='answered_by_group_contacts_and_LP')],
    pending=[],new_questions_asked=0))
assert all(prefs[k]==v for k,v in read(PREFS).items())
assert len(observations)==7
print('Author explanation and v46 recorded; all previous preference fields preserved.')
