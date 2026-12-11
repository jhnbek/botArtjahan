from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import unittest
import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N=OUT.parent/'level_revision_20261013'
sys.path[:0]=[str(OUT),str(N),str(ROOT)]
from origin_features_v2 import FEATURES,extract
from fit_origin_ranker import fit,score,components,metrics
from qualified_candidate.engine.level_discovery import Bar

def read(p):return json.loads(p.read_text('utf8'))

class FeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        snapshot=read(N/'qualified_experiment/snapshot.json')
        pre=read(N/'qualified_experiment/preselection.json')
        raw=read(OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
        window=snapshot['levels'][0]['history_window'];cls.offset=window['start_index']
        cls.bars=[Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0)
                  for r in raw[cls.offset:window['end_index']]]
        cls.level=next(r for r in pre if r['price']==107432.6)
        cls.detail=next(r for r in snapshot['selection_audit'] if r['price']==107432.6)

    def features(self,bars=None,level=None,detail=None):
        return extract(bars or self.bars,level or self.level,detail or self.detail,audit_index_offset=self.offset)

    def test_score_decision_labels_and_text_do_not_enter_vector(self):
        level,detail=deepcopy(self.level),deepcopy(self.detail)
        level.update(source='manual_teacher',kb_score=10**9,automation_confidence=1,
                     basis_tags=['author_approved'],selection={'label':True})
        detail.update(strength_score=-99999,decision='kept',reasons=['author_override'])
        detail['origin_evidence'].update(valid=False,strength_bonus=9999,
            historically_reinforced_origin=True,body_strength_score=9999)
        self.assertEqual(self.features(),self.features(level=level,detail=detail))

    def test_wrong_index_frame_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'audit_origin_index_mismatch'):
            extract(self.bars,self.level,self.detail,audit_index_offset=0)

    def test_different_origin_cannot_be_joined_by_price_alone(self):
        detail=deepcopy(self.detail);detail['bsu_time']='2025-07-07T00:00:00+00:00'
        with self.assertRaisesRegex(ValueError,'origin_identity_mismatch'):
            self.features(detail=detail)

    def test_monetary_rescaling_does_not_reveal_asset_price(self):
        scale=8.;bars=[replace(b,open=b.open*scale,high=b.high*scale,low=b.low*scale,
                              close=b.close*scale) for b in self.bars]
        level,detail=deepcopy(self.level),deepcopy(self.detail)
        level['price']*=scale;detail['price']*=scale
        profile=level['structure'];profile['price']*=scale;profile['atr_at_bsu']*=scale
        for e in profile['events']:
            e['price']*=scale;e['atr']*=scale
        np.testing.assert_allclose(self.features(),self.features(bars,level,detail),rtol=1e-12,atol=1e-12)

    def test_LP_cannot_add_an_ordinary_historical_body(self):
        level,detail=deepcopy(self.level),deepcopy(self.detail)
        used={i for e in level['structure']['events'] for i in e.get('indices',[e['index']])}
        index=next(i for i in range(len(self.bars)-1,self.level['bsu_index'],-1) if i not in used)
        level['structure']['events'].extend([
            dict(index=index,indices=[index],kind='H',price=level['price'],atr=100.,
                 confirms_level=True,role='touch',known_index=index),
            dict(index=index,indices=[index],kind='H',entry_context_only=True,
                 confirms_level=False,role='false_breakout',known_index=index)])
        detail['stopping_contacts'].append(dict(index=index+self.offset,kind='H',
            known_index=index+self.offset,basis='incoming_stop'))
        self.assertEqual(self.features(),self.features(level=level,detail=detail))

    def test_future_reaction_evidence_is_rejected(self):
        detail=deepcopy(self.detail)
        detail['reaction_episodes'][0]['best']['known_index']=self.offset+len(self.bars)
        with self.assertRaisesRegex(ValueError,'reaction_outside_closed_snapshot'):
            self.features(detail=detail)

    def test_all_features_are_finite_and_normalized(self):
        corpus=read(OUT/'feature_corpus_v2.json')
        x=np.array([r['values'] for r in corpus['rows']])
        self.assertEqual(x.shape,(853,len(FEATURES)))
        self.assertTrue(np.isfinite(x).all());self.assertTrue(((0<=x)&(x<=1)).all())
        self.assertNotIn('price',FEATURES);self.assertNotIn('decision',FEATURES)


class ScorerTests(unittest.TestCase):
    def test_learns_preference_and_serialization_preserves_scores(self):
        x=[[0.],[.1],[.9],[1.]];y=[0,0,1,1]
        model=fit(x,y)
        self.assertGreater(score(model,[[1.]])[0],score(model,[[0.]])[0])
        np.testing.assert_array_equal(score(model,x),score(json.loads(json.dumps(model)),x))

    def test_single_class_or_nan_cannot_be_trained(self):
        for x,y in [([[0],[1]],[1,1]),([[0],[float('nan')]],[0,1])]:
            with self.assertRaises(ValueError):fit(x,y)

    def test_area_holdout_groups_transitive_neighbors_without_using_labels(self):
        rows=[dict(origin={'price':p},label=i%2) for i,p in enumerate([100.,101.,102.,110.])]
        self.assertEqual(components(rows),[[0,1,2],[3]])
        for r in rows:r['label']=1-r['label']
        self.assertEqual(components(rows),[[0,1,2],[3]])

    def test_metrics_distinguish_ties_from_correct_order(self):
        self.assertEqual(metrics([0,1],[0.,0.])['pairwise_auc'],.5)
        self.assertEqual(metrics([0,1],[-1.,1.])['pairwise_auc'],1.)
        self.assertEqual(metrics([0,1],[1.,-1.])['pairwise_auc'],0.)

if __name__=='__main__':unittest.main()
