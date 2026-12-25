#!/usr/bin/env python3
"""Offline snapshot lineage: archived rows => Blood state => owned reachability index."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
PINS = {
    'ghostdag-coloring/coloring.blood':'915fceeabe27098dcc8c410c78bc40e552b940fccecb66761dd791a9da5d6d35',
    'dag-state-replay/state.blood':'33e2c47ee0d253c18685b492e6b25acaea64f1dd3e8eb433ef38ea2aa957c8c1',
    'dag-reachability-lab/reachability.blood':'d64650a744b350ea69c36231c3d1b6ab0ff0da067c0c390677bd4340ae286ad4',
    'dag-reachability-lab/verify.py':'37bc19dc3f59b41951b4e25552c69fde283c1fb29ad324b95ce01c1407761d85',
    'dag-reachability-lab/oracle.template.rs':'c630882ac1fc19711a1124ae2182f6481da4da17932f2faac7f36a5a27521773',
}
FIXTURES = ['6e1fbe4599d405bdeab686c8546b666eb435e4274745a691c87b7e29c615c72a','360921785867d097b42c9703f387b6ec57b16a3e076350bb97030f93ecf60bed','c01bf3a51787cfd40c66e41eb972d67fe4c256a8431aa78dfda144e1dafd9646','7137bde3b8623b65e1def5e5a4e6adccca6a82e211c162b8b7bed07abf470cfd','c082a10ea76c3346c75bac8feb0a6b1cfd1a822730e599ebc9c2587a73d72674','0c551ad45c81fb3e34d97f8eec08befd908a7f324100eb2a5d473003de73841e']
def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin: raise ValueError(f'input pin mismatch: {path}')
    return raw
def datasets(root):
    base=root/'testing/integration/testdata'
    for i,digest in enumerate(FIXTURES):
        doc=json.loads(checked(base/'dags'/f'dag{i}.json',digest))
        blocks=doc['Blocks']
        ids=[doc['GenesisID']]+[r['ID'] for r in blocks]
        mapping={x:i for i,x in enumerate(ids)}
        yield (f'dag{i}',doc['K'],[x.encode().ljust(32,b'\0') for x in ids],
               [[]]+[[mapping[p] for p in r['Parents']] for r in blocks],
               [65535]+[mapping[r['ExpectedSelectedParent']] for r in blocks],1539502703)
    archive=base/'dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
    checked(archive,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
    with gzip.open(archive,'rt') as f:
        config=json.loads(next(f)); hs=[json.loads(next(f))['header'] for i in range(8)]
    assert config['skip_proof_of_work'] and config['blockrate']['ghostdag_k']==20
    ids=[bytes.fromhex(h['hash']) for h in hs]
    m={k:i for i,k in enumerate(ids)}
    parents=[[]]+[[m[bytes.fromhex(p)] for p in h['parentsByLevel'][0]] for h in hs[1:]]
    selected=[65535]+[max(ps,key=lambda j:(int(hs[j]['blueWork'],16),ids[j])) for ps in parents[1:]]
    # Archived blueWork and shortest-child compact target, not an invented weight.
    bits=hs[0]['bits']; assert all(h['bits']==bits for h in hs)
    target=(bits&0x007fffff) << (8*((bits>>24)-3))
    own=(1<<256)//(1+target)
    assert own==int(hs[1]['blueWork'],16)-int(hs[0]['blueWork'],16)
    yield 'archive devnet 0 through 7',20,ids,parents,selected,own

def local_oracle(ps,sel):
    n=len(ps)
    outgoing=[[] for _ in ps]; tree=[[] for _ in ps]
    for i in range(1,n):
        assert sel[i] in ps[i]
        tree[sel[i]].append(i)
        for p in ps[i]: assert 0<=p<i; outgoing[p].append(i)
    def descend(g,i):
        seen={i}; todo=[i]
        while todo:
            cur=todo.pop()
            for child in g[cur]:
                if child not in seen: seen.add(child); todo.append(child)
        return seen
    spans=[None]*n
    def visit(i,t):
        a=t
        for c in tree[i]: t=visit(c,t)
        spans[i]=(a,t)
        return t+1
    assert visit(0,1)==1+n
    covers=[]; truth=[]
    for i in range(n):
        all_future=descend(outgoing,i); remaining=all_future-descend(tree,i)
        roots=sorted((r for r in remaining if sel[r] not in remaining),key=lambda r:spans[r][0])
        assert all(spans[r][1]<spans[s][0] for r,s in zip(roots,roots[1:]))
        covers.append(roots);truth.extend(int(j in all_future) for j in range(n))
    return spans,covers,truth
def literal(x):
    if isinstance(x,bytes): x=list(x)
    if isinstance(x,(list,tuple)): return '['+','.join(literal(o) for o in x)+']'
    return str(x)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rust-root',required=True,type=Path)
    ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood')
    args=ap.parse_args()
    for rel,pin in PINS.items(): checked(PORT/rel,pin)
    merged=runpy.run_path(str(PORT/'dag-reachability-lab/verify.py'))
    rust=merged['rust_harness'](*(merged['source'](args.rust_root,name) for name in ('interval.rs','inquirer.rs')))
    env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
    with tempfile.TemporaryDirectory(prefix='blood-snapshot-reach-') as tmp:
        tmp=Path(tmp); pkg=tmp/'package'; pkg.mkdir()
        for f in HERE.glob('*.blood'): shutil.copy(f,pkg/f.name)
        for rel in PINS:
            if rel.endswith('.blood'): shutil.copy(PORT/rel,pkg/Path(rel).name)
        (tmp/'oracle.rs').write_text(rust)
        def run(cmd,**kw): return subprocess.run(cmd,env=env,check=True,**kw)
        run([args.rustc,'--version'])
        run([args.rustc,'-A','warnings','--edition=2024','-C','debug-assertions=yes',tmp/'oracle.rs','-o',tmp/'oracle'])
        tests=['namespace kaspa.dagstate']; total=positives=xc=roots_total=restored=0
        for name,k,ids,parents,selected,work in datasets(args.rust_root):
            spans,covers,expected=local_oracle(parents,selected); n=len(ids)
            oracle_in=[' '.join(str(v) for p in [spans[a],spans[b],*[spans[r] for r in covers[a]]] for v in p) for a in range(n) for b in range(n)]
            actual=list(map(int,run([tmp/'oracle'],input='\n'.join(oracle_in)+'\n',capture_output=True,text=True).stdout.split()))
            if actual!=expected: raise ValueError('upstream Rust query disagrees with parent traversal')
            total+=n*n;positives+=sum(actual)
            x=sum(1 for a in range(n) for b in range(n) if expected[a*n+b] and not(spans[a][0]<=spans[b][0]<=spans[b][1]<=spans[a][1]))
            roots_total+=sum(map(len,covers));xc+=x;restored+=n
            print(f'{name}: {n} rows, {n*n} queries, {x} cross-tree true',flush=True)
            tests.extend([f'test "{name} hash lookup from canonical snapshot compared with compiled Rust" {{',
                f'let ids: Vec<Vec<u8>> = {literal(ids)}',
                f'let parents: Vec<Vec<u64>> = {literal(parents)}',
                f'let .Some(s) = expected_state({k},ids,parents,{literal(selected)},{literal(work.to_bytes(24,"little"))}) else {{ assert false; return }}',
                'let .Some(idx) = restore_reach(snapshot(s)) else { assert false; return }',
                f'assert exact_index(idx,ids,{literal([a for a,b in spans])},{literal([b for a,b in spans])},{literal(covers)},{literal(actual)})','}'])
        (pkg/'oracle_tests.blood').write_text('\n'.join(tests)+'\n')
        print(f'{restored} rows in 7 independent snapshots; {total} hash queries per runtime, {positives} true, {xc} cross-tree, {roots_total} cover roots',flush=True)
        for command in (['--version'],['check'],['lint'],['test','--engine','vm'],['test','--engine','native']):
            run([args.blood,'--db',tmp/'db',*command],cwd=pkg)
if __name__=='__main__': main()
