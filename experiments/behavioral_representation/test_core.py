"""Synthetic mathematical invariants. These are tests, not empirical data."""
import unittest
from collections import Counter

from core import represent, transition, network, shuffled, LABELS, STATES


class Invariants(unittest.TestCase):
    def test_no_bridging(self):
        rows, f=transition(['C','NO_FIT','RE'],LABELS)
        self.assertEqual(f['pairs'],0)
        self.assertEqual(f['affected_pairs'],2)
        self.assertFalse(any(r['count'] for r in rows))
        expanded, e=transition(['C','NO_FIT','RE'],STATES)
        self.assertEqual(e['pairs'],2)
        self.assertEqual(sum(r['count'] for r in expanded),2)

    def test_row_probabilities(self):
        rows, _=transition(['C','C','RE','C'],LABELS)
        self.assertEqual(sum(r['probability'] for r in rows if r['source']=='C'),1)
        self.assertEqual(sum(r['probability'] for r in rows if r['source']=='RFQ'),0)

    def test_window_normalization(self):
        f,edges,nodes=network(['C','NO_FIT','RE'],2)
        self.assertEqual(f['pair_count'],3)
        self.assertAlmostEqual(f['total_weight'],(1+1+.5)/3)
        long=[r for r in edges if r['lag']==2]
        self.assertEqual((long[0]['source'],long[0]['target']),('C','RE'))
        self.assertAlmostEqual(sum(r['pagerank'] for r in nodes),1)
        self.assertAlmostEqual(sum(r['in_share'] for r in nodes),1)

    def test_r2_r3_identity(self):
        sequence=['C','RE','C','NO_FIT']
        rows,_=transition(sequence,STATES)
        _,edges,_=network(sequence,1)
        expected={(r['source'],r['target']):r['count']/3 for r in rows if r['count']}
        self.assertEqual(expected,{(r['source'],r['target']):r['weight'] for r in edges})

    def test_shuffle_invariants(self):
        seq=['C','C','RE','NO_FIT','PQ']
        a=shuffled(seq,'synthetic-session',0,123)
        self.assertEqual(a,shuffled(seq,'synthetic-session',0,123))
        self.assertEqual(Counter(a),Counter(seq))
        self.assertEqual(represent(a)[0],represent(seq)[0])

    def test_degenerate(self):
        for sequence in [['C'],['NO_FIT'],['C']*5]:
            r1,r2,r3,*_=represent(sequence)
            self.assertEqual(r1['fine_entropy'],0)
            self.assertEqual(r2['status_pairs'],len(sequence)-1)
            for w in [1,2,3,5]:
                self.assertEqual(r3[f'w{w}_density'],0)
                self.assertEqual(r3[f'w{w}_reciprocity'],0)

    def test_no_cross_session_pairs(self):
        self.assertEqual(represent(['C'])[1]['status_pairs']+represent(['RE'])[1]['status_pairs'],0)

    def test_order_changes_features(self):
        a=represent(['C','C','RE','RE'])
        b=represent(['C','RE','C','RE'])
        self.assertEqual(a[0],b[0])
        self.assertNotEqual(a[1],b[1])
        self.assertNotEqual(a[2],b[2])


if __name__=='__main__':
    unittest.main()
