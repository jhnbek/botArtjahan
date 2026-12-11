import unittest

from final_peer_replay import proposals, raw_identity, surviving_endpoint
from later_neighbor_trial import too_close


class NoOtherGeometricOverlap:
    @staticmethod
    def same_price_zone(first, second, params):
        return False


def record(price, *, reason=None, stronger=None, representative=None, restored=False):
    return dict(zone={"price":price}, reasons=[] if reason is None else [reason],origin="2025-11-24",
                stronger=stronger, representative=representative,
                recovered_held_group=restored,ordinary_days=3)


class FinalNeighborGraphTest(unittest.TestCase):
    def test_follow_the_final_decision_even_if_an_old_pointer_remains(self):
        rows={100:record(100,reason="same_area_qualified_origin",stronger=999,representative=103),
              103:record(103,reason="too_close_to_stronger_level",stronger=107,representative=999)}
        self.assertEqual(surviving_endpoint(100,rows,{107}),[100,103,107])
        rows[103]["stronger"]=100
        self.assertIsNone(surviving_endpoint(100,rows,{107}))

    def test_real_quality_refusal_is_not_a_proximity_chain(self):
        for reason in ("no_fast_strong_reaction","excluded_level_price","unresolved_chopping"):
            rows={100:record(100,reason="too_close_to_stronger_level",stronger=103),
                  103:record(103,reason=reason,stronger=107)}
            self.assertIsNone(surviving_endpoint(100,rows,{107}))
        self.assertIsNone(surviving_endpoint(100,{100:record(100,reason="same_area_qualified_origin",stronger=107)},{107}))

    def test_recheck_discarded_peers_on_both_sides_and_retain_true_neighbors(self):
        rows={100:record(100,reason="same_area_qualified_origin",representative=103,restored=True),
              103:record(103,reason="too_close_to_stronger_level",stronger=107),
              97:record(97,reason="too_close_to_stronger_level",stronger=93),
              107:record(107),93:record(93)}
        result=proposals(rows,{107,93},4,.015,None,NoOtherGeometricOverlap,True)
        self.assertEqual([x["price"] for x in result],[100])
        self.assertEqual(result[0]["cleared_peer_paths"],{"103":[103,107],"97":[97,93]})
        rows[102]=record(102)
        self.assertEqual(proposals(rows,{107,93,102},4,.015,None,NoOtherGeometricOverlap,True),[])

    def test_equal_to_minimum_spacing_is_allowed(self):
        self.assertFalse(too_close(100,104,4,.015))
        self.assertTrue(too_close(100,103.99,4,.015))
        self.assertTrue(too_close(100,101.49,1,.015))

    def test_raw_provenance_requires_the_same_day_and_price(self):
        row={"bsu_index":12,"bsu_time":"2025-11-24","price":100.1}
        for change in ({"bsu_index":13},{"bsu_time":"2025-11-25"},{"price":100.2}):
            self.assertNotEqual(raw_identity([row]),raw_identity([dict(row,**change)]))



class PortableRecheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from confirmed_neighbor_validation import algorithm
        from importlib import import_module
        fn, _, _ = algorithm("remaining")
        cls.module = import_module(fn.__module__.partition(".")[0]+".engine.remaining_neighbor_selection")

    def test_multiple_candidates_still_compete_with_each_other(self):
        review = self.module.RemainingNeighbors({100: {99: [99,97], 101:[101,104]}, 101: {100:[100,97],103:[103,104]}})
        self.assertFalse(review.ignore(100, 101))
        self.assertTrue(review.ignore(99, 100))
        self.assertTrue(review.ignore(101, 103))
        self.assertFalse(review.ignore(97, 104))

    def test_a_rejected_neighbor_cannot_lift_an_independent_quality_refusal(self):
        blocked={100:{"reasons":["too_close_to_stronger_level"],"stronger_price":102},
                 102:{"reasons":["weak_channel_interior"],"stronger_price":106}}
        self.assertIsNone(self.module.remaining_path(100,blocked,{106}))

    def test_late_gates_must_accept_the_subject_without_displacing_a_working_price(self):
        from types import SimpleNamespace
        levels={p:SimpleNamespace(price=p) for p in (90,96,100,104,110)}
        prior={p:{"decision":"kept","reasons":[]} for p in levels}
        records={p:dict(row) for p,row in prior.items()}
        records[96].update(decision="rejected",reasons=["too_close_to_stronger_level"],stronger_price=90)
        records[104].update(decision="rejected",reasons=["too_close_to_stronger_level"],stronger_price=110)
        records[100].update(decision="rejected",reasons=["same_area_qualified_origin"],representative_price=104,independent_held_limit_basis={"known_index":3})
        sources={100:{"known_at_ms":200,"later_ordinary_contacts":[{"known_at_ms":500}]}}
        profiles={p:{"price":p,"precise_mirror":None,"atr_at_bsu":4} for p in levels}
        params=SimpleNamespace(merge_atr=.15,precision_atr=.04)
        baseline=[levels[90],levels[110]]
        def outcome(prices):
            def finish(eligible, trial, remaining):
                self.assertTrue(remaining.ignore(100,96))
                self.assertTrue(remaining.ignore(104,100))
                return [levels[p] for p in prices]
            return finish
        def call(prices):
            return self.module.recheck_neighbors(baseline,records,prior,sources,list(levels.values()),profiles,
                params,5,.015,600,outcome(prices))
        self.assertEqual(call([100,110]),baseline)
        self.assertEqual(call([90,110]),baseline)
        self.assertNotIn("remaining_neighbor_review",records[100])
        self.assertEqual([x.price for x in call([90,100,110])],[90,100,110])
        self.assertEqual(records[100]["remaining_neighbor_review"]["known_at_ms"],600)


if __name__=="__main__":
    unittest.main()
