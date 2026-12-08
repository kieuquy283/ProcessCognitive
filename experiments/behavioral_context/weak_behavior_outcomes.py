#!/usr/bin/env python3
"""E4/E5 exploratory StudentBench weak lexical PROXY (NOT human-gold labels).

No E1B human agreement or E2 context Macro-F1 is claimed. Runs only on GRE Quant
development split from E8R, leaving the E8R holdout outcomes unused. Reports
aggregates only; no dialogue text, session keys, labels per session or predictions.
"""
import argparse,csv,hashlib,json,re,sys
from pathlib import Path
from collections import Counter
import numpy as np,pandas as pd
from sklearn.model_selection import KFold,GridSearchCV
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
from controlled_event_ablation import (
  NUMERIC,CAT,BAGS,SYMBOLS,assign_original_e8_folds,ridge_pipeline
)

LABELS=("ANSWER_REQUEST","EXPLANATION_REQUEST","REASONING_PRESENTATION",
        "VERIFICATION","REVISION","INTERACTION_MANAGEMENT","UNCLEAR")
RULES=[
("REVISION",r"\b(actually|i was wrong|i meant|i change|let me correct|on second thought|instead i|revised|i made a mistake)\b"),
("VERIFICATION",r"\b(check|verify|am i right|is this right|is that right|is it correct|correct\?|right\?|wrong\?|did i get|my answer correct)\b"),
("REASONING_PRESENTATION",r"\b(because|therefore|i think|i calculated|i got|i assumed|i tried|my reasoning|let x|my work is)\b"),
("EXPLANATION_REQUEST",r"\b(why|how|explain|explanation|confused|understand|clarify|walk me through|step by step)\b"),
("ANSWER_REQUEST",r"\b(what is the answer|give me the answer|just the answer|solve (this|it|the)|which (choice|option|answer)|tell me the answer)\b"),
("INTERACTION_MANAGEMENT",r"\b(ok|okay|thanks|thank you|next|continue|skip|stop|hello|hi|repeat|shorter|another question|go on|yes|no|sure)\b")]
PATTERNS=[(name,re.compile(pattern,re.I)) for name,pattern in RULES]
P=tuple("proxy_"+k for k in LABELS)
T=tuple("trans_"+a+"__"+b for a in LABELS for b in LABELS)

def label(text):
    for name,pattern in PATTERNS:
        if pattern.search(text or ""):return name
    return "UNCLEAR"

def csv_rows(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def prefix(events,p):
    ps=[int(e["trajectory_position"]) for e in events]
    if ps!=list(range(1,len(events)+1)):raise ValueError("nonconsecutive trajectory_position")
    if p.get("posttest_started_elapsed_seconds") is None:return None,"missing_boundary"
    stop=float(p["posttest_started_elapsed_seconds"])
    first=next((int(e["trajectory_position"]) for e in events
                if e.get("timestamp_elapsed_seconds","")!=""
                and float(e["timestamp_elapsed_seconds"])>=stop),None)
    last=max((int(e["trajectory_position"]) for e in events
              if e["event_type"]=="student_message" and e.get("content","").strip()),default=0)
    if first is not None and first<=last:return None,"ambiguous_boundary"
    return (events if first is None else events[:first-1]),("no_cross" if first is None else "safe_suffix")

def symbols(events):
    result=[]
    for e in events:
        k=e["event_type"]
        if k=="student_message":result.append("S")
        elif k=="ai_tutor_message":result.append("A")
        elif k=="practice_problem_shown":result.append("P")
        elif k=="practice_answer_submitted":
            c=(e.get("is_correct") or "").strip().lower()
            result.append("C" if c in ("true","1") else "W" if c in ("false","0") else "U")
    return result

def features(values,ordered=True):
    n=len(values);count=Counter(values);tr=Counter(zip(values,values[1:]))
    return {**{"proxy_"+k:count[k]/max(n,1) for k in LABELS},
            **{"trans_"+a+"__"+b:tr[a,b]/max(n-1,1) for a in LABELS for b in LABELS}}

def shuffle(seq,key):
    digest=hashlib.sha256(("20261202|"+key).encode()).digest()
    rng=np.random.default_rng(int.from_bytes(digest[:8],"big"))
    arr=np.array(seq,dtype=object);rng.shuffle(arr)
    return arr.tolist()

def build(root,sessions,fold_map):
    index={}
    for path in (root/"1_main_leaderboard_data/gre_quant").glob(
            "ai_arm_*/task_id_*/student_data/student.json"):
        p=json.loads(path.read_text(encoding="utf-8"))
        if p["student_id"] in index:raise RuntimeError("duplicated session ID")
        index[p["student_id"]]=path.parent.parent/"ai_tutoring_data/student_ai_tutor_interaction_trajectory.csv"
    records=[];folds=[];seqs=[];status=Counter()
    for i in sorted(fold_map):
        p=sessions[i]["profile"];sid=p["student_id"];events=csv_rows(index[sid])
        pre,why=prefix(events,p)
        if pre is None:status[why]+=1;continue
        student=[e for e in pre if e["event_type"]=="student_message" and e.get("content","").strip()]
        if len(student)<2:status["lt2_student_turns"]+=1;continue
        seq=[label(e["content"]) for e in student]
        sym=symbols(pre)
        ans=[e for e in pre if e["event_type"]=="practice_answer_submitted"]
        final={}
        for e in ans:
            if e.get("practice_problem_id"):
                final[e["practice_problem_id"]]=(e.get("is_correct") or "").lower() in ("true","1")
        rec={
          "pretest_score_points":p["pretest_score_points"],
          "pretest_irt_theta":p.get("pretest_irt_theta"),
          "practice_problems_answered_count":len(final),
          "practice_problems_final_correct_count":sum(final.values()),
          "practice_answer_submissions_count":len(ans),
          "student_messages_sent_to_tutor":len(student),
          "ai_tutor_messages_sent_to_student":sum(e["event_type"]=="ai_tutor_message" for e in pre),
          "all_event_count":len(pre),
          "ai_model_preset_id":p.get("ai_model_preset_id"),
          "assessment_form_order":p.get("assessment_form_order"),
          "y":p["posttest_score_points"]
        }
        c=Counter(sym)
        rec.update({"bag_"+s:c[s]/max(len(sym),1) for s in SYMBOLS})
        rec.update(features(seq))
        null=features(shuffle(seq,sid))
        rec.update({"null_"+k:null[k] for k in T})
        records.append(rec);folds.append(fold_map[i]);seqs.append(seq);status[why]+=1
    return pd.DataFrame(records),np.array(folds),seqs,dict(status)

def e4(seqs,B=100):
    pairs=[(a,b) for a in LABELS for b in LABELS]
    obs=Counter()
    for z in seqs:obs.update(zip(z,z[1:]))
    rng=np.random.default_rng(20261202)
    null=np.zeros((B,len(pairs)),dtype=np.float32)
    for i in range(B):
        c=Counter()
        for z in seqs:
            x=np.array(z,dtype=object);rng.shuffle(x);c.update(zip(x,x[1:]))
        null[i]=[c[p] for p in pairs]
    out=[]
    for k,(a,b) in enumerate(pairs):
        mean=float(null[:,k].mean());o=obs[a,b]
        p=(1+np.sum(np.abs(null[:,k]-mean)>=abs(o-mean)-1e-5))/(B+1)
        out.append({"from":a,"to":b,"observed":o,"null_mean":round(mean,2),
                    "ratio":round(o/mean,3) if mean else None,"p_raw":float(p)})
    rank=sorted(range(len(out)),key=lambda i:out[i]["p_raw"])
    best=1.0
    for j in range(len(rank)-1,-1,-1):
        i=rank[j];best=min(best,out[i]["p_raw"]*len(rank)/(j+1))
        out[i]["q_BH"]=round(best,4)
    return sorted(out,key=lambda x:(x["q_BH"],-abs(x["observed"]-x["null_mean"])))[:12]

def e5(df,folds,B=300):
    if len(df)<80 or set(folds.tolist())!={0,1,2,3}:raise RuntimeError("insufficient dev folds")
    base=list(NUMERIC)+list(CAT)+list(BAGS)
    arms={"M0_baseline":base,
          "M1_plus_weak_label_proportions":base+list(P),
          "M2_plus_weak_label_transitions":base+list(P)+list(T),
          "M2_null_shuffled_transitions":base+list(P)+["null_"+k for k in T]}
    y=df.y.to_numpy(dtype=float)
    if any(k in df.columns for k in ("student_id","score_lift_points","posttest_score_points")):
        raise RuntimeError("forbidden ID/outcome features")
    out={k:np.full(len(df),np.nan) for k in arms}
    for f in range(4):
        tr=np.flatnonzero(folds!=f);te=np.flatnonzero(folds==f)
        for key,cols in arms.items():
            est=GridSearchCV(ridge_pipeline(cols),{"model__alpha":[1.,10.,100.,1000.]},
                             cv=KFold(n_splits=3,shuffle=True,random_state=20261202+f),
                             scoring="neg_mean_absolute_error")
            est.fit(df.iloc[tr][cols],y[tr]);out[key][te]=est.predict(df.iloc[te][cols])
    metrics={}
    for name,pred in out.items():
        if not np.isfinite(pred).all():raise RuntimeError("missing OOF predictions")
        metrics[name]={"MAE":float(mean_absolute_error(y,pred)),
                       "RMSE":float(np.sqrt(mean_squared_error(y,pred))),
                       "R2":float(r2_score(y,pred))}
    ix=np.random.default_rng(20261202).integers(0,len(y),size=(B,len(y)))
    contrasts={}
    for name,a,b in [("label_vs_baseline","M0_baseline","M1_plus_weak_label_proportions"),
                     ("order_vs_label","M1_plus_weak_label_proportions","M2_plus_weak_label_transitions"),
                     ("ordered_vs_shuffled","M2_null_shuffled_transitions","M2_plus_weak_label_transitions")]:
        gain=np.abs(y-out[a])-np.abs(y-out[b])
        contrasts[name]={"MAE_reduction_positive_improvement":float(gain.mean()),
                         "CI95_bootstrap":np.quantile(gain[ix].mean(axis=1),[.025,.975]).tolist()}
    return {"status":"EXPLORATORY_UNVALIDATED_WEAK_PROXY", "n_development_sessions":len(df),
            "metrics":metrics,"contrasts":contrasts}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--per-tutor",type=int,default=62)
    args=parser.parse_args()
    if not (args.data/"studentbench_overall_parameters.json").exists():
        raise SystemExit("real StudentBench data missing")
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    from studentbench_loader import load_sessions
    sessions=load_sessions(args.data,per_tutor=args.per_tutor)
    folds,holdout=assign_original_e8_folds(sessions)
    df,folds,seqs,censor=build(args.data,sessions,folds)
    c=Counter(k for z in seqs for k in z)
    n=sum(c.values())
    result={"status":"EXPLORATORY_UNVALIDATED_WEAK_PROXY_NOT_E1B_E2_COMPLETION",
        "n_loaded_sessions":len(sessions),
        "n_holdout_sessions_not_evaluated":len(holdout),
        "prepost_causal_filter":censor,
        "E1B":{"status":"BLOCKED_TWO_INDEPENDENT_HUMAN_LABELERS",
                "rule_counts":dict(c),"n_dev_student_turns":n,
                "fraction_UNCLEAR":c["UNCLEAR"]/n},
        "E2":{"status":"BLOCKED_HUMAN_GOLD_FOR_CONTEXT_ABLATION",
                "reason":"No validated gold Macro-F1; context coverage already in E0 audit"},
        "E4":{"status":"WEAK_PROXY_SEQUENCE_PERMUTATION_ONLY","n_session_sequences":len(seqs),
                "n_transitions":sum(len(z)-1 for z in seqs),
                "n_permutations":100,"top_BH_transitions":e4(seqs)},
        "E5":e5(df,folds),
        "limitations":"Weak lexical rules NOT behavioral ground truth; outcome is associational, GRE Quant development only, holdout sealed. Aggregate-only output.",
        "source_revision_requested":"304c8d63c726e72b60510bba3a44454fc0726721",
        "full_snapshot_SHA256_verified":False}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
