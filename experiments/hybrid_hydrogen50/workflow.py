"""CPU semantic preparation and explicitly gated Hydrogen execution. Private outputs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import re
import shutil
import sqlite3
import subprocess
import sys

import numpy as np
import pandas as pd

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'behavioral_representation'))
from run import context,dump,sha
from core import LABELS,UNRESOLVED
from rules import candidates,route


def safe_current(text):
    if re.search(r'pre[ -]?test|post[ -]?test|score|percentile|\bIRT\b|ability|assessment|profile|grade|performance',text,re.I):
        return '[CURRENT MESSAGE WITHHELD: ASSESSMENT-BEARING CONTENT]',True
    return text,False


def read(p):
    return pd.read_csv(p,keep_default_na=False)


def config(out):
    c=json.loads((out/'config.json').read_text())
    p=json.loads((out/'provenance.json').read_text())
    for f in ['config.json','codebook_T0.md','sampling_manifest.csv']:
        if sha(out/f)!=p['frozen'][f]:raise ValueError('Frozen input changed '+f)
    return c,p


def prepare(a):
    if a.out.exists():raise ValueError('Preserve existing run')
    a.out.mkdir(parents=True)
    c=json.loads(Path(__file__).with_name('config.json').read_text())
    s=read(a.source/'sessions_private.csv')
    allowed=s[s.valid.astype(str).str.lower().eq('true') & s.split.eq('development') &
              s.e5_holdout.astype(str).str.lower().eq('false') & s.repeat_participant.astype(str).str.lower().eq('false')]
    db=sqlite3.connect(a.source/'checkpoint.sqlite')
    turns=pd.read_sql_query('SELECT * FROM turns ORDER BY session_id,position',db);db.close()
    teacher=read(a.source/'legacy_annotations.csv')
    teacher['teacher_protocol']='E1T_abbreviated_context'
    sol=a.source.parent/'quota_sol25/annotations.csv'
    if sol.exists():
        extra=read(sol).rename(columns={'position':'trajectory_position'})
        extra['teacher_protocol']='Sol25_permitted_prior_context'
        teacher=pd.concat([teacher,extra],ignore_index=True).drop_duplicates('utterance_id',keep='last')
    # Avoid training/test session overlap, including teachers with different protocols.
    pool=allowed[~allowed.session_id.isin(teacher.session_id)].copy()
    pool['turns']=pool.session_id.map(turns.groupby('session_id').size())
    rng=random.Random(c['seed']);selected=[]
    for domain in ['gre_quant','gre_verbal']:
        f=pool[pool.domain==domain].sort_values(['turns','session_id'])
        for index,(indices,n) in enumerate(zip(np.array_split(np.arange(len(f)),3),c['length_strata_quotas'])):
            chosen=f.iloc[rng.sample(indices.tolist(),n)].copy();chosen['length_stratum']=index
            selected.append(chosen)
    sample=pd.concat(selected).sort_values(['domain','length_stratum','session_id'])
    sample[['session_id','domain','tutor','split','turns','length_stratum']].to_csv(a.out/'sampling_manifest.csv',index=False)
    target=turns[turns.session_id.isin(sample.session_id)]
    target.to_csv(a.out/'turns_private.csv',index=False)
    teacher=teacher[teacher.session_id.isin(allowed.session_id)]
    if set(teacher.session_id)&set(sample.session_id):raise ValueError('Teacher leakage')
    teacher.to_csv(a.out/'teachers_private.csv',index=False)
    shutil.copy2(a.source/'codebook_T0.md',a.out/'codebook_T0.md')
    shutil.copy2(Path(__file__).with_name('config.json'),a.out/'config.json')
    dump(a.out/'provenance.json',dict(status='PREPARED',source=str(a.source.resolve()),
        quality='UNVALIDATED_PROVISIONAL',teacher_protocols=teacher.teacher_protocol.value_counts().to_dict(),
        frozen={f:sha(a.out/f) for f in ['config.json','codebook_T0.md','sampling_manifest.csv']},
        teacher_sha=sha(a.out/'teachers_private.csv'),turns_sha=sha(a.out/'turns_private.csv'),
        source_provenance_sha=sha(a.source/'provenance.json')))
    dump(a.out/'checkpoint.json',dict(status='PREPARED',sessions=len(sample),turns=len(target),
        semantic_completed=0,hydrogen_completed=0,quality_verified=False))
    print(sample.groupby('domain').turns.agg(['count','sum','min','max']).to_string())


class Encoder:
    def __init__(self,out,c):
        from fastembed import TextEmbedding
        self.out=out;self.c=c
        self.db=sqlite3.connect(out/'embedding_cache.sqlite')
        self.db.execute('CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, vector BLOB)')
        self.model=TextEmbedding(model_name=c['embedding_model'],cache_dir=str(out/'model_cache'),threads=c['embedding_threads'])
    def vector(self,text):
        if not text:return np.zeros(384,dtype=np.float32)
        # Context compression is explicit. No future context is introduced.
        vectors=[]
        for i in range(0,len(text),self.c['chunk_characters']):
            chunk=text[i:i+self.c['chunk_characters']]
            key=hashlib.sha256((self.c['embedding_model']+'|'+chunk).encode()).hexdigest()
            row=self.db.execute('SELECT vector FROM embeddings WHERE key=?',(key,)).fetchone()
            if row:v=np.frombuffer(row[0],dtype=np.float32)
            else:
                v=np.asarray(next(self.model.embed([chunk])),dtype=np.float32)
                self.db.execute('INSERT INTO embeddings VALUES (?,?)',(key,v.tobytes()));self.db.commit()
            vectors.append(v)
        value=np.mean(vectors,axis=0);norm=np.linalg.norm(value)
        return value/norm if norm else value
    def features(self,source,sid,position,text):
        ctx=context(argparse.Namespace(out=source),sid,int(position))
        text,ctx['current_redacted']=safe_current(text)
        ai=next((r['text'] for r in reversed(ctx['prior']) if r['role']=='ai_tutor_message'),'')
        history=[self.vector(r['role']+' '+r['text']) for r in ctx['prior']]
        prior=np.mean(history,axis=0) if history else np.zeros(384,dtype=np.float32)
        return np.concatenate([self.vector(text),self.vector(ai),self.vector(ctx['task']),prior]),ctx


def train(a):
    from sklearn.linear_model import LogisticRegression
    import joblib
    c,p=config(a.out);source=Path(p['source']);teacher=read(a.out/'teachers_private.csv')
    if sha(a.out/'teachers_private.csv')!=p['teacher_sha']:raise ValueError('Teacher changed')
    enc=Encoder(a.out,c);rows=[]
    features=a.out/'teacher_features.npy'
    if features.exists():x=np.load(features)
    else:
        for i,r in enumerate(teacher.itertuples()):
            text=getattr(r,'student_text','')
            v,_=enc.features(source,r.session_id,r.trajectory_position,text);rows.append(v)
            if i%50==0:print('teacher embeddings',i,len(teacher),flush=True)
        x=np.asarray(rows);np.save(features,x)
    if len(x)!=len(teacher):raise ValueError('Feature count mismatch')
    valid=teacher.fit_status.eq('EXACT_FIT').to_numpy()
    fine=LogisticRegression(C=1.0,class_weight='balanced',max_iter=2000,random_state=c['seed']).fit(x[valid],teacher.loc[valid,'primary_label'])
    fit=LogisticRegression(C=1.0,class_weight='balanced',max_iter=2000,random_state=c['seed']).fit(x,teacher.fit_status)
    joblib.dump(dict(fine=fine,fit=fit,support=teacher.loc[valid,'primary_label'].value_counts().to_dict()),a.out/'semantic.joblib')
    dump(a.out/'semantic_metadata.json',dict(teacher_rows=len(teacher),teacher_sha=p['teacher_sha'],
        model=c['embedding_model'],unsupported_labels=sorted(set(LABELS)-set(fine.classes_)),
        context='current,last AI,task,mean of all permitted prior message embeddings',
        chunk_characters=c['chunk_characters'],quality_verified=False,
        artifacts={str(f.relative_to(a.out/'model_cache')):sha(f) for f in (a.out/'model_cache').rglob('*') if f.is_file() and f.suffix in ['.onnx','.json']},
        note='Character chunks can still be truncated by encoder tokenizer. This representation is lossy and not equivalent to LLM full context.'))
    print('Trained provisional model; no quality evaluation performed')


def predict(a):
    import joblib
    c,p=config(a.out);source=Path(p['source']);m=joblib.load(a.out/'semantic.joblib');enc=Encoder(a.out,c)
    turns=read(a.out/'turns_private.csv')
    file=a.out/'routing.csv';results=read(file).to_dict('records') if file.exists() else []
    seen={r['utterance_id'] for r in results}
    for r in turns.itertuples():
        if r.utterance_id in seen:continue
        x,ctx=enc.features(source,r.session_id,r.position,r.text)
        fp=m['fine'].predict_proba(x[None])[0];order=np.argsort(fp)[::-1]
        code=m['fine'].classes_[order[0]];prob=float(fp[order[0]]);margin=float(fp[order[0]]-fp[order[1]])
        status=m['fit'].predict(x[None])[0]
        ai=next((z['text'] for z in reversed(ctx['prior']) if z['role']=='ai_tutor_message'),'')
        signals=candidates(r.text,ai)
        target,reason=route(status,code,prob,margin,m['support'].get(code,0),signals,c)
        if ctx['current_redacted']:target,reason='HYDROGEN','Assessment-bearing current text withheld; do not use scores'
        results.append(dict(utterance_id=r.utterance_id,session_id=r.session_id,position=r.position,
            student_text=r.text,predicted_label=code,predicted_fit_status=status,probability=prob,margin=margin,
            rule_signals=json.dumps(signals),route=target,reason=reason,quality='UNVALIDATED_PROVISIONAL'))
        pd.DataFrame(results).to_csv(file.with_suffix('.tmp'),index=False);file.with_suffix('.tmp').replace(file)
    table=pd.DataFrame(results)
    table[table.route=='HYDROGEN'].to_csv(a.out/'hydrogen_queue.csv',index=False)
    dump(a.out/'routing_summary.json',dict(turns=len(table),routes=table.route.value_counts().to_dict(),quality_verified=False))
    print(table.route.value_counts().to_string())


def doctor(a):
    exe=shutil.which('agy')
    if not exe:raise ValueError('Antigravity CLI missing')
    for command in [['--version'],['models'],['usage','--json']]:
        r=subprocess.run([exe]+command,capture_output=True,text=True,encoding='utf8',timeout=60)
        print(r.stdout or r.stderr)
        if r.returncode:raise ValueError('CLI check failed')


def batch(a):
    c,p=config(a.out);source=Path(p['source'])
    queue=read(a.out/'hydrogen_queue.csv').sort_values(['session_id','position'])
    done=set()
    file=a.out/'hydrogen_decisions.json'
    if file.exists():done={r['utterance_id'] for r in json.loads(file.read_text(encoding='utf8'))}
    pending=queue[~queue.utterance_id.isin(done)].drop_duplicates('session_id').head(c['batch_sessions'])
    packet=[]
    for r in pending.itertuples():
        ctx=context(argparse.Namespace(out=source),r.session_id,int(r.position))
        current,redacted=safe_current(r.student_text)
        ctx.update(utterance_id=r.utterance_id,student_text=current,current_redacted=redacted)
        # Do not show teacher/rule/semantic labels to Hydrogen.
        packet.append(ctx)
    dump(a.out/'next_batch.json',packet)
    print('Prepared',len(packet),'targets, one next pending target per session. No model call.')


def validate(a):
    c,p=config(a.out);manifest=read(a.out/'sampling_manifest.csv');turns=read(a.out/'turns_private.csv');teacher=read(a.out/'teachers_private.csv')
    if len(manifest)!=50 or manifest.domain.value_counts().to_dict()!={'gre_quant':25,'gre_verbal':25}:raise ValueError('Quota mismatch')
    if set(manifest.session_id)&set(teacher.session_id):raise ValueError('Teacher leakage')
    if not turns.utterance_id.is_unique or not manifest.session_id.is_unique:raise ValueError('Duplicates')
    if len(turns)!=manifest.turns.sum():raise ValueError('Missing turns')
    if not turns.groupby('session_id').position.apply(lambda z:z.is_monotonic_increasing).all():raise ValueError('Order')
    if sha(a.out/'turns_private.csv')!=p['turns_sha']:raise ValueError('Changed input')
    print('Integrity verified:',len(manifest),'sessions;',len(turns),'turns. Quality not evaluated.')


def export(a):
    c,p=config(a.out)
    turns=read(a.out/'turns_private.csv')
    r=read(a.out/'routing.csv').set_index('utterance_id') if (a.out/'routing.csv').exists() else None
    h={x['utterance_id']:x for x in json.loads((a.out/'hydrogen_decisions.json').read_text(encoding='utf8'))} if (a.out/'hydrogen_decisions.json').exists() else {}
    rows=[]
    for t in turns.itertuples():
        row=dict(session_id=t.session_id,utterance_id=t.utterance_id,trajectory_position=t.position,
            student_text=t.text,primary_label='',fit_status='',alternative_labels='[]',secondary_labels='[]',
            label_source='',annotation_status='PENDING_SEMANTIC',quality='UNVALIDATED_PROVISIONAL')
        if t.utterance_id in h:
            x=h[t.utterance_id]
            row.update({k:x[k] for k in ['primary_label','fit_status','evidence','reason']})
            row.update(alternative_labels=json.dumps(x['alternative_labels']),secondary_labels=json.dumps(x['secondary_labels']),
                label_source='HYDROGEN',annotation_status='PROVISIONAL')
        elif r is not None and t.utterance_id in r.index:
            x=r.loc[t.utterance_id]
            if x.route!='HYDROGEN':row.update(primary_label=x.predicted_label,fit_status='EXACT_FIT',label_source=x.route,
                annotation_status='PROVISIONAL',reason=x.reason,evidence=t.text)
            else:row['annotation_status']='PENDING_LLM'
        rows.append(row)
    table=pd.DataFrame(rows)
    table.to_csv(a.out/'annotations_provisional.csv',index=False)
    states=table.annotation_status.value_counts().to_dict()
    done=table.annotation_status.eq('PROVISIONAL').groupby(table.session_id).all()
    dump(a.out/'checkpoint.json',dict(status='PROVISIONAL_COMPLETE' if done.all() else 'PARTIAL',
        sessions=len(done),completed_sessions=int(done.sum()),turns=len(table),states=states,
        label_sources=table.label_source.value_counts().to_dict(),quality_verified=False))
    print(json.dumps(states))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','doctor','train','predict','batch','validate','export'])
    parser.add_argument('--source',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();globals()[args.command](args)
