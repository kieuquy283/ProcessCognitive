import unittest
from rules import candidates,route
from hydrogen import decode_result,validate
from workflow import safe_current

C={'minimum_examples_per_label':20,'semantic_probability':.85,'semantic_margin':.2}


class RulesTests(unittest.TestCase):
    def test_rule_is_candidate(self):
        self.assertEqual(candidates('thank you','')[0]['candidates'],['AP','A'])
    def test_boundary_routes_llm(self):
        self.assertEqual(route('EXACT_FIT','AP',.99,.9,100,candidates('thanks',''),C)[0],'HYDROGEN')
    def test_sparse_routes_llm(self):
        self.assertEqual(route('EXACT_FIT','RFQ',.99,.9,0,[],C)[0],'HYDROGEN')
    def test_uncertain_is_not_no_fit(self):
        self.assertEqual(route('EXACT_FIT','C',.4,.1,100,[],C)[0],'HYDROGEN')
    def test_fit_status_routes_llm(self):
        self.assertEqual(route('NO_FIT','C',.99,.9,100,[],C)[0],'HYDROGEN')
    def test_provisional_acceptance(self):
        self.assertEqual(route('EXACT_FIT','C',.95,.8,100,[],C)[0],'SEMANTIC')
    def test_rule_conflict(self):
        self.assertEqual(route('EXACT_FIT','C',.95,.8,100,candidates("I don't understand",''),C)[0],'HYDROGEN')
    def test_stream_result(self):
        self.assertEqual(decode_result('{"event":"result","result":{"status":"SUCCESS"}}\n')['status'],'SUCCESS')
    def test_no_result_rejected(self):
        with self.assertRaises(ValueError):decode_result('{"event":"progress"}')
    def test_nonfit_cannot_have_primary(self):
        with self.assertRaises(ValueError):validate(dict(utterance_id='synthetic',fit_status='NO_FIT',primary_label='C',alternative_labels=[],secondary_labels=[],evidence='x',reason='x'),'synthetic')
    def test_current_score_withheld(self):
        text,redacted=safe_current('Synthetic pretest score 17')
        self.assertTrue(redacted)
        self.assertNotIn('17',text)


if __name__=='__main__':unittest.main()
