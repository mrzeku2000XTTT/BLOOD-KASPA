#!/usr/bin/env python3
"""Compare compiled upstream Rust, Blood and independent transitive closure; offline."""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
PINS = {
    'interval.rs': '442b8b9daed9a0775a6d04ebfaf59304b11bc4b7486a156f9b9181bba667cc33',
    'inquirer.rs': '152cf17a07f0d70a46ac444cae262a7e19fdad8963a2748a32bd27d6dffe667b',
}
def source(root, name):
    p = root / 'consensus/src/processes/reachability' / name
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError('Unexpected upstream file: '+name)
    return data.decode()
def section(txt, begin, end):
    start = txt.index(begin)
    return txt[start:txt.index(end,start)].rstrip()
def rust_harness(interval, query):
    code=(HERE/'oracle.template.rs').read_text()
    sections={
        'CONTAINS':section(interval, 'pub fn contains(', '    pub fn strictly_contains('),
        'CHAIN':section(query, 'pub fn is_chain_ancestor_of(', '/// Returns true if'),
        'DAG':section(query, 'pub fn is_dag_ancestor_of(', '/// Finds the tree child'),
        'SEARCH':section(query,'enum SearchOutput {','#[cfg(test)]'),
    }
    for mark,fn in sections.items():
        code=code.replace('/*UPSTREAM_'+mark+'*/',fn)
    return code
def manual_graph(query):
    spec=section(query,'let manual_test = DagTestCase {','expected_past_relations:')
    rows=re.findall(r'\((\d+), vec!\[([\d, ]+)\]\)',spec)
    out=[[]]
    for n,parents in rows:
        if int(n)!=len(out)+1: raise ValueError('nonconsecutive IDs')
        out.append([int(x)-1 for x in parents.split(',')])
    if len(out)!=12: raise ValueError('expected pinned 12-block fixture')
    return out
def fixture(ps, origin=1):
    # A selected-parent tree need not be the canonical GHOSTDAG tree to test
    # this lookup. Select each fixture's first parent, build synthetic valid
    # intervals and use graph traversal to precompute a minimal covering set.
    n=len(ps); tree=[[] for _ in ps]
    outgoing=[[] for _ in ps]
    for i,row in enumerate(ps):
        if i: tree[row[0]].append(i)
        for parent in row: outgoing[parent].append(i)
    intervals=[None]*n
    def visit(i,num):
        start=num
        for child in tree[i]: num=visit(child,num)
        intervals[i]=(start,num)
        return num+1
    visit(0,origin)
    def descendants(out,i):
        result=set(); todo=[i]
        while todo:
            j=todo.pop()
            if j not in result: result.add(j);todo.extend(out[j])
        return result
    records=[]
    for i in range(n):
        all_desc=descendants(outgoing,i)
        remaining=all_desc-descendants(tree,i)
        cover=sorted((intervals[j] for j in remaining if ps[j][0] not in remaining))
        records.append((intervals[i],cover,intervals,[int(j in all_desc) for j in range(n)]))
    return records
def bspan(s):return f'span({s[0]}, {s[1]})'
def blood_tests(cases, outputs):
    lines=['namespace kaspa.reachability']
    o=iter(outputs)
    for ix,(a,fc,queries,truth) in enumerate(cases):
        expected=[next(o) for _ in queries]
        if expected!=truth:raise ValueError(f'compiled Rust vs graph closure mismatch row {ix}')
        lines+=['',f'test "compiled-rust reachability row {ix}" {{',
                '    let cover: Vec<Span> = ['+', '.join(map(bspan,fc))+']',
                '    let source = '+bspan(a)]
        for t,e in zip(queries,expected):
            lines += ['    assert dag_ancestor(source, '+bspan(t)+', cover) == .Some('+('true' if e else 'false')+')']
        lines+=['}']
    if list(o):raise ValueError('extra oracle results')
    return '\n'.join(lines)+'\n'
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source-root',type=Path,default=HERE.parent.parent)
    ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood')
    ap.add_argument('--native',action='store_true');args=ap.parse_args()
    q=source(args.source_root,'inquirer.rs'); iv=source(args.source_root,'interval.rs')
    manual=manual_graph(q)
    # FCI with multiple disjoint entries: node 1 is an extra parent of the
    # subtrees below siblings 2,3,4,5. Node 14 merges two of those branches.
    braided=[[],[0],[0],[0],[0],[0],[2,1],[3,1],[4,1],[5,1],[6],[7],[8],[9],[10,11],[12,13]]
    cases=fixture(manual)+fixture(braided,2**64-1-len(braided))
    assert max(len(c) for _,c,_,_ in cases)>=4
    with tempfile.TemporaryDirectory(prefix='blood-dag-query-') as td:
        td=Path(td); proj=td/'pkg';proj.mkdir()
        for f in ('package.blood','reachability.blood','invalid_tests.blood'):shutil.copy(HERE/f,proj/f)
        (td/'oracle.rs').write_text(rust_harness(iv,q))
        subprocess.run([args.rustc,'--version'],check=True)
        subprocess.run([args.rustc,'--edition=2024','-A','warnings','-C','debug-assertions=yes',str(td/'oracle.rs'),'-o',str(td/'oracle')],check=True)
        rows=[' '.join(str(x) for s in [a,t,*fc] for x in s) for a,fc,ts,_ in cases for t in ts]
        results=subprocess.run([str(td/'oracle')],input='\n'.join(rows)+'\n',capture_output=True,text=True,check=True)
        vals=list(map(int,results.stdout.split()))
        (proj/'parity_tests.blood').write_text(blood_tests(cases,vals))
        print(f'{len(cases)} fixture source rows, {len(vals)} queries, {sum(vals)} true answers; independent graph traversal == compiled upstream Rust',flush=True)
        print(f'Largest future covering set: {max(len(c) for _,c,_,_ in cases)} items',flush=True)
        for sub in (['--version'],['check'],['lint'],['test','--engine','vm']):
            subprocess.run([args.blood,*sub],cwd=proj,check=True)
        if args.native:subprocess.run([args.blood,'test','--engine','native'],cwd=proj,check=True)
if __name__=='__main__':main()
