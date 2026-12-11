import unittest

from knowledge_bot.evaluate_observed_entry_candidate import evaluation_label
from knowledge_bot.prepare_market_training import HOUR


class AuthorEntryEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.windows=[dict(scenario_id=7,start_ms=10*HOUR,end_ms_exclusive=11*HOUR,direction='long')]

    def test_accepted_hour_is_eligibility_not_the_preceding_wait(self):
        self.assertEqual(evaluation_label(7,9*HOUR,'wait',{},self.windows),('wait',None))
        self.assertEqual(evaluation_label(7,10*HOUR,'wait',{},self.windows),
                         ('long','author_accepted_first_entry_window'))

    def test_later_waits_and_entries_are_outside_first_entry_score(self):
        for original in ('wait','long'):
            self.assertEqual(evaluation_label(7,11*HOUR,original,{},self.windows),
                             ('unlabelled','after_author_accepted_first_entry_window'))

    def test_other_scenarios_and_unlabelled_states_are_preserved(self):
        self.assertEqual(evaluation_label(8,12*HOUR,'long',{},self.windows),('long',None))
        self.assertEqual(evaluation_label(8,12*HOUR,'long',{8:'wait'},self.windows),
                         ('wait','author_entry_window_override'))
        self.assertEqual(evaluation_label(8,12*HOUR,'unlabelled',{8:'wait'},self.windows),
                         ('unlabelled',None))

    def test_malformed_or_ambiguous_first_window_rejected(self):
        for windows in (self.windows*2,[dict(self.windows[0],end_ms_exclusive=12*HOUR)]):
            with self.assertRaises(ValueError):
                evaluation_label(7,10*HOUR,'wait',{},windows)


if __name__=='__main__':
    unittest.main()
