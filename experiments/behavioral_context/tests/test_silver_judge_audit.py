"""These are synthetic software tests, NOT StudentBench LLM judge results."""
import hashlib,json,sys
from pathlib import Path
import pandas as pd,pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from silver_judge_audit import audit

def fixture(tmp_path):
    rows=[{"pilot_id":f"E1-{i+1:03d}",
           "turn_key":f"FICTIONAL_SESSION_{i}|{i}",
           "session_id":f"FICTIONAL_SESSION_{i}",
           "split":"development" if i<200 else "locked_holdout"}
          for i in range(280)]
    m=pd.DataFrame(rows);m.to_csv(tmp_path/"manifest.csv",index=False)
    digest=hashlib.sha256("\n".join(sorted(m.turn_key)).encode()).hexdigest()
    (tmp_path/"sample.json").write_text(json.dumps({"selected_keys_sha256":digest}))
    (tmp_path/"cb.json").write_text(json.dumps({
        "research_protocol_locked":True,"human_gold":False,
        "rubric_sha256":"sha-rubric-test","labels":["ANSWER_REQUEST","EXPLANATION_REQUEST"]}))
    for name,family in [("A","FAMILY_ONE"),("B","FAMILY_TWO")]:
        d=m[["pilot_id","turn_key"]].copy()
        d["label"]=["ANSWER_REQUEST" if i%2 else "EXPLANATION_REQUEST" for i in range(280)]
        d["judge_model_id"]=family+"_model"
        d["judge_family"]=family
        d["run_id"]=name+"_RUN"
        d["prompt_sha256"]=name+"_PROMPT"
        d["codebook_sha256"]="sha-rubric-test"
        d["source"]="llm"
        d.to_csv(tmp_path/(name+".csv"),index=False)
    return [tmp_path/(z+".csv") for z in ("A","B")]+[
        tmp_path/"manifest.csv",tmp_path/"sample.json",tmp_path/"cb.json",
        tmp_path/"aggregate.json"]

def test_independent_judges_silver_only(tmp_path):
    r=audit(*fixture(tmp_path))
    assert r["raw_agreement"]==1.0 and r["cohen_kappa"]==pytest.approx(1)
    assert r["status"].startswith("INTER_LLM_")
    assert "FICTIONAL_SESSION" not in (tmp_path/"aggregate.json").read_text()

def test_same_family_rejected(tmp_path):
    f=fixture(tmp_path);df=pd.read_csv(f[1])
    df["judge_family"]="FAMILY_ONE";df.to_csv(f[1],index=False)
    with pytest.raises(RuntimeError,match="different model families"):
        audit(*f)

def test_unfrozen_codebook_rejected(tmp_path):
    f=fixture(tmp_path);cb=json.loads(f[4].read_text());cb["research_protocol_locked"]=False
    f[4].write_text(json.dumps(cb))
    with pytest.raises(RuntimeError,match="not frozen"):
        audit(*f)

def test_unexpected_label_and_outcome_rejected(tmp_path):
    f=fixture(tmp_path)
    df=pd.read_csv(f[0]);df.loc[0,"label"]="FAKE"
    df.to_csv(f[0],index=False)
    with pytest.raises(RuntimeError,match="invalid label"):audit(*f)
    df.loc[0,"label"]="ANSWER_REQUEST"
    df["posttest_score_points"]=23
    df.to_csv(f[0],index=False)
    with pytest.raises(RuntimeError,match="outcome leakage"):audit(*f)

def test_sample_hash_and_independent_phase(tmp_path):
    f=fixture(tmp_path)
    r=audit(*f,phase="locked_holdout")
    assert r["n_units"]==80
    (tmp_path/"sample.json").write_text(json.dumps({"selected_keys_sha256":"WRONG"}))
    with pytest.raises(RuntimeError,match="hash mismatch"):
        audit(*f,phase="development")

def test_refuse_overwrite(tmp_path):
    f=fixture(tmp_path);audit(*f)
    with pytest.raises(RuntimeError,match="refuse to overwrite"):audit(*f)
