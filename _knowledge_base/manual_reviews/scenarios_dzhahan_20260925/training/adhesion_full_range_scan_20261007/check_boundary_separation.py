"""Known author boundary constraints must not be replaced by a similarity label."""
from pathlib import Path
import hashlib
import json

from knowledge_bot.scenario_adhesion_retrieval import rank_adhesion

OUT=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    refs=read(OUT/'references.json')
    extra=read(OUT/'source37_features.json')
    eth=next(r for r in read(OUT/'ETH_and_contrasts.json') if r['id']=='withdrawn_three_bar_window')
    score37=rank_adhesion(extra['description'],refs)['distance']
    score_eth=rank_adhesion(eth['description'],refs)['distance']
    assert score37==extra['ranking_against_unchanged_five_references']['distance']
    assert score_eth==eth['ranking']['distance']
    leave_one_reference_out=[]
    for reference in refs:
        others=[r for r in refs if r['id']!=reference['id']]
        ranking=rank_adhesion(reference['description'],others)
        leave_one_reference_out.append(dict(id=reference['id'],nearest_reference=ranking['nearest_reference_id'],
                                            distance=ranking['distance']))
    report=dict(schema='adhesion_boundary_separation_diagnostic_v1',
        known_positive_source37_distance=score37,withdrawn_ETH_three_bar_distance=score_eth,
        distance_order='smaller_is_more_similar',
        can_one_upper_distance_cutoff_keep_source37_and_exclude_withdrawn_ETH=score37<score_eth,
        implication='No such scalar cutoff for these fixed five references; use sequence/boundary evidence, not just nearest distance.',
        constraint_scope='Author retained ETH14-16 and excluded16-17 from that example; this is a boundary constraint, not a generic negative-window label.',
        leave_one_reference_out=leave_one_reference_out,source37_added_to_references=False,
        labels_inferred=False,threshold_selected=False,independent_validation=False,
        sources_sha256={name:sha(OUT/name) for name in ('references.json','source37_features.json','ETH_and_contrasts.json')})
    (OUT/'boundary_separation.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({key:report[key] for key in ('known_positive_source37_distance','withdrawn_ETH_three_bar_distance',
        'can_one_upper_distance_cutoff_keep_source37_and_exclude_withdrawn_ETH')},indent=2))


if __name__=='__main__':run()
