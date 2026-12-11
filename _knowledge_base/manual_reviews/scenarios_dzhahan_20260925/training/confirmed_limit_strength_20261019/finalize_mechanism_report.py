"""Attach source scope and verify frozen candidate/result bindings; no replay."""
import hashlib
import json
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    path=OUT/'final_mechanism_report.json'
    report=json.loads(path.read_text(encoding='utf8'))
    # Only the ablation harness acquired an explicit archived-helper argument
    # after its last execution; no executed selector/helper/result changed.
    key=(OUT/'mechanism_experiment.py').relative_to(ROOT).as_posix()
    report['source_hashes'][key]=sha(ROOT/key)
    assert all(sha(ROOT/p)==v for p,v in report['source_hashes'].items())
    sources=[
        ('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
         '35-95','Mirror proximity and precise repeated limit holding are different strengthening evidence. Additional touches may strengthen an existing line; no universal anti-mirror rule follows.'),
        ('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',
         '449-499','A local line inside established channel boundaries can remain weak despite later contacts. Other local continuation levels can still be useful; geometry alone does not ban all local lines.'),
        ('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',
         '317-349','A completed held limit can exist before a large subsequent departure. Knowledge follows the closing confirmation; the hypothesis must not require every limit to have a fast episode.')]
    report['primary_source_scope']=[{'path':p,'lines':lines,'supports':claim,
        'does_not_supply':'A numeric score, universal held-first ordering, or blanket foreign-LP/chop prohibition.'} for p,lines,claim in sources]
    report['engineering_interpretation']='The two consumers are a testable interpretation of attributed reaction versus independent holding. Exact author answers motivate evaluation, not literal formula constants. The five unassessed removals prevent treating label passes as corpus-wide correctness.'
    report['status']='hypothesis_not_promoted'
    report['accepted_for_research']=False
    report['active_research_candidate_changed']=False
    report['source_hashes'].update({p:sha(ROOT/p) for p,_,_ in sources})
    for p in [Path(__file__),OUT/'author_reply.json',OUT/'author_alignment.json',OUT/'source_preferences_v16.json',
              OUT/'full_history_context.json',OUT/'limit_priority_review.json']:
        report['source_hashes'][p.relative_to(ROOT).as_posix()]=sha(p)
    report['source_bindings_verified_after_freeze']=all(sha(ROOT/p)==v for p,v in report['source_hashes'].items())
    assert report['source_bindings_verified_after_freeze']
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(report['checks']),
        'bindings':len(report['source_hashes']),'status':report['status'],'sha256':sha(path)}))

if __name__=='__main__':main()
