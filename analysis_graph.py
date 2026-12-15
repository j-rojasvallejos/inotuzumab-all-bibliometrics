"""Deterministic weighted modularity clustering and input checks for the study."""
import csv, itertools
from pathlib import Path
from collections import Counter

levels={3:'authors',4:'journals',5:'organizations',6:'countries'}
def read_graph(p, other=None):
    E = {}
    S = Counter()
    with Path(p).open(encoding='utf-8-sig', newline='') as f:
        lines = csv.reader(f)
        if next(lines) != ['entity_1', 'entity_2', 'weight']:
            raise ValueError('Check the edge-list header.')
        for a, b, raw_weight in lines:
            weight = int(raw_weight)
            if not a or not b or a >= b or weight <= 0 or (a, b) in E:
                raise ValueError(f'Invalid or duplicate edge: {a!r}, {b!r}.')
            E[a, b] = weight
            S[a] += weight
            S[b] += weight
    if other:
        with Path(other).open(encoding='utf-8-sig', newline='') as f:
            nodes = list(csv.DictReader(f))
        expected = {r['name']: int(r['TLS']) for r in nodes}
        if len(nodes) != len(expected) or expected != dict(S):
            raise ValueError('Node names or strengths disagree with the edge list.')
    return E,S

def cluster(E,S):
    """Agglomerative modularity with integer comparison and a lexical tie break."""
    W=sum(E.values())
    nodes=sorted(S)
    groups={i:[i] for i in nodes}
    strengths=dict(S)
    cross=Counter()
    for (a,b),w in E.items(): cross[tuple(sorted((a,b)))]+=w
    Q=-sum(k*k for k in S.values())
    while len(groups)>1:
        neg,a,b=min((strengths[a]*strengths[b]-2*W*cross[a,b],a,b)
                    for a,b in itertools.combinations(sorted(groups),2))
        if neg>=0:break
        Q-=2*neg
        strengths[a]+=strengths.pop(b)
        groups[a].extend(groups.pop(b))
        for c in groups:
            if c!=a: cross[tuple(sorted((a,c)))]+=cross[tuple(sorted((b,c)))]
    return sorted(groups.values(),key=lambda v:(-sum(S[n] for n in v),v[0])),Q/((2*W)**2)

