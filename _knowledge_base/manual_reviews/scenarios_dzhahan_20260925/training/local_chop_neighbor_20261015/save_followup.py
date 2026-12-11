"""Keep the author's distinction between a local reaction and the parent chop exit."""
from copy import deepcopy
from datetime import datetime,timezone
from prepare import OUT,BASE,ROOT,read,write,sha

def main():
    quote=('то что от уровня 118 844 было движенеи на 3 атр это мало что значит, '
        'т.к. там есть уровень от 10 июля, был распил уровня и ууже после 30 июля цена пошла вниз')
    write('author_followup.json',dict(source_kind='direct_user_message',recorded_utc=datetime.now(timezone.utc).isoformat(),
        exact_text=quote,literal_price_in_message=118844,
        contextual_reference=dict(price=119844.9,bar_date='2025-07-28',parent_price=117896.7,parent_date='2025-07-10'),
        reference_interpretation='Continuing the explicit preceding119844.9/3ATR comparison; no new118844 bar or label is inferred.',
        confirmed_meaning='The decline after July30 follows the chop at the July10 level. Its3ATR distance alone provides little evidence of independent strength of the local line.',
        implementation_scope='Retain measured geometry for audit; do not allow that departure alone to override the earlier PN foundation. The bounded working-set filter removes the local neighbor.',
        not_claimed='The entire decline has not been assigned a new quantitative causal contribution or a newly invented start threshold.'))
    parent=BASE/'source_preferences_v7.json';old=read(parent);prefs=deepcopy(old)
    source_id='A20261015_JULY30_CHOP_EXIT_NOT_LOCAL_STRENGTH'
    prefs['sources'][source_id]=dict(path=(OUT/'author_followup.json').relative_to(ROOT).as_posix(),
        sha256=sha(OUT/'author_followup.json'),json_pointer='/exact_text',source_kind='direct_user_message',quote=quote)
    pair=next(p for p in prefs['preferences'] if p['id']=='P117_JUL28')
    pair['author_source_ids'].append(source_id)
    pair['interpretation']+=' The author further explained that the3ATR decline began afterJuly30, following the parent-level chop; distance alone does not prove independent local strength.'
    pair['constraints'].append('Do not treat the measured3ATR departure as proof that the July28 local boundary outranks the July10 PN foundation.')
    prefs.update(schema='author_level_origin_preferences_v8',
        parent_binding=dict(path=parent.relative_to(ROOT).as_posix(),sha256=sha(parent)),
        version_note='Clarifies the existing P117_JUL28 rationale; all labels and exact price/bar identities unchanged.',
        verification=dict(exact_origin_learning_pairs=9,labels_changed=False,pairwise_fit_performed=False,production_promoted=False))
    assert len(prefs['preferences'])==23
    assert all(a['pairwise_label']==b['pairwise_label'] and a['preferred']==b['preferred'] and a['disfavored']==b['disfavored']
        for a,b in zip(prefs['preferences'],old['preferences']))
    write('source_preferences_v8.json',prefs)
    print('Author clarification preserved;23 comparisons/nine exact pairs unchanged.')

if __name__=='__main__':main()
