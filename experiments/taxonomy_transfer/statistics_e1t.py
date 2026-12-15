"""Analyze confirmed primaries. Run with the private directory as argument."""
from annotate import CODES, STATUS, run
import sys, json
from pathlib import Path
from collections import Counter
import pandas as pd
import numpy as np

groups = dict(question=CODES[:3],evaluation=CODES[3:6],constructive=CODES[6:9],
              active=['AP'],metacognition=CODES[10:13],off_topic=['OT'])
category = {c:g for g,cs in groups.items() for c in cs}

def describe(a):
    return dict(mean=float(a.mean()),median=float(a.median()),minimum=int(a.min()),
                maximum=int(a.max()),histogram={str(k):int(v) for k,v in a.value_counts().items()})

def analyze(out):
    run(out)
    cp=json.loads((out/'annotation_checkpoint.json').read_text())
    if cp['remaining']:
        raise SystemExit('Incomplete annotations')
    x=pd.read_csv(out/'annotations.csv',keep_default_na=False)
    assert x.fit_status.isin(STATUS).all()
    assert x.primary_label.isin(CODES).equals(x.fit_status.eq(STATUS[0]))
    x['state']=x.primary_label.where(x.primary_label!='',x.fit_status)
    x['category']=x.primary_label.map(category)
    x['words']=x.student_text.str.split().str.len()
    x['chars']=x.student_text.str.len()
    for name,status in [('no_fit',STATUS[2]),('ambiguity',STATUS[1])]:
        path=out/(name+'_review.csv')
        if not path.exists():
            x[x.fit_status==status].assign(theme='',nearest='',boundary='',adaptation='').to_csv(path,index=False)
    sessions=x.groupby('session_id',sort=False)
    ss=sessions.agg(domain=('domain','first'),tutor=('tutor','first'),n=('state','size'),
                    sequence=('state',' '.join),mean_words=('words','mean'))
    for col,labels in [('primary_label',CODES),('category',groups),('fit_status',STATUS)]:
        for label in labels:
            ss[label]=x[col].eq(label).groupby(x.session_id).sum()
    ss['potential']=ss.EXACT_FIT+ss.AMBIGUOUS
    metrics=STATUS+['potential']+CODES+list(groups)
    ss.join(ss[metrics].div(ss.n,axis=0).add_suffix('_rate')).to_csv(out/'session_statistics.csv')
    rng=np.random.default_rng(20261215)
    pools=json.loads((out/'provenance.json').read_text())['pools']
    stats={'bootstrap':5000,'seed':20261215}
    results=[]
    components=[]
    def report(key,point,boot):
        for i,label in enumerate(metrics,1):
            lo,hi=np.percentile(boot[:,i]/boot[:,0],[2.5,97.5])
            results.append(dict(domain=key,metric=label,count=point[i],n=point[0],
                percent=100*point[i]/point[0],low95=100*lo,high95=100*hi))
    for domain,z in ss.groupby('domain'):
        assert len(z)==50
        values=z[['n']+metrics].to_numpy()
        point=values.sum(0)
        boot=values[rng.integers(0,len(z),(5000,len(z)))].sum(1)
        components.append((point,boot,pools[domain]/len(z)))
        report(domain,point,boot)
    for key,weight in [('balanced',False),('eligible_frame_estimate',True)]:
        report(key,*[sum(c[i]*(c[2] if weight else 1) for c in components) for i in (0,1)])
    pd.DataFrame(results).to_csv(out/'domain_comparison.csv',index=False)
    scopes=[('all','all',ss)]
    for level in ['domain','tutor',['domain','tutor']]:
        scopes.extend((str(level),str(k),v) for k,v in ss.groupby(level))
    for name,labels in [('label',CODES),('category',groups)]:
        dist=[]
        for level,key,z in scopes:
            for code in labels:
                a=z[code]
                dist.append(dict(level=level,stratum=key,code=code,count=a.sum(),
                    percent=100*a.sum()/z.n.sum(),sessions=(a>0).sum(),
                    mean_count=a.mean(),mean_percent=100*(a/z.n).mean()))
        pd.DataFrame(dist).to_csv(out/(name+'_distribution.csv'),index=False)
    for key,z in [('all',ss),*ss.groupby('domain')]:
        v=x[x.session_id.isin(z.index)]
        counts=z[CODES].sum()
        positive=counts[counts>0]
        stats[key]=dict(sessions=len(z),turns=len(v),session_lengths=describe(z.n),
            words=describe(v.words),characters=describe(v.chars),
            absent=list(counts[counts==0].index),
            max_min_present=float(positive.max()/positive.min()) if len(positive) else None)
    grams={2:Counter(),3:Counter()}
    for seq in ss.sequence:
        a=seq.split()
        for n,counter in grams.items():
            counter.update(zip(*(a[i:] for i in range(n))))
    for n,counter in grams.items():
        stats[str(n)+'gram']={' '.join(k):v for k,v in counter.most_common()}
    for name,labels in [('fine',CODES),('coarse',list(groups)),('with_status',CODES+STATUS[1:])]:
        mat=pd.DataFrame(0,index=labels,columns=labels)
        for (a,b),count in grams[2].items():
            if name=='coarse':
                a,b=category.get(a),category.get(b)
            if a in labels and b in labels:
                mat.loc[a,b]+=count
        mat.to_csv(out/('transition_matrix_'+name+'.csv'),index_label='from')
        n=int(mat.values.sum())
        stats[name]=dict(pairs=n,self_rate=float(mat.values.trace()/n) if n else None,
                         excluded=len(x)-len(ss)-n)
    assert stats['with_status']['excluded']==0
    (out/'statistics.json').write_text(json.dumps(stats,indent=2))

if __name__=='__main__':
    analyze(Path(sys.argv[1]))
