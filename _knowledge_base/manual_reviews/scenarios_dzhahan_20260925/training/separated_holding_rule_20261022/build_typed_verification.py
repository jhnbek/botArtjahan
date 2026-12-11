from prepare import *
def main():
    source=(OUT/'verify_candidate.py').read_text(encoding='utf-8')
    replacements={"RESULT=OUT/'result'":"RESULT=OUT/'result_typed'",
        "OUT/'candidate'":"OUT/'candidate_typed'",
        "    prior=module(BASE/'candidate/engine/level_evidence_strength.py','_prior_holding_rule')\n":"",
        'original=strength.dense_stopping_group;outcomes={}':'original=strength.separated_stopping_group;outcomes={}',
        "strength.dense_stopping_group=prior.dense_stopping_group if mode=='control' else original":
            "strength.separated_stopping_group=(lambda *a,**kw:None) if mode=='control' else original",
        'finally:strength.dense_stopping_group=original':'finally:strength.separated_stopping_group=original',
        'baseline_author_evaluation.json':'baseline_typed_author_evaluation.json'}
    for old,new in replacements.items():
        assert old in source,old;source=source.replace(old,new)
    (OUT/'verify_typed.py').write_text(source,encoding='utf-8')
if __name__=='__main__':main()
