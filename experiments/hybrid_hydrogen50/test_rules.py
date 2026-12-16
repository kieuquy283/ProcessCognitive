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

    def test_probability_preserved(self):
        self.assertEqual(safe_current('Find the probability of a red ball'),('Find the probability of a red ball',False))
    def test_unknown_route_rejected(self):
        import tempfile,json
        from pathlib import Path
        from argparse import Namespace
        from unittest.mock import patch
        import pandas as pd
        import workflow
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)
            pd.DataFrame([dict(session_id='s',utterance_id='s|1',position=1,text='x')]).to_csv(out/'turns_private.csv',index=False)
            pd.DataFrame([dict(utterance_id='s|1',route='TYPO',predicted_label='',predicted_fit_status='EXACT_FIT',reason='')]).to_csv(out/'routing.csv',index=False)
            with patch.object(workflow,'config',return_value=({},{})),patch.object(workflow,'validate'):
                with self.assertRaises(ValueError):workflow.export(Namespace(out=out))
            self.assertFalse((out/'checkpoint.json').exists())
    def test_context_excludes_future_and_preserves_probability(self):
        import tempfile
        from pathlib import Path
        from argparse import Namespace
        import pandas as pd
        import workflow
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder);trajectory=out/'trajectory.csv'
            pd.DataFrame([dict(trajectory_position=1,event_type='practice_problem_shown',content='Compute probability'),dict(trajectory_position=2,event_type='ai_tutor_message',content='pretest score 17'),dict(trajectory_position=4,event_type='student_message',content='future')]).to_csv(trajectory,index=False)
            pd.DataFrame([dict(session_id='s',valid=True,split='development',e5_holdout=False,trajectory=str(trajectory))]).to_csv(out/'sessions_private.csv',index=False)
            ctx=workflow.context(Namespace(out=out),'s',3)
            self.assertEqual(ctx['task'],'Compute probability')
            self.assertEqual(len(ctx['prior']),1)
            self.assertEqual(ctx['suppressed_messages'],1)
    def test_context_holdout_rejected(self):
        import tempfile
        from pathlib import Path
        from argparse import Namespace
        import pandas as pd
        import workflow
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)
            pd.DataFrame([dict(session_id='s',valid=True,split='holdout',e5_holdout=False,trajectory='never_open')]).to_csv(out/'sessions_private.csv',index=False)
            with self.assertRaises(ValueError):workflow.context(Namespace(out=out),'s',3)

    def test_atomic_journal_replayed_without_generation(self):
        import tempfile,json
        from pathlib import Path
        from argparse import Namespace
        from unittest.mock import patch
        import hydrogen
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder);commit=dict(decisions=[{'utterance_id':'s|1'}],conversation={'sessions':['s']})
            (out/'hydrogen_commit.json').write_text(json.dumps(commit))
            (out/'next_batch.json').write_text('[]')
            with patch.object(hydrogen,'config',return_value=({},{})),patch.object(hydrogen,'batch'),patch.object(hydrogen,'quota') as quota:
                hydrogen.run(Namespace(out=out,execute=False))
                quota.assert_not_called()
            self.assertEqual(json.loads((out/'hydrogen_decisions.json').read_text(encoding='utf8')),commit['decisions'])
            self.assertEqual(json.loads((out/'conversation.json').read_text(encoding='utf8')),commit['conversation'])

    def test_bge_dimension_and_warm_cache(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import numpy as np
        import workflow
        class FakeEmbedding:
            @staticmethod
            def list_supported_models():return [dict(model='test-bge',dim=768)]
            def __init__(self,**kwargs):pass
            def embed(self,texts,**kwargs):
                for text in texts:yield np.ones(768,dtype=np.float32)/np.sqrt(768)
        with tempfile.TemporaryDirectory() as folder:
            with patch('fastembed.TextEmbedding',FakeEmbedding),patch.object(workflow,'context',return_value=dict(prior=[],task='task')):
                enc=workflow.Encoder(Path(folder),dict(embedding_model='test-bge',embedding_threads=1,chunk_characters=500))
                self.assertEqual(enc.vector('').shape,(768,))
                enc.warm(None,[('s',1,'current')])
                value,_=enc.features(None,'s',1,'current')
                self.assertEqual(value.shape,(3072,))
                np.testing.assert_allclose(value[:768],enc.vector('current'))
                self.assertEqual(enc.db.execute('SELECT COUNT(*) FROM embeddings').fetchone()[0],2)
                enc.db.close()

    def test_alignment_discards_only_committed_extras(self):
        from hydrogen import align_labels
        result,discarded=align_labels([{'utterance_id':'done'},{'utterance_id':'b'},{'utterance_id':'a'}],[{'utterance_id':'a'},{'utterance_id':'b'}],['done'])
        self.assertEqual([r['utterance_id'] for r in result],['a','b'])
        self.assertEqual(discarded,['done'])
        with self.assertRaises(ValueError):align_labels([{'utterance_id':'unknown'},{'utterance_id':'a'}],[{'utterance_id':'a'}],[])
        with self.assertRaises(ValueError):align_labels([{'utterance_id':'a'},{'utterance_id':'a'}],[{'utterance_id':'a'}],[])


if __name__=='__main__':unittest.main()
