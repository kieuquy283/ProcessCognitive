"""Private CLI. Run from repository root. No automatic semantic classifier."""
import argparse
import csv
import hashlib
import json
import math
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

from core import LABELS, UNRESOLVED, STATES, represent, shuffled


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    def clean(v):
        if isinstance(v,float) and not math.isfinite(v):
            return None
        if isinstance(v,dict):
            return {k:clean(x) for k,x in v.items()}
        if isinstance(v,list):
            return [clean(x) for x in v]
        return v
    path = Path(path)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(clean(value),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    tmp.replace(path)


def save(path, rows):
    pd.DataFrame(rows).to_csv(path,index=False)


def read(path):
    return pd.read_csv(path,keep_default_na=False)


def database(out):
    return sqlite3.connect(out/'checkpoint.sqlite')


def prepare(args):
    out, source = args.out, args.source
    if (out/'checkpoint.sqlite').exists():
        raise ValueError('Existing run. Use status, next or build. Preserve original checkpoint.')
    out.mkdir(parents=True,exist_ok=True)
    codebook=source/'codebook_T0.md'
    protocol=Path(__file__).with_name('protocol.md')
    provenance=json.loads((source/'provenance.json').read_text())
    actual_revision=subprocess.check_output(['git','-C',str(source/'hfrepo'),'rev-parse','HEAD'],text=True).strip()
    if actual_revision!=provenance['revision']:
        raise ValueError('Dataset checkout revision changed')
    for name in ['sampling_manifest.csv','input.csv','annotations.csv']:
        if sha(source/name)!=provenance['hashes_private'][name]:
            raise ValueError('Reference hash mismatch '+name)
    recovered=source/'recovered'
    for name, expected in zip(['sessions_E0_INTERNAL.csv','turns_E1_PRIVATE_UNLABELED.csv'],provenance['hashes']):
        if sha(recovered/name)!=expected:
            raise ValueError('E1 hash mismatch '+name)
    manifest=read(source/'sampling_manifest.csv').set_index('session_id')
    audit=read(recovered/'sessions_E0_INTERNAL.csv')
    turns=read(recovered/'turns_E1_PRIVATE_UNLABELED.csv')
    if not turns.turn_key.is_unique or not audit.session_id.is_unique:
        raise ValueError('Duplicate IDs')
    records=[]
    paths={}
    for path in sorted((source/'hfrepo/1_main_leaderboard_data').glob('gre_*/ai_arm_*/task_id_*/student_data/student.json')):
        profile=json.loads(path.read_text(encoding='utf8'))
        sid=profile['student_id']
        paths[sid]=path.parent.parent/'ai_tutoring_data/student_ai_tutor_interaction_trajectory.csv'
        r=manifest.loc[sid]
        records.append(dict(session_id=sid,domain=profile['instrument_id'],tutor=profile['ai_model_preset_id'],
            pretest=profile['pretest_score_points'],posttest=profile['posttest_score_points'],
            assessment_form=profile['assessment_form_order'],split=r['split'],
            e5_holdout='E5_hold' in r['exclusion'],repeat_participant='repeat' in r['exclusion'],
            valid=str(r['audit_pass']).lower()=='true',
            tutor_messages=profile['ai_tutor_messages_sent_to_student'],
            trajectory=str(paths[sid].resolve())))
    sessions=pd.DataFrame(records)
    eligible=set(sessions[sessions.valid].session_id)
    if set(turns.session_id)!=eligible:
        raise ValueError('Turn session universe mismatch')
    turns=turns.sort_values(['session_id','trajectory_position'])
    save(out/'sessions_private.csv',records)
    # Only identifiers and current text in database. Scores reside in separate metadata.
    db=database(out)
    db.execute('CREATE TABLE turns (utterance_id TEXT PRIMARY KEY, session_id TEXT, position INTEGER, text TEXT)')
    db.execute('CREATE TABLE labels (utterance_id TEXT PRIMARY KEY, status TEXT, primary_label TEXT, alternatives TEXT, secondary TEXT, evidence TEXT, reason TEXT, context_sha TEXT, model TEXT, effort TEXT, FOREIGN KEY(utterance_id) REFERENCES turns(utterance_id))')
    db.executemany('INSERT INTO turns VALUES (?,?,?,?)',[(r.turn_key,r.session_id,int(r.trajectory_position),r.current_utterance) for r in turns.itertuples()])
    db.commit()
    db.close()
    (out/'codebook_T0.md').write_bytes(codebook.read_bytes())
    (out/'protocol.md').write_bytes(protocol.read_bytes())
    dump(out/'provenance.json',dict(status='PARTIAL',revision=provenance['revision'],
        codebook_sha=sha(codebook),protocol_sha=sha(protocol),source=str(source.resolve()),
        seed=args.seed,source_sessions=len(sessions),valid_sessions=len(eligible),eligible_turns=len(turns),
        model_id=None,effort=None,legacy_labels='Separate historical protocol, not full-context labels',
        holdout='Blocked pending original development review and protocol freeze',
        source_hashes={p.name:sha(p) for p in [recovered/'sessions_E0_INTERNAL.csv',recovered/'turns_E1_PRIVATE_UNLABELED.csv',source/'annotations.csv']},
        code_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        code_hashes={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')}))
    # Preserve original annotations verbatim, never import them as compliant labels.
    (out/'legacy_annotations.csv').write_bytes((source/'annotations.csv').read_bytes())
    status(args)


def sessions_allowed(args):
    s=read(args.out/'sessions_private.csv')
    # Existing holdout remains sealed. No command-line override.
    return s[s.valid.astype(str).str.lower().eq('true') & s.split.eq('development') &
             s.e5_holdout.astype(str).str.lower().eq('false')]


def status(args):
    db=database(args.out)
    pending=pd.read_sql_query('SELECT t.session_id, count(*) n, count(l.utterance_id) labeled FROM turns t LEFT JOIN labels l USING(utterance_id) GROUP BY t.session_id',db)
    db.close()
    allowed=set(sessions_allowed(args).session_id)
    state=dict(status='PARTIAL',valid_sessions=len(pending),eligible_turns=int(pending.n.sum()),
               full_context_labeled_turns=int(pending.labeled.sum()),
               full_context_complete_sessions=int((pending.n==pending.labeled).sum()),
               development_sessions_available=len(allowed),
               sealed_sessions=int((~pending.session_id.isin(allowed)).sum()))
    dump(args.out/'annotation_checkpoint.json',state)
    db=database(args.out)
    export=pd.read_sql_query('SELECT t.session_id,t.position trajectory_position,t.utterance_id,t.text student_text,l.status fit_status,l.primary_label,l.alternatives alternative_labels,l.secondary secondary_labels,l.evidence,l.reason,l.context_sha,l.model model_id,l.effort reasoning_effort FROM labels l JOIN turns t USING(utterance_id) ORDER BY t.session_id,t.position',db)
    db.close()
    domain=read(args.out/'sessions_private.csv').set_index('session_id').domain
    export['domain']=export.session_id.map(domain)
    export.to_csv(args.out/'annotations_full_context.csv',index=False)
    print(json.dumps(state,indent=2))


def context(args, sid, position):
    s=sessions_allowed(args).set_index('session_id')
    if sid not in s.index:
        raise ValueError('Session is not authorized development')
    # Conservative context quarantine, never used to assign behavioral codes.
    sensitive=re.compile(r'pre[ -]?test|post[ -]?test|score|percentile|\bIRT\b|ability|assessment|profile|grade|performance',re.I)
    prior=[]
    task=''
    suppressed=0
    with open(s.loc[sid,'trajectory'],encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            pos=int(row['trajectory_position'])
            if pos>=position:
                break
            text=row.get('content','').strip()
            role=row['event_type']
            if not text:
                continue
            if role in ('student_message','ai_tutor_message','practice_problem_shown'):
                if sensitive.search(text):
                    suppressed+=1
                    if role=='practice_problem_shown':
                        task=''
                    continue
                if role=='practice_problem_shown':
                    task=text
                prior.append(dict(position=pos,role=role,text=text))
    return dict(prior=prior,task=task,suppressed_messages=suppressed)


def next_batch(args):
    db=database(args.out)
    allowed=set(sessions_allowed(args).session_id)
    rows=pd.read_sql_query('SELECT t.* FROM turns t LEFT JOIN labels l USING(utterance_id) WHERE l.utterance_id IS NULL ORDER BY session_id,position',db)
    db.close()
    choices=rows[rows.session_id.isin(allowed)].groupby('session_id').size().sort_values()
    if args.session:
        sid=args.session
        if sid not in choices.index:
            if sid in allowed:
                print('Authorized session already complete')
                return
            raise ValueError('No authorized pending session')
    elif len(choices):
        sid=choices.index[0]
    else:
        print('No authorized pending turns')
        return
    batch=[]
    # A batch contains only the earliest pending turn, preventing future disclosure.
    row=rows[rows.session_id==sid].iloc[0]
    ctx=context(args,sid,int(row.position))
    ctx.update(utterance_id=row.utterance_id,student_text=row.text)
    ctx['context_sha']=hashlib.sha256(json.dumps(ctx,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    batch.append(ctx)
    dump(args.out/'next_batch.json',batch)
    print(json.dumps(batch,ensure_ascii=False,indent=2))


def ingest(args):
    p=json.loads((args.out/'provenance.json').read_text())
    if sha(args.out/'codebook_T0.md')!=p['codebook_sha'] or sha(args.out/'protocol.md')!=p['protocol_sha']:
        raise ValueError('Codebook or protocol changed')
    batch={r['utterance_id']:r for r in json.loads((args.out/'next_batch.json').read_text(encoding='utf8'))}
    decisions=json.loads(args.decisions.read_text(encoding='utf-8-sig'))
    db=database(args.out)
    db.execute('PRAGMA foreign_keys=ON')
    with db:
        for row in decisions:
            key=row['utterance_id']
            if key not in batch or row['context_sha']!=batch[key]['context_sha']:
                raise ValueError('Unexpected context or ID')
            status,code=row['fit_status'],row['primary_label']
            alt,secondary=row['alternative_labels'],row['secondary_labels']
            if status not in ['EXACT_FIT']+UNRESOLVED:
                raise ValueError('Invalid status')
            if (status=='EXACT_FIT')!=(code in LABELS) or (status!='EXACT_FIT' and code!=''):
                raise ValueError('Invalid primary')
            if (status=='AMBIGUOUS' and len(alt)<2) or (status!='AMBIGUOUS' and alt):
                raise ValueError('Invalid alternatives')
            if not set(alt+secondary)<=set(LABELS) or len(set(alt+secondary))!=len(alt+secondary) or code in secondary or (secondary and not code):
                raise ValueError('Invalid secondary')
            if not row['evidence'].strip() or not row['reason'].strip() or not row.get('full_context_reviewed'):
                raise ValueError('Missing semantic evidence/context attestation')
            db.execute('INSERT INTO labels VALUES (?,?,?,?,?,?,?,?,?,?)',(key,status,code,json.dumps(alt),json.dumps(secondary),row['evidence'],row['reason'],row['context_sha'],row.get('model_id') or 'UNVERIFIED',row.get('reasoning_effort') or 'UNVERIFIED'))
    db.close()
    # Immutable decision files allow semantic provenance independent of SQLite.
    archive=args.out/'decisions'
    archive.mkdir(exist_ok=True)
    decision_sha=sha(args.decisions)
    dump(archive/(decision_sha+'.json'),dict(context=list(batch.values()),decisions=decisions))
    globals()['status'](args)


def build(args):
    out=args.out
    if args.name and Path(args.name).name!=args.name:
        raise ValueError('Artifact name must be a single directory name')
    target=out/(args.name or ('historical' if args.legacy else 'full_context'))
    if target.exists():
        raise ValueError('Output already exists. Preserve it or choose a fresh run.')
    target.mkdir()
    meta=read(out/'sessions_private.csv').set_index('session_id')
    db=database(out)
    turns=pd.read_sql_query('SELECT * FROM turns ORDER BY session_id,position',db)
    if args.legacy:
        a=read(out/'legacy_annotations.csv')
    else:
        a=pd.read_sql_query('SELECT t.session_id,t.position trajectory_position,t.utterance_id,l.status fit_status,l.primary_label FROM turns t JOIN labels l USING(utterance_id) ORDER BY t.session_id,t.position',db)
    db.close()
    expected=turns.groupby('session_id').size()
    if not a.utterance_id.is_unique:
        raise ValueError('Duplicate annotation IDs')
    joined=a.merge(turns,how='left',on='utterance_id',suffixes=('','_source'),validate='one_to_one')
    if joined.position.isna().any() or not joined.session_id.eq(joined.session_id_source).all() or not joined.trajectory_position.eq(joined.position).all():
        raise ValueError('Annotation source mismatch')
    if 'student_text' in joined and not joined.student_text.eq(joined.text).all():
        raise ValueError('Changed annotation text')
    allowed=set(sessions_allowed(args).session_id)
    features={k:[] for k in ['r1','r2','r3','combined']}
    transitions=[]; edges=[]; nodes=[]; sequences=[]; ngrams=[]
    controls=[]; r3matrices=[]
    complete=[]
    p=json.loads((out/'provenance.json').read_text())
    for sid, group in a.groupby('session_id',sort=True):
        if sid not in allowed:
            raise ValueError('Attempt to represent sealed session')
        group=group.sort_values('trajectory_position')
        if len(group)!=expected[sid]:
            continue
        if not group.fit_status.isin(['EXACT_FIT']+UNRESOLVED).all() or not group.primary_label.isin(LABELS).equals(group.fit_status.eq('EXACT_FIT')):
            raise ValueError('Invalid label state')
        seq=[r.primary_label if r.fit_status=='EXACT_FIT' else r.fit_status for r in group.itertuples()]
        r1,r2,r3,t,g,c,grams=represent(seq)
        base=dict(session_id=sid,domain=meta.loc[sid,'domain'],tutor=meta.loc[sid,'tutor'],
                  pretest=meta.loc[sid,'pretest'],posttest=meta.loc[sid,'posttest'],
                  split=meta.loc[sid,'split'],repeat_participant=meta.loc[sid,'repeat_participant'],
                  assessment_form=meta.loc[sid,'assessment_form'],tutor_messages=meta.loc[sid,'tutor_messages'],
                  annotation_protocol='historical_abbreviated_context' if args.legacy else 'full_permitted_prior_context')
        for key,value in zip(['r1','r2','r3'],[r1,r2,r3]):
            features[key].append({**base,**value})
        features['combined'].append({**base,**{'r1_'+k:v for k,v in r1.items()},**{'r2_'+k:v for k,v in r2.items()},**{'r3_'+k:v for k,v in r3.items()}})
        for row,state in zip(group.itertuples(),seq):
            sequences.append(dict(session_id=sid,utterance_id=row.utterance_id,position=row.trajectory_position,state=state))
        for level,rows in t.items():
            transitions.extend(dict(session_id=sid,level=level,**row) for row in rows)
        for window,rows in g.items():
            edges.extend(dict(session_id=sid,window=window,**row) for row in rows)
            aggregate=Counter()
            for row in rows:
                aggregate[row['source'],row['target']]+=row['weight']
            r3matrices.extend(dict(session_id=sid,window=window,source=u,target=v,weight=aggregate[u,v]) for u in STATES for v in STATES)
            nodes.extend(dict(session_id=sid,window=window,**row) for row in c[window])
        for n,counter in grams.items():
            ngrams.extend(dict(session_id=sid,n=n,ngram='|'.join(k),count=v) for k,v in sorted(counter.items()))
        for replicate in range(args.shuffles):
            control=shuffled(seq,sid,replicate,p['seed'])
            assert Counter(control)==Counter(seq)
            cr1,cr2,cr3,*_=represent(control)
            assert cr1==r1
            controls.append(dict(session_id=sid,replicate=replicate,seed=p['seed'],sequence=json.dumps(control),
                                 **{'r2_'+k:v for k,v in cr2.items()},**{'r3_'+k:v for k,v in cr3.items()}))
        complete.append(sid)
    for name,rows in features.items():
        save(target/(name+'_features.csv'),rows)
    for name,rows in [('transitions',transitions),('graph_edges_by_lag',edges),('graph_matrices',r3matrices),('graph_nodes',nodes),('sequences',sequences),('ngrams',ngrams),('shuffle_controls',controls)]:
        save(target/(name+'.csv'),rows)
    progress=turns.groupby('session_id').size().rename('eligible_turns').to_frame()
    progress['labeled_turns']=a.groupby('session_id').size().reindex(progress.index,fill_value=0)
    progress['represented']=progress.index.isin(complete)
    progress=progress.join(meta.drop(columns=['trajectory']))
    progress.to_csv(target/'cohort_status.csv')
    # Preserve the complete cohort in a modeling table without zero imputations.
    all_sessions=progress.reset_index()
    if complete:
        extra=pd.DataFrame(features['combined'])
        extra=extra[['session_id']+[c for c in extra if c.startswith(('r1_','r2_','r3_'))]]
        all_sessions=all_sessions.merge(extra,on='session_id',how='left',validate='one_to_one')
    all_sessions.to_csv(target/'combined_all_sessions.csv',index=False)
    summary=dict(status='PARTIAL',protocol='historical' if args.legacy else 'full_context',
                 represented_sessions=len(complete),represented_turns=len(sequences),
                 annotated_turns=len(a),valid_sessions=len(expected),eligible_turns=len(turns),
                 shuffles=args.shuffles,seed=p['seed'],
                 codebook_sha=p['codebook_sha'],protocol_sha=p['protocol_sha'],
                 annotation_sha=sha(out/'legacy_annotations.csv') if args.legacy else None,
                 checkpoint_sha=sha(out/'checkpoint.sqlite'),
                 code_sha={f.name:sha(f) for f in Path(__file__).parent.glob('*.py')})
    if complete:
        f=pd.DataFrame(features['r1'])
        summary['domains']=f.groupby('domain').session_id.count().to_dict()
        summary['statuses']={s:int(f['count_'+s].sum()) for s in STATES}
        summary['session_lengths']=f.n_turns.describe().to_dict()
    dump(target/'summary.json',summary)
    dump(target/'output_hashes.json',{f.name:sha(f) for f in target.glob('*.csv')})
    (target/'report.md').write_text('# Behavioral representations\n\nPARTIAL.\n\n'+
        f'Represented {len(complete)} of {len(expected)} sessions and {len(sequences)} of {len(turns)} turns. '+
        ('Historical E1T annotations retain abbreviated-context limitations. ' if args.legacy else 'Only complete sessions with full permitted context are represented. ')+
        'Holdout remains sealed. Scores joined only after labels. No ML training. See protocol and summary.json.\n',encoding='utf8')
    print(json.dumps(summary,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','status','next','ingest','build'])
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--seed',type=int,default=20261216)
    parser.add_argument('--session')
    parser.add_argument('--decisions',type=Path)
    parser.add_argument('--legacy',action='store_true')
    parser.add_argument('--shuffles',type=int,default=20)
    parser.add_argument('--name',help='Fresh output directory name, for rerun comparisons')
    args=parser.parse_args()
    if args.shuffles<1:
        parser.error('shuffles must be positive')
    {'prepare':prepare,'status':status,'next':next_batch,'ingest':ingest,'build':build}[args.command](args)


if __name__=='__main__':
    main()
