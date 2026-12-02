#!/usr/bin/env python3
"""E2 gold-only C0/C1/C2/C3 context ablation. NOT executable without human gold.

280 frozen E1 pilot rows (200 dev / 80 holdout), correct sampling SHA256,
human-adjudicated labels and approved+frozen codebook are mandatory.
Only aggregate F1 is written; an existing output blocks repeat holdout tests.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV,GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report,f1_score

CASES=("C0_utterance","C1_plus_last_AI","C2_plus_prior_dialogue","C3_plus_GRE_task")

def checked(sheet,manifest,gold,codebook,sampling):
    cb=json.loads(Path(codebook).read_text(encoding="utf-8"))
    sample=json.loads(Path(sampling).read_text(encoding="utf-8"))
    if not (cb.get("approved") is True and cb.get("frozen") is True):
        raise RuntimeError("E2 BLOCKED: approved frozen human codebook missing")
    a=pd.read_csv(sheet,keep_default_na=False)
    m=pd.read_csv(manifest,keep_default_na=False)
    g=pd.read_csv(gold,keep_default_na=False)
    for x in (a,m,g):
        if len(x)!=280 or x.pilot_id.duplicated().any() or x.turn_key.duplicated().any():
            raise RuntimeError("E2 BLOCKED: incomplete/duplicated 280-turn corpus")
    if not {"pilot_id","turn_key","session_id","split"}.issubset(m.columns):
        raise RuntimeError("E2 BLOCKED: invalid source manifest")
    if not {"pilot_id","turn_key","label","annotation_source"}.issubset(g.columns):
        raise RuntimeError("E2 BLOCKED: no independent reference")
    if not g.annotation_source.eq("human_adjudicated").all():
        raise RuntimeError("E2 BLOCKED: LLM silver cannot be treated as gold")
    needed={"pilot_id","turn_key","session_id","trajectory_position","current_utterance",
            "last_ai_response","prior_dialogue_json","task_context_text"}
    if needed-set(a.columns):raise RuntimeError("E2 BLOCKED: missing context columns")
    digest=hashlib.sha256("\n".join(sorted(m.turn_key)).encode()).hexdigest()
    if digest!=sample.get("selected_keys_sha256"):raise RuntimeError("E2 BLOCKED: source sampling hash mismatch")
    x=m[["pilot_id","turn_key","session_id","split"]].merge(
        a[["pilot_id","turn_key","trajectory_position","current_utterance",
           "last_ai_response","prior_dialogue_json","task_context_text"]],
        on="pilot_id",suffixes=("","_sheet"),validate="one_to_one"
    ).merge(g[["pilot_id","turn_key","label"]],on="pilot_id",
        suffixes=("","_gold"),validate="one_to_one")
    if len(x)!=280 or not ((x.turn_key==x.turn_key_sheet)&(x.turn_key==x.turn_key_gold)).all():
        raise RuntimeError("E2 BLOCKED: keys inconsistent")
    if x.split.value_counts().to_dict()!={"development":200,"locked_holdout":80}:
        raise RuntimeError("E2 BLOCKED: split counts invalid")
    d=x[x.split=="development"];h=x[x.split=="locked_holdout"]
    if set(d.session_id)&set(h.session_id):raise RuntimeError("E2 BLOCKED: session overlap")
    if set(x.label)-set(cb["labels"]):raise RuntimeError("E2 BLOCKED: invalid gold label")
    for r in x.itertuples(index=False):
        hist=json.loads(r.prior_dialogue_json)
        if not isinstance(hist,list) or any(int(z["trajectory_position"])>=int(r.trajectory_position) for z in hist):
            raise RuntimeError("E2 BLOCKED: future context leak")
    return d,h,list(cb["labels"]),digest

def feature_text(r,condition):
    current="STUDENT: "+r.current_utterance
    if condition==CASES[0]:return current
    if condition==CASES[1]:return "AI: "+r.last_ai_response+"\n"+current
    hist=json.loads(r.prior_dialogue_json)
    history="\n".join(("AI" if z["role"]=="ai_tutor" else "STUDENT")+": "+z["content"] for z in hist)
    if condition==CASES[2]:return "HISTORY: "+history+"\n"+current
    if condition==CASES[3]:return "TASK: "+r.task_context_text+"\nHISTORY: "+history+"\n"+current
    raise ValueError("unknown input condition")

def run(sheet,manifest,gold,codebook,sampling,out,boot=300):
    target=Path(out)
    if target.exists():raise RuntimeError("E2 BLOCKED: locked holdout already evaluated at this path")
    dev,hold,classes,digest=checked(sheet,manifest,gold,codebook,sampling)
    results={"status":"HUMAN_ADJUDICATED_E2_CONTEXT_ABLATION","sample_sha256":digest,
        "n_dev":200,"n_holdout":80,"cases":{},"note":"No cognitive state or causal outcome claim."}
    truth=hold.label.to_numpy()
    ids=sorted(hold.session_id.unique())
    group_idxs={k:np.flatnonzero(hold.session_id.to_numpy()==k) for k in ids}
    for case in CASES:
        train=[feature_text(r,case) for r in dev.itertuples(index=False)]
        test=[feature_text(r,case) for r in hold.itertuples(index=False)]
        model=GridSearchCV(Pipeline([("tfidf",TfidfVectorizer(ngram_range=(1,2),
           max_features=5000,sublinear_tf=True)),("logreg",LogisticRegression(
           max_iter=600,class_weight="balanced"))]),
           {"logreg__C":[0.1,1.,10.]},cv=GroupKFold(n_splits=4),scoring="f1_macro")
        model.fit(train,dev.label,groups=dev.session_id)
        pred=model.predict(test)
        report=classification_report(truth,pred,labels=classes,output_dict=True,zero_division=0)
        rng=np.random.default_rng(20261202);values=[]
        for i in range(boot):
            sample=rng.choice(ids,size=len(ids),replace=True)
            idx=np.concatenate([group_idxs[k] for k in sample])
            values.append(f1_score(truth[idx],pred[idx],labels=classes,average="macro",zero_division=0))
        results["cases"][case]={
            "dev_cv_macro_F1":float(model.best_score_),
            "dev_best_C":float(model.best_params_["logreg__C"]),
            "holdout_macro_F1":float(report["macro avg"]["f1-score"]),
            "holdout_macro_F1_cluster_CI95":np.quantile(values,[.025,.975]).tolist(),
            "per_label_F1":{k:float(report[k]["f1-score"]) for k in classes}}
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return results

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("sheet","manifest","gold","codebook","sampling","out"):
        p.add_argument("--"+k,required=True)
    args=p.parse_args()
    print(json.dumps(run(args.sheet,args.manifest,args.gold,args.codebook,args.sampling,args.out),indent=2))
