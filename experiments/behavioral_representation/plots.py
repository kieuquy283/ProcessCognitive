"""Static scientific plots from computed private artifacts."""
import argparse
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from core import GROUPS,STATES


def plot(path):
    output=path/'figures'
    output.mkdir(exist_ok=True)
    r1=pd.read_csv(path/'r1_features.csv')
    r2=pd.read_csv(path/'r2_features.csv')
    r3=pd.read_csv(path/'r3_features.csv')
    title=json.loads((path/'summary.json').read_text())['protocol']
    fig,ax=plt.subplots(figsize=(7,4))
    r1.groupby('domain')[[f'group_rate_{g}' for g in GROUPS]].mean().T.rename(index=lambda s:s.replace('group_rate_','')).plot.bar(ax=ax)
    ax.set_ylabel('Mean session rate over all learner turns')
    ax.set_title('R1 — '+title)
    fig.tight_layout();fig.savefig(output/'r1_groups.png',dpi=180);plt.close(fig)
    transitions=pd.read_csv(path/'transitions.csv')
    matrix=transitions[transitions.level=='status'].groupby(['source','target'])['count'].sum().unstack(fill_value=0).reindex(index=STATES,columns=STATES,fill_value=0)
    fig,ax=plt.subplots(figsize=(9,8))
    im=ax.imshow(matrix.values,cmap='Blues')
    ax.set_xticks(range(len(STATES)),STATES,rotation=90)
    ax.set_yticks(range(len(STATES)),STATES)
    ax.set_title('R2 adjacent counts — '+title)
    fig.colorbar(im,ax=ax);fig.tight_layout();fig.savefig(output/'r2_counts.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4))
    for domain,z in r3.groupby('domain'):
        ax.plot([1,2,3,5],[z[f'w{w}_density'].mean() for w in [1,2,3,5]],marker='o',label=domain)
    ax.set(xlabel='Maximum learner-turn distance',ylabel='Mean observed-node density',title='R3 — '+title)
    ax.legend();fig.tight_layout();fig.savefig(output/'r3_density.png',dpi=180);plt.close(fig)
    controls=pd.read_csv(path/'shuffle_controls.csv')
    original=r2.set_index('session_id').status_conditional_entropy
    null=controls.groupby('session_id').r2_status_conditional_entropy.mean()
    fig,ax=plt.subplots(figsize=(5,5))
    ax.scatter(original.loc[null.index],null,s=15)
    lim=max(float(original.max()),float(null.max()),1)
    ax.plot([0,lim],[0,lim],color='gray',linestyle='--')
    ax.set(xlabel='Observed conditional entropy (bits)',ylabel='Mean shuffled conditional entropy (bits)',title='Order control — '+title)
    fig.tight_layout();fig.savefig(output/'order_control.png',dpi=180);plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',type=Path)
    plot(p.parse_args().path)
