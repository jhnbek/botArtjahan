"""Complete metadata/evaluation on an existing replay, without rerunning prices."""
from prepare import *
def main():
    result=OUT/'result'
    s=read(result/'snapshot.json');w=read(result/'working_selection.json')
    w['as_of_ms']=s['as_of_ms'];write(result/'working_selection.json',w)
    u=module(T/'sept20_breakout_attribution_20261021/shadow/run_replay.py','_metadata_eval')
    u.PREFS=PREFS;u.OUT=result
    evaluation=u.evaluate(result/'snapshot.json',result/'working_selection.json',result/'author_evaluation.json')
    r=read(result/'verification.json')
    r['passes_all_author_constraints']=evaluation['passes_all_author_constraints']
    r['failed_author_constraints']=u.failed_constraints(evaluation)
    r['checks']['evaluation_integrity_verified']=all(evaluation['legacy_evaluation']['integrity'].values()) and all(evaluation['selection_overrides_evaluation']['integrity'].values())
    r['all_checks_passed']=all(r['checks'].values())
    r['metadata_completion_only']=True
    write(result/'verification.json',r)
    print({'checks':r['all_checks_passed'],'author_constraints':r['passes_all_author_constraints']})
if __name__=='__main__':main()
