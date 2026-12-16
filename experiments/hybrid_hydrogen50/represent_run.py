"""R1/R2/R3 reuse with session-level shuffle controls. No ML or causal inference."""
import argparse,json
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
from workflow import read,config,dump,sha
from core import represent,shuffled,STATES,LABELS

def build(source,out,shuffles=20):
    if out.exists():raise ValueError('Preserve existing representations')
    if shuffles<1:raise ValueError('Positive shuffle count')
    c,p=config(source);a=read(source/'annotations_provisional.csv');m=read(source/'sampling_manifest.csv');meta=read(Path(p['source'])/'sessions_private.csv').set_index('session_id')
    if not a.utterance_id.is_unique:raise ValueError('Duplicate annotations')
    out.mkdir(parents=True);features={k:[] for k in ['r1','r2','r3','combined']};sequences=[];transitions=[];edges=[];nodes=[];matrices=[];grams=[];controls=[];cohort=[];contrasts=[]
    feature_catalog={}
    metrics=['r2_fine_conditional_entropy','r2_coarse_conditional_entropy','r2_fine_self_rate','r2_coarse_self_rate','r2_status_conditional_entropy','r2_status_self_rate','r3_w2_density','r3_w3_density','r3_w5_density','r3_w5_reciprocity','r3_w5_edge_entropy']
    for sid,f in a.groupby('session_id',sort=True):
        manifest=m.set_index('session_id').loc[sid];complete=f.annotation_status.eq('PROVISIONAL').all() and len(f)==manifest.turns;cohort.append(dict(session_id=sid,represented=bool(complete),eligible=len(f),annotated=int(f.annotation_status.eq('PROVISIONAL').sum())))
        if not complete:continue
        row=meta.loc[sid]
        if str(row.valid).lower()!='true' or row.split!='development' or str(row.e5_holdout).lower()!='false' or str(row.repeat_participant).lower()!='false':raise ValueError('Unauthorized session')
        f=f.sort_values('trajectory_position');seq=[r.primary_label if r.fit_status=='EXACT_FIT' else r.fit_status for r in f.itertuples()]
        if not set(seq)<=set(STATES):raise ValueError('Invalid states')
        base=dict(annotation_protocol='hybrid_WangT0_BGE_Hydrogen_v1',quality='UNVALIDATED_PROVISIONAL',session_id=sid,domain=manifest.domain,tutor=manifest.tutor,wave=int(manifest.get('wave',1)),length_stratum=int(manifest.length_stratum),split='development',pretest=row.pretest,posttest=row.posttest,assessment_form=row.assessment_form,tutor_messages=row.tutor_messages)
        r1,r2,r3,t,g,centrality,ng=represent(seq);feature_catalog={key:list(value) for key,value in [('r1',r1),('r2',r2),('r3',r3)]};assert sum(r1['count_'+k] for k in STATES)==len(seq)
        flat={**{'r1_'+k:v for k,v in r1.items()},**{'r2_'+k:v for k,v in r2.items()},**{'r3_'+k:v for k,v in r3.items()}}
        for key,value in [('r1',r1),('r2',r2),('r3',r3),('combined',flat)]:features[key].append({**base,**value})
        sequences.extend(dict(session_id=sid,utterance_id=r.utterance_id,trajectory_position=r.trajectory_position,state=state) for r,state in zip(f.itertuples(),seq))
        for level,table in t.items():transitions.extend(dict(session_id=sid,level=level,**item) for item in table)
        adjacent=Counter((x,y) for x,y in zip(seq,seq[1:]))
        assert sum(adjacent.values())==max(0,len(seq)-1)
        for window,table in g.items():
            assert sum(r['count'] for r in table)==sum(max(0,len(seq)-lag) for lag in range(1,window+1))
            if window==1:assert Counter({(r['source'],r['target']):r['count'] for r in table})==adjacent
            edges.extend(dict(session_id=sid,window=window,**item) for item in table);nodes.extend(dict(session_id=sid,window=window,node_type='WANG_BEHAVIOR' if item['node'] in LABELS else 'UNRESOLVED_STATUS',**item) for item in centrality[window]);weights=Counter()
            for item in table:weights[item['source'],item['target']]+=item['weight']
            matrices.extend(dict(session_id=sid,window=window,source=x,target=y,weight=weights[x,y]) for x in STATES for y in STATES)
        for n,counts in ng.items():grams.extend(dict(session_id=sid,n=n,sequence='|'.join(k),count=v) for k,v in counts.items())
        samples=[]
        for rep in range(shuffles):
            control=shuffled(seq,sid,rep,c['seed']);assert Counter(control)==Counter(seq)
            cr1,cr2,cr3,*_=represent(control);assert cr1==r1
            values={**{'r2_'+k:v for k,v in cr2.items()},**{'r3_'+k:v for k,v in cr3.items()}};samples.append(values)
            controls.append(dict(session_id=sid,replicate=rep,seed=c['seed'],sequence=json.dumps(control),**values))
        for metric in metrics:contrasts.append(dict(session_id=sid,domain=base['domain'],wave=base['wave'],length_stratum=base['length_stratum'],metric=metric,real=flat[metric],shuffle_mean=float(np.mean([r[metric] for r in samples])),difference=flat[metric]-float(np.mean([r[metric] for r in samples]))))
    for name,table in list(features.items())+[('sequences',sequences),('transitions',transitions),('graph_edges_by_lag',edges),('graph_nodes',nodes),('graph_matrices',matrices),('ngrams',grams),('shuffle_controls',controls),('cohort_status',cohort),('paired_order_contrasts',contrasts)]:pd.DataFrame(table).to_csv(out/(name+'_features.csv' if name in features else name+'.csv'),index=False)
    full=m.merge(meta[['pretest','posttest','assessment_form','tutor_messages']].reset_index(),on='session_id',how='left',validate='one_to_one')
    if features['combined']:
        feature_table=pd.DataFrame(features['combined'])
        full=full.merge(feature_table[['session_id']+[k for k in feature_table if k.startswith(('r1_','r2_','r3_'))]],on='session_id',how='left',validate='one_to_one')
    full=full.merge(pd.DataFrame(cohort)[['session_id','represented','annotated']],on='session_id',how='left',validate='one_to_one')
    full['annotation_protocol']='hybrid_WangT0_BGE_Hydrogen_v1';full['quality']='UNVALIDATED_PROVISIONAL'
    full.to_csv(out/'combined_all_sessions.csv',index=False)
    descriptions=[]
    for name in ['r1','r2','r3']:
        f=pd.DataFrame(features[name])
        if not len(f):continue
        numeric=[k for k in f.select_dtypes(include='number') if k not in ['pretest','posttest','wave','length_stratum','assessment_form','tutor_messages']]
        for domain,part in [('ALL',f)]+list(f.groupby('domain')):
            for metric in numeric:
                x=part[metric];descriptions.append(dict(method=name,domain=domain,metric=metric,n=len(x),mean=float(x.mean()),std=float(x.std()) if len(x)>1 else None,median=float(x.median()),minimum=float(x.min()),maximum=float(x.max())))
    pd.DataFrame(descriptions).to_csv(out/'representation_statistics.csv',index=False)
    dump(out/'feature_dictionary.json',dict(behavioral_features=feature_catalog,combined_feature_prefixes=['r1_','r2_','r3_'],assessment_metadata=['pretest','posttest','assessment_form'],outcome_not_a_behavioral_predictor=['posttest'],note='Assessment columns are attached after annotation and are excluded from behavioral feature vectors. No outcome prediction is trained here.'))
    intervals=[];rng=np.random.default_rng(c['seed'])
    paired=pd.DataFrame(contrasts)
    for metric,f in paired.groupby('metric') if len(paired) else []:
        for domain,part in [('ALL',f)]+list(f.groupby('domain')):
            strata=[g.difference.to_numpy() for _,g in part.groupby(['wave','domain','length_stratum'])];draw=[]
            for _ in range(2000):draw.append(float(np.concatenate([g[rng.integers(0,len(g),len(g))] for g in strata]).mean()))
            intervals.append(dict(domain=domain,metric=metric,sessions=len(part),mean_real=float(part.real.mean()),mean_shuffle=float(part.shuffle_mean.mean()),mean_difference=float(part.difference.mean()),lower=float(np.quantile(draw,.025)),upper=float(np.quantile(draw,.975))))
    pd.DataFrame(intervals).to_csv(out/'paired_bootstrap_intervals.csv',index=False)
    summary=dict(status='COMPLETE_REPRESENTATIONS' if len(features['r1'])==len(m) else 'PARTIAL',selected_sessions=len(m),represented_sessions=len(features['r1']),represented_turns=len(sequences),shuffle_replicates=shuffles,bootstrap_replicates=2000,seed=c['seed'],annotation_sha256=sha(source/'annotations_provisional.csv'),core_sha256=sha(Path(__file__).resolve().parents[1]/'behavioral_representation/core.py'),quality_verified=False)
    if features['combined']:
        combined=pd.DataFrame(features['combined'])
        selected=['r1_fine_entropy','r1_unresolved_rate','r2_fine_conditional_entropy','r2_status_self_rate','r3_w5_density','r3_w5_edge_entropy']
        combined[selected].corr(method='spearman').to_csv(out/'cross_method_spearman.csv')
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,axes=plt.subplots(1,3,figsize=(12,4))
        for ax,key in zip(axes,['r1_fine_entropy','r2_fine_conditional_entropy','r3_w5_density']):
            data=[combined.loc[combined.domain.eq(domain),key].dropna().to_numpy() for domain in ['gre_quant','gre_verbal']]
            ax.boxplot(data)
            ax.set_xticks([1,2],['Quant','Verbal'])
            ax.set_title(key)
        fig.tight_layout();fig.savefig(out/'representation_distributions.png',dpi=160);plt.close(fig)
    dump(out/'statistics.json',summary)
    text='# Behavioral representations of provisional annotations\n\n'+f"Represented {summary['represented_sessions']}/{summary['selected_sessions']} selected sessions with {summary['represented_turns']} learner utterances. Status {summary['status']}. Used {shuffles} shuffled controls per session and 2,000 session bootstrap replicates.\n\n"
    text+='Primary labels drive the sequences. Secondary labels remain in the annotation table and are excluded from these representations. R1 measures 14 labels, six groups, diversity and unresolved rates. R2 uses adjacent eligible learner utterances and retains unresolved states. Entropies use base-two logarithms. R1 entropy is normalized over confirmed labels, with unresolved rates reported separately. R3 uses directed ordered co-occurrences at cumulative learner-turn distances 1, 2, 3 and 5, with 1/distance weights divided by the number of eligible pairs. Adjacency and nonadjacency remain separate. R3 includes strengths, PageRank, density, reciprocity and entropy. PageRank damping is .85, tolerance 1e-12 and maximum iterations 1000. Density and reciprocity exclude self-loops. Window-one R3 is derived from the extended R2 adjacency matrix and adds no independent ordered observations. Larger windows include nonadjacent pairs. Status nodes explicitly preserve unresolved classification, so network summaries can also reflect annotation uncertainty. These edges do not establish causal or semantic dependency. Retained prior annotation outputs may induce serial consistency. Shuffle contrasts can therefore reflect annotation artifacts as well as learner ordering.\n\n'
    text+='Twenty within-session permutations preserve the full state composition. R1 invariance, adjacent R2/R3 count agreement and window pair counts are asserted for every represented session. Paired contrasts compare real order with each session mean over shuffled controls. Two thousand bootstrap draws resample sessions within wave, domain and length stratum. Reported intervals are pointwise and exploratory. Intervals describe selected order summaries conditional on unvalidated labels and the observed session shuffle means, with no additional resampling of within-session shuffle replicates. They establish neither predictive value nor educational effectiveness. No learning-outcome prediction model, independent label-quality assessment, holdout access or score-driven feature selection is performed. Pretest and posttest are attached only after annotation for future analyses.\n\n'
    if intervals:
        text+='| Domain | Metric | Sessions | Real mean | Shuffle mean | Difference | CI lower | CI upper |\n| --- | --- | --- | --- | --- | --- | --- | --- |\n'
        for row in intervals:
            text+=f"| {row['domain']} | {row['metric']} | {row['sessions']} | {row['mean_real']:.4f} | {row['mean_shuffle']:.4f} | {row['mean_difference']:.4f} | {row['lower']:.4f} | {row['upper']:.4f} |\n"
    (out/'report.md').write_text(text,encoding='utf8');print(json.dumps(summary,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--shuffles',type=int,default=20);a=p.parse_args();build(a.source,a.out,a.shuffles)
