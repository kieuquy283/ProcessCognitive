#!/usr/bin/env python3
"""Audit two independently-generated LLM label CSVs against frozen StudentBench E1.

Provides inter-LLM RELIABILITY, not human validity or correctness. Outputs
aggregate-only JSON; never publishes raw transcripts or participant labels.
Requires A and B to be distinct model families, and neither may see outcomes.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix, f1_score

DISPOSITIONS=("UNCLEAR","OUT_OF_SCOPE")

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def audit(a_path,b_path,manifest_path,summary_path,codebook_path,out_path,
          phase="development"):
    if phase not in ("development","locked_holdout"):
        raise ValueError("unknown phase")
    cb=read_json(codebook_path)
    if cb.get("research_protocol_locked") is not True:
        raise RuntimeError("E1B BLOCKED: silver label protocol not frozen")
    if cb.get("human_gold") is True:
        raise RuntimeError("E1B BLOCKED: do not describe LLM-only reference as human gold")
    names=list(cb.get("labels",[]))+list(DISPOSITIONS)
    if len(names)!=len(set(names)) or not cb.get("labels"):
        raise RuntimeError("E1B BLOCKED: ontology labels missing/duplicated")
    manifest=pd.read_csv(manifest_path,keep_default_na=False)
    summary=read_json(summary_path)
    if len(manifest)!=280 or manifest.pilot_id.duplicated().any():
        raise RuntimeError("E1B BLOCKED: frozen 280-row manifest missing")
    if not {"pilot_id","turn_key","session_id","split"}.issubset(manifest.columns):
        raise RuntimeError("E1B BLOCKED: invalid split manifest")
    sample_hash=hashlib.sha256("\n".join(sorted(manifest.turn_key)).encode()).hexdigest()
    if sample_hash!=summary.get("selected_keys_sha256"):
        raise RuntimeError("E1B BLOCKED: frozen sample hash mismatch")
    if manifest.split.value_counts().to_dict()!={"development":200,"locked_holdout":80}:
        raise RuntimeError("E1B BLOCKED: split counts invalid")
    dv=set(manifest.loc[manifest.split=="development","session_id"])
    ht=set(manifest.loc[manifest.split=="locked_holdout","session_id"])
    if dv&ht:
        raise RuntimeError("E1B BLOCKED: dev/holdout source session overlap")
    a=pd.read_csv(a_path,keep_default_na=False)
    b=pd.read_csv(b_path,keep_default_na=False)
    required={"pilot_id","turn_key","label","judge_model_id","judge_family",
              "run_id","prompt_sha256","codebook_sha256","source"}
    for actor,frame in (("A",a),("B",b)):
        if not required.issubset(frame.columns):
            raise RuntimeError(f"E1B BLOCKED: judge {actor} schema missing")
        if len(frame)!=280 or frame.pilot_id.duplicated().any():
            raise RuntimeError(f"E1B BLOCKED: judge {actor} missing/duplicated rows")
        if not set(frame.pilot_id)==set(manifest.pilot_id):
            raise RuntimeError(f"E1B BLOCKED: judge {actor} unexpected sample IDs")
        joined=frame[["pilot_id","turn_key"]].merge(
            manifest[["pilot_id","turn_key"]],on="pilot_id",
            suffixes=("","_expected"),validate="one_to_one")
        if not (joined.turn_key==joined.turn_key_expected).all():
            raise RuntimeError(f"E1B BLOCKED: judge {actor} mismatched source keys")
        if not frame.source.eq("llm").all():
            raise RuntimeError(f"E1B BLOCKED: judge {actor} not LLM sourced")
        for key in ("judge_model_id","judge_family","run_id","prompt_sha256","codebook_sha256"):
            if frame[key].eq("").any() or frame[key].nunique()!=1:
                raise RuntimeError(f"E1B BLOCKED: judge {actor} inconsistent {key}")
        if not frame.codebook_sha256.eq(cb.get("rubric_sha256","")).all():
            raise RuntimeError(f"E1B BLOCKED: judge {actor} codebook/rubric mismatch")
        if not set(frame.label).issubset(names):
            raise RuntimeError(f"E1B BLOCKED: judge {actor} invalid label")
        if any(x in frame.columns for x in
               ("posttest_score_points","pretest_score_points","score_lift_points","is_correct")):
            raise RuntimeError("E1B BLOCKED: outcome leakage into annotation CSV")
    if a.judge_family.iloc[0]==b.judge_family.iloc[0]:
        raise RuntimeError("E1B BLOCKED: two judges must be different model families")
    if a.judge_model_id.iloc[0]==b.judge_model_id.iloc[0]:
        raise RuntimeError("E1B BLOCKED: A and B are not independent models")
    merged=manifest[["pilot_id","session_id","split"]].merge(
        a[["pilot_id","label"]].rename(columns={"label":"A"}),on="pilot_id",
        validate="one_to_one").merge(
        b[["pilot_id","label"]].rename(columns={"label":"B"}),on="pilot_id",
        validate="one_to_one")
    selected=merged.loc[merged.split==phase]
    n_expected=200 if phase=="development" else 80
    if len(selected)!=n_expected:
        raise RuntimeError("E1B BLOCKED: expected phase sample count mismatch")
    A=selected.A.to_numpy();B=selected.B.to_numpy()
    agree=A==B
    k=cohen_kappa_score(A,B,labels=names)
    outcome={
        "status":"INTER_LLM_RELIABILITY_ONLY_NOT_HUMAN_GOLD",
        "sample_sha256":sample_hash,"phase":phase,"n_units":len(selected),
        "n_source_sessions":int(selected.session_id.nunique()),
        "judge_A_model_id":a.judge_model_id.iloc[0],
        "judge_B_model_id":b.judge_model_id.iloc[0],
        "judge_A_family":a.judge_family.iloc[0],
        "judge_B_family":b.judge_family.iloc[0],
        "rubric_sha256":cb["rubric_sha256"],
        "raw_agreement":float(np.mean(agree)),
        "cohen_kappa":float(k) if np.isfinite(k) else None,
        "inter_judge_macro_f1_not_accuracy":float(
            f1_score(A,B,labels=names,average="macro",zero_division=0)),
        "unresolved_disagreement_units":int((~agree).sum()),
        "silver_consensus_coverage":float(np.mean(
            agree & ~np.isin(A,DISPOSITIONS))),
        "A_disposition_rate":float(np.mean(np.isin(A,DISPOSITIONS))),
        "B_disposition_rate":float(np.mean(np.isin(B,DISPOSITIONS))),
        "label_names":names,
        "confusion_A_rows_B_columns":confusion_matrix(A,B,labels=names).tolist(),
        "WARNING":"Agreement/stability are not human-labeled accuracy or pedagogical construct validity.",
    }
    target=Path(out_path);target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        raise RuntimeError("E1B BLOCKED: refuse to overwrite previous silver audit")
    target.write_text(json.dumps(outcome,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return outcome

def main():
    p=argparse.ArgumentParser()
    for k in ("a","b","manifest","summary","codebook","out"):
        p.add_argument("--"+k,required=True)
    p.add_argument("--phase",choices=("development","locked_holdout"),
                   default="development")
    a=p.parse_args()
    result=audit(a.a,a.b,a.manifest,a.summary,a.codebook,a.out,a.phase)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
