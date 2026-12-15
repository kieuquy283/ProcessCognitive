"""Run from repository root. Pass private working directory as argument."""
import sys, json, random, hashlib, inspect, subprocess
from pathlib import Path
from collections import defaultdict
import pandas as pd
import numpy as np

sys.path.insert(0, 'experiments/behavioral_context')
import e1_context_pilot as pilot
from extract_e1_candidates import extract

out = Path(sys.argv[1]).resolve()
repo = out/'hfrepo'
revision = '304c8d63c726e72b60510bba3a44454fc0726721'
def check(condition, message):
    if not condition:
        raise RuntimeError(message)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

check(subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'], text=True).strip()==revision,'revision')
folder = out/'recovered'
s = folder/'sessions_E0_INTERNAL.csv'
t = folder/'turns_E1_PRIVATE_UNLABELED.csv'
m = folder/'E1_split_manifest_PRIVATE.csv'
if not (s.exists() and t.exists()):
    extract(repo,folder,6,80)
# Observe full partitions immediately after the original shuffle. Suppress both annotation exports.
parts = {}
src = inspect.getsource(pilot.prepare_e1)
src = src.replace('dev = set(ids) - hold','dev = set(ids) - hold\n        parts[section] = (dev,hold)').replace('for who in ("A", "B"):', 'for who in ():')
env = dict(vars(pilot), parts=parts)
exec(src,env)
env['prepare_e1'](s,t,folder,seed=20261126)
audit = pd.read_csv(s)
turns = pd.read_csv(t,keep_default_na=False)
split = pd.read_csv(m)
hashes = [sha(p) for p in (s,t,m)] + [hashlib.sha256('\n'.join(sorted(split.turn_key)).encode()).hexdigest()]
print(hashes,audit.groupby(['section','audit_pass']).size(),len(turns),flush=True)
check(hashes==['e28a1d00254a8078b6780adbf8cd3d4e261a6c68c11a182a77a453c321859023',
'11a899332215e794774721c27c86da8f8efab2ce07085affe4896309b763caf7',
'9c9997548706dc0668f6acc93148533db1d471e953f005e2b403a8b7c9f4a93c',
'0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af'],'E1 hashes')
dev = set.union(*(p[0] for p in parts.values()))
hold = set.union(*(p[1] for p in parts.values()))
check(not dev & hold and all(r.session_id in (dev if r.split=='development' else hold) for r in split.itertuples()),'E1')
repeats = set(pd.read_csv(repo/'6_population_demographics/repeat_participant_sessions.csv').student_id)
# E5 uses the first 62 shuffled tasks per Quant arm and E8 grouping.
groups = defaultdict(list)
tutors = {}
for arm in sorted((repo/'1_main_leaderboard_data').glob('gre_*/ai_arm_*')):
    tasks = sorted(arm.glob('task_id_*'))
    random.Random('semantic:1_main_leaderboard_data/gre_quant/'+arm.name).shuffle(tasks)
    for i,task in enumerate(tasks):
        p = json.loads((task/'student_data/student.json').read_text(encoding='utf8'))
        sid = p['student_id']
        tutors[sid] = p['ai_model_preset_id']
        if arm.parent.name=='gre_quant' and i<62:
            groups[tutors[sid],p['assessment_form_order']].append(sid)
e5 = set()
for key,ids in groups.items():
    ids.sort()
    random.Random('embedding'+str(key)+':20261024').shuffle(ids)
    e5.update(ids[::5])
check(sum(map(len,groups.values()))==806 and len(e5)==172,'E5')
def reason(r):
    k=r.session_id
    return '|'.join(a for a,b in [('failed',not r.audit_pass),('E1_hold',k in hold),
        ('unknown',k not in dev|hold),('E5_hold',k in e5),('repeat',k in repeats)] if b)
audit['exclusion']=audit.apply(reason,axis=1)
audit['split']=audit.session_id.map(lambda k:'development' if k in dev else 'locked_holdout' if k in hold else 'unknown')
audit['tutor']=audit.session_id.map(tutors)
audit['revision']=revision
audit['seed']=20261215
rng=random.Random(20261215)
sample=[]
pools={}
for domain,frame in audit[audit.exclusion==''].groupby('section'):
    pools[domain]=len(frame)
    sample.extend(rng.sample(sorted(frame.session_id),50))
check(len(set(sample))==100,'quota')
audit['order']=audit.session_id.map(dict(zip(sample,range(1,101)))).fillna(0).astype(int)
manifest=out/'sampling_manifest.csv'
data=audit.to_csv(index=False).encode()
if manifest.exists():
    check(manifest.read_bytes()==data,'frozen sample changed')
else:
    manifest.write_bytes(data)
rows=turns[turns.session_id.isin(sample)].merge(audit,on='session_id').sort_values(['order','trajectory_position'])
check(rows.session_id.nunique()==100 and rows.turn_key.is_unique,'turn coverage')
rows.to_csv(out/'input.csv',index=False)
info=dict(revision=revision,hashes=hashes,pools=pools,seed=20261215,split_seed=20261126,
    e5_hold=len(e5),e1_hold=len(hold),repeats_in_cohort=int(audit.session_id.isin(repeats).sum()),
    selected_turns=len(rows),manifest=sha(manifest),model_id=None,reasoning_effort=None,
    pandas=pd.__version__,numpy=np.__version__,python=sys.version)
print(info)
(out/'provenance.json').write_text(json.dumps(info,indent=2))
