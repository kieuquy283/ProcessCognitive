"""Transcribe explicitly selected judgments. No text-based inference."""
import sys,json
from pathlib import Path
from annotate import run,STATUS
out=Path(sys.argv[1])
batch=json.loads((out/'next.json').read_text(encoding='utf8'))
decisions={}
for line in sys.stdin:
    index,tag,reason=line.strip().split(' ',2)
    row=batch[int(index)]
    key=row['utterance_id']
    assert key not in decisions
    main,*extra=tag.split('+')
    status=STATUS[2] if tag=='-' else STATUS[3] if tag=='?' else STATUS[1] if '/' in tag else STATUS[0]
    decisions[key]=[status,main if status==STATUS[0] else '',tag.split('/') if status==STATUS[1] else [],extra,row['student_text'],reason]
run(out,decisions)
