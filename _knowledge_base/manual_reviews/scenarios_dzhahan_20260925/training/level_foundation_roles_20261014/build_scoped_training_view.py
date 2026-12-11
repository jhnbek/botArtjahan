"""Keep selection supervision distinct from computed foundation observations."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
PREVIOUS=OUT.parent/'level_origin_learning_20261014'


def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def identity(x):return float(x['price']),x['date'],x['kind']


def main():
    dest=OUT/'scoped_training_view.json';assert not dest.exists()
    training=read(PREVIOUS/'training_rows.json')
    source=read(OUT/'supervision_scope_audit.json')
    ledger=read(OUT/'foundation_ledger.json')
    by_id={r['fact_id']:r for r in source['records']}
    observed={identity(r['origin']):r for r in ledger['records']}
    rows=[]
    for row in training:
        evidence=by_id[row['fact_id']]
        facts=observed[identity(row['origin'])]
        assert evidence['original_label']==row['label']
        assert identity(evidence['origin'])==identity(row['origin'])
        rows.append(dict(fact_id=row['fact_id'],origin=row['origin'],
            selection_supervision=dict(target=row['label'],scope='author_retained_or_rejected_at_reviewed_chart',
                                       source_record_ids=row['source_record_ids']),
            universal_foundation_supervision=dict(target=None,reason='not_inferred_from_selection_decision'),
            reason_context=dict(category=evidence['diagnostic_primary_reason'],
                                interpretation_is_author_label=False),
            computed_observations=dict(own_PN=facts['own_bar']['PN']['confirmed'],
                                       ordinary_origin_wick=facts['own_bar']['ordinary_wick'],
                                       mirror_pair_observed=facts['foundation_type_observations']['mirror'] is not None,
                                       inflection_detector_confirmed=facts['foundation_type_observations']['inflection']['detector_confirmed'],
                                       evidence_record_identity=facts['origin']),
            computed_observations_are_not_author_targets=True))
    assert len(rows)==71
    result=dict(schema='separate_selection_supervision_and_foundation_observations_v1',
        rows=rows,selection_targets_preserved=71,universal_foundation_targets_invented=0,
        negative_selection_with_PN=sum(r['selection_supervision']['target']==0 and r['computed_observations']['own_PN'] is True for r in rows),
        negative_selection_with_mirror_geometry=sum(r['selection_supervision']['target']==0 and r['computed_observations']['mirror_pair_observed'] for r in rows),
        no_new_negative_or_positive_existence_labels=True,
        original_fit_scope_already_declared_selection=True,
        model_retrained=False,production_promoted=False,
        source_sha256={str(p.relative_to(OUT.parent)):sha(p) for p in
                       [PREVIOUS/'training_rows.json',OUT/'supervision_scope_audit.json',OUT/'foundation_ledger.json']})
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','source_sha256']}))


if __name__=='__main__':main()
