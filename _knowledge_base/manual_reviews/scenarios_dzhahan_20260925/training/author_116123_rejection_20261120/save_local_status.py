"""Resolve the author's stronger neighbour as local-only, without inventing entry rules."""
from copy import deepcopy
from common import *


def main():
    assert not (OUT/'local_status_reply.json').exists()
    source=OUT/'local_status_reply.json'
    reply=dict(id='A20261120_114710_LOCAL_ONLY_EXCELLENT_ENTRY',
        question_id='BTC_114710_WORKING_STATUS_AFTER_116123_COMPARISON',
        question='116123 исключаю; сравнение114710сильнее записываю. Прежнее исключение114710 из рабочего набора из-за близости к117896.7 сверху и111968 снизу сохраняем или теперь возвращаем114710 в рабочий набор?',
        verbatim='его можно оставить как локальный уровень, но он будет слабее. Его можно будет учитывать если будет только очено хорошая ТВХ для сделки',
        price=114710.0,symbol='BTCUSDT',interval='1d',
        author_role='local_level',local_reference_allowed=True,
        equal_priority_to_major_neighbors_authorized=False,
        unrestricted_working_restoration_authorized=False,
        entry_condition_verbatim='только очено хорошая ТВХ',
        numerical_entry_quality_rule_provided=False,automatic_entry_authorized=False,
        relative_comparison_114710_over116123_retained=True)
    save(source,reply)
    path=OUT/'source_preferences_v40.json'
    prefs=read(path)
    # Keep the original pre-clarification v40 capture as evidence. This stage
    # has not been frozen or supplied to any training process.
    (OUT/'source_preferences_v40_before_local_reply.json').write_bytes(path.read_bytes())
    sid=reply['id']
    prefs['sources'][sid]=dict(path=rel(source),sha256=sha(source),json_pointer='/verbatim',quote=reply['verbatim'],
        source_kind='direct_user_clarification',verified_verbatim_chat=True)
    oldid='A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION'
    previous=next(r for r in prefs['author_scoped_origin_selection_reviews'] if r['id']==oldid)
    superseded=deepcopy(previous)
    superseded.update(superseded_by=sid,supersession_scope='Blanket exclusion becomes local reference allowed; no unrestricted working inclusion inferred.')
    prefs.setdefault('superseded_author_scoped_origin_selection_reviews',[]).append(superseded)
    prefs['author_scoped_origin_selection_reviews']=[r for r in prefs['author_scoped_origin_selection_reviews'] if r['id']!=oldid]
    prefs.setdefault('author_conditional_local_level_reviews',[]).append(dict(
        id='LOCAL114710_CONDITIONAL_ENTRY_ONLY',source_id=sid,symbol='BTCUSDT',interval='1d',price=114710.0,
        observed_origin_identity=deepcopy(previous['observed_origin_identity']),
        local_reference_allowed=True,major_working_level_selected=None,
        stronger_than_116123=True,secondary_to_major_neighbors=True,
        entry_quality_requirement_verbatim=reply['entry_condition_verbatim'],
        numeric_or_machine_entry_quality_rule=None,automatic_entry_authorized=False,
        superseded_scoped_working_review=oldid,raw_existence_relabelled=False))
    quality=next(r for r in prefs['author_relative_strength_selection_reviews'] if r['id']=='Q114710_OVER116123_WEAK_REACTION')
    quality.update(preferred_working_selection=None,preferred_local_reference_allowed=True,
        preferred_prior_exclusion_preserved_pending_clarification=False,
        preferred_clarification_source_id=sid)
    prefs['v40_extension'].update(local_reply_source_id=sid,prior114710_selection_review_unchanged=False,
        prior114710_blanket_exclusion_superseded_by_local_only=True,
        unrestricted114710_working_positive_not_inferred=True)
    prefs['version_note']='v40: corrected2025 rejection116123;114710 stronger comparatively and allowed as a secondary local level only with very good entry. No automatic entry criterion invented.'
    save(path,prefs)
    questions=read(OUT/'questions.json')
    q=questions['pending'].pop()
    q.update(status='resolved_local_only',answer=reply['verbatim'],source=rel(source),
        local_reference_allowed=True,unrestricted_working_restoration=False)
    questions['resolved'].append(q)
    save(OUT/'questions.json',questions)
    print('114710 local-only clarification saved; no unrestricted admission or automatic entry.')


if __name__=='__main__':main()
