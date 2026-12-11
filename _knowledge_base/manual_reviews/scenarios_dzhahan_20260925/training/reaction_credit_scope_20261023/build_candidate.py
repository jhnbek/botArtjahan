"""Use the previously checked chain only in the ordinary reaction consumer."""
from prepare import *
def main():
    src=T/'continuation_reaction_review_20261022/candidate_chain/engine/continuation_context.py'
    text=src.read_text(encoding='utf8')
    # Keep established chain geometry/clock/own-LP guards, but do not install it
    # into stopping_contexts. Its copied output is private to this consumer.
    text += '''

def excluded_reaction_credit(bars, price, event, events, context):
    if (not event.get('confirms_level') or not context
            or context.get('basis')!='rejection_tail'):
        return None
    key=(event['index'], event['kind'])
    reviewed, diagnostics=separate_continuation_tail_contexts(bars,price,events,{key:context})
    observation=reviewed[key].get('continuation_context',{})
    if (reviewed[key].get('basis') is not None
            or observation.get('reason')!='earlier_body_cross_then_continuing_closes_and_wicks'):
        return None
    return dict(index=event['index'],kind=event['kind'],known_index=event['index'],
        cross_index=observation['cross_index'],
        reason='continuation_displacement_not_independent_rejection_credit',
        ordinary_contact_and_stopping_context_unchanged=True,
        independent_origin_and_group_require_separate_proof=True,
        engineering_subset_not_universal_accumulation_detector=True)
'''
    (OUT/'candidate/engine/reaction_credit_context.py').write_text(text,encoding='utf8')
    p=OUT/'candidate/engine/level_selection.py';text=p.read_text(encoding='utf8')
    old="        if context is not None and not context.get('basis'):\n            continue\n"
    new=old+"        from .reaction_credit_context import excluded_reaction_credit\n"+\
        "        if excluded_reaction_credit(bars,price,event,events,context) is not None:\n            continue\n"
    assert text.count(old)==1;text=text.replace(old,new,1)
    old="        records[level.price]=details\n"
    new="""        from .reaction_credit_context import excluded_reaction_credit
        excluded_credits=[observation for event in profile['events']
            if (observation:=excluded_reaction_credit(bars,level.price,event,profile['events'],
                contexts.get((event['index'],event['kind'])))) is not None]
        if excluded_credits:
            details['excluded_continuation_reaction_credit']=excluded_credits
"""+old
    assert text.count(old)==1;text=text.replace(old,new,1);p.write_text(text,encoding='utf8')
    # Reuse the validated replay mechanics; control disables only the new consumer.
    script=(T/'continuation_reaction_review_20261022/run_experiment.py').read_text(encoding='utf8')
    script=script.replace("helper=importlib.import_module(c['d'].__package__+'.continuation_context')",
        "helper=importlib.import_module(c['d'].__package__+'.reaction_credit_context')")
    script=script.replace('helper.prior_wick_continuation','helper.excluded_reaction_credit')
    script=script.replace('(lambda *a:False)','(lambda *a:None)')
    script=script.replace("BASE/'result_typed/","BASE/'result_monotonic/")
    script=script.replace("BASE/'result_typed'","BASE/'result_monotonic'")
    script=script.replace('(64137.1,64136.,107432.6,90025.,117896.7,70066.)',
        '(64137.1,64136.,62389.4,63770.,107432.6,90025.,117896.7,70066.)')
    (OUT/'run_experiment.py').write_text(script,encoding='utf8')
    print('New chain only restricts reaction credit; native stopping/group evidence untouched.')
if __name__=='__main__':main()
