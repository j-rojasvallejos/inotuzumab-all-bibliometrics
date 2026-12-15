"""Check the repository and optionally exported VOSviewer files. Standard library only."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LEVELS = ['authors','journals','organizations','countries']
EXPECTED = [(61,1011,16936), (19,95,287), (57,863,4845), (17,133,2875)]

def load(p, delimiter=','):
    with p.open(encoding='utf-8-sig',newline='') as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))

def require(test, reason):
    if not test:
        raise ValueError(reason)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plots",type=Path,help="Also check VOSviewer outputs under this directory.")
    opts = parser.parse_args()
    for line in (ROOT/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        code, name = line.split('  ', 1)
        content=(ROOT/name).read_bytes()
        lf=content.replace(b'\r\n',b'\n')
        require(any(sha256(x).hexdigest()==code for x in (content,lf,lf.replace(b'\n',b'\r\n'))), name)
    for n, (level, expected) in enumerate(zip(LEVELS,EXPECTED),3):
        base=opts.plots/'VOSviewer' if opts.plots else None
        rows=load(ROOT/'networks'/f'fig{n}.csv')
        nodes=load(ROOT/'networks'/f'nodes_{level}.csv')
        edges=load(ROOT/'networks'/f'links_{level}.csv')
        require(len(rows)==len(nodes)==expected[0], 'Node count')
        require(len(edges)==expected[1], 'Link count')
        keys={i:r['name'] for i,r in enumerate(rows,1)}
        strength=Counter()
        original={}
        for e in edges:
            a,b,w=e['entity_1'],e['entity_2'],int(e['weight'])
            require(a<b and w>0 and (a,b) not in original, 'Invalid edge')
            original[a,b]=w
            strength[a]+=w
            strength[b]+=w
        require(len(strength)==expected[0] and sum(original.values())==expected[2], 'Network totals')
        for table in [nodes,rows]:
            require({r['name']:int(r['TLS']) for r in table}==dict(strength), 'TLS')
        if base:
            items=load(base/f'Figure_{n}_map.txt','\t')
            require(len(items)==len(rows), 'VOSviewer map length')
            for i,(v,m) in enumerate(zip(items,rows),1):
                require(int(v['id'])==i and ' '.join(m['label'].split())==v['label'], 'Labels')
                require(v['cluster']==m['cluster'] and int(v['weight<Total link strength>'])==int(m['TLS']), 'Map fields')
                require(abs(float(v['x'])*380+600-float(m['x']))<1e-5 and
                        abs(360-float(v['y'])*380-float(m['y']))<1e-5, 'Map coordinates')
            graph={}
            with (base/f'Figure_{n}_network.txt').open(encoding='utf-8') as f:
                for line in f:
                    i,j,w=map(int,line.split('\t'))
                    a,b=sorted((keys[i],keys[j]))
                    require(a!=b and w>0 and (a,b) not in graph, 'Invalid edge')
                    graph[a,b]=w
            require(graph==original, 'Network weights')
        print(f'Figure {n} verified. {len(rows)} nodes, {len(original)} links.')
if __name__=='__main__':
    main()
