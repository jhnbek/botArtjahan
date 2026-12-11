"""Apply the author's explicit year correction without overwriting the original reply."""
from prepare import OUT,read,save,sha,rel


def main():
    path=OUT/'period_confirmation.json'
    assert not path.exists()
    source_id='A20261029_63770_PERIOD_CORRECTED_2026'
    confirmation=dict(id=source_id,date='2026-10-29',source='direct_user_async_question_reply',
        question='Для63 770 вы имели в виду4 июня—17 августа2026 года? В сохранённой истории за этот '
                 'период2025 года BTC был выше98 000; в2026 году цена многократно пересекала63 770. '
                 'Само исключение уровня уже учитываю.',
        verbatim='Да, 2026 год',verified_verbatim_chat=True,
        confirmed_period=dict(start='2026-06-04',end='2026-08-17'),
        original_reply_preserved='author_reply.json',supersedes_original_year_2025=True,
        working_exclusion_unchanged=True)
    save(path,confirmation)
    p=OUT/'source_preferences_v36.json';d=read(p)
    d['sources'][source_id]=dict(path=rel(path),sha256=sha(path),json_pointer='/verbatim',
        quote=confirmation['verbatim'],verified_verbatim_chat=True,source_kind='direct_user_reply')
    row=next(r for r in d['author_scoped_origin_selection_reviews']
             if r['id']=='A20261029_63770_AUG02_REPEATED_CHOP_WORKING_REJECTION')
    row['author_source_ids'].append(source_id)
    row.update(year_clarification_pending=False,author_confirmed_chop_period=confirmation['confirmed_period'],
        label_scope='Reject the reviewed current63770 group from working selection. '
                    'No geometric or contact rejection. Author explicitly corrected the context year to2026.')
    d['version_note']='v36: exact63770 working exclusion for repeated chop/no reaction, confirmed4Jun–17Aug2026;88560 neighbour90025 resolved. No general thresholds inferred.'
    d['v36_extension'].update(unconfirmed_context_year_not_applied=False,
                              explicit_context_year_confirmation_source=source_id)
    save(p,d)
    print('Author explicitly confirmed2026; original2025 wording retained in separate source.')


if __name__=='__main__':main()
