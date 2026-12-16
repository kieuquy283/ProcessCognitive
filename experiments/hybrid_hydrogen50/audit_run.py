"""Audit data integrity and representation invariants, without assessing label quality."""
import argparse,json
from pathlib import Path
from collections import Counter
import pandas as pd
from workflow import config,read,dump,sha
from hydrogen import validate
from core import STATES

def audit(out):
    c,p=config(out);m=read(out/'sampling_manifest.csv');t=read(out/'turns_private.csv');a=read(out/'annotations_provisional.csv')
    assert m.session_id.is_unique and t.utterance_id.is_unique and a.utterance_id.is_unique
    assert set(a.utterance_id)==set(t.utterance_id) and set(a.session_id)==set(m.session_id)
    assert sha(out/'turns_private.csv')==p['turns_sha']
    assert t.groupby('session_id').size().to_dict()==m.set_index('session_id').turns.to_dict()
    joined=a.merge(t,on='utterance_id',validate='one_to_one',suffixes=('','_source'))
    assert joined.session_id.eq(joined.session_id_source).all() and joined.trajectory_position.eq(joined.position).all() and joined.student_text.eq(joined.text).all()
    assert a.groupby('session_id').trajectory_position.apply(lambda values:values.is_monotonic_increasing).all()
    source=read(Path(p['source'])/'sessions_private.csv').set_index('session_id').loc[m.session_id]
    assert source.valid.astype(str).str.lower().eq('true').all() and source.split.eq('development').all()
    assert source.e5_holdout.astype(str).str.lower().eq('false').all() and source.repeat_participant.astype(str).str.lower().eq('false').all()
    for record in a[a.annotation_status.eq('PROVISIONAL')].to_dict('records'):
        record['alternative_labels']=json.loads(record['alternative_labels']);record['secondary_labels']=json.loads(record['secondary_labels']);validate(record,record['utterance_id'])
    complete=a.groupby('session_id').annotation_status.apply(lambda values:values.eq('PROVISIONAL').all())
    if (out/'teachers_private.csv').exists():assert not set(m.session_id)&set(read(out/'teachers_private.csv').session_id)
    if (out/'hydrogen_queue.csv').exists():
        queue=read(out/'hydrogen_queue.csv');decisions=json.loads((out/'hydrogen_decisions.json').read_text(encoding='utf8')) if (out/'hydrogen_decisions.json').exists() else []
        ids=[r['utterance_id'] for r in decisions];assert len(ids)==len(set(ids)) and set(ids)<=set(queue.utterance_id)
        if complete.all():assert set(ids)==set(queue.utterance_id)
    stats=json.loads((out/'statistics.json').read_text(encoding='utf8')) if (out/'statistics.json').exists() else None
    if stats:assert stats['eligible_turns']==len(t) and stats['evaluated_turns']==int(a.annotation_status.eq('PROVISIONAL').sum())
    repr_dir=out/'representations';representation_checks=False
    if repr_dir.exists():
        s=json.loads((repr_dir/'statistics.json').read_text(encoding='utf8'));expected=set(complete[complete].index)
        for name in ['r1','r2','r3','combined']:
            f=read(repr_dir/(name+'_features.csv'));assert f.session_id.is_unique and set(f.session_id)==expected
        full=read(repr_dir/'combined_all_sessions.csv');assert len(full)==len(m) and full.session_id.is_unique
        controls=pd.read_csv(repr_dir/'shuffle_controls.csv',usecols=['session_id','replicate','sequence'],keep_default_na=False)
        assert len(controls)==len(expected)*s['shuffle_replicates']
        states={sid:Counter(row.primary_label if row.fit_status=='EXACT_FIT' else row.fit_status for row in f.itertuples()) for sid,f in a[a.session_id.isin(expected)].groupby('session_id')}
        for row in controls.itertuples():assert Counter(json.loads(row.sequence))==states[row.session_id]
        transitions=read(repr_dir/'transitions.csv');pairs=sum(int(t[t.session_id.eq(sid)].shape[0])-1 for sid in expected)
        assert int(transitions.loc[transitions.level.eq('status'),'count'].sum())==pairs
        graphs=read(repr_dir/'graph_edges_by_lag.csv');assert int(graphs.loc[graphs.window.eq(1),'count'].sum())==pairs
        matrices=read(repr_dir/'graph_matrices.csv');assert len(matrices)==len(expected)*len(STATES)**2*4
        representation_checks=True
    result=dict(status='PASS',scope='Structural integrity only; independent annotation quality remains unassessed',sessions=len(m),turns=len(t),complete_sessions=int(complete.sum()),representation_checks=representation_checks,quality_verified=False)
    dump(out/'integrity_audit.json',result);print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);audit(p.parse_args().out)
