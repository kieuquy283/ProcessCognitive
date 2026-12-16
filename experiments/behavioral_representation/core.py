"""Deterministic session representations. No dialogue classification occurs here."""
from collections import Counter
import hashlib
import math
import random

LABELS = 'CQ PQ REQ EVQ A FB C P RE AP RFQ RF RFN OT'.split()
GROUPS = dict(question=LABELS[:3], evaluation=LABELS[3:6],
              constructive=LABELS[6:9], active=['AP'],
              metacognition=LABELS[10:13], off_topic=['OT'])
TO_GROUP = {code: group for group, codes in GROUPS.items() for code in codes}
UNRESOLVED = ['AMBIGUOUS', 'NO_FIT', 'INSUFFICIENT_CONTEXT']
STATES = LABELS + UNRESOLVED


def entropy(values):
    total = sum(values)
    return -sum((v / total) * math.log2(v / total) for v in values if v) if total else 0.0


def shuffled(sequence, session_id, replicate, seed):
    key = f'{seed}|{session_id}|{replicate}'.encode()
    rng = random.Random(int.from_bytes(hashlib.sha256(key).digest(), 'big'))
    result = list(sequence)
    rng.shuffle(result)
    return result


def matrices(sequence, vocabulary, lag=1):
    allowed = set(vocabulary)
    counts = Counter((a, b) for a, b in zip(sequence, sequence[lag:])
                     if a in allowed and b in allowed)
    return counts


def transition(sequence, vocabulary):
    counts = matrices(sequence, vocabulary)
    outgoing = Counter()
    for (a, b), n in counts.items():
        outgoing[a] += n
    total = sum(counts.values())
    rows = [dict(source=a, target=b, count=counts[a, b],
                 probability=counts[a, b] / outgoing[a] if outgoing[a] else 0.0)
            for a in vocabulary for b in vocabulary]
    conditional = sum(n / total * entropy([counts[a, b] for b in vocabulary])
                      for a, n in outgoing.items()) if total else 0.0
    features = dict(pairs=total, affected_pairs=max(0, len(sequence)-1)-total,
                    conditional_entropy=conditional,
                    edge_entropy=entropy(list(counts.values())),
                    self_rate=sum(n for (a, b), n in counts.items() if a == b)/total if total else 0.0)
    return rows, features


def network(sequence, window):
    """Cumulative lags 1..window, directed weights 1/lag divided by pair count.

    Unresolved states remain nodes. Density and reciprocity exclude loops.
    Return lag-specific contributions to distinguish adjacent relations.
    """
    edges = Counter()
    contributions = []
    pair_count = sum(max(0, len(sequence)-d) for d in range(1, window+1))
    for lag in range(1, window+1):
        for (a, b), count in sorted(matrices(sequence, STATES, lag).items()):
            weight = count / lag / pair_count if pair_count else 0.0
            edges[a, b] += weight
            contributions.append(dict(source=a, target=b, lag=lag, count=count, weight=weight))
    nodes = sorted(set(sequence))
    off_diagonal = {(a, b) for a, b in edges if a != b}
    possible = len(nodes)*(len(nodes)-1)
    incoming, outgoing = Counter(), Counter()
    for (a, b), weight in edges.items():
        outgoing[a] += weight
        incoming[b] += weight
    total_weight = sum(edges.values())
    # PageRank, uniform dangling redistribution, loops retained.
    rank = {a: 1/len(nodes) for a in nodes} if nodes else {}
    for _ in range(1000):
        dangling = sum(rank[a] for a in nodes if not outgoing[a])
        updated = {a: (1-.85)/len(nodes)+.85*dangling/len(nodes) for a in nodes}
        for (a, b), weight in edges.items():
            updated[b] += .85*rank[a]*weight/outgoing[a]
        difference = sum(abs(updated[a]-rank[a]) for a in nodes)
        rank = updated
        if difference < 1e-12:
            break
    features = dict(nodes=len(nodes), directed_edges=len(edges), pair_count=pair_count,
                    density=len(off_diagonal)/possible if possible else 0.0,
                    reciprocity=sum((b, a) in off_diagonal for a, b in off_diagonal)/len(off_diagonal) if off_diagonal else 0.0,
                    edge_entropy=entropy(list(edges.values())), total_weight=total_weight,
                    adjacent_weight=sum(r['weight'] for r in contributions if r['lag']==1),
                    nonadjacent_weight=sum(r['weight'] for r in contributions if r['lag']>1))
    centrality = [dict(node=a, in_strength=incoming[a], out_strength=outgoing[a],
                       in_share=incoming[a]/total_weight if total_weight else 0.0,
                       out_share=outgoing[a]/total_weight if total_weight else 0.0,
                       pagerank=rank[a]) for a in nodes]
    return features, contributions, centrality


def represent(sequence):
    if not sequence or not set(sequence) <= set(STATES):
        raise ValueError('Expected a nonempty valid state sequence')
    n = len(sequence)
    counts = Counter(sequence)
    r1 = {'n_turns': n}
    confirmed = sum(counts[c] for c in LABELS)
    for code in STATES:
        r1[f'count_{code}'] = counts[code]
        r1[f'rate_{code}'] = counts[code]/n
    group_counts = {g: sum(counts[c] for c in codes) for g, codes in GROUPS.items()}
    for g, count in group_counts.items():
        r1[f'group_count_{g}'] = count
        r1[f'group_rate_{g}'] = count/n
    r1.update(confirmed=confirmed, unresolved_rate=(n-confirmed)/n,
              fine_richness=sum(counts[c]>0 for c in LABELS),
              group_richness=sum(v>0 for v in group_counts.values()),
              fine_entropy=entropy([counts[c] for c in LABELS]),
              group_entropy=entropy(list(group_counts.values())))
    r1['fine_evenness'] = r1['fine_entropy']/math.log2(r1['fine_richness']) if r1['fine_richness']>1 else 0.0
    coarse = [TO_GROUP.get(s, s) for s in sequence]
    r2, transitions = {}, {}
    for name, seq, vocab in [('fine', sequence, LABELS), ('coarse', coarse, list(GROUPS)),
                             ('status', sequence, STATES)]:
        rows, features = transition(seq, vocab)
        transitions[name] = rows
        r2.update({f'{name}_{k}': v for k, v in features.items()})
        for row in rows:
            for field in ('count','probability'):
                r2[f'{name}_{field}_{row["source"]}_{row["target"]}'] = row[field]
    r3, graphs, centralities = {}, {}, {}
    for window in (1,2,3,5):
        features, graphs[window], centralities[window] = network(sequence, window)
        r3.update({f'w{window}_{k}': v for k,v in features.items()})
        by_node = {r['node']: r for r in centralities[window]}
        for node in STATES:
            for field in ('in_strength','out_strength','in_share','out_share','pagerank'):
                r3[f'w{window}_{field}_{node}'] = by_node.get(node,{}).get(field,0.0)
    grams = {k: Counter(tuple(sequence[i:i+k]) for i in range(n-k+1)) for k in (2,3)}
    return r1, r2, r3, transitions, graphs, centralities, grams
