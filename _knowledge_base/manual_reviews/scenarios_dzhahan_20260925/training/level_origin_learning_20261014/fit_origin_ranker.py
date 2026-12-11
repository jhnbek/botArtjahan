"""Small regularized research scorer of reviewed origin preference.

Labels describe the author's retained/rejected origins on one frozen BTC chart.
The output is an ordinal research score, NOT trade win probability. Training,
group-held-out review and unlabeled scoring are reported separately. No model
is installed into level discovery, entry prediction or order execution.
"""
from pathlib import Path
import hashlib
import json
import math
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

OUT=Path(__file__).resolve().parent

def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def identity(origin):return (float(origin['price']),origin['date'],origin['kind'])
def fit(x,y,l2=1.):
    x=np.asarray(x,dtype=float);y=np.asarray(y,dtype=float)
    if x.ndim!=2 or y.shape!=(len(x),) or len(set(y))!=2:
        raise ValueError('both_classes_required')
    if not np.isfinite(x).all() or not np.isfinite(y).all() or set(y)!={0.,1.}:
        raise ValueError('invalid_training_input')
    # Class balance and regularization are fixed research settings, not tuned
    # against these examples. No standardization statistics from held-out rows.
    center=x.mean(axis=0);z=x-center
    sw=np.where(y==1,.5/np.sum(y==1),.5/np.sum(y==0))
    def objective(theta):
        weights,bias=theta[:-1],theta[-1];scores=z@weights+bias
        residual=sw*(expit(scores)-y)
        loss=np.sum(sw*(np.logaddexp(0,scores)-y*scores))+.5*l2*np.sum(weights**2)
        gradient=np.r_[z.T@residual+l2*weights,np.sum(residual)]
        return loss,gradient
    result=minimize(objective,np.zeros(x.shape[1]+1),method='L-BFGS-B',jac=True,
                    options=dict(maxiter=2000,ftol=1e-12,gtol=1e-9))
    if not result.success:raise RuntimeError(result.message)
    return dict(weights=result.x[:-1].tolist(),bias=float(result.x[-1]),center=center.tolist(),
                l2=l2,balanced_class_loss=True,converged=True,iterations=result.nit)

def score(model,x):
    x=np.asarray(x,dtype=float)
    return (x-np.asarray(model['center']))@np.asarray(model['weights'])+model['bias']

def metrics(y,s):
    y=np.asarray(y);s=np.asarray(s)
    if len(y)==0:return dict(n=0)
    positive=s[y==1];negative=s[y==0]
    auc=(float(np.mean((positive[:,None]>negative).astype(float)+
                       .5*(positive[:,None]==negative))) if len(positive) and len(negative) else None)
    recalls=[float(np.mean((s[y==k]>=0)==bool(k))) for k in (0,1) if np.any(y==k)]
    return dict(n=len(y),positive_count=int(np.sum(y)),negative_count=int(np.sum(y==0)),
                pairwise_auc=auc,balanced_accuracy_at_zero=float(np.mean(recalls)),
                positive_above_zero=int(np.sum(positive>=0)),negative_below_zero=int(np.sum(negative<0)))

def components(rows,min_fraction=.015):
    """Hold out connected nearby price areas, using the existing spacing scale.

    Price is used for leakage-aware partitioning only, never as a feature. The
    split is retrospective within one chart, not an independent market test.
    """
    ordered=sorted(range(len(rows)),key=lambda i:rows[i]['origin']['price'])
    groups=[]
    for i in ordered:
        if not groups:groups.append([i]);continue
        previous=rows[groups[-1][-1]]['origin']['price'];price=rows[i]['origin']['price']
        if (price-previous)/previous <= min_fraction:groups[-1].append(i)
        else:groups.append([i])
    return groups

def main():
    features=read(OUT/'feature_corpus_v2.json');labels=read(OUT/'label_eligibility.json')
    rows=features['rows'];by_key={identity(r['origin']):r for r in rows}
    joined=[];missing=[]
    for fact in labels['facts']:
        info=fact['identity'];key=(float(info['wick_price']),info['origin_date'],info['wick_kind'])
        if key not in by_key:
            missing.append(dict(fact_id=fact['id'],identity=info,label=fact['label'],
                                reason='not_generated_in_fixed_autonomous_candidate_universe'))
            continue
        r=by_key[key]
        joined.append(dict(origin=r['origin'],values=r['values'],label=fact['label'],
            fact_id=fact['id'],source_record_ids=fact['source_record_ids']))
    assert len({identity(r['origin']) for r in joined})==len(joined),'duplicate_origin_weight'
    x=np.array([r['values'] for r in joined]);y=np.array([r['label'] for r in joined])
    folds=[];held_out=[]
    for number,test in enumerate(components(joined),1):
        train=[i for i in range(len(joined)) if i not in test]
        if len(set(y[train]))<2:
            folds.append(dict(id=number,status='insufficient_training_classes',test_fact_ids=[joined[i]['fact_id'] for i in test]));continue
        model=fit(x[train],y[train]);pred=score(model,x[test])
        assert not set(train)&set(test)
        folds.append(dict(id=number,status='evaluated',train_fact_ids=[joined[i]['fact_id'] for i in train],
            test_fact_ids=[joined[i]['fact_id'] for i in test],metrics=metrics(y[test],pred),model=model))
        for i,s in zip(test,pred):
            held_out.append(dict(origin=joined[i]['origin'],label=int(y[i]),score=float(s),
                                 fact_id=joined[i]['fact_id'],fold=number))
    model=fit(x,y);training=metrics(y,score(model,x))
    model.update(schema='reviewed_origin_preference_scorer_v1',features=features['features'],
        training_examples=len(joined),score_semantics='ordinal_author_origin_preference_not_trade_probability',
        known_at='frozen_current_closed_snapshot',early_causal_ranker=False,
        deployment_status='research_only_not_connected',automatic_orders_allowed=False)
    all_scores=score(model,[r['values'] for r in rows])
    ranked=sorted((dict(origin=r['origin'],score=float(s),baseline=r['baseline'],
                        as_of_ms=r['as_of_ms']) for r,s in zip(rows,all_scores)),
                  key=lambda r:(-r['score'],r['origin']['price'],r['origin']['date']))
    report=dict(schema='reviewed_origin_learning_evaluation_v1',
        generated_candidate_count=len(rows),features=len(features['features']),
        exact_source_facts=len(labels['facts']),joined_training_origins=len(joined),
        positive_training_origins=int(np.sum(y)),negative_training_origins=int(np.sum(y==0)),
        missing_generated_origins=missing,fit_metrics=training,
        grouped_label_held_out_metrics=metrics([r['label'] for r in held_out],[r['score'] for r in held_out]),
        grouped_label_held_out_scope='connected_1.5percent_price_areas_within_one_frozen_BTC_chart',
        folds=folds,held_out_predictions=held_out,
        model_weights=[dict(feature=f,weight=w) for f,w in zip(features['features'],model['weights'])],
        manual_teacher_prices_used_at_inference=False,old_selection_scores_used_as_features=False,
        independent_market_validation=False,profitability_evaluated=False,production_promoted=False,
        limits=['Nine positive origins cannot establish universal author-level logic.',
                'Shared BTC bars and retrospective author review remain; grouped validation is not a blind market test.',
                'Only already generated candidates can be scored; four exact negative origins are absent.',
                'An ordinal scorer alone does not repair candidate admission, nearby-price choice or final spacing.',
                'Area-only lines, type-only rejections and marker-only rejections are withheld, not negative labels.'],
        source_sha256={p.name:sha(p) for p in [OUT/'feature_corpus_v2.json',OUT/'label_eligibility.json']},
        code_sha256={Path(__file__).name:sha(Path(__file__))})
    write(OUT/'training_rows.json',joined);write(OUT/'origin_ranker.json',model)
    write(OUT/'ranked_candidates.json',ranked);write(OUT/'learning_evaluation.json',report)
    print(json.dumps({k:report[k] for k in ['joined_training_origins','positive_training_origins','negative_training_origins','fit_metrics','grouped_label_held_out_metrics','production_promoted']}))

if __name__=='__main__':main()
