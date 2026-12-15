"""Recover only E1 inputs from pinned Git objects in a dedicated private checkout."""
import sys
import subprocess as sp
import time
from pathlib import Path

url = 'https://huggingface.co/datasets/handshake-ai-research/studentbench'
rev = '304c8d63c726e72b60510bba3a44454fc0726721'
out = Path(sys.argv[1]).resolve()
repo = out/'hfrepo'
repo.mkdir(exist_ok=True, parents=True)

def git(*args, required=True):
    return sp.run(['git','-C',repo,'-c','core.autocrlf=false','-c','http.maxRequests=1',
                   *args],capture_output=True,text=True,check=required)

if not (repo/'.git').exists():
    if list(repo.iterdir()):
        raise SystemExit('Unexpected nonempty directory')
    git('init')
    git('remote','add','origin',url)
if git('remote','get-url','origin').stdout.strip()!=url:
    raise SystemExit('Unexpected origin')
if git('cat-file','-e',rev+'^{commit}',required=False).returncode:
    for retry in range(7):
        result=git('fetch','--depth=1','origin',rev,required=False)
        if result.returncode==0:
            break
        if retry==6:
            raise SystemExit(result.stderr)
        time.sleep(10*2**retry)
head=git('rev-parse','--verify','HEAD',required=False)
if head.returncode:
    git('update-ref','HEAD',rev)
elif head.stdout.strip()!=rev:
    raise SystemExit('Different revision. Preserve this checkout.')
prefix='1_main_leaderboard_data/gre_*/ai_arm_*/task_id_*/'
patterns=['studentbench_overall_parameters.json','6_population_demographics/repeat_participant_sessions.csv']
patterns += [prefix+p for p in ['student_data/student.json','student_data/pretest_responses.csv',
            'student_data/posttest_responses.csv','ai_tutoring_data/student_ai_tutor_interaction_trajectory.csv']]
for pattern in patterns:
    if git('diff','--diff-filter=M','--name-only','HEAD','--',pattern).stdout:
        raise SystemExit('Modified source files, refusing to overwrite')
    git('checkout','HEAD','--',pattern)
git('fsck','--connectivity-only','--no-dangling')
sp.run([sys.executable,Path(__file__).with_name('prepare.py'),out],check=True)
