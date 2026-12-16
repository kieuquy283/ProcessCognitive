"""Run pending batches sequentially. Never bypass quota or silently spend credits."""
import argparse
from datetime import datetime,timezone
import json

from hydrogen import run
from workflow import batch,export
from run import dump


if __name__=='__main__':
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--overages-disabled',action='store_true')
    p.add_argument('--max-batches',type=int,default=1)
    a=p.parse_args()
    if a.max_batches<1:raise ValueError('Positive max-batches required')
    for i in range(a.max_batches):
        batch(a)
        if not json.loads((a.out/'next_batch.json').read_text(encoding='utf8')):break
        try:run(a)
        except Exception as error:
            dump(a.out/'supervisor_stop.json',dict(reason=str(error),time=datetime.now(timezone.utc).isoformat(),
                status='PAUSED_QUOTA' if 'QUOTA' in str(error) or 'windows' in str(error) else 'BLOCKED'))
            export(a)
            raise
        export(a)
        if not a.execute:break
