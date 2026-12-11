"""Stricter grouping using all generated candidates, including unlabeled bridges."""
from pathlib import Path
import hashlib
import json
import numpy as np
from fit_origin_ranker import fit,score,metrics,components,identity

OUT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    dest=OUT/'full_area_holdout.json';assert not dest.exists()
    corpus=read(OUT/'feature_corpus_v2.json')['rows'];train=read(OUT/'training_rows.json')
    by_key={identity(r['origin']):r for r in corpus}
    row_indices={identity(r['origin']):i for i,r in enumerate(train)}
    groups=[]
    for group in components(corpus):
        keys=[identity(corpus[i]['origin']) for i in group]
        targets=[row_indices[k] for k in keys if k in row_indices]
        if targets:groups.append((group,targets))
    x=np.array([r['values'] for r in train]);y=np.array([r['label'] for r in train])
    folds=[];predictions=[];comparisons=[];poison_checks=[]
    for number,(all_candidates,test) in enumerate(groups,1):
        training=[i for i in range(len(train)) if i not in test]
        if len(set(y[training]))<2:raise ValueError('insufficient_training_classes')
        model=fit(x[training],y[training]);pred=score(model,x[test])
        # Meaningful isolation contract: arbitrary held-out targets/features
        # cannot change any learned center, coefficient or intercept.
        poisoned_x=x.copy();poisoned_y=y.copy()
        poisoned_x[test]=-9999.;poisoned_y[test]=1-poisoned_y[test]
        check=fit(poisoned_x[training],poisoned_y[training])
        assert model==check,'held_out_data_changed_training'
        poison_checks.append(dict(fold=number,exact_train_model_unchanged=True))
        baseline=np.array([by_key[identity(train[i]['origin'])]['baseline']['score'] for i in test])
        pos=np.flatnonzero(y[test]==1);neg=np.flatnonzero(y[test]==0)
        for a in pos:
            for b in neg:
                comparisons.append(dict(fold=number,
                    positive_fact=train[test[a]]['fact_id'],negative_fact=train[test[b]]['fact_id'],
                    learned_order=float((pred[a]>pred[b])+.5*(pred[a]==pred[b])),
                    legacy_score_order=float((baseline[a]>baseline[b])+.5*(baseline[a]==baseline[b]))))
        folds.append(dict(id=number,generated_candidates=len(all_candidates),
            test_fact_ids=[train[i]['fact_id'] for i in test],
            train_fact_ids=[train[i]['fact_id'] for i in training],
            metrics=metrics(y[test],pred),model=model))
        for i,s in zip(test,pred):
            predictions.append(dict(fact_id=train[i]['fact_id'],origin=train[i]['origin'],
                                    label=int(y[i]),score=float(s),fold=number))
    assert sorted(r['fact_id'] for r in predictions)==sorted(r['fact_id'] for r in train)
    report=dict(schema='full_generated_price_area_holdout_v1',
        grouping_candidate_count=len(corpus),components_with_labels=len(groups),
        labelled_origin_count=len(train),folds=folds,predictions=predictions,
        metrics=metrics([r['label'] for r in predictions],[r['score'] for r in predictions]),
        within_fold_origin_label_comparisons=len(comparisons),
        within_fold_ordering=dict(learned=sum(r['learned_order'] for r in comparisons)/len(comparisons),
                                  legacy_score=sum(r['legacy_score_order'] for r in comparisons)/len(comparisons)),
        comparison_scope='retained_vs_rejected_origins_within_fold_not_explicit_pairwise_author_labels',
        pairs=comparisons,held_out_poison_checks=poison_checks,
        grouping_includes_unlabelled_price_bridges=True,price_grouping_fraction=.015,
        threshold_source='existing_level_minimum_spacing_not_tuned_to_validation',
        model_retrained_or_selected_from_this_report=False,
        independent_market_validation=False,production_promoted=False,
        limits=['One frozen BTC chart; bars, regime and retrospective author annotations remain shared.',
                'Pooled out-of-fold AUC mixes four score scales; within-fold ordering is reported separately.',
                'This checks origin preference only; final price selection and spacing are separate.'],
        source_sha256={p.name:sha(p) for p in [OUT/'feature_corpus_v2.json',OUT/'training_rows.json',OUT/'fit_origin_ranker.py',Path(__file__)]})
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps({k:report[k] for k in ['components_with_labels','metrics','within_fold_ordering','production_promoted']}))

if __name__=='__main__':main()
