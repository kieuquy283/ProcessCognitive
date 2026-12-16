"""Synthetic fixtures for context isolation and checkpoint validation."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from run import context, dump


class PipelineInvariants(unittest.TestCase):
    def test_context_future_and_assessment_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)
            trajectory=out/'events.csv'
            with trajectory.open('w',newline='',encoding='utf8') as f:
                writer=csv.DictWriter(f,fieldnames=['trajectory_position','event_type','content'])
                writer.writeheader()
                for p,kind,text in [(1,'practice_problem_shown','Synthetic task'),
                                    (2,'ai_tutor_message','Your pretest score is 9'),
                                    (3,'student_message','Prior turn'),
                                    (4,'ai_tutor_message','Allowed previous response'),
                                    (5,'student_message','Current turn'),
                                    (6,'ai_tutor_message','FORBIDDEN_FUTURE')]:
                    writer.writerow(dict(trajectory_position=p,event_type=kind,content=text))
            pd.DataFrame([dict(session_id='synthetic',split='development',valid=True,
                               e5_holdout=False,trajectory=str(trajectory))]).to_csv(out/'sessions_private.csv',index=False)
            result=context(SimpleNamespace(out=out),'synthetic',5)
            self.assertEqual([r['position'] for r in result['prior']],[1,3,4])
            self.assertEqual(result['suppressed_messages'],1)
            self.assertNotIn('FORBIDDEN_FUTURE',json.dumps(result))
            self.assertNotIn('score',json.dumps(result))

    def test_holdout_never_opens_trajectory(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)
            pd.DataFrame([dict(session_id='sealed',split='locked_holdout',valid=True,
                               e5_holdout=False,trajectory='DOES_NOT_EXIST')]).to_csv(out/'sessions_private.csv',index=False)
            with self.assertRaisesRegex(ValueError,'authorized'):
                context(SimpleNamespace(out=out),'sealed',5)

    def test_strict_json_and_atomic_replace(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'checkpoint.json'
            dump(p,{'undefined':float('nan'),'count':1})
            self.assertEqual(json.loads(p.read_text()),dict(undefined=None,count=1))
            self.assertFalse(p.with_suffix('.json.tmp').exists())


if __name__=='__main__':
    unittest.main()
