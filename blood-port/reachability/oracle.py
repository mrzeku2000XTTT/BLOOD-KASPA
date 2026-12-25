"""Generate deterministic reachability fixtures from pinned upstream JSON.

The reference traverses explicit parent lists with a work stack and visited set.
The Blood implementation instead marks rows in reverse topological order.
No external dependency, network, or Rust execution.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,random

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
TESTDATA=ROOT/'testing/integration/testdata'

def read(p):
    if p.suffix=='.gz':
        with gzip.open(p,'rt') as f: return json.load(f)
    return json.loads(p.read_text())

def build_graph(genesis, blocks, id_key, parents_key, selected_key=None):
    # Follow upstream stress integration test: append ORIGIN as parent of genesis.
    ids=['<ORIGIN>',genesis]+[b[id_key] for b in blocks]
    assert len(ids)==len(set(ids))
    pos={v:i for i,v in enumerate(ids)}
    rows=[[],[0]]
    selected=[len(ids),0]
    for row,b in enumerate(blocks,2):
        parents=[pos[x] for x in b[parents_key]]
        assert parents and len(parents)==len(set(parents)) and all(p<row for p in parents)
        rows.append(parents)
        if selected_key:
            parent=pos[b[selected_key]]
            assert parent in parents
            selected.append(parent)
    return ids,rows,selected

def past(rows,queried):
    visited=set()
    stack=[queried]
    while stack:
        row=stack.pop()
        if row in visited:continue
        visited.add(row)
        stack.extend(rows[row])
    return visited

def chain(selected,queried):
    result=set()
    while queried!=len(selected):
        assert queried not in result
        result.add(queried)
        queried=selected[queried]
    return result

def pack(visited,n):
    mask=bytearray((n+7)//8)
    for x in visited: mask[x//8]|=1<<(x%8)
    return mask.hex()

def encode(rows):
    # Compact deterministic fixture only: degree byte, then u16-le positive parent distances.
    result=bytearray()
    for row,ps in enumerate(rows):
        result.append(len(ps))
        for p in ps: result.extend((row-p).to_bytes(2,'little'))
    return result.hex()

def lit(xs): return '['+','.join(map(str,xs))+']'

def generate():
    lines=['// Generated from pinned upstream fixtures by oracle.py.','namespace kaspa.reachability','']
    manifest=[]
    for path in sorted((TESTDATA/'dags').glob('dag*.json')):
        data=read(path)
        ids,rows,selected=build_graph(data['GenesisID'],data['Blocks'],'ID','Parents','ExpectedSelectedParent')
        n=len(rows)
        lines += [f'test "upstream {path.stem} exhaustive DAG and selected chain" {{',
                  f'    let .Some(graph)=fixture_graph("{encode(rows)}") else {{ assert false; return }}',
                  f'    let selected: Vec<u64>={lit(selected)}',
                  f'    assert row_count(graph)=={n}']
        for node in range(n):
            lines+= [f'    assert fixture_matches(graph,{node},"{pack(past(rows,node),n)}")',
                     f'    assert fixture_chain_matches(graph,selected,{node},"{pack(chain(selected,node),n)}")']
        lines += ['}','']
        manifest.append({'fixture':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                         'upstream_blocks':n-1,'rows_with_origin':n,'edges_with_origin':sum(map(len,rows)),
                         'queried_rows':n,'dag_membership_bits_checked':n*n,'selected_chain_bits_checked':n*n})
    rng=random.Random(22322)
    for path in sorted((TESTDATA/'reachability').glob('*.json.gz')):
        data=read(path)
        assert not data[0]['parents']
        ids,rows,_=build_graph(data[0]['id'],data[1:],'id','parents')
        n=len(rows)
        middle_merge=next(i for i in range(n//2,n) if len(rows[i])>1)
        queries=sorted(set([0,1,n//4,n//2,n*3//4,n-1,middle_merge,rng.randrange(2,n),rng.randrange(2,n)]))
        lines += [f'test "upstream {path.name[:-8]} sampled full graph" {{',
                  f'    let .Some(graph)=fixture_graph("{encode(rows)}") else {{ assert false; return }}',
                  f'    assert row_count(graph)=={n}']
        for node in queries:
            lines.append(f'    assert fixture_matches(graph,{node},"{pack(past(rows,node),n)}")')
        lines += ['}','']
        manifest.append({'fixture':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                         'upstream_blocks':n-1,'rows_with_origin':n,'edges_with_origin':sum(map(len,rows)),
                         'queried_rows':queries,'dag_membership_bits_checked':n*len(queries),'selected_chain_bits_checked':0})
    return '\n'.join(lines),json.dumps(manifest,indent=2)+'\n'

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    generated,manifest=generate()
    for path,data in [(HERE/'fixture_tests.blood',generated),(HERE/'fixture-manifest.json',manifest)]:
        if args.check:
            if path.read_text()!=data: raise SystemExit(f'fixture drift: {path.name}')
        else:path.write_text(data)
    receipt=json.loads(manifest)
    print('ok:',len(receipt),'upstream fixtures;',
          sum(x['dag_membership_bits_checked'] for x in receipt),'DAG membership bits;',
          sum(x['selected_chain_bits_checked'] for x in receipt),'selected-chain bits')
