"""Read-only CLI demonstration of computed artifacts. No web app or dialogue output."""
import argparse
import json
from pathlib import Path
import pandas as pd


def demo(out,artifact):
    print('ANNOTATION CHECKPOINT')
    print(json.dumps(json.loads((out/'annotation_checkpoint.json').read_text()),indent=2))
    root=out/artifact
    summary=json.loads((root/'summary.json').read_text())
    print('\nREPRESENTATION SCOPE')
    print(json.dumps({k:summary[k] for k in ['status','protocol','represented_sessions','represented_turns','shuffles']},indent=2))
    if not summary['represented_sessions']:
        return
    for key,columns in [('r1',['n_turns','fine_richness','unresolved_rate']),
                        ('r2',['status_pairs','status_conditional_entropy','fine_affected_pairs']),
                        ('r3',['w1_density','w5_density','w5_reciprocity','w5_edge_entropy'])]:
        f=pd.read_csv(root/(key+'_features.csv'))
        print('\n'+key.upper()+' — mean by domain')
        print(f.groupby('domain')[columns].mean().round(4).to_string())
    controls=pd.read_csv(root/'shuffle_controls.csv')
    print('\nSHUFFLED CONTROLS',len(controls),'replicates')
    print('Figures:',root/'figures')
    print('Exploratory representations. No prediction or learning-effect claim.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--artifact',default='historical_final')
    a=p.parse_args();demo(a.out,a.artifact)
