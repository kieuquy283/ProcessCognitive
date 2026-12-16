"""Prepare a disjoint second wave using the frozen trained BGE classifier."""
import argparse,json,shutil,sqlite3,random
from pathlib import Path
import numpy as np
import pandas as pd
from workflow import read,config,dump,sha,Encoder

def prepare(parent,out,seed):
    if out.exists():raise ValueError('Preserve existing output')
    c,p=config(parent);source=Path(p['source']);s=read(source/'sessions_private.csv');teachers=read(parent/'teachers_private.csv');first=read(parent/'sampling_manifest.csv')
    s=s[s.valid.astype(str).str.lower().eq('true')&s.split.eq('development')&s.e5_holdout.astype(str).str.lower().eq('false')&s.repeat_participant.astype(str).str.lower().eq('false')]
    s=s[~s.session_id.isin(set(teachers.session_id)|set(first.session_id))].copy()
    db=sqlite3.connect(source/'checkpoint.sqlite');db.execute('CREATE TEMP TABLE allowed_ids (session_id TEXT PRIMARY KEY)');db.executemany('INSERT INTO allowed_ids VALUES (?)',[(sid,) for sid in s.session_id])
    sizes=pd.read_sql_query('SELECT t.session_id,COUNT(*) turns FROM turns t JOIN allowed_ids a USING(session_id) GROUP BY t.session_id',db).set_index('session_id').turns
    s['turns']=s.session_id.map(sizes);rng=random.Random(seed);chosen=[]
    for domain in ['gre_quant','gre_verbal']:
        f=s[s.domain.eq(domain)].sort_values(['turns','session_id'])
        for index,(indices,n) in enumerate(zip(np.array_split(np.arange(len(f)),3),c['length_strata_quotas'])):
            part=f.iloc[rng.sample(indices.tolist(),n)].copy();part['length_stratum']=index;chosen.append(part)
    sample=pd.concat(chosen).sort_values(['domain','length_stratum','session_id']);out.mkdir(parents=True)
    sample[['session_id','domain','tutor','split','turns','length_stratum']].to_csv(out/'sampling_manifest.csv',index=False)
    db.execute('CREATE TEMP TABLE target_ids (session_id TEXT PRIMARY KEY)');db.executemany('INSERT INTO target_ids VALUES (?)',[(sid,) for sid in sample.session_id])
    turns=pd.read_sql_query('SELECT t.* FROM turns t JOIN target_ids a USING(session_id) ORDER BY t.session_id,t.position',db);db.close();turns.to_csv(out/'turns_private.csv',index=False)
    for name in ['teachers_private.csv','codebook_T0.md','semantic.joblib','semantic_metadata.json','embedding_cache.sqlite']:shutil.copy2(parent/name,out/name)
    shutil.copytree(parent/'model_cache',out/'model_cache')
    c.update(version='hybrid-bge-wave2-unvalidated',seed=seed,quota_ledger=str((parent/'quota_windows.json').resolve()))
    dump(out/'config.json',c)
    q=dict(p);q.update(parent_run=str(parent.resolve()),method_version=c['version'],sampling_seed=seed,semantic_training_seed=json.loads((parent/'config.json').read_text(encoding='utf8'))['seed'],reused_model_sha256=sha(parent/'semantic.joblib'),turns_sha=sha(out/'turns_private.csv'),teacher_sha=sha(out/'teachers_private.csv'),excluded_previous_manifest_sha=sha(parent/'sampling_manifest.csv'))
    q['frozen']={name:sha(out/name) for name in ['config.json','codebook_T0.md','sampling_manifest.csv']};q.pop('output_sha256',None);dump(out/'provenance.json',q)
    if set(sample.session_id)&(set(first.session_id)|set(teachers.session_id)):raise ValueError('Overlap')
    dump(out/'checkpoint.json',dict(status='PREPARED',sessions=len(sample),turns=len(turns),quality_verified=False));print(sample.groupby('domain').turns.agg(['count','sum']).to_string())

def warm(out):
    c,p=config(out);t=read(out/'turns_private.csv');enc=Encoder(out,c);enc.warm(Path(p['source']),[(r.session_id,r.position,r.text) for r in t.itertuples()]);enc.db.close();print('Embedding prewarm complete; no annotation predictions or generation')

def merge(first,second,out):
    if out.exists():raise ValueError('Preserve existing merged run')
    c,p=config(first);d,q=config(second);second_provenance=q
    if sha(first/'codebook_T0.md')!=sha(second/'codebook_T0.md') or sha(first/'semantic.joblib')!=sha(second/'semantic.joblib'):raise ValueError('Different models or taxonomy')
    out.mkdir(parents=True)
    for name in ['sampling_manifest.csv','turns_private.csv','annotations_provisional.csv']:
        parts=[]
        for wave,source in [(1,first),(2,second)]:
            f=read(source/name)
            if name=='sampling_manifest.csv':f['wave']=wave
            parts.append(f)
        combined=pd.concat(parts,ignore_index=True)
        key='session_id' if name=='sampling_manifest.csv' else 'utterance_id'
        if not combined[key].is_unique:raise ValueError('Duplicate merged IDs')
        combined.to_csv(out/name,index=False)
    shutil.copy2(first/'codebook_T0.md',out/'codebook_T0.md');c.update(version='hybrid-bge100-pooled-unvalidated');dump(out/'config.json',c)
    q=dict(p);q['method_version']=c['version'];q.pop('parent_run',None);q['trajectory_hashes']={**p.get('trajectory_hashes',{}),**second_provenance.get('trajectory_hashes',{})};q.update(parent_runs=[str(first.resolve()),str(second.resolve())],parent_annotation_sha256=[sha(x/'annotations_provisional.csv') for x in [first,second]],turns_sha=sha(out/'turns_private.csv'));q['frozen']={name:sha(out/name) for name in ['config.json','codebook_T0.md','sampling_manifest.csv']};q.pop('output_sha256',None)
    manifest=read(out/'sampling_manifest.csv');q['sampling_summary']={'waves':manifest.wave.nunique(),'sessions':len(manifest),'domain_counts':manifest.domain.value_counts().to_dict(),'wave_counts':{str(k):int(v) for k,v in manifest.wave.value_counts().items()}}
    dump(out/'provenance.json',q)
    (out/'hydrogen_logs').mkdir()
    for wave,source in [(1,first),(2,second)]:
        for f in (source/'hydrogen_logs').glob('*.usage.json'):shutil.copy2(f,out/'hydrogen_logs'/f'wave{wave}_{f.name}')
    print('Merged two disjoint waves')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','warm','merge']);p.add_argument('--parent',type=Path);p.add_argument('--second',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--seed',type=int,default=20261218);a=p.parse_args()
    if a.command=='prepare':prepare(a.parent,a.out,a.seed)
    elif a.command=='warm':warm(a.out)
    else:merge(a.parent,a.second,a.out)
