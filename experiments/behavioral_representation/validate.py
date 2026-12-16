"""Validate empirical features and optionally compare deterministic reruns."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

import numpy as np
import pandas as pd

from core import LABELS, STATES, shuffled


def validate(path, comparison=None):
    summary=json.loads((path/'summary.json').read_text())
    manifest=json.loads((path/'output_hashes.json').read_text())
    for name,digest in manifest.items():
        if hashlib.sha256((path/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Artifact changed '+name)
    if not summary['represented_sessions']:
        print('No complete sessions. Inventory only, no empirical feature checks.')
        return
    tables={key:pd.read_csv(path/(key+'_features.csv')) for key in ['r1','r2','r3','combined']}
    r1=tables['r1']
    for table in tables.values():
        assert table.session_id.is_unique
        assert table.session_id.tolist()==r1.session_id.tolist()
        assert np.isfinite(table.select_dtypes('number')).all().all()
    assert len(r1)==summary['represented_sessions']
    assert r1.n_turns.sum()==summary['represented_turns']
    cohort=pd.read_csv(path/'cohort_status.csv')
    assert cohort.session_id.is_unique and len(cohort)==summary['valid_sessions']
    assert cohort.eligible_turns.sum()==summary['eligible_turns']
    assert cohort.represented.sum()==len(r1)
    if (path/'combined_all_sessions.csv').exists():
        all_sessions=pd.read_csv(path/'combined_all_sessions.csv')
        assert all_sessions.session_id.is_unique and len(all_sessions)==len(cohort)
        feature_columns=[c for c in all_sessions if c.startswith(('r1_','r2_','r3_'))]
        assert all_sessions.loc[~all_sessions.represented,feature_columns].isna().all().all()
    assert r1[['count_'+c for c in STATES]].sum(axis=1).eq(r1.n_turns).all()
    assert np.allclose(r1[['rate_'+c for c in STATES]].sum(axis=1),1)
    sequence=pd.read_csv(path/'sequences.csv')
    assert sequence.utterance_id.is_unique
    assert sequence.groupby('session_id').position.apply(lambda a:a.is_monotonic_increasing).all()
    transitions=pd.read_csv(path/'transitions.csv')
    expanded=transitions[transitions.level=='status']
    assert expanded['count'].sum()==len(sequence)-len(r1)
    sums=expanded.groupby(['session_id','source']).probability.sum().to_numpy()
    assert (np.isclose(sums,0)|np.isclose(sums,1)).all()
    edges=pd.read_csv(path/'graph_edges_by_lag.csv')
    matrix=pd.read_csv(path/'graph_matrices.csv')
    assert edges.lag.ge(1).all() and edges.lag.le(edges.window).all()
    lag1=edges[edges.window==1].set_index(['session_id','source','target'])
    n=r1.set_index('session_id').n_turns
    for row in lag1.itertuples():
        assert np.isclose(row.weight,row.count/(n[row.Index[0]]-1))
    assert np.allclose(edges.groupby('window').weight.sum(),matrix.groupby('window').weight.sum())
    by_session={sid:list(group.state) for sid,group in sequence.groupby('session_id')}
    controls=pd.read_csv(path/'shuffle_controls.csv')
    for row in controls.itertuples():
        original=by_session[row.session_id]
        control=json.loads(row.sequence)
        assert Counter(original)==Counter(control)
        assert control==shuffled(original,row.session_id,row.replicate,row.seed)
    assert len(controls)==len(r1)*summary['shuffles']
    gram=pd.read_csv(path/'ngrams.csv')
    for k in (2,3):
        expected=sum(max(0,len(s)-k+1) for s in by_session.values())
        assert gram.loc[gram.n==k,'count'].sum()==expected
    if comparison:
        for name in manifest:
            other=comparison/name
            pd.testing.assert_frame_equal(pd.read_csv(path/name),pd.read_csv(other),check_exact=True)
    print(json.dumps(dict(validated_sessions=len(r1),validated_turns=len(sequence),
                         shuffle_replicates=len(controls),deterministic_rerun=bool(comparison)),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--compare',type=Path)
    args=p.parse_args()
    validate(args.path,args.compare)
