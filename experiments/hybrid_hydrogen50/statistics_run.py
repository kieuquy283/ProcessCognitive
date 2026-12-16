"""Exploratory statistics conditional on provisional machine labels."""
import argparse,json
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd
from workflow import config,read,dump
from core import LABELS,GROUPS,TO_GROUP,UNRESOLVED

def analyze(out,reps=2000):
    if reps<2000:raise ValueError('Minimum 2000 bootstrap replicates')
    c,p=config(out);a=read(out/'annotations_provisional.csv');m=read(out/'sampling_manifest.csv');t=read(out/'turns_private.csv')
    if not a.utterance_id.is_unique or set(a.utterance_id)!=set(t.utterance_id):raise ValueError('ID mismatch')
    meta_cols=['session_id','domain','tutor','length_stratum']+(['wave'] if 'wave' in m else [])
    a=a.merge(m[meta_cols],on='session_id',validate='many_to_one').sort_values(['session_id','trajectory_position'])
    a['evaluated']=a.annotation_status.eq('PROVISIONAL');a['state']=np.where(a.evaluated,np.where(a.fit_status.eq('EXACT_FIT'),a.primary_label,a.fit_status),'PENDING')
    if not set(a.state)<=set(LABELS+UNRESOLVED+['PENDING']):raise ValueError('Invalid states')
    a['category']=a.state.map(TO_GROUP).fillna('');metrics=['EXACT_FIT']+UNRESOLVED+LABELS+list(GROUPS);rows=[]
    for sid,f in a.groupby('session_id'):
        row=dict(session_id=sid,domain=f.domain.iloc[0],tutor=f.tutor.iloc[0],length_stratum=f.length_stratum.iloc[0],turns=len(f),evaluated=int(f.evaluated.sum()),characters=int(f.student_text.str.len().sum()))
        if 'wave' in f:row['wave']=int(f.wave.iloc[0])
        row.update({k:int((f.fit_status.eq(k)&f.evaluated).sum()) for k in ['EXACT_FIT']+UNRESOLVED});row.update({k:int(f.state.eq(k).sum()) for k in LABELS});row.update({k:int(f.category.eq(k).sum()) for k in GROUPS});rows.append(row)
    sessions=pd.DataFrame(rows);sessions.to_csv(out/'session_statistics.csv',index=False)
    def rate(f):
        den=f.evaluated.sum();v=f[metrics].sum().to_numpy(dtype=float)/den if den else np.full(len(metrics),np.nan)
        return np.r_[v,v[0]+v[1]]
    rng=np.random.default_rng(c['seed']);boot={k:[] for k in ['ALL','gre_quant','gre_verbal','Quant_minus_Verbal']};strata=[f for _,f in sessions.groupby((['wave'] if 'wave' in sessions else [])+['domain','length_stratum'])]
    for i in range(reps):
        s=pd.concat([f.iloc[rng.integers(0,len(f),len(f))] for f in strata]);q=rate(s[s.domain.eq('gre_quant')]);v=rate(s[s.domain.eq('gre_verbal')])
        for key,value in [('ALL',rate(s)),('gre_quant',q),('gre_verbal',v),('Quant_minus_Verbal',q-v)]:boot[key].append(value)
    ci=[]
    for domain,values in boot.items():
        for i,key in enumerate(metrics+['POTENTIAL_COVERAGE']):
            col=np.asarray(values)[:,i];col=col[np.isfinite(col)];ci.append(dict(domain=domain,metric=key,lower=float(np.quantile(col,.025)) if len(col) else None,upper=float(np.quantile(col,.975)) if len(col) else None))
    ci.extend([{**r,'metric':'STRICT_COVERAGE'} for r in list(ci) if r['metric']=='EXACT_FIT'])
    pd.DataFrame(ci).to_csv(out/'bootstrap_intervals.csv',index=False)
    domains=[];labels=[];categories=[]
    for domain,f in [('ALL',a),('gre_quant',a[a.domain.eq('gre_quant')]),('gre_verbal',a[a.domain.eq('gre_verbal')])]:
        n=int(f.evaluated.sum());row=dict(domain=domain,sessions=f.session_id.nunique(),eligible=len(f),evaluated=n,pending=len(f)-n)
        for k in ['EXACT_FIT']+UNRESOLVED:row[k]=int((f.fit_status.eq(k)&f.evaluated).sum())
        row.update({k.lower()+'_rate':row[k]/n if n else None for k in ['EXACT_FIT']+UNRESOLVED})
        lengths=f.groupby('session_id').size();row.update(mean_turns=float(lengths.mean()),median_turns=float(lengths.median()),minimum_turns=int(lengths.min()),maximum_turns=int(lengths.max()))
        row.update(strict_coverage=row['EXACT_FIT']/n if n else None,potential_coverage=(row['EXACT_FIT']+row['AMBIGUOUS'])/n if n else None);domains.append(row)
        for k in LABELS:
            hit=f.state.eq(k);labels.append(dict(domain=domain,label=k,count=int(hit.sum()),percent_evaluated=float(100*hit.sum()/n) if n else None,percent_confirmed=float(100*hit.sum()/row['EXACT_FIT']) if row['EXACT_FIT'] else None,sessions=f[hit].session_id.nunique(),mean_session_fraction=float(f.assign(hit=hit).groupby('session_id').hit.mean().mean())))
        for k in GROUPS:categories.append(dict(domain=domain,category=k,count=int(f.category.eq(k).sum()),percent_evaluated=float(100*f.category.eq(k).sum()/n) if n else None,percent_confirmed=float(100*f.category.eq(k).sum()/row['EXACT_FIT']) if row['EXACT_FIT'] else None))
    tutor_table=a.groupby(['domain','tutor','label_source','state']).agg(count=('utterance_id','size'),sessions=('session_id','nunique')).reset_index()
    tutor_table['percent_eligible_within_domain_tutor']=100*tutor_table['count']/tutor_table.groupby(['domain','tutor'])['count'].transform('sum')
    tutor_table.to_csv(out/'tutor_domain_distribution.csv',index=False)
    for name,table in [('domain_comparison',domains),('label_distribution',labels),('category_distribution',categories)]:pd.DataFrame(table).to_csv(out/(name+'.csv'),index=False)
    fine,coarse,extended,bigrams,trigrams=[Counter() for _ in range(5)];pairs=affected=0
    for _,f in a.groupby('session_id'):
        seq=f.state.tolist();pairs+=max(0,len(seq)-1)
        for x,y in zip(seq,seq[1:]):
            extended[x,y]+=1;bigrams[x,y]+=1
            if x in LABELS and y in LABELS:fine[x,y]+=1;coarse[TO_GROUP[x],TO_GROUP[y]]+=1
            else:affected+=1
        trigrams.update(zip(seq,seq[1:],seq[2:]))
    for name,counts,vocab in [('fine',fine,LABELS),('coarse',coarse,list(GROUPS)),('with_status',extended,LABELS+UNRESOLVED+['PENDING'])]:
        mat=pd.DataFrame([[counts[x,y] for y in vocab] for x in vocab],index=vocab,columns=vocab);mat.to_csv(out/f'transition_matrix_{name}.csv');mat.div(mat.sum(axis=1).replace(0,np.nan),axis=0).fillna(0).to_csv(out/f'transition_probability_{name}.csv')
    for name,counts in [('bigrams',bigrams),('trigrams',trigrams)]:pd.DataFrame([dict(sequence=' -> '.join(k),count=v) for k,v in counts.most_common()],columns=['sequence','count']).to_csv(out/(name+'.csv'),index=False)
    for state,name in [('NO_FIT','no_fit_review'),('AMBIGUOUS','ambiguity_review')]:a[a.fit_status.eq(state)&a.evaluated].to_csv(out/(name+'.csv'),index=False)
    usage=Counter()
    for f in (out/'hydrogen_logs').glob('*.usage.json'):usage.update({k:v for k,v in json.loads(f.read_text(encoding='utf8'))['incremental_usage'].items() if isinstance(v,(int,float))})
    result=dict(status='PROVISIONAL_COMPLETE' if a.evaluated.all() else 'PARTIAL',eligible_turns=len(a),evaluated_turns=int(a.evaluated.sum()),pending_turns=int((~a.evaluated).sum()),sessions=len(sessions),completed_sessions=int(sessions.evaluated.eq(sessions.turns).sum()),domain_summary=domains,bootstrap_replicates=reps,bootstrap_seed=c['seed'],bootstrap_unit='session within wave (if pooled), domain and length stratum',target_population='Selected balanced development sample only',transition_pairs=pairs,pairs_affected_by_unresolved_or_pending=affected,incremental_hydrogen_tokens=dict(usage),quality_verified=False)
    result['coverage_ci95']={domain:{r['metric']:{'lower':r['lower'],'upper':r['upper']} for r in ci if r['domain']==domain and r['metric'] in ['STRICT_COVERAGE','POTENTIAL_COVERAGE','NO_FIT','AMBIGUOUS','INSUFFICIENT_CONTEXT']} for domain in ['ALL','gre_quant','gre_verbal','Quant_minus_Verbal']}
    result['session_length_summary']=sessions.turns.describe().to_dict()
    result['utterance_character_summary']=a.student_text.str.len().describe(percentiles=[.1,.25,.5,.75,.9,.95,.99]).to_dict()
    result['utterance_whitespace_word_summary']=a.student_text.str.split().str.len().describe(percentiles=[.1,.25,.5,.75,.9,.95,.99]).to_dict()
    dump(out/'statistics.json',result)
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(10,4));ax.bar(LABELS,[int(a.state.eq(k).sum()) for k in LABELS]);ax.set_ylabel('Provisional EXACT_FIT primary labels');fig.tight_layout();fig.savefig(out/'label_distribution.png',dpi=160);plt.close(fig)
    report='# Hybrid BGE annotation experiment\n\n'+f"Status {result['status']}. Evaluated {result['evaluated_turns']}/{len(a)} turns. Completed sessions {result['completed_sessions']}/{len(sessions)}. All labels are unvalidated provisional decisions.\n\n"+'```text\n'+pd.DataFrame(domains).to_string(index=False)+'\n```\n\n'
    report+='Coverage denominators include evaluated turns only. Pending turns remain explicit. EXACT_FIT primary labels alone enter label distributions. Session-stratified percentile bootstrap resamples sessions within wave, domain and length stratum. Reported intervals are pointwise. Zero observed classes have degenerate bootstrap intervals, which do not rule out rare behaviors. Intervals describe sampling variation conditional on machine labels and exclude annotation error. Quant-minus-Verbal comparisons are exploratory. No confirmatory significance, accuracy, agreement, learning-effect or causal claims are made.\n\n'
    report+='The sample balances domains and length strata and excludes teacher sessions, holdouts and published repeats. Results do not estimate natural StudentBench frequencies. Session IDs do not establish independent individuals. Partial completion may bias distributions. Mixed teacher protocols, unsupported semantic classes, lossy context pooling, assessment redaction and a single generative source limit semantic validity. Routing sources are selected by difficulty and are not independent annotators. Resumed conversations retain prior annotation outputs and may induce serial consistency or cross-session anchoring. Observed sequence structure may therefore reflect annotator context as well as learner dialogue. Context redaction is heuristic and cannot guarantee detection of every indirect assessment disclosure. Review CSVs await qualitative analysis. Taxonomy extensions require further evidence.\n\n'
    report+=f'Adjacent pairs {pairs}; pairs affected by unresolved or pending states {affected}. Such states remain in sequence. Fine and coarse matrices never join across removed turns or sessions. Raw dialogue and detailed labels remain private. Runtime, source and artifact hashes are recorded in provenance.json.\n'
    def table(rows,columns):
        return '| '+' | '.join(columns)+' |\n| '+' | '.join(['---']*len(columns))+' |\n'+''.join('| '+' | '.join(str(r.get(k,'')) for k in columns)+' |\n' for r in rows)+'\n'
    def percentage(x):return f'{100*x:.2f}%' if x is not None else 'NA'
    interval={(r['domain'],r['metric']):(r['lower'],r['upper']) for r in ci}
    report+='\n## Observed distributions\n\n'
    summary_rows=[]
    for row in domains:
        summary_rows.append(dict(domain=row['domain'],sessions=row['sessions'],evaluated=row['evaluated'],pending=row['pending'],strict=percentage(row['strict_coverage']),potential=percentage(row['potential_coverage']),no_fit=percentage(row['no_fit_rate']),ambiguous=percentage(row['ambiguous_rate']),insufficient=percentage(row['insufficient_context_rate'])))
    report+=table(summary_rows,['domain','sessions','evaluated','pending','strict','potential','no_fit','ambiguous','insufficient'])
    label_rows=[]
    for row in labels:
        if row['domain']!='ALL':continue
        lo,hi=interval[('ALL',row['label'])]
        label_rows.append(dict(label=row['label'],count=row['count'],percent=f"{row['percent_evaluated']:.2f}%" if row['percent_evaluated'] is not None else 'NA',CI95=f'{100*lo:.2f}% to {100*hi:.2f}%' if lo is not None else 'NA',sessions=row['sessions']))
    report+=table(label_rows,['label','count','percent','CI95','sessions'])
    report+='Micro proportions weight utterances equally. The mean_session_fraction column weights sessions equally. Conditional percentages among confirmed labels are separate CSV fields. Tutor comparisons remain descriptive and may reflect task, session length or sampling composition.\n\n'
    report+='Annotation sources '+json.dumps(a.label_source.value_counts().to_dict())+'.\n\n'
    report+='Incremental CLI usage counters '+json.dumps(dict(usage))+'. Cache-read and thinking counters are retained separately and are not added to the CLI total-token field. These counters are not billed-dollar estimates.\n\n'
    from fastembed import TextEmbedding
    dim=next(item['dim'] for item in TextEmbedding.list_supported_models() if item['model']==c['embedding_model'])
    teacher_count=len(read(out/'teachers_private.csv')) if (out/'teachers_private.csv').exists() else p.get('teacher_count','not recorded')
    report+=f"The classifier uses {c['embedding_model']} with {dim}-dimensional ONNX embeddings and {4*dim} concatenated features, two balanced LogisticRegression heads and {teacher_count} training utterances with inherited provisional labels. Label probability {c['semantic_probability']}, fit probability {c['fit_probability']}, label margin {c['semantic_margin']}, fit margin {c['fit_margin']}, nearest similarity {c['neighbor_similarity']}, five-neighbor agreement {c['neighbor_agreement']} and minimum label support {c['minimum_examples_per_label']} were fixed before target routing. Gates were not calibrated as accuracy estimates. Hybrid routing does not demonstrate improved accuracy. Training teachers and sampled target sessions are disjoint.\n\n"
    sampling_seeds=[json.loads((Path(parent)/'config.json').read_text(encoding='utf8'))['seed'] for parent in p.get('parent_runs',[])] or [c['seed']]
    report+=f"Requested generation model {c['hydrogen_model']}. Actual model verification is recorded from CLI init events in provenance. Generation temperature, seed and reasoning effort were not exposed. Sampling seeds {sampling_seeds}; bootstrap seed {c['seed']}.\n\n"
    report+='Wang T0 is retained provisionally. Frequencies and coverage alone cannot justify adding categories, extending definitions or claiming transfer validity. NO_FIT and AMBIGUOUS inventories support a later qualitative review. Independent label assessment remains outstanding.\n\n'
    report+='Sources include [Wang et al.](https://doi.org/10.1007/s10639-024-13195-9), [StudentBench pinned revision](https://huggingface.co/datasets/handshake-ai-research/studentbench/tree/304c8d63c726e72b60510bba3a44454fc0726721), and [BGE-base model card](https://huggingface.co/BAAI/bge-base-en-v1.5).\n'
    (out/'experiment_report.md').write_text(report,encoding='utf8');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--replicates',type=int,default=2000);a=p.parse_args();analyze(a.out,a.replicates)
