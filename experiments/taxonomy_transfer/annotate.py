"""One pending utterance per session per batch. JSON decisions keyed by utterance_id."""
import hashlib, json, sys
from pathlib import Path
import pandas as pd

CODES = 'CQ PQ REQ EVQ A FB C P RE AP RFQ RF RFN OT'.split()
STATUS = 'EXACT_FIT AMBIGUOUS NO_FIT INSUFFICIENT_CONTEXT'.split()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(out, decisions=None):
    cp = out/'annotation_checkpoint.json'
    source = out/'input.csv'
    file = out/'annotations.csv'
    x = pd.read_csv(source,keep_default_na=False).rename(columns=dict(
        section='domain',turn_key='utterance_id',current_utterance='student_text'))
    assert len(x)==json.loads((out/'provenance.json').read_text())['selected_turns']
    assert x.utterance_id.is_unique and x.session_id.nunique()==100
    frozen = {p:digest(out/p) for p in ['codebook_T0.md','input.csv','sampling_manifest.csv']}
    if cp.exists():
        assert json.loads(cp.read_text())['frozen']==frozen
    columns = 'session_id domain trajectory_position utterance_id student_text tutor'.split()
    records = []
    if file.exists():
        old = pd.read_csv(file,keep_default_na=False)
        assert old.utterance_id.is_unique
        assert old[columns].reset_index(drop=True).equals(x[x.utterance_id.isin(old.utterance_id)][columns].reset_index(drop=True))
        records = old.to_dict('records')
    done = {r['utterance_id'] for r in records}
    pending = x[~x.utterance_id.isin(done)]
    batch = pending.drop_duplicates('session_id')
    if decisions:
        assert set(decisions)<=set(batch.utterance_id)
        for _,r in batch.iterrows():
            if r.utterance_id not in decisions:
                continue
            status,primary,alt,extra,evidence,reason = decisions[r.utterance_id]
            assert status in STATUS and evidence.strip() and reason.strip()
            assert primary in CODES if status==STATUS[0] else primary==''
            assert len(alt)>=2 if status==STATUS[1] else not alt
            assert not extra or primary
            codes=alt+extra+([primary] if primary else [])
            assert set(codes)<=set(CODES) and len(set(codes))==len(codes)
            records.append(dict(r[columns],primary_label=primary,alternative_labels='|'.join(alt),
                secondary_labels='|'.join(extra),fit_status=status,evidence=evidence,reason=reason))
        tmp=file.with_suffix('.tmp')
        pd.DataFrame(records).set_index('utterance_id',drop=False).loc[
            x[x.utterance_id.isin(done|set(decisions))].utterance_id].to_csv(tmp,index=False)
        tmp.replace(file)
        return run(out)
    state=dict(frozen=frozen,completed_sessions=100-pending.session_id.nunique(),
        completed_turns=len(done),remaining=len(pending),status='PARTIAL' if len(pending) else 'REVIEW')
    if cp.exists() and not len(pending):
        prior=json.loads(cp.read_text())
        if 'limitations' in prior:
            state={**prior,**state,'status':'PARTIAL'}
    tmp=cp.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,indent=2))
    tmp.replace(cp)
    batch[['utterance_id','task_context_text','prior_dialogue_json','last_ai_response','student_text']].to_json(
        out/'next.json',orient='records',force_ascii=False)
    print(state)

if __name__=='__main__':
    run(Path(sys.argv[1]),json.load(sys.stdin) if len(sys.argv)>2 else None)
