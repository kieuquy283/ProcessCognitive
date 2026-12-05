"""Synthetic-only E2 gates; synthetic labels are never real validation."""
import json,sys
from pathlib import Path
import pytest,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from e2_human_gold_ablation import checked

def fake(tmp_path,source="human_adjudicated",approved=True):
    rows=[];man=[];gold=[]
    for i in range(280):
        sid=f"FICTIONAL_{i}"
        key=f"{sid}|3"
        pid=f"E1-{i+1:03d}"
        rows.append({"pilot_id":pid,"turn_key":key,"session_id":sid,
            "trajectory_position":3,"current_utterance":"Why?",
            "last_ai_response":"FICTIONAL tutor",
            "prior_dialogue_json":json.dumps([{"role":"ai_tutor","content":"fiction",
              "trajectory_position":2}]),"task_context_text":"FICTIONAL exercise"})
        man.append({"pilot_id":pid,"turn_key":key,"session_id":sid,
            "split":"development" if i<200 else "locked_holdout"})
        gold.append({"pilot_id":pid,"turn_key":key,
            "label":"EXPLANATION_REQUEST","annotation_source":source})
    import hashlib
    sha=hashlib.sha256("\n".join(sorted(x["turn_key"] for x in man)).encode()).hexdigest()
    (tmp_path/"source.json").write_text(json.dumps({"selected_keys_sha256":sha}))
    (tmp_path/"codebook.json").write_text(json.dumps(
        {"approved":approved,"frozen":True,"labels":["EXPLANATION_REQUEST"]}))
    for name,x in (("sheet",rows),("manifest",man),("gold",gold)):
        pd.DataFrame(x).to_csv(tmp_path/(name+".csv"),index=False)
    return [tmp_path/(name+".csv") for name in ("sheet","manifest","gold")]+[
        tmp_path/"codebook.json",tmp_path/"source.json"]
def test_human_reference_schema_and_holdout_disjoint(tmp_path):
    d,h,labels,sha=checked(*fake(tmp_path))
    assert len(d)==200 and len(h)==80 and not set(d.session_id)&set(h.session_id)
def test_reject_unapproved_codebook(tmp_path):
    with pytest.raises(RuntimeError,match="approved frozen"):
        checked(*fake(tmp_path,approved=False))
def test_reject_silver_as_gold(tmp_path):
    with pytest.raises(RuntimeError,match="LLM silver"):
        checked(*fake(tmp_path,source="llm_silver"))
