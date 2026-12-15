"""E1T. Run with sessions.csv split.csv repeats.csv (session_id) paths.csv
(session_id,trajectory) from local metadata. Then supply Astra annotations.csv
(turn_key,status,labels,reason), pipe-separated candidates. Run again to analyze.
Use only current utterance and prior dialogue. Apply Wang Table 2 literally
https://link.springer.com/article/10.1007/s10639-024-13195-9/tables/2
No score, future context, keyword rules or forced labels.
"""
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / 'annotation_work/e1t_wang100'
SEED = 20261215
GROUPS = dict(question='CQ PQ REQ', evaluation='EVQ A FB',
              constructive='C P RE', active='AP', metacognition='RFQ RF RFN',
              off_topic='OT')
LABELS = ' '.join(GROUPS.values()).split()
STATUS = 'EXACT_FIT AMBIGUOUS NO_FIT INSUFFICIENT_CONTEXT'.split()
DOMAINS = ['gre_quant', 'gre_verbal']


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(name, rows, fields=None):
    with (OUT / name).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sample(sessions, split, repeats, paths):
    ids = {r['session_id'] for r in sessions}
    check(len(ids) == len(sessions) == 2139 and '' not in ids, 'E1 cohort')
    check(Counter(r['split'] for r in split) == {'development': 200, 'locked_holdout': 80}
          and len({r['turn_key'] for r in split}) == 280, 'E1 split')
    blocked = {r['session_id'] for r in split if r['split'] == 'locked_holdout'}
    check(repeats and {r['session_id'] for r in split + repeats} <= ids, 'exclusion IDs')
    blocked.update(r['session_id'] for r in repeats)
    valid = [r for r in sessions if r['audit_pass'].lower() == 'true']
    check(len(valid) == 2136, 'E1 audit')
    rng = random.Random(SEED)
    files = {r['session_id']: Path(r['trajectory']).resolve() for r in paths}
    check(len(files) == len(paths) == len(set(files.values())) and set(files) == ids,
          'trajectory mapping')
    manifest, inputs = [], []
    for domain in DOMAINS:
        pool = sorted(r['session_id'] for r in valid
                      if r['section'] == domain and r['session_id'] not in blocked)
        for sid in rng.sample(pool, 50):
            history = []
            start = len(inputs)
            for i, event in enumerate(read(files[sid]), 1):
                pos = int(event['trajectory_position'])
                check(pos == i, 'trajectory order')
                role, text = event['event_type'], event['content'].strip()
                if text and role in ('student_message', 'ai_tutor_message'):
                    if role == 'student_message':
                        inputs.append(dict(turn_key=f'{sid}|{pos}', current=text,
                                           prior=json.dumps(history, ensure_ascii=False)))
                    history.append([role, text])
            check(len(inputs) > start, 'empty session')
            manifest.append(dict(session_id=sid, section=domain, seed=SEED,
                                 pool=len(pool), turns=len(inputs)-start))
    return manifest, inputs


def analyze(manifest, inputs, annotations):
    check([r['turn_key'] for r in annotations] == [r['turn_key'] for r in inputs],
          'Astra keys or order')
    counts = {r['session_id']: Counter() for r in manifest}
    pairs, previous, review = Counter(), {}, []
    for row in annotations:
        sid = row['turn_key'].rsplit('|', 1)[0]
        status = row['status']
        codes = row['labels'].split('|') if row['labels'] else []
        check(status in STATUS and set(codes) <= set(LABELS)
              and len(codes) == len(set(codes)) and row['reason'].strip()
              and (len(codes) >= 2 if status == 'AMBIGUOUS'
                   else len(codes) == int(status == 'EXACT_FIT')), row['turn_key'])
        c = counts[sid]
        c['n'] += 1
        c[status] += 1
        code = codes[0] if status == 'EXACT_FIT' else None
        if code:
            c[code] += 1
            if previous.get(sid):
                pairs[previous[sid], code] += 1
        previous[sid] = code
        if status == 'NO_FIT':
            review.append(row)
    for c in counts.values():
        c['potential'] = c['EXACT_FIT'] + c['AMBIGUOUS']
        for group, codes in GROUPS.items():
            c[group] = sum(c[k] for k in codes.split())
    metrics = STATUS + ['potential'] + LABELS + list(GROUPS)
    rng = np.random.default_rng(SEED)
    distribution, stats = [], {}
    totals = []
    for domain in DOMAINS + ['overall']:
        if domain != 'overall':
            values = np.array([[counts[r['session_id']][k] for k in ['n'] + metrics]
                               for r in manifest if r['section'] == domain])
            totals.append((values.sum(0), values[rng.integers(50, size=(5000, 50))].sum(1)))
            point, boot = totals[-1]
        else:
            point, boot = map(sum, zip(*totals))
        stats[domain] = {'n': int(point[0])}
        for j, key in enumerate(metrics, 1):
            lo, hi = np.quantile(boot[:, j]/boot[:, 0], [.025, .975])
            item = dict(count=int(point[j]), rate=point[j]/point[0], low=lo, high=hi)
            stats[domain][key] = item
            if key in LABELS:
                distribution.append(dict(section=domain, label=key, **item))
    stats['sessions'] = {s: {k: c[k] for k in ['n'] + metrics} for s, c in counts.items()}
    save('label_distribution.csv', distribution)
    save('transition_matrix.csv', [{'from': a, **{b: pairs[a,b] for b in LABELS}}
                                   for a in LABELS])
    save('no_fit_review.csv', review, list(annotations[0]))
    (OUT/'statistics.json').write_text(json.dumps(stats, indent=2), encoding='utf8')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    manifest, inputs = sample(*map(read, sys.argv[1:]))
    for name, rows in [('sampling_manifest.csv', manifest), ('astra_input.csv', inputs)]:
        if (OUT/name).exists():
            check(read(OUT/name) == [{k: str(v) for k,v in r.items()} for r in rows],
                  'changed input')
        else:
            save(name, rows)
    source = OUT/'annotations.csv'
    if not source.exists():
        sys.exit('Waiting for Astra annotations')
    analyze(manifest, inputs, read(source))

