"""Reuse the established full replay harness without editing frozen stages."""
from prepare import *

def main():
    text=(PREV/'verify_monotonic.py').read_text(encoding='utf-8')
    replacements={
        'from register_reply import *':'from prepare import *',
        "RESULT=OUT/'result_monotonic'":"RESULT=OUT/'result'",
        "OUT/'candidate_monotonic'":"OUT/'candidate'",
        "original=salience.review_origin_salience;outcomes={}":
            "original=salience.review_origin_salience;mirror_original=salience.reinforced_own_mirror;outcomes={}",
        "salience.review_origin_salience=(lambda *a,**kw:None) if mode=='control' else original":
            "salience.review_origin_salience=(lambda *a,**kw:None) if mode=='control' else original\n        salience.reinforced_own_mirror=(lambda *a,**kw:None) if mode=='control' else mirror_original",
        'finally:salience.review_origin_salience=original':
            'finally:\n            salience.review_origin_salience=original\n            salience.reinforced_own_mirror=mirror_original',
        'baseline_monotonic_author_evaluation.json':'baseline_author_evaluation.json',
    }
    for old,new in replacements.items():
        assert old in text,old
        text=text.replace(old,new)
    (OUT/'verify_candidate.py').write_text(text,encoding='utf-8')
    print('Full raw/control/candidate/public verification prepared.')

if __name__=='__main__':main()
