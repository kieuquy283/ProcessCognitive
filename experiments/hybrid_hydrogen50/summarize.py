"""Aggregate observed routing only. No generation or quality assessment."""
import argparse,json
from pathlib import Path
from workflow import read,config,dump,sha

def main(out):
    c,p=config(out);r=read(out/'routing.csv');manifest=read(out/'sampling_manifest.csv')
    r=r.merge(manifest[['session_id','domain']],on='session_id',validate='many_to_one')
    counts=r.groupby(['domain','route']).size().unstack(fill_value=0)
    counts.to_csv(out/'domain_routing.csv')
    summary=dict(status='PARTIAL_AWAITING_HYDROGEN',turns=len(r),sessions=r.session_id.nunique(),routes=r.route.value_counts().to_dict(),reasons=r[r.route.eq('HYDROGEN')].reason.value_counts().to_dict(),quality_verified=False,hydrogen_generation_calls=0)
    summary['gate_failures_nonexclusive']=dict(fit_probability=int((r.fit_probability<c['fit_probability']).sum()),fit_margin=int((r.fit_margin<c['fit_margin']).sum()),fine_probability=int((r.probability<c['semantic_probability']).sum()),neighbor_agreement=int((r.neighbor_agreement<c['neighbor_agreement']).sum()),neighbor_similarity=int((r.neighbor_similarity<c['neighbor_similarity']).sum()))
    dump(out/'routing_summary.json',summary)
    metadata=json.loads((out/'semantic_metadata.json').read_text(encoding='utf8'))
    report=f"# Hybrid V2 routing experiment\n\nProcessed {len(r)} utterances from {r.session_id.nunique()} development sessions using {c['embedding_model']} ({c['version']}).\n\n"+'```text\n'+counts.to_string()+'\n```'+"\n\n"
    report+=f"Hydrogen pending {int(r.route.eq('HYDROGEN').sum())}, or {r.route.eq('HYDROGEN').mean():.2%}. No Hydrogen generation was executed during this CPU run.\n\n"
    report+="All accepted labels are unvalidated provisional machine predictions. Routing proportions do not establish accuracy or quota savings. Thresholds were fixed before routing. Teacher protocols mix E1T abbreviated context and Sol25 prior context. Correlated classifier and similarity evidence cannot replace independent review. Character chunking and history pooling lose information. Multi-function labels may be missed by the single-label semantic head. Assessment masking remains conservative. Hydrogen execution and account settings remain untested.\n\n"
    report+="Unsupported semantic labels "+', '.join(metadata['unsupported_labels'])+".\n\nModel SHA256 "+sha(out/'semantic.joblib')+"\n"
    (out/'report.md').write_text(report,encoding='utf8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);main(parser.parse_args().out)
