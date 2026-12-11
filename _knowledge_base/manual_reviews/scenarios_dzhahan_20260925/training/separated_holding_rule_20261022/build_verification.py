"""Full baseline/control/public verification for the holding-rule correction."""
from prepare import *
def main():
    source=(BASE/'verify_candidate.py').read_text(encoding='utf-8')
    old="""    salience=importlib.import_module(c['d'].__package__+'.origin_salience')
    original=salience.review_origin_salience;mirror_original=salience.reinforced_own_mirror;outcomes={}
"""
    new="""    strength=importlib.import_module(c['d'].__package__+'.level_evidence_strength')
    prior=module(BASE/'candidate/engine/level_evidence_strength.py','_prior_holding_rule')
    original=strength.dense_stopping_group;outcomes={}
"""
    assert old in source;source=source.replace(old,new)
    old="""        salience.review_origin_salience=(lambda *a,**kw:None) if mode=='control' else original
        salience.reinforced_own_mirror=(lambda *a,**kw:None) if mode=='control' else mirror_original"""
    assert old in source;source=source.replace(old,
        "        strength.dense_stopping_group=prior.dense_stopping_group if mode=='control' else original")
    old="""        finally:
            salience.review_origin_salience=original
            salience.reinforced_own_mirror=mirror_original"""
    assert old in source;source=source.replace(old,"        finally:strength.dense_stopping_group=original")
    (OUT/'verify_candidate.py').write_text(source,encoding='utf-8')
    print('Prepared full 598-origin control and fresh public calculation.')
if __name__=='__main__':main()
